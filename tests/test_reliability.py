import datetime
import json
import os

import pytest

from src.services import reliability as rel


@pytest.mark.parametrize("msg,klass", [
    ("Credits Finished: All configured AI providers have exhausted their quota", "quota"),
    ("gemini-omni-1.1-flash returned 402: Your prepayment credits are depleted", "quota"),
    ("OpenAI API quota is exhausted (429 insufficient_quota)", "quota"),
    ("image request failed: ReadTimeout", "provider"),
    ("3D scene plan failed validation:\n- scenes must cover beats", "validation"),
    ("Narrated maths failed verification, so the reel was not produced", "validation"),
    ("Reel failed QA standards: Reel duration 3.1s is below minimum 15.0s.", "validation"),
    ("name 'math' is not defined", "bug"),
    ("'NoneType' object has no attribute 'scenes'", "bug"),
])
def test_failures_are_classified(msg, klass):
    assert rel.classify_error(msg) == klass
    assert rel.classify_error(RuntimeError(msg)) == klass


def test_the_breaker_opens_for_quota_and_closes_after_its_time(tmp_path, monkeypatch):
    from src.core.config import settings
    monkeypatch.setattr(settings, "LOCAL_STORAGE_DIR", str(tmp_path))
    assert not rel.Breaker.status()["open"]
    rel.Breaker.trip("quota", "credits depleted", now=1000.0)
    assert rel.Breaker.status(now=1000.0 + 60)["open"] and not rel.Breaker.status(now=1000.0 + 60 * 31)["open"]
    rel.Breaker.trip("validation", "x", now=1000.0)   # a class with no pause does not open it
    rel.Breaker.reset(); assert not rel.Breaker.status()["open"]


def test_spend_ignores_tests_and_failed_calls_and_caps_make_work_wait(tmp_path, monkeypatch):
    from src.core.config import settings
    monkeypatch.setattr(settings, "LOCAL_STORAGE_DIR", str(tmp_path))
    log = tmp_path / "log.jsonl"
    now = datetime.datetime(2026, 11, 20, 12, 0)
    rows = [{"ts": "2026-11-20T09:00:00", "source": "job", "tier": "free", "model": "m", "cost_usd": 4.0, "status": "ok"},
            {"ts": "2026-11-20T09:05:00", "source": "test", "tier": "free", "model": "m", "cost_usd": 100.0, "status": "ok"},
            {"ts": "2026-11-20T09:06:00", "source": "job", "tier": "premium", "model": "m", "cost_usd": 0.0, "status": "failed"},
            {"ts": "2026-11-18T09:00:00", "source": "job", "tier": "premium", "model": "n", "cost_usd": 3.0, "status": "ok"},
            {"ts": "2026-10-30T09:00:00", "source": "job", "tier": "premium", "model": "n", "cost_usd": 50.0, "status": "ok"}]
    log.write_text("\n".join(json.dumps(r) for r in rows))
    r = rel.spend_report(now, str(log))
    assert r["today_usd"] == 4.0 and r["week_usd"] == 7.0 and r["month_usd"] == 7.0 and not r["daily_alert"]
    assert r["by_tier_month"] == {"free": 4.0, "premium": 3.0}
    log.write_text(json.dumps({"ts": "2026-11-20T09:00:00", "source": "job", "tier": "free", "model": "m", "cost_usd": 8.5, "status": "ok"}))
    assert rel.spend_report(now, str(log))["daily_alert"] and rel.can_start_paid_work(now, str(log))["ok"]
    log.write_text(json.dumps({"ts": "2026-11-20T09:00:00", "source": "job", "tier": "free", "model": "m", "cost_usd": 10.5, "status": "ok"}))
    out = rel.can_start_paid_work(now, str(log))
    assert not out["ok"] and "daily budget" in out["why"]
