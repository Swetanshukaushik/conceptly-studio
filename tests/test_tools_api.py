"""Studio tools API: signed-in only, the syllabus tree and live list load, and nothing goes live without an explicit confirm."""
import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath("."))
from src.core.config import settings  # noqa: E402
from src.main import app  # noqa: E402


def _client():
    c = TestClient(app)
    token = c.post("/api/auth/login", json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD}).json()["access_token"]
    return c, {"Authorization": f"Bearer {token}"}


def test_tools_need_sign_in():
    with TestClient(app) as c:
        for path in ("/api/tools/syllabus", "/api/tools/live", "/api/tools/assets", "/api/tools/tasks"):
            assert c.get(path).status_code == 401


def test_syllabus_tree_and_topic():
    c, h = _client()
    with c:
        d = c.get("/api/tools/syllabus", headers=h).json()
        assert d["count"] > 0 and d["tree"]
        topic = d["tree"][0]["subjects"][0]["chapters"][0]["topics"][0]
        p = c.get(f"/api/tools/syllabus/topic/{topic['id']}", headers=h).json()
        assert p["topic"]["title"] == topic["title"] and p["brief"]
        assert c.get("/api/tools/syllabus/topic/no-such-topic", headers=h).status_code == 404


def test_publish_and_rollback_need_confirm():
    c, h = _client()
    with c:
        reels = c.get("/api/tools/live", headers=h).json()["reels"]
        job = reels[0]["short"] if reels else "00000000"
        for act in ("publish", "rollback"):
            r = c.post(f"/api/tools/regen/{act}", headers=h, json={"jobs": [job]})
            assert r.status_code == 400 and "confirm" in r.json()["detail"]


def test_assets_list_licences():
    c, h = _client()
    with c:
        a = c.get("/api/tools/assets", headers=h).json()
        assert a["models"] and all(m.get("licence") for m in a["models"])
