"""Shared helpers for the reel API modules."""
import json

from src.models.entities import ReelJob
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
from src.services.tiers import catalog as tiers_catalog


def format_job_response(job: ReelJob) -> dict:
    script = None
    if job.script_data:
        try:
            script = json.loads(job.script_data)
        except Exception as _e:
            from src.services.errors import swallowed; swallowed("reels.format_job_response", _e)
            script = None
            
    quiz = None
    if job.quiz_data:
        try:
            quiz = json.loads(job.quiz_data)
        except Exception as _e:
            from src.services.errors import swallowed; swallowed("reels.format_job_response", _e)
            quiz = None

    return {
        "id": job.id,
        "user_id": job.user_id,
        "generation_tier": job.generation_tier,
        "script_generator": getattr(job, "script_generator", "AUTO") or "AUTO",
        "exam_type": job.exam_type,
        "class_level": job.class_level,
        "subject": job.subject,
        "topic_title": job.topic_title,
        "topic_id": job.topic_id,
        "status": job.status,
        "script_data": script,
        "quiz_data": quiz,
        "avatar": script.get("avatar") if isinstance(script, dict) else None,
        "domain_dossier": script.get("domain_dossier") if isinstance(script, dict) else None,
        "video_url": job.video_url,
        "local_video_path": job.local_video_path,
        "duration_sec": job.duration_sec,
        "error_message": job.error_message,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "stages": [
            {
                "id": s.id,
                "stage_name": s.stage_name,
                "status": s.status,
                "progress_percent": s.progress_percent,
                "log_message": s.log_message,
                "updated_at": s.updated_at
            }
            for s in job.stages
        ],
        "artifacts": [
            {
                "id": a.id,
                "artifact_type": a.artifact_type,
                "file_path": a.file_path,
                "cloud_url": a.cloud_url,
                "created_at": a.created_at
            }
            for a in job.artifacts
        ]
    }
