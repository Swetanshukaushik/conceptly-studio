"""The clip endpoints never spend without the price being confirmed, and approving pays for the planned clips exactly once."""
import json
import os
import sys
import uuid

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath("."))
from src.api.auth import get_current_user
from src.core.config import settings
from src.database.session import SessionLocal
from src.main import app
from src.models.entities import ReelJob
from src.services.media.ledger import SpendLedger
from src.services.media.providers import FakeClipProvider, FakeImageProvider, MediaGateway
from src.services.premium import clips, director, stills, style
from tests.test_clip_spend import Counter, _go


@pytest.fixture
def held_job(tmp_path, monkeypatch):
    monkeypatch.setattr(stills.time, "sleep", lambda s: None)
    monkeypatch.setitem(style.cfg()["clips"], "hold", True)
    monkeypatch.setattr(settings, "LOCAL_STORAGE_DIR", str(tmp_path / "store"))
    job_id = str(uuid.uuid4())
    gw = MediaGateway(SpendLedger(6.0), FakeImageProvider(), FakeClipProvider())
    # the held run writes next to the job exactly where the API looks for it
    res, assets = _go(tmp_path / "scratch", gw)
    store_assets = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job_id, "assets")
    os.makedirs(os.path.dirname(store_assets), exist_ok=True)
    import shutil
    shutil.copytree(assets, store_assets)
    shutil.copy(os.path.join(os.path.dirname(assets), director.CHECKPOINT), os.path.join(os.path.dirname(store_assets), director.CHECKPOINT))
    script = {"storyboard": res["storyboard"].model_dump(), "premium": res["premium"]}
    db = SessionLocal()
    db.add(ReelJob(id=job_id, subject="History", topic_title="Salt March", generation_tier="PREMIUM_VIDEO", status="GATE_1_READY", script_data=json.dumps(script)))
    db.commit()
    app.dependency_overrides[get_current_user] = lambda: object()
    yield job_id, script
    app.dependency_overrides.pop(get_current_user, None)
    db.query(ReelJob).filter(ReelJob.id == job_id).delete()
    db.commit(); db.close()


def test_the_plan_is_shown_free_and_a_paid_call_needs_the_confirmed_price(held_job, monkeypatch):
    job_id, script = held_job
    gw = MediaGateway(SpendLedger(6.0), FakeImageProvider(), FakeClipProvider())   # one provider counts the calls; each request gets its own ledger, as in the app
    monkeypatch.setattr(director, "new_gateway", lambda *a, **k: MediaGateway(SpendLedger(6.0), gw.image_provider, gw.clip_provider))
    monkeypatch.setattr(clips, "default_clip_judge", Counter({"score": 8, "issues": []}))
    with TestClient(app) as c:
        plan = c.get(f"/api/reels/{job_id}/clips").json()
        assert plan["held"] and plan["waiting"] == 2 and plan["estimate_usd"] == clips.estimate_usd(2)
        low = c.post(f"/api/reels/{job_id}/clips", json={"confirm_usd": 0.5})
        assert low.status_code == 409 and len(gw.clip_provider.calls) == 0
        ok = c.post(f"/api/reels/{job_id}/clips", json={"confirm_usd": plan["estimate_usd"]})
        assert ok.status_code == 200 and ok.json()["made"] == [1, 3] and len(gw.clip_provider.calls) == 2
        again = c.post(f"/api/reels/{job_id}/clips", json={"confirm_usd": 0})
        assert again.status_code == 200 and again.json()["made"] == [] and len(gw.clip_provider.calls) == 2   # approving twice pays once
        one = c.post(f"/api/reels/{job_id}/scenes/1/clip", json={"force": True, "confirm_usd": 0})
        assert one.status_code == 409 and len(gw.clip_provider.calls) == 2
        free = c.post(f"/api/reels/{job_id}/scenes/1/clip", json={"confirm_usd": 0})   # nothing changed: free
        assert free.status_code == 200 and free.json()["made"] is True and free.json()["spent_usd"] == 0 and len(gw.clip_provider.calls) == 2
