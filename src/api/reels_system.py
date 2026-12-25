"""Reel API: system status, spend, queue, domain packs, config status and the live architecture page."""
import os
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.core.config import settings
from src.database.session import get_db
from src.models.entities import User, ReelJob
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
from src.api.auth import get_current_user
from src.services.llm_factory import LLMFactory
from src.services.tiers import catalog as tiers_catalog
from src.api.reels_common import format_job_response  # noqa: F401

router = APIRouter()


@router.get("/system/packs")
def list_domain_packs():
    """Domain packs the Concept Router can choose from (config/packs)."""
    from src.services.concept_router import catalog
    return {"packs": catalog()}


@router.post("/system/route")
def preview_route(subject: str, topic_title: str = "", current_user: User = Depends(get_current_user)):
    """Which pack would handle this topic? Rule-based routing only: no LLM call, so it is free."""
    from src.services.concept_router import route
    return route(subject, topic_title, use_llm=False)


@router.get("/system/spend")
def system_spend(current_user: User = Depends(get_current_user)):
    """Spend today, this week and this month against the caps in config/budget.json, by tier and model, plus whether work is paused."""
    from src.services import reliability
    return {**reliability.spend_report(), "can_start": reliability.can_start_paid_work()}


@router.post("/system/breaker/reset")
def reset_breaker(current_user: User = Depends(get_current_user)):
    """Resume the queue after a credit or provider pause (for example once credits are topped up)."""
    from src.services import reliability
    reliability.Breaker.reset()
    return {"breaker": reliability.Breaker.status()}


@router.get("/system/queue")
def queue_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """What is waiting, running and parked as failed, with the failure class of each failed task."""
    from src.models.entities import QueuedTask
    counts = {}
    for st, in db.query(QueuedTask.state).all():
        counts[st] = counts.get(st, 0) + 1
    failed = db.query(QueuedTask).filter(QueuedTask.state == "failed").order_by(QueuedTask.updated_at.desc()).limit(50).all()
    return {"counts": counts, "failed": [{"task_id": t.id, "job_id": t.job_id, "task": t.task, "attempts": t.attempts, "error_class": t.error_class, "error": (t.error or "")[:200]} for t in failed]}


def _local_readiness():
    """What this machine needs to render a Free reel: Chrome (the 3D renderer), FFmpeg (encoding) and the Kokoro voice files."""
    import shutil
    chrome = any(os.path.exists(p) for p in [os.environ.get("CHROME_PATH") or "", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"])
    ffmpeg = bool(shutil.which("ffmpeg") or any(os.path.exists(p) for p in ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"]))
    kokoro = all(os.path.exists(os.path.join("models", "kokoro", f)) for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"))
    return {"chrome": chrome, "ffmpeg": ffmpeg, "kokoro": kokoro, "node": bool(shutil.which("node"))}


@router.get("/system/config-status")
def get_system_config_status(current_user: User = Depends(get_current_user)):
    llm_ok = bool(LLMFactory.is_llm_configured() or settings.ALLOW_OFFLINE_DEV_FALLBACK)
    visual_ok = bool(settings.FAL_KEY or settings.OPENAI_API_KEY or settings.HF_TOKEN or settings.POLLEN_KEY)
    cinema_ok = bool(settings.FAL_KEY or settings.KLING_API_KEY or settings.RUNWAY_API_KEY or settings.LUMA_API_KEY)

    tier_status = {}
    for t in tiers_catalog()["tiers"]:
        available = t["status"] == "available"
        missing = [] if llm_ok else ["a script engine (Claude Code sign-in or an API key)"]
        enabled = available and not missing
        if not available:
            tooltip = f"{t['label']} is {t.get('status_note', t['status']).lower()} and cannot be selected yet."
        elif missing:
            tooltip = "⚠️ No script engine: sign in to Claude Code (run `claude`, then /login) or add an API key to .env"
        else:
            tooltip = f"✓ Ready to generate ({t['tagline']})"
        tier_status[t["key"]] = {
            "name": t["label"], "cost": t["price_label"], "status": t["status"],
            "enabled": enabled, "required_keys": t["required_keys"], "missing_keys": missing, "tooltip": tooltip,
        }

    return {
        "llm_configured": llm_ok,
        "visual_configured": visual_ok,
        "video_configured": cinema_ok,
        "free_tier_active": True,
        "gemini_active": bool(settings.GEMINI_API_KEY),
        "openai_active": bool(settings.OPENAI_API_KEY),
        "anthropic_active": LLMFactory.claude_available(),
        "claude_code": {k: v for k, v in LLMFactory.claude_code_status().items() if k in ("installed", "logged_in")},
        "fal_active": bool(settings.FAL_KEY),
        "kling_active": bool(settings.KLING_API_KEY),
        "runway_active": bool(settings.RUNWAY_API_KEY),
        "hf_active": bool(settings.HF_TOKEN),
        "pollen_active": bool(settings.POLLEN_KEY),
        "tiers": tier_status,
        "local": _local_readiness(),
        "tier_catalog": tiers_catalog(),
        "active_provider": (
            "Google Gemini 2.5 Flash" if settings.GEMINI_API_KEY
            else "OpenAI GPT-4o" if settings.OPENAI_API_KEY
            else "Anthropic Claude 3.5" if settings.ANTHROPIC_API_KEY
            else "Offline Dev Fallback" if settings.ALLOW_OFFLINE_DEV_FALLBACK
            else "None (Missing GEMINI_API_KEY)"
        )
    }

@router.get("/system/live-architecture")
def get_live_system_architecture(db: Session = Depends(get_db)):
    """Live facts for the Architecture page: what this machine is ready to run, the job counts, and the size of the
    engine's libraries (assets, looks, room kits, teaching pieces). Everything is read from disk and the database."""
    import json
    from collections import Counter
    from datetime import timedelta
    from src.models.entities import QueuedTask

    def jload(*parts):
        try:
            with open(os.path.join("config", *parts), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    lib = jload("assets", "library.json")
    try:
        from src.services import teach_kit
        pieces = sorted(teach_kit.MOVES)
    except Exception:
        pieces = []
    props_dir = os.path.join("config", "props")
    props = sorted(f[:-5] for f in os.listdir(props_dir) if f.endswith(".json")) if os.path.isdir(props_dir) else []
    looks_dir = os.path.join("config", "looks")
    looks = sorted(f[:-5] for f in os.listdir(looks_dir) if f.endswith(".json")) if os.path.isdir(looks_dir) else []

    by_status = Counter(st for st, in db.query(ReelJob.status).all())
    week = datetime.utcnow() - timedelta(days=7)
    queue = Counter(st for st, in db.query(QueuedTask.state).all())
    cc = LLMFactory.claude_code_status()
    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "ready": {
            **_local_readiness(),
            "claude_code": bool(cc.get("installed") and cc.get("logged_in")),
            "claude_api": LLMFactory.claude_available(),
            "gemini": bool(settings.GEMINI_API_KEY), "openai": bool(settings.OPENAI_API_KEY),
            "video_clips": bool(settings.FAL_KEY or settings.KLING_API_KEY),
        },
        "jobs": {
            "total": sum(by_status.values()), "by_status": dict(by_status),
            "published": by_status.get("PUBLISHED", 0), "failed": by_status.get("FAILED", 0),
            "last_7_days": db.query(ReelJob).filter(ReelJob.created_at >= week).count(),
        },
        "queue": dict(queue),
        "library": {
            "models": len(lib.get("models", [])), "hdri": len(lib.get("hdri", [])), "surfaces": len(lib.get("surfaces", [])),
            "molecules": len(lib.get("molecules", [])), "textures": len(lib.get("textures", [])),
        },
        "looks": looks,
        "room_kits": [p for p in props if p.endswith("_room")],
        "props": len(props),
        "teach_pieces": pieces,
        "subject_packs": sorted(f[:-5] for f in os.listdir(os.path.join("config", "packs")) if f.endswith(".json")) if os.path.isdir(os.path.join("config", "packs")) else [],
    }
