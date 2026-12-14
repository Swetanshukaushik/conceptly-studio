"""Stage 1: curriculum, writer (dossier, script, quiz), checks, routing and 3D scene design; pauses at Gate 1.

Called as PipelineOrchestrator._stage1_blueprint(...); `cls` is PipelineOrchestrator, so its helpers (cls._update_stage, ...) are used unchanged."""
import hashlib
import os
import json
from src.services import reel_options
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from src.core.config import settings
from src.database.session import SessionLocal
from src.models.entities import ReelJob, JobStage, ReelArtifact
from src.models.schemas import JobStatus, ReelGenerationTier, ReelScript, QuizPayload, DomainPedagogyDossier, PREMIUM_FAMILY
from src.services.curriculum_resolver import curriculum_resolver
from src.agents.curriculum_agent import CurriculumAgent
from src.agents.script_agent import ScriptAgent
from src.agents.factcheck_agent import FactCheckAgent
from src.agents.quiz_agent import QuizAgent
from src.services.llm_factory import LLMFactory
from src.agents.scene_director import SceneDirectorAgent
from src.engines.visuals.visual_factory import VisualAssetFactory
from src.engines.tts.tts_engine import TTSFactory, EdgeTTSEngine
from src.engines.render.subtitle_generator import SubtitleGenerator
from src.engines.render.card_renderer import CardRenderer
from src.engines.render.audio_mixer import AudioMixer
from src.engines.render.ffmpeg_compositor import FFmpegCompositor
from src.engines.render.motion_compositor import FFmpegMotionCompositor
from src.engines.storage.storage_service import get_storage_service
from src.services.tiers import get_tier, require_available


def run(cls, job_id: str, avatar_id: Optional[str] = "AUTO", auto_advance: bool = False):
    """
    Step 1: Curriculum Discovery -> Concept Extraction -> Scriptwriting -> Fact Check -> Scene Directing.
    If auto_advance is True, immediately advances through Gate 1 to Stage 2 and Stage 3 (Direct End-to-End).
    Otherwise pauses at GATE_1_READY for creator review.
    """
    db = SessionLocal()
    try:
        job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
        if not job:
            return

        tier = ReelGenerationTier(job.generation_tier)

        # Enforce API Key requirement: avoid silent fallback
        from src.services.llm_factory import LLMFactory
        if not LLMFactory.is_llm_configured() and not settings.ALLOW_OFFLINE_DEV_FALLBACK:
            raise RuntimeError("Missing GEMINI_API_KEY: Please configure your Google Gemini API key in .env to dynamically generate blueprints and screenplays without hardcoding.")

        # Tier-aware Visual Requirement: strictly NO silent fallbacks
        if tier == ReelGenerationTier.TIER_4_CINEMA or (tier in PREMIUM_FAMILY and get_tier(job.generation_tier)["renderer"] != "studio3d"):
            if not (settings.FAL_KEY or settings.KLING_API_KEY or settings.RUNWAY_API_KEY or settings.LUMA_API_KEY):
                raise RuntimeError(
                    f"Credits Finished: Tier '{tier.value}' requires an external video model with active credits. "
                    "Please configure FAL_KEY (recommended for Fal.ai Kling / LTX) or RUNWAY_API_KEY in your .env file."
                )

        # 1. Curriculum Discovery
        cls._update_stage(db, job_id, "CURRICULUM_DISCOVERY", "IN_PROGRESS", 20, "Resolving topic in curriculum hierarchy...")
        resolved = curriculum_resolver.resolve_topic(
            topic_title=job.topic_title,
            exam_type=job.exam_type,
            class_level=job.class_level,
            subject=job.subject
        )
        job.topic_id = resolved["topic_id"]
        db.commit()
        cls._update_stage(db, job_id, "CURRICULUM_DISCOVERY", "COMPLETED", 100, f"Resolved topicId: {job.topic_id}")

        # Resolve Character Avatar early so Domain Ingestion is attuned to the presenter persona
        from src.services.avatar_catalog import AvatarCatalogService
        avatar = AvatarCatalogService.resolve_avatar(
            exam_type=job.exam_type,
            subject=job.subject,
            tier=tier.value,
            avatar_id=avatar_id,
            topic_title=job.topic_title
        )

        # 2. Stage 0: Deep Domain & Pedagogical Assessment (Powered by selected Script Generator)
        script_gen = getattr(job, "script_generator", "AUTO") or "AUTO"
        cls._update_stage(db, job_id, "CONCEPT_EXTRACTION", "IN_PROGRESS", 40, f"Running Domain Assessment via {script_gen} engine...")
        from src.agents.domain_intelligence_agent import DomainIntelligenceAgent
        from src.services.config_loader import load_json as _pipeline_cfg
        # One request writes dossier, script and quiz together (falls back to the per-agent chain offline)
        use_writer = bool(_pipeline_cfg("pipeline.json").get("consolidated_writer")) and LLMFactory.is_llm_configured()
        pending_quiz = None
        if use_writer:
            from src.agents.writer_agent import WriterAgent
            # A retry after a later failure keeps the script already written, so the shots and stills made for it stay valid
            writer_ckpt = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id, "writer_checkpoint.json")
            try:
                with open(writer_ckpt, encoding="utf-8") as f:
                    saved = json.load(f)
                dossier, script, pending_quiz = DomainPedagogyDossier.parse_obj(saved["dossier"]), ReelScript.parse_obj(saved["script"]), (QuizPayload.parse_obj(saved["quiz"]) if saved.get("quiz") else None)
                cls._update_stage(db, job_id, "CONCEPT_EXTRACTION", "IN_PROGRESS", 50, "Reusing the script written before the failure...")
            except (OSError, ValueError, KeyError):
                _Writer = WriterAgent
                if int(_pipeline_cfg("pipeline.json").get("writer_version", 1)) >= 2:
                    from src.agents.writer_v2 import WriterV2 as _Writer   # plan -> draft -> critique -> revise
                dossier, script, pending_quiz = _Writer.write(
                    topic_title=job.topic_title, exam_type=job.exam_type, class_level=job.class_level, subject=job.subject,
                    tier=tier, avatar_name=f"{avatar.name} ({avatar.title})", provider=script_gen, topic_id=job.topic_id,
                    notes="\n\n".join(x for x in (getattr(job, "custom_prompt", None), reel_options.grounding_notes(job)) if x) or None
                )
                os.makedirs(os.path.dirname(writer_ckpt), exist_ok=True)
                if getattr(_Writer, "last_report", None):
                    with open(os.path.join(os.path.dirname(writer_ckpt), "writer_report.json"), "w", encoding="utf-8") as f:
                        json.dump(_Writer.last_report, f, ensure_ascii=False, indent=1)
                with open(writer_ckpt, "w", encoding="utf-8") as f:
                    json.dump({"dossier": dossier.dict(), "script": script.dict(), "quiz": pending_quiz.dict() if pending_quiz is not None else None}, f)
        else:
            dossier = DomainIntelligenceAgent.analyze_topic_domain(
                topic_title=job.topic_title,
                exam_type=job.exam_type,
                class_level=job.class_level,
                subject=job.subject,
                tier=tier,
                avatar_name=f"{avatar.name} ({avatar.title})",
                provider=script_gen
            )
        concept = DomainIntelligenceAgent.to_concept_breakdown(dossier)
        cls._update_stage(db, job_id, "CONCEPT_EXTRACTION", "COMPLETED", 100, f"Hook: {dossier.counter_intuitive_hook} [{dossier.provider_used}]")

        # Dynamic Character Store Resolution: Update avatar if AI chose a specific persona
        if dossier.chosen_character_name and avatar_id in ("AUTO", "DEFAULT", None, ""):
            avatar = AvatarCatalogService.resolve_avatar(
                exam_type=job.exam_type,
                subject=job.subject,
                tier=tier.value,
                avatar_id="AUTO",
                topic_title=job.topic_title,
                ai_chosen_character_name=dossier.chosen_character_name,
                ai_visual_brief=dossier.character_visual_brief_3d,
                ai_voice_persona=dossier.character_voice_persona
            )

        # 3. Scriptwriting (Isaac Newton-inspired Natural Philosopher Spoken Narration)
        cls._update_stage(db, job_id, "SCRIPTWRITING", "IN_PROGRESS", 60, f"Drafting spoken narration ({script_gen} engine)...")
        if not use_writer:
            script = ScriptAgent.generate_script(
                concept=concept,
                tier=tier,
                target_duration_sec=60,
                script_generator=script_gen
            )

        # 4. Fact Check & Guardrail
        is_valid, report, script = FactCheckAgent.verify_and_clean_script(script)

        # 5. Scene Directing
        tier_cfg = require_available(job.generation_tier)
        use_3d = tier_cfg["renderer"] == "studio3d"
        job_output_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id)
        frames_dir = os.path.join(job_output_dir, "storyboard_frames")
        assets_dir = os.path.join(job_output_dir, "assets")
        os.makedirs(frames_dir, exist_ok=True)

        premium_record = None
        if use_3d:
            cls._update_stage(db, job_id, "SCRIPTWRITING", "IN_PROGRESS", 80, "Designing 3D scenes for each narration beat...")
            from src.agents.scene3d_director import Scene3DDirector
            from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
            from src.services.concept_router import route as route_topic
            route = route_topic(job.subject, job.topic_title, tier=tier, provider=script_gen)
            cls._update_stage(db, job_id, "SCRIPTWRITING", "IN_PROGRESS", 80, f"Routed to the {route['label']} pack ({route['method']}). Designing 3D scenes...")
            from src.services.config_loader import load_json as _cfg
            premium_record = None
            if tier_cfg.get("scene_mode") in ("generated_stills", "generated_clips") and route["pack"] in _cfg("premium.json")["supported_packs"]:
                from src.services.premium.director import direct_premium_storyboard
                cls._update_stage(db, job_id, "SCRIPTWRITING", "IN_PROGRESS", 82, "Planning shots and generating stills under the spend cap...")
                result = direct_premium_storyboard(script=script, subject=job.subject, class_level=job.class_level, exam_type=job.exam_type,
                                                   assets_dir=assets_dir, tier=tier, provider=script_gen, route=route)
                storyboard, premium_record = result["storyboard"], result["premium"]
            else:
                storyboard = Scene3DDirector.direct_storyboard(
                    route=route, script=script, subject=job.subject, class_level=job.class_level, exam_type=job.exam_type,
                    assets_dir=assets_dir, tier=tier, provider=script_gen, look=reel_options.look_for(job)
                )
                if tier_cfg.get("scene_mode") in ("generated_stills", "generated_clips"):
                    storyboard.qa = (storyboard.qa or []) + [f"{route['label']} renders on the in-house 3D engine inside Premium; the premium voice still applies."]
            # Gate 1 previews come from the same 3D scenes the final video plays, one frame per scene.
            # Vision QA scores each frame and re-designs low-scoring beats once before the creator sees them.
            qa_notes = list(storyboard.qa or [])
            if premium_record is None and _cfg("qa.json").get("enabled", True):
                cls._update_stage(db, job_id, "SCRIPTWRITING", "IN_PROGRESS", 90, "Vision QA: reviewing each 3D scene...")
                qa_notes += Scene3DDirector.vision_review(storyboard, assets_dir, frames_dir, tier=tier, provider=script_gen)
                for scene in storyboard.scenes:
                    scene.image_url = f"/media/jobs/{job_id}/storyboard_frames/scene_{scene.scene_number:02d}.png"
            else:
                preview_spec = Studio3DEngine.build_spec(storyboard, look=storyboard.style_bible)
                mids = [sc.start_sec + 0.55 * (sc.end_sec - sc.start_sec) for sc in storyboard.scenes]
                stills = Studio3DEngine.render_stills(preview_spec, mids, frames_dir, assets_dir=assets_dir)
                for scene, still in zip(storyboard.scenes, stills):
                    target = os.path.join(frames_dir, f"scene_{scene.scene_number:02d}.png")
                    os.replace(still, target)
                    scene.image_path = target
                    scene.image_url = f"/media/jobs/{job_id}/storyboard_frames/scene_{scene.scene_number:02d}.png"
            storyboard.qa = qa_notes or None
        else:
            cls._update_stage(db, job_id, "SCRIPTWRITING", "IN_PROGRESS", 80, f"Directing scenes with {avatar.name} ({avatar.title})...")
            storyboard = SceneDirectorAgent.direct_storyboard(
                script=script,
                subject=job.subject,
                class_level=job.class_level,
                exam_type=job.exam_type,
                tier=tier,
                avatar=avatar
            )
            VisualAssetFactory.reset_job_session()
            for scene in storyboard.scenes:
                img_path = os.path.join(frames_dir, f"scene_{scene.scene_number:02d}.png")
                VisualAssetFactory.render_scene_image(
                    scene=scene,
                    output_image_path=img_path,
                    tier=tier,
                    avatar=avatar
                )
                scene.image_path = img_path
                scene.image_url = f"/media/jobs/{job_id}/storyboard_frames/scene_{scene.scene_number:02d}.png"

        script.storyboard = storyboard
        cls._update_stage(db, job_id, "SCRIPTWRITING", "COMPLETED", 100, f"Screenplay & {len(storyboard.scenes)} visual scenes generated.")

        # Save script, storyboard & assigned avatar persona to job
        script_dict = script.dict()
        script_dict["avatar"] = avatar.dict()
        script_dict["domain_dossier"] = dossier.dict()
        script_dict["script_generator"] = script_gen
        script_dict["tts_vocal_direction"] = script.tts_vocal_direction
        if pending_quiz is not None:
            script_dict["pending_quiz"] = pending_quiz.dict()
            script_dict["pending_quiz_for"] = cls._script_fingerprint(script)
        from src.services import quality_gate
        quiz_issues = quality_gate.quiz_problems(script_dict.get("pending_quiz"), script_dict, tier=tier, provider=script_gen) if pending_quiz is not None else []
        if quiz_issues:
            script_dict.pop("pending_quiz", None)   # a quiz that disagrees with the narration is regenerated after Gate 1 instead of shipped
            script_dict["quiz_check"] = {"dropped_pending_quiz": quiz_issues}
        if use_3d and premium_record is not None:
            script_dict["premium"] = premium_record
        hook = quality_gate.review_hook(script_dict, tier=tier, provider=script_gen)   # only called when the keyword check misses the opener
        if hook:
            script_dict["hook_review"] = hook
        script_dict["quality_gate"] = quality_gate.evaluate(script_dict, tier_limits=get_tier(job.generation_tier).get("limits"))
        job.script_data = json.dumps(script_dict)

        if auto_advance:
            job.status = JobStatus.GATE_1_APPROVED.value
            cls._update_stage(db, job_id, "GATE_1_REVIEW", "COMPLETED", 100, "Auto-advanced: Screenplay and visual beats confirmed.")
            db.commit()
            db.close()
            cls.run_stage2_quiz(job_id=job_id, auto_advance=True)
            return
        else:
            job.status = JobStatus.GATE_1_READY.value
            cls._update_stage(db, job_id, "GATE_1_REVIEW", "IN_PROGRESS", 50, "Awaiting creator approval of screenplay and visual storyboard.")
            db.commit()

    except Exception as e:
        import traceback
        traceback.print_exc()
        job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED.value
            job.error_message = str(e)
            db.commit()
        print(f"❌ Stage 1 Pipeline Error on Job {job_id}: {e}")
    finally:
        try:
            db.close()
        except Exception as _e:
            from src.services.errors import swallowed; swallowed("orchestrator._stage1_blueprint", _e)
            pass
