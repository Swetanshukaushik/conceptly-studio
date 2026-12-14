"""Reel API: create, list, read and re-generate scenes. The other reel endpoints live in reels_system, reels_premium and reels_gates
(all under /reels; the system routes are registered first so /system/... is never read as a job id)."""
import os
import json
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from src.core.config import settings
from src.database.session import get_db
from src.models.entities import User, ReelJob, JobStage, ReelArtifact
from src.models.schemas import (
    CreateReelRequest,
    ReelJobRead,
    Gate1ApprovalRequest,
    Gate2ApprovalRequest,
    Gate3PublishRequest,
    SceneRegenerateRequest,
    ClipRequestBody,
    SceneBeat,
    ReelGenerationTier,
    JobStatus
)
from src.engines.visuals.visual_factory import VisualAssetFactory
from src.api.auth import get_current_user
from src.pipeline.orchestrator import PipelineOrchestrator
from src.services.llm_factory import LLMFactory
from src.services.tiers import catalog as tiers_catalog, get_tier, require_available
from src.api.reels_common import format_job_response  # noqa: F401  (re-exported)
from src.api import reels_system, reels_premium, reels_gates

router = APIRouter(prefix="/reels", tags=["reels"])
router.include_router(reels_system.router)


@router.post("/create", response_model=ReelJobRead)
def create_reel_job(
    payload: CreateReelRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Enforce active LLM configuration: prevent silent hardcoding
    if not LLMFactory.is_llm_configured() and not settings.ALLOW_OFFLINE_DEV_FALLBACK:
        raise HTTPException(
            status_code=400,
            detail="Missing LLM API Key: GEMINI_API_KEY is not configured in .env. A valid API key is required to dynamically generate blueprints, scripts, and quizzes without hardcoding."
        )

    # Tier Key Validation: strictly NO silent fallbacks
    try:
        require_available(payload.generation_tier.value)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Script Generator Key Validation: strictly NO silent fallbacks
    selected_generator = (payload.script_generator or "AUTO").upper().strip()
    if selected_generator == "CLAUDE_CODE":
        cc = LLMFactory.claude_code_status()
        if not cc["installed"] or not cc["logged_in"]:
            raise HTTPException(status_code=400, detail="Claude Code (developer mode) is not ready: " + ("install Claude Code" if not cc["installed"] else "run `claude` in a terminal and sign in with /login") + ", then try again.")
    if selected_generator in ("CLAUDE", "ANTHROPIC") and not LLMFactory.claude_available():
        raise HTTPException(
            status_code=400,
            detail="Missing Claude credentials: set ANTHROPIC_API_KEY in .env (or sign in with `ant auth login`), or select another Script Generator."
        )
    if selected_generator == "OPENAI" and not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="Missing OpenAI API Key: OPENAI_API_KEY is not configured in .env. Please configure OPENAI_API_KEY or select Google Gemini."
        )
    if selected_generator == "GEMINI" and not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="Missing Gemini API Key: GEMINI_API_KEY is not configured in .env. Please configure GEMINI_API_KEY or select OpenAI."
        )

    from src.services import reel_options
    fields = {"exam_type": payload.exam_type, "class_level": payload.class_level, "subject": payload.subject, "topic_title": payload.topic_title,
              "topic_id": payload.topic_id, "custom_prompt": (payload.custom_prompt or "").strip()[:1500] or None}
    if payload.pack_id:   # a syllabus topic: its pack fills the topic and the grounded brief; the creator's own notes are kept after it
        try:
            fields = reel_options.fields_from_pack(payload.pack_id, fields["custom_prompt"])
        except KeyError:
            raise HTTPException(status_code=400, detail=f"Unknown syllabus topic '{payload.pack_id}'")
    job = ReelJob(
        user_id=current_user.id,
        generation_tier=payload.generation_tier.value,
        script_generator=selected_generator,
        options=reel_options.clean_json(payload.options),
        status=JobStatus.PENDING.value,
        **fields,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    
    # Initialize initial pipeline stages
    initial_stages = [
        "CURRICULUM_DISCOVERY",
        "CONCEPT_EXTRACTION",
        "SCRIPTWRITING",
        "GATE_1_REVIEW",
        "QUIZ_GENERATION",
        "GATE_2_REVIEW",
        "VOICE_SYNTHESIS",
        "KINETIC_SUBTITLES",
        "VIDEO_COMPOSITING",
        "GATE_3_REVIEW",
        "PUBLISHING"
    ]
    for name in initial_stages:
        stage = JobStage(job_id=job.id, stage_name=name, status="PENDING")
        db.add(stage)
    db.commit()
    db.refresh(job)
    
    # Trigger Direct End-to-End Pipeline in Background (or Stage 1 Blueprint if direct_synthesis is False)
    from src.services import queue as job_queue   # durable: survives a restart, retried by failure class, paused on credit errors
    job_queue.enqueue(db, job.id, "end_to_end" if getattr(payload, "direct_synthesis", True) else "stage1", {"avatar_id": payload.avatar_id})
    
    return format_job_response(job)

@router.get("", response_model=List[ReelJobRead])
def list_reel_jobs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    jobs = db.query(ReelJob).order_by(ReelJob.created_at.desc()).all()
    return [format_job_response(j) for j in jobs]

@router.get("/{job_id}", response_model=ReelJobRead)
def get_reel_job(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return format_job_response(job)

@router.post("/{job_id}/scenes/{scene_number}/regenerate", response_model=SceneBeat)
def regenerate_scene_visual(
    job_id: str,
    scene_number: int,
    payload: SceneRegenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if not job.script_data:
        raise HTTPException(status_code=400, detail="No script data exists for this job")
    
    script_dict = json.loads(job.script_data)
    storyboard = script_dict.get("storyboard")
    if not storyboard or "scenes" not in storyboard:
        raise HTTPException(status_code=400, detail="No storyboard scenes found in script")
    
    target_idx = None
    target_scene_dict = None
    for idx, s in enumerate(storyboard["scenes"]):
        if s.get("scene_number") == scene_number:
            target_idx = idx
            target_scene_dict = s
            break
            
    if target_scene_dict is None:
        raise HTTPException(status_code=404, detail=f"Scene {scene_number} not found")
        
    scene = SceneBeat.parse_obj(target_scene_dict)
    if payload.visual_prompt:
        scene.visual_prompt = payload.visual_prompt
    if payload.camera_motion:
        scene.camera_motion = payload.camera_motion
    if payload.visual_modality:
        scene.visual_modality = payload.visual_modality
        
    tier = ReelGenerationTier(job.generation_tier)
    job_output_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id)
    frames_dir = os.path.join(job_output_dir, "storyboard_frames")
    os.makedirs(frames_dir, exist_ok=True)
    img_path = os.path.join(frames_dir, f"scene_{scene.scene_number:02d}.png")
    
    from src.services.tiers import get_tier
    if script_dict.get("premium") and get_tier(job.generation_tier).get("scene_mode") in ("generated_stills", "generated_clips"):
        # Premium: only this beat's still is made again (one paid image, spend-capped); every other scene, the script and the plan stay as they are
        from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
        from src.models.schemas import Storyboard
        from src.services.premium.director import regenerate_beat_still
        assets_dir = os.path.join(job_output_dir, "assets")
        try:
            changed = regenerate_beat_still(storyboard, script_dict["premium"], scene_number, assets_dir, new_prompt=payload.visual_prompt)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))
        for n in changed:   # new preview frame for just the scenes that changed
            sc = SceneBeat.parse_obj(next(s for s in storyboard["scenes"] if s["scene_number"] == n))
            spec = Studio3DEngine.build_spec(Storyboard(topic_title=storyboard.get("topic_title", ""), total_scenes=1, layout=storyboard.get("layout"), header=storyboard.get("header"), scenes=[sc]), look=storyboard.get("style_bible") or "")
            still = Studio3DEngine.render_stills(spec, [sc.start_sec + 0.55 * (sc.end_sec - sc.start_sec)], frames_dir, assets_dir=assets_dir)[0]
            os.replace(still, os.path.join(frames_dir, f"scene_{n:02d}.png"))
        scene = SceneBeat.parse_obj(next(s for s in storyboard["scenes"] if s["scene_number"] == scene_number))
        scene.image_path = img_path
        scene.image_url = f"/media/jobs/{job_id}/storyboard_frames/scene_{scene.scene_number:02d}.png"
        storyboard["scenes"][target_idx] = scene.dict()
        job.script_data = json.dumps(script_dict)
        db.commit()
        return scene
    if get_tier(job.generation_tier)["renderer"] == "studio3d":
        # Free tier: the creator's note re-directs this beat's 3D scene; narration and timing stay fixed
        from src.agents.scene3d_director import Scene3DDirector
        from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
        from src.models.schemas import Storyboard
        assets_dir = os.path.join(job_output_dir, "assets")
        look = storyboard.get("style_bible") or ""
        if payload.visual_prompt:
            try:
                scene = Scene3DDirector.redesign_scene(
                    storyboard.get("topic_title", ""), scene, payload.visual_prompt, look, assets_dir,
                    tier=tier, provider=script_dict.get("script_generator") or "AUTO",
                    layout=storyboard.get("layout") or "full", header=storyboard.get("header"),
                    pack=(storyboard.get("route") or {}).get("pack"),
                )
            except Exception as e:
                raise HTTPException(status_code=422, detail=str(e))
        one = Storyboard(topic_title=storyboard.get("topic_title", ""), total_scenes=1, layout=storyboard.get("layout"), header=storyboard.get("header"), scenes=[scene])
        spec = Studio3DEngine.build_spec(one, look=look)
        still = Studio3DEngine.render_stills(spec, [scene.start_sec + 0.55 * (scene.end_sec - scene.start_sec)], frames_dir, assets_dir=assets_dir)[0]
        os.replace(still, img_path)
    else:
        VisualAssetFactory.render_scene_image(scene, img_path, tier=tier)
    scene.image_path = img_path
    scene.image_url = f"/media/jobs/{job_id}/storyboard_frames/scene_{scene.scene_number:02d}.png"
    
    storyboard["scenes"][target_idx] = scene.dict()
    job.script_data = json.dumps(script_dict)
    db.commit()
    return scene


router.include_router(reels_premium.router)
router.include_router(reels_gates.router)
