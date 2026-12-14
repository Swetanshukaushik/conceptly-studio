"""Reel API: retry, the three review gates, publishing metadata and publishing."""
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


@router.post("/{job_id}/metadata")
def make_publish_metadata(job_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Writes a title, caption and hashtags for a finished reel (one cheap call) and stores them with the job."""
    from src.services import metadata
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job or not job.script_data:
        raise HTTPException(status_code=404, detail="Job not found or has no script")
    script = json.loads(job.script_data)
    meta = metadata.generate(script, job.topic_title, job.class_level, tier=ReelGenerationTier(job.generation_tier) if job.generation_tier in ReelGenerationTier.__members__ else None)
    if not meta:
        raise HTTPException(status_code=502, detail="Could not write the posting copy; try again")
    script["publish_meta"] = meta
    job.script_data = json.dumps(script); db.commit()
    return meta


@router.post("/{job_id}/retry", response_model=ReelJobRead)
def retry_failed_job(
    job_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Resumes a failed job at the stage that failed. Work saved by the failed run (script, shot plan, finished stills,
    narration audio) is reused, so only what is missing is produced again."""
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.FAILED.value:
        raise HTTPException(status_code=400, detail="Only a failed job can be retried")
    from src.services import queue as job_queue
    job.error_message = None
    task = job_queue.runnable_stage(job)
    job.status = job_queue.START_STATUS[task]
    db.commit()
    db.refresh(job)
    job_queue.enqueue(db, job.id, task)
    return format_job_response(job)

@router.post("/{job_id}/gate1/approve", response_model=ReelJobRead)
def approve_gate1_script(
    job_id: str,
    payload: Gate1ApprovalRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    approved = payload.script_data.dict()
    # The approval payload is typed as a ReelScript and drops everything else. Keep the pipeline's own keys from the stored
    # record (presenter avatar and voice, domain dossier, pre-written quiz and the script it belongs to).
    try:
        for key, value in json.loads(job.script_data or "{}").items():
            approved.setdefault(key, value)
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("reels.approve_gate1_script", _e)
        pass
    job.script_data = json.dumps(approved)
    job.status = JobStatus.GATE_1_APPROVED.value
    db.commit()
    db.refresh(job)
    
    # Trigger Stage 2 Quiz Generation in Background based on approved script
    from src.services import queue as job_queue
    job_queue.enqueue(db, job.id, "stage2")
    
    return format_job_response(job)

@router.post("/{job_id}/gate2/approve", response_model=ReelJobRead)
def approve_gate2_quiz(
    job_id: str,
    payload: Gate2ApprovalRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job.quiz_data = json.dumps(payload.quiz_data.dict())
    job.status = JobStatus.GATE_2_APPROVED.value
    PipelineOrchestrator._update_stage(db, job_id, "GATE_2_REVIEW", "COMPLETED", 100, "Quiz approved by creator.")
    db.commit()
    db.refresh(job)
    
    # Trigger Stage 3 Video Synthesis in Background
    from src.services import queue as job_queue
    job_queue.enqueue(db, job.id, "stage3")
    
    return format_job_response(job)

@router.get("/{job_id}/publish/preview")
def publish_preview(job_id: str, force: bool = False, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """What would be sent to Conceptly Core, and what stops it, without sending anything."""
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    from src.services import app_publish   # the app has no ingest API: publish as the live Class 6 reels went out
    return app_publish.preflight(job)


@router.post("/{job_id}/gate3/publish", response_model=ReelJobRead)
def publish_gate3_reel(
    job_id: str,
    payload: Gate3PublishRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if payload.publish_to_conceptly:
        from src.services import app_publish   # upload to Supabase, write the app's rows, confirm the catalog
        try:
            record = app_publish.publish(job)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Publishing failed: {e}")
        script_dict = json.loads(job.script_data); script_dict["publish"] = record; job.script_data = json.dumps(script_dict)
        job.video_url = record["videoUrl"]
        PipelineOrchestrator._update_stage(db, job_id, "PUBLISHING", "COMPLETED", 100,
            f"Live in the app: {record['where']} ({record['quizCount']} quiz questions)" + ("" if record["catalog_visible"] else "; the app's catalog has not shown it yet"))

    PipelineOrchestrator._update_stage(db, job_id, "GATE_3_REVIEW", "COMPLETED", 100, "Approved and published by creator.")
    job.status = JobStatus.PUBLISHED.value
    db.commit()
    db.refresh(job)
    
    return format_job_response(job)
