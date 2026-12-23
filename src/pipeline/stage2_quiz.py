"""Stage 2: the checkpoint quiz from the approved script; pauses at Gate 2.

Called as PipelineOrchestrator._stage2_quiz(...); `cls` is PipelineOrchestrator, so its helpers (cls._update_stage, ...) are used unchanged."""
import json

from src.database.session import SessionLocal
from src.models.entities import ReelJob
from src.models.schemas import JobStatus, ReelGenerationTier, ReelScript, QuizPayload
from src.agents.quiz_agent import QuizAgent


def run(cls, job_id: str, auto_advance: bool = False):
    """
    Step 2: Triggered after Gate 1 approval.
    Produces Quiz MCQs based on approved script.
    If auto_advance is True, immediately advances to Stage 3 Video Synthesis.
    Otherwise pauses at GATE_2_READY.
    """
    db = SessionLocal()
    try:
        job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
        if not job or not job.script_data:
            return

        tier = ReelGenerationTier(job.generation_tier)
        script_dict = json.loads(job.script_data)
        script = ReelScript.parse_obj(script_dict)

        cls._update_stage(db, job_id, "GATE_1_REVIEW", "COMPLETED", 100, "Script & Storyboard approved by creator.")
        cls._update_stage(db, job_id, "QUIZ_GENERATION", "IN_PROGRESS", 50, "Generating checkpoint concept-testing MCQs...")

        pending = script_dict.get("pending_quiz")
        if pending and script_dict.get("pending_quiz_for") == cls._script_fingerprint(script):
            quiz = QuizPayload.parse_obj(pending)  # written with the script in the one-call writer; script unchanged since
        else:
            quiz = QuizAgent.generate_quiz(
                script=script,
                topic_id=job.topic_id,
                tier=tier,
                domain_dossier=script_dict.get("domain_dossier")
            )

        from src.services import quality_gate
        issues = quality_gate.quiz_problems(quiz.dict(), script_dict, tier=tier, provider=getattr(job, "script_generator", "AUTO") or "AUTO")
        if issues:   # one regeneration with the objections, then keep the result and flag it for the creator
            quiz = QuizAgent.generate_quiz(script=script, topic_id=job.topic_id, tier=tier, domain_dossier=script_dict.get("domain_dossier"), feedback=issues)
            issues = quality_gate.quiz_problems(quiz.dict(), script_dict, tier=tier, provider=getattr(job, "script_generator", "AUTO") or "AUTO")
        script_dict["quiz_check"] = {"issues": issues}
        script_dict["quality_gate"] = quality_gate.evaluate(script_dict, quiz_issues=issues)
        job.script_data = json.dumps(script_dict)
        job.quiz_data = json.dumps(quiz.dict())
        cls._update_stage(db, job_id, "QUIZ_GENERATION", "COMPLETED", 100, f"Generated {len(quiz.questions)} checkpoint questions.")

        if auto_advance:
            job.status = JobStatus.GATE_2_APPROVED.value
            cls._update_stage(db, job_id, "GATE_2_REVIEW", "COMPLETED", 100, "Auto-advanced: Checkpoint assessment confirmed.")
            db.commit()
            db.close()
            cls.run_stage3_video_synthesis(job_id=job_id)
            return
        else:
            job.status = JobStatus.GATE_2_READY.value
            cls._update_stage(db, job_id, "GATE_2_REVIEW", "IN_PROGRESS", 50, "Awaiting creator approval of quiz questions.")
            db.commit()

    except Exception as e:
        import traceback
        traceback.print_exc()
        job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED.value
            job.error_message = str(e)
            db.commit()
        print(f"❌ Stage 2 Pipeline Error on Job {job_id}: {e}")
    finally:
        try:
            db.close()
        except Exception as _e:
            from src.services.errors import swallowed; swallowed("orchestrator._stage2_quiz", _e)
            pass
