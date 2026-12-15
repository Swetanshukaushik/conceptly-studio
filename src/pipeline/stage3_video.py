"""Stage 3: voice, word timings, subtitles, 3D render and audio mix into the final reel; pauses at Gate 3.

Called as PipelineOrchestrator._stage3_video_synthesis(...); `cls` is PipelineOrchestrator, so its helpers (cls._update_stage, ...) are used unchanged."""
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


def run(cls, job_id: str):
    """
    Step 3: Triggered after Gate 2 approval.
    Executes Voice Synthesis + Word Chronometry + Kinetic Subtitles + Movie Compositing.
    Pauses at GATE_3_READY with rendered MP4 inside the mobile simulator player.
    """
    db = SessionLocal()
    try:
        job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
        if not job or not job.script_data:
            return

        job.status = JobStatus.PROCESSING.value
        db.commit()

        tier = ReelGenerationTier(job.generation_tier)
        script_dict = json.loads(job.script_data)
        script = ReelScript.parse_obj(script_dict)

        job_output_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id)
        os.makedirs(job_output_dir, exist_ok=True)

        # 1. Voice Synthesis & Word Chronometry directly from scene lines for 1-to-1 sync
        cls._update_stage(db, job_id, "VOICE_SYNTHESIS", "IN_PROGRESS", 20, f"Synthesizing neural speech ({tier.value} tier)...")
        from src.services.media import usage as _usage_mod
        tts_engine = TTSFactory.get_engine(tier, ledger=_usage_mod.current_ledger())
        
        # Crucial: Synthesize from richly punctuated acts to preserve natural breathing, suspense pauses, and curious questions
        if script.acts:
            full_speech_text = "  ".join(act.spoken_text.strip() for act in script.acts)
        elif script.storyboard and script.storyboard.scenes:
            full_speech_text = "  ".join(s.spoken_line.strip() for s in script.storyboard.scenes)
        else:
            full_speech_text = job.topic_title

        raw_audio_path = os.path.join(job_output_dir, "speech_raw.wav")
        avatar_info = script_dict.get("avatar", {})
        avatar = avatar_info
        avatar_voice = avatar_info.get("voice_id") or settings.DEFAULT_EDGE_TTS_VOICE
        avatar_rate = avatar_info.get("voice_rate") or "+0%"
        avatar_pitch = avatar_info.get("voice_pitch") or "+0Hz"
        # A narrator character with its own voice (config/characters) overrides the generic presenter voice
        from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
        nar_voice = ((Studio3DEngine.narrator_spec(((script_dict.get("storyboard") or {}).get("route"))) or {}).get("photo") or {}).get("voice")
        if nar_voice:
            avatar_voice, avatar_rate, avatar_pitch = nar_voice["id"], nar_voice.get("rate", avatar_rate), nar_voice.get("pitch", avatar_pitch)
        
        # A retry after a render failure reuses the narration already paid for (same text, voice and tier)
        speech_meta = os.path.join(job_output_dir, "speech_meta.json")
        speech_key = hashlib.sha1(f"{tier.value}|{avatar_voice}|{avatar_rate}|{avatar_pitch}|{full_speech_text}".encode()).hexdigest()
        word_timestamps = None
        try:
            with open(speech_meta, encoding="utf-8") as f:
                saved_speech = json.load(f)
            if saved_speech.get("key") == speech_key and os.path.exists(raw_audio_path):
                from src.engines.tts.tts_engine import WordTimestamp
                word_timestamps = [WordTimestamp(**w) for w in saved_speech["words"]]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        if word_timestamps is None:
            # Pass persona prosody (rate, pitch) if supported by TTS engine
            if isinstance(tts_engine, EdgeTTSEngine):
                word_timestamps = tts_engine.synthesize(
                    full_speech_text, raw_audio_path, voice=avatar_voice, rate=avatar_rate, pitch=avatar_pitch
                )
            else:
                word_timestamps = tts_engine.synthesize(full_speech_text, raw_audio_path, voice=avatar_voice)
            with open(speech_meta, "w", encoding="utf-8") as f:
                json.dump({"key": speech_key, "words": [w.dict() for w in word_timestamps]}, f)
        cls._update_stage(db, job_id, "VOICE_SYNTHESIS", "COMPLETED", 100, f"Extracted {len(word_timestamps)} word boundary timestamps.")

        # Align scene cuts to exact spoken audio chronometry
        if script.storyboard and script.storyboard.scenes:
            cls._align_storyboard_to_word_timestamps(script.storyboard, word_timestamps)
            script_dict["storyboard"] = script.storyboard.dict()
            if script_dict.get("quality_gate") and tier in PREMIUM_FAMILY:   # real narration length, not the estimate
                from src.services import quality_gate as _qg2
                script_dict["quality_gate"] = _qg2.evaluate(script_dict, quiz_issues=(script_dict.get("quiz_check") or {}).get("issues"), tier_limits=get_tier(job.generation_tier).get("limits"))
            job.script_data = json.dumps(script_dict)
            db.commit()

        # 2. Kinetic ASS Subtitle Compilation
        cls._update_stage(db, job_id, "KINETIC_SUBTITLES", "IN_PROGRESS", 40, "Compiling bouncing karaoke ASS subtitles...")
        ass_path = os.path.join(job_output_dir, "kinetic_subtitles.ass")
        SubtitleGenerator.generate_ass(word_timestamps, ass_path)
        cls._update_stage(db, job_id, "KINETIC_SUBTITLES", "COMPLETED", 100, "Subtitles anchored at Y=1400px (Amber active word highlight).")

        # 3. Audio Ducking, BGM & Cinematic Sound FX Mixing
        cls._update_stage(db, job_id, "VIDEO_COMPOSITING", "IN_PROGRESS", 60, "Mixing speech, ambient BGM, and cinematic sound FX...")
        mixed_audio_path = os.path.join(job_output_dir, "audio_mixed.wav")
        AudioMixer.mix_speech_and_bgm(raw_audio_path, mixed_audio_path, storyboard=script.storyboard)

        # 4. Cinematic Motion Compositing
        final_mp4_path = os.path.join(job_output_dir, f"reel_{job_id}.mp4")

        # Enforce External Video Tool Requirement: strictly NO fallbacks
        if tier == ReelGenerationTier.ULTRA or (tier in PREMIUM_FAMILY and get_tier(job.generation_tier)["renderer"] != "studio3d"):
            if not (settings.FAL_KEY or settings.KLING_API_KEY or settings.RUNWAY_API_KEY or settings.LUMA_API_KEY):
                raise RuntimeError(
                    f"Missing External Video AI Tool: Tier '{tier.value}' requires an external video diffusion model. "
                    "Please set FAL_KEY (recommended for Fal.ai Kling / LTX), KLING_API_KEY, or RUNWAY_API_KEY in your .env file."
                )

        tier_cfg = require_available(job.generation_tier)
        if tier_cfg["renderer"] == "studio3d":
            from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
            cls._update_stage(db, job_id, "VIDEO_COMPOSITING", "IN_PROGRESS", 80, f"Rendering {len(script.storyboard.scenes)} real-time 3D scenes ({tier_cfg['label']} tier)...")
            render_spec = Studio3DEngine.build_spec(script.storyboard, look=script.storyboard.style_bible, word_timestamps=word_timestamps)
            from src.services import lipsync
            n_cues = lipsync.apply(render_spec, raw_audio_path, " ".join(sc.spoken_line for sc in script.storyboard.scenes))
            if n_cues:
                print(f"[{job_id}] lip sync: {n_cues} mouth shapes from the speech")
            try:   # the creator's choices: quiz moment, keyword captions, camera feel
                for note in reel_options.apply(render_spec, job, json.loads(job.quiz_data) if job.quiz_data else None):
                    print(f"[{job_id}] options: {note}")
            except Exception as e:
                print(f"[{job_id}] options not applied: {e}")
            render_info = Studio3DEngine.render_reel(
                render_spec, final_mp4_path, audio_path=mixed_audio_path,
                assets_dir=os.path.join(job_output_dir, "assets")
            )
            if render_info.get("warnings"):
                print("⚠️ studio3d warnings:", render_info["warnings"])
        elif script.storyboard and script.storyboard.scenes:
            cls._update_stage(db, job_id, "VIDEO_COMPOSITING", "IN_PROGRESS", 80, f"Synthesizing {len(script.storyboard.scenes)} moving video clips ({tier.value} tier)...")
            FFmpegMotionCompositor.composite_storyboard(
                storyboard=script.storyboard,
                audio_path=mixed_audio_path,
                output_mp4_path=final_mp4_path,
                ass_subtitle_path=ass_path,
                tier=tier,
                avatar=avatar
            )
        else:
            # Fallback to procedural card frames
            cls._update_stage(db, job_id, "VIDEO_COMPOSITING", "IN_PROGRESS", 80, "Encoding procedural card frames...")
            frames_dir = os.path.join(job_output_dir, "frames")
            frame_paths = CardRenderer.render_reel_frames(
                script=script,
                subject=job.subject,
                class_level=job.class_level,
                output_dir=frames_dir
            )
            FFmpegCompositor.composite_reel(
                script=script,
                frame_paths=frame_paths,
                audio_path=mixed_audio_path,
                ass_subtitle_path=ass_path,
                output_mp4_path=final_mp4_path
            )

        cls._update_stage(db, job_id, "VIDEO_COMPOSITING", "COMPLETED", 100, "Composited Full HD 1080x1920 MP4.")

        # 5. Automated Video Quality & Technical Standard Validation
        cls._update_stage(db, job_id, "VIDEO_COMPOSITING", "IN_PROGRESS", 95, "Validating 1080x1920 30fps container integrity & audio sync...")
        from src.engines.render.validator import VideoQualityValidator, VideoQualityValidationError
        est_dur = float(getattr(script, "estimated_duration_sec", 15.0) or 15.0)
        expected_min_dur = 15.0 if est_dur >= 15.0 else max(2.0, est_dur * 0.50)
        qa_result = VideoQualityValidator.validate_master_reel(final_mp4_path, min_duration_sec=expected_min_dur, max_duration_sec=80.0)
        if not qa_result["is_valid"]:
            error_msg = f"Reel failed QA standards: {'; '.join(qa_result['errors'])}"
            raise VideoQualityValidationError(error_msg, qa_result)
        print(f"✅ [Quality Validator] Reel passed 100% technical validation: {qa_result['metrics']}")

        # Keep a copy of every finished test render in a stable folder (config/pipeline.json archive_dir)
        try:
            cls._archive_reel(job, final_mp4_path, script_dict, tier_label=job.generation_tier)
        except Exception as archive_err:
            print(f"⚠️ Reel archive skipped: {archive_err}")

        # 6. Register Artifacts & Upload to Storage
        storage = get_storage_service()
        rel_media_name = f"reels/{job_id}/reel_{job_id}.mp4"
        accessible_video_url = storage.upload_file(final_mp4_path, rel_media_name)

        poster_path, poster_url = os.path.join(job_output_dir, "poster.jpg"), None
        try:   # contract: a small poster shown while the video buffers (a frame from the first seconds, about 40 KB)
            import subprocess
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.0", "-i", final_mp4_path, "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "6", poster_path], check=True, timeout=60)
            poster_url = storage.upload_file(poster_path, f"reels/{job_id}/poster.jpg")
        except Exception as poster_err:
            print(f"⚠️ Poster skipped: {poster_err}")

        job.local_video_path = final_mp4_path
        job.video_url = accessible_video_url
        job.status = JobStatus.GATE_3_READY.value
        if poster_url:
            db.add(ReelArtifact(job_id=job.id, artifact_type="POSTER_JPG", file_path=poster_path, cloud_url=poster_url))
        
        # Record Artifacts
        db.add(ReelArtifact(job_id=job.id, artifact_type="VIDEO_MP4", file_path=final_mp4_path, cloud_url=accessible_video_url))
        db.add(ReelArtifact(job_id=job.id, artifact_type="SUBTITLE_ASS", file_path=ass_path, cloud_url=None))
        db.add(ReelArtifact(job_id=job.id, artifact_type="AUDIO_WAV", file_path=mixed_audio_path, cloud_url=None))

        cls._update_stage(db, job_id, "GATE_3_REVIEW", "IN_PROGRESS", 50, "Ready for creator review in mobile simulator.")
        db.commit()

    except Exception as e:
        import traceback
        traceback.print_exc()
        job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED.value
            job.error_message = str(e)
            db.commit()
        print(f"❌ Stage 3 Compositor Error on Job {job_id}: {e}")
    finally:
        db.close()
