"""Reel API: Premium clip plans (review, approve, re-roll a scene's clip)."""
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
from src.api.reels_common import format_job_response  # noqa: F401

router = APIRouter()


def _premium_clip_job(job_id: str, db: Session):
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    script_dict = json.loads(job.script_data) if job.script_data else {}
    storyboard, premium = script_dict.get("storyboard"), script_dict.get("premium")
    if not storyboard or not premium or "clips" not in premium:
        raise HTTPException(status_code=400, detail="This job has no Premium Video clip plan")
    return job, script_dict, storyboard, premium


def _save_clip_job(job: ReelJob, script_dict: dict, premium: dict) -> None:
    """Stores the job after a clip change: later stages continue from this cost total, and the quality gate is checked again on the new clips."""
    from src.services import quality_gate
    script_dict["cost"] = premium["cost"]
    if script_dict.get("quality_gate"):
        script_dict["quality_gate"] = quality_gate.evaluate(script_dict, quiz_issues=(script_dict.get("quiz_check") or {}).get("issues"),
                                                            tier_limits=get_tier(job.generation_tier).get("limits"))
    job.script_data = json.dumps(script_dict)


def _refresh_previews(job_id: str, storyboard: dict, beats: List[int]) -> None:
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    from src.models.schemas import Storyboard
    job_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id)
    frames_dir, assets_dir = os.path.join(job_dir, "storyboard_frames"), os.path.join(job_dir, "assets")
    os.makedirs(frames_dir, exist_ok=True)
    for n in beats:   # a new preview frame for just the scenes that changed
        sc = SceneBeat.parse_obj(next(s for s in storyboard["scenes"] if s["scene_number"] == n))
        spec = Studio3DEngine.build_spec(Storyboard(topic_title=storyboard.get("topic_title", ""), total_scenes=1, layout=storyboard.get("layout"), header=storyboard.get("header"), scenes=[sc]), look=storyboard.get("style_bible") or "")
        still = Studio3DEngine.render_stills(spec, [sc.start_sec + 0.55 * (sc.end_sec - sc.start_sec)], frames_dir, assets_dir=assets_dir)[0]
        os.replace(still, os.path.join(frames_dir, f"scene_{n:02d}.png"))


@router.get("/{job_id}/clips")
def clip_plan(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """The clip plan and what approving it will cost; nothing is spent by asking."""
    from src.services.premium import clips as clips_mod
    job, script_dict, storyboard, premium = _premium_clip_job(job_id, db)
    c = premium["clips"]
    waiting = [b for b in (c.get("beats") or []) if not (premium.get("per_beat", {}).get(str(b["beat"])) or {}).get("clip")]
    return {**c, "waiting": len(waiting), "estimate_usd": clips_mod.estimate_usd(len(waiting)) if c.get("held") else 0.0,
            "spent_usd": (premium.get("cost") or {}).get("spent_usd", 0.0)}


@router.post("/{job_id}/clips")
def approve_clips(job_id: str, payload: ClipRequestBody, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Pays for the planned clips once, from the pictures already made. Refused unless `confirm_usd` covers the estimate; earlier paid work is never repeated."""
    from src.services.premium import clips as clips_mod
    from src.services.premium.director import make_held_clips
    job, script_dict, storyboard, premium = _premium_clip_job(job_id, db)
    waiting = [b for b in (premium["clips"].get("beats") or []) if not (premium.get("per_beat", {}).get(str(b["beat"])) or {}).get("clip")]
    estimate = clips_mod.estimate_usd(len(waiting))
    if not waiting:
        return {"made": [], "spent_usd": 0.0, "clips": premium["clips"]}
    if payload.confirm_usd + 1e-9 < estimate:
        raise HTTPException(status_code=409, detail=f"These {len(waiting)} clips are expected to cost ${estimate:.2f}; confirm that amount to continue.")
    assets_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id, "assets")
    before = (premium.get("cost") or {}).get("spent_usd", 0.0)
    try:
        made = make_held_clips(storyboard, premium, assets_dir)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    _refresh_previews(job_id, storyboard, [b["beat"] for b in waiting])
    _save_clip_job(job, script_dict, premium)
    db.commit()
    return {"made": made, "spent_usd": round(premium["cost"]["spent_usd"] - before, 6), "clips": premium["clips"]}


@router.post("/{job_id}/scenes/{scene_number}/clip")
def regenerate_scene_clip(job_id: str, scene_number: int, payload: ClipRequestBody, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Redoes one beat's clip only. Free when nothing changed; a new motion or `force` pays for exactly one clip and needs `confirm_usd`."""
    from src.services.premium import clips as clips_mod
    from src.services.premium.director import regenerate_beat_clip
    job, script_dict, storyboard, premium = _premium_clip_job(job_id, db)
    has = bool((premium.get("per_beat", {}).get(str(scene_number)) or {}).get("clip"))
    estimate = clips_mod.estimate_usd(1) if (payload.force or payload.motion or not has) else 0.0
    if payload.confirm_usd + 1e-9 < estimate:
        raise HTTPException(status_code=409, detail=f"One new clip is expected to cost ${estimate:.2f}; confirm that amount to continue.")
    assets_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id, "assets")
    before = (premium.get("cost") or {}).get("spent_usd", 0.0)
    try:
        ok = regenerate_beat_clip(storyboard, premium, scene_number, assets_dir, new_motion=payload.motion, force=payload.force)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    _refresh_previews(job_id, storyboard, [scene_number])
    _save_clip_job(job, script_dict, premium)
    db.commit()
    return {"made": ok, "spent_usd": round(premium["cost"]["spent_usd"] - before, 6), "clips": premium["clips"]}
