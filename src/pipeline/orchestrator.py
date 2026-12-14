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

class PipelineOrchestrator:
    """
    Coordinates asynchronous execution of the multi-agent pipeline and manages
    the Human-in-the-Loop (HITL) pause-and-resume states at:
    - GATE 1: Creative Blueprint (Script & Visual Cues)
    - GATE 2: Quiz Assessment
    - GATE 3: Final Reel Decision
    """

    @staticmethod
    def _update_stage(
        db: Session,
        job_id: str,
        stage_name: str,
        status: str,
        progress: int = 100,
        log_message: Optional[str] = None
    ):
        stage = db.query(JobStage).filter(
            JobStage.job_id == job_id,
            JobStage.stage_name == stage_name
        ).first()
        if stage:
            stage.status = status
            stage.progress_percent = progress
            if log_message:
                stage.log_message = log_message
            stage.updated_at = datetime.utcnow()
            db.commit()

    @staticmethod
    def _archive_reel(job: Any, mp4_path: str, script_dict: Dict[str, Any], tier_label: str = "") -> Optional[str]:
        """Copies the finished reel and a small metadata file into the reels library folder. Test renders, not published reels."""
        import re
        import shutil
        from src.services.config_loader import load_json
        folder = load_json("pipeline.json").get("archive_dir")
        if not folder:
            return None
        root = folder if os.path.isabs(folder) else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), folder)
        os.makedirs(root, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "_", (job.topic_title or "reel").lower()).strip("_")[:50]
        stem = f"{datetime.utcnow().strftime('%Y-%m-%d_%H%M')}_{slug}_{job.id[:8]}"
        shutil.copyfile(mp4_path, os.path.join(root, stem + ".mp4"))
        sb = script_dict.get("storyboard") or {}
        meta = {
            "topic": job.topic_title, "subject": job.subject, "class_level": job.class_level, "exam_type": job.exam_type, "tier": tier_label,
            "job_id": job.id, "created_utc": datetime.utcnow().isoformat(), "status": "test render, not published, not reviewed",
            "layout": sb.get("layout"), "look": sb.get("style_bible"), "qa_notes": sb.get("qa"),
            "narration": [a.get("spoken_text") for a in (script_dict.get("acts") or [])],
        }
        with open(os.path.join(root, stem + ".json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=1, ensure_ascii=False)
        return os.path.join(root, stem + ".mp4")

    @staticmethod
    def _script_fingerprint(script: ReelScript) -> str:
        """Identifies the narration a pre-generated quiz was written for; an edited script invalidates it."""
        import hashlib
        return hashlib.sha1("\n".join(a.spoken_text.strip() for a in script.acts).encode("utf-8")).hexdigest()

    @classmethod
    def _costed(cls, job_id: str, fn):
        """Runs a pipeline stage with the job's spend ledger active, so every paid call (text, vision, image, voice) is priced and
        added to it. Nested stage calls (auto-advance) share the outer ledger. The total is saved with the job when the outermost stage ends."""
        from src.services.media import usage
        from src.services.media.ledger import SpendLedger
        if usage.current_job_id() == job_id:
            return fn()
        db = SessionLocal()
        try:
            job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
            tier_cfg = get_tier(job.generation_tier) if job else get_tier(None)
            prior = (json.loads(job.script_data).get("cost") if job and job.script_data else None)
            tier_key = tier_cfg["key"]
        finally:
            db.close()
        ledger = SpendLedger.from_dict(prior, tier_cfg["cost_cap_usd"]) if prior else SpendLedger(tier_cfg["cost_cap_usd"])
        with usage.job_scope(job_id, ledger, tier_key):
            try:
                return fn()
            finally:
                cls._save_cost(job_id, ledger)

    @classmethod
    def _save_cost(cls, job_id: str, ledger) -> None:
        from src.services import quality_gate
        db = SessionLocal()
        try:
            job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
            if not job or not job.script_data:
                return
            script_dict = json.loads(job.script_data)
            cost = ledger.to_dict()
            for e in cost["entries"]:
                e.pop("token", None)
            script_dict["cost"] = cost
            if script_dict.get("premium"):
                script_dict["premium"]["cost"] = cost
            if script_dict.get("quality_gate"):
                script_dict["quality_gate"] = quality_gate.evaluate(script_dict, quiz_issues=(script_dict.get("quiz_check") or {}).get("issues"),
                                                                    tier_limits=get_tier(job.generation_tier).get("limits"))
            job.script_data = json.dumps(script_dict)
            db.commit()
        except Exception as e:
            print(f"⚠️ Could not save the cost report for job {job_id}: {e}")
        finally:
            db.close()

    @classmethod
    def run_stage1_blueprint(cls, job_id: str, avatar_id: Optional[str] = "AUTO", auto_advance: bool = False):
        return cls._costed(job_id, lambda: cls._stage1_blueprint(job_id, avatar_id, auto_advance))

    @classmethod
    def run_stage2_quiz(cls, job_id: str, auto_advance: bool = False):
        return cls._costed(job_id, lambda: cls._stage2_quiz(job_id, auto_advance))

    @classmethod
    def run_stage3_video_synthesis(cls, job_id: str):
        return cls._costed(job_id, lambda: cls._stage3_video_synthesis(job_id))

    @classmethod
    def _stage1_blueprint(cls, job_id: str, avatar_id: Optional[str] = "AUTO", auto_advance: bool = False):
        from src.pipeline import stage1_blueprint
        return stage1_blueprint.run(cls, job_id, avatar_id, auto_advance)

    @classmethod
    def _stage2_quiz(cls, job_id: str, auto_advance: bool = False):
        from src.pipeline import stage2_quiz
        return stage2_quiz.run(cls, job_id, auto_advance)

    @classmethod
    def run_pipeline_end_to_end(cls, job_id: str, avatar_id: Optional[str] = "AUTO"):
        """
        Direct End-to-End Autonomous Reel Factory:
        Executes Stage 1 (Creative Blueprint & Visual Scenes) -> Stage 2 (Assessment Quizzes)
        -> Stage 3 (Neural Speech, Karaoke Subtitles, Audio Mixing, and Video Clip Compositing)
        without intermediate human pause gates, delivering the final ready-to-view MP4.
        """
        cls.run_stage1_blueprint(job_id=job_id, avatar_id=avatar_id, auto_advance=True)

    @classmethod
    def _align_storyboard_to_word_timestamps(cls, storyboard: Any, word_timestamps: list):
        """Aligns each scene's start_sec and end_sec to real speech audio word timestamps."""
        if not word_timestamps or not storyboard or not storyboard.scenes:
            return
        
        import re
        total_audio_end = word_timestamps[-1].end_sec
        w_idx = 0
        num_words = len(word_timestamps)
        
        for i, scene in enumerate(storyboard.scenes):
            clean_line = scene.spoken_line.strip().strip('.')
            if clean_line.startswith('...'):
                clean_line = clean_line[3:].strip()
            s_words = [re.sub(r'[^a-zA-Z0-9\u0900-\u097f]', '', w.lower()) for w in clean_line.split() if re.sub(r'[^a-zA-Z0-9\u0900-\u097f]', '', w)]
            
            start_w = w_idx
            matched = 0
            while w_idx < num_words and matched < len(s_words):
                w_clean = re.sub(r'[^a-zA-Z0-9\u0900-\u097f]', '', word_timestamps[w_idx].word.lower())
                if w_clean == s_words[matched]:
                    matched += 1
                w_idx += 1
            end_w = max(start_w, w_idx - 1)
            
            scene.start_sec = word_timestamps[start_w].start_sec if start_w < num_words else 0.0
            scene.end_sec = word_timestamps[min(end_w, num_words - 1)].end_sec
            
        # Seamlessly chain scene boundaries
        for i in range(len(storyboard.scenes) - 1):
            curr = storyboard.scenes[i]
            nxt = storyboard.scenes[i + 1]
            curr.end_sec = nxt.start_sec
            
        # Last scene finishes with a subtle buffer matching total audio duration
        last_scene = storyboard.scenes[-1]
        last_scene.end_sec = max(last_scene.start_sec + 2.5, total_audio_end + 0.6)

    @classmethod
    def _stage3_video_synthesis(cls, job_id: str):
        from src.pipeline import stage3_video
        return stage3_video.run(cls, job_id)

