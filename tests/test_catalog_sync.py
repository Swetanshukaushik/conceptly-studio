"""The studio side of the app's catalog index: verify a publish is visible, mirror it, never hide a failure."""
import json

import httpx
import pytest

from src.core.config import settings
from src.services import catalog_sync as cs


def topic(tid, reel="r", quiz=2, dur=30):
    return {"id": tid, "title": tid, "difficulty": "easy", "reelCount": 1, "quizCount": quiz, "durationSec": dur, "reels": [{"id": f"{reel}-{tid}", "durationSec": dur}]}


def index(topics, version="v1"):
    ch = {"id": "c1", "title": {"en": "Chapter One", "hi": "x"}, "order": 1, "topicCount": len(topics), "reelCount": len(topics), "topics": topics}
    course = {"id": "science-6", "source": "core", "name": "Class 6 Science", "classLevel": 6, "chapterCount": 1, "topicCount": len(topics),
              "reelCount": len(topics), "quizCount": sum(t["quizCount"] for t in topics), "durationSec": sum(t["durationSec"] for t in topics), "chapters": [ch]}
    return {"schemaVersion": 1, "version": version, "generatedAt": "2026-12-10T00:00:00Z",
            "stats": {"tracks": 1, "courses": 1, "chapters": 1, "topics": len(topics), "reels": len(topics), "quizQuestions": 0, "durationSec": 0},
            "tracks": [{"id": "SCHOOL", "label": "School", "courses": [course]}], "youtube": [],
            "hidden": {"placeholderReels": 14, "topicsWithoutPlayableReels": 14, "chaptersWithoutPlayableTopics": 0, "coursesWithoutPlayableChapters": 0}}


def client_for(handler):
    return httpx.Client(transport=httpx.MockTransport(handler), timeout=5)


@pytest.fixture(autouse=True)
def no_token(monkeypatch):
    monkeypatch.setattr(settings, "CATALOG_ADMIN_TOKEN", None)
    monkeypatch.setattr(settings, "CONCEPTLY_API_BASE_URL", "https://api.test/v1")


def test_verify_reports_missing_topic_reel_and_quiz_shortfall():
    idx = index([topic("t1"), topic("t2", quiz=1)])
    exp = [cs.Expected("t1", "r-t1", 2), cs.Expected("t2", "r-t2", 2), cs.Expected("t3"), cs.Expected("t1", "other-reel")]
    problems = cs.verify(idx, exp)
    assert any("t2: expected 2 quiz" in p for p in problems)
    assert any(p.startswith("t3: not in the live catalog") for p in problems)
    assert any("reel other-reel is not listed" in p for p in problems)
    assert len(problems) == 3
    assert cs.verify(idx, [cs.Expected("t1", "r-t1", 2)]) == []


def test_expected_from_bundle_and_from_partial_file(tmp_path):
    bundle = {"chapters": [{"topics": [{"id": "t1", "reel": {"id": "r1"}, "quiz": [1, 2]}]}]}
    (tmp_path / "b.json").write_text(json.dumps(bundle))
    (tmp_path / "p.json").write_text(json.dumps({"topics": [{"id": "t9", "reelId": "r9", "quizCount": 3}]}))
    assert cs.expected_from_bundle(str(tmp_path / "b.json")) == [cs.Expected("t1", "r1", 2)]
    assert cs.expected_from_bundle(str(tmp_path / "p.json")) == [cs.Expected("t9", "r9", 3)]


def test_markdown_is_deterministic_and_lists_the_tree():
    md = cs.render_markdown(index([topic("t1")]))
    assert md == cs.render_markdown(index([topic("t1")]))
    assert "Catalog version: `v1`" in md and "Class 6 Science (`science-6`)" in md and "(`t1`): 1 reel, 2 quiz, 30s" in md
    assert "14 placeholder reel(s)" in md


def test_sync_waits_until_the_published_topic_appears(tmp_path):
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(200, json=index([topic("t1")] if calls["n"] < 3 else [topic("t1"), topic("t2")], version=f"v{calls['n']}"))

    sleeps = []
    res = cs.sync([cs.Expected("t2")], wait_sec=60, client=client_for(handler), sleep=sleeps.append,
                  md_path=str(tmp_path / "LIVE.md"), json_path=str(tmp_path / "live.json"))
    assert res.ok and calls["n"] == 3 and len(sleeps) == 2
    assert "t2" in (tmp_path / "LIVE.md").read_text()
    assert json.loads((tmp_path / "live.json").read_text())["version"] == "v3"
    assert res.refreshed is None   # no token configured: refresh skipped, not faked


def test_sync_fails_loudly_when_topic_never_appears(tmp_path):
    res = cs.sync([cs.Expected("missing")], wait_sec=0, client=client_for(lambda r: httpx.Response(200, json=index([topic("t1")]))),
                  md_path=str(tmp_path / "a.md"), json_path=str(tmp_path / "a.json"))
    assert not res.ok and "missing: not in the live catalog" in res.problems[0]


def test_sync_reports_an_old_backend_without_catalog(tmp_path):
    res = cs.sync([cs.Expected("t1")], client=client_for(lambda r: httpx.Response(404, json={"message": "Cannot GET /v1/catalog"})),
                  md_path=str(tmp_path / "a.md"), json_path=str(tmp_path / "a.json"))
    assert not res.ok and "could not read the live catalog" in res.problems[0]
    assert not (tmp_path / "a.md").exists()   # nothing mirrored from a failed read


def test_refresh_uses_the_token_and_reports_refusal(monkeypatch):
    seen = {}

    def handler(req):
        if req.method == "POST":
            seen["token"] = req.headers.get("x-admin-token")
            return httpx.Response(200 if seen["token"] == "good" else 403, json={})
        return httpx.Response(200, json=index([topic("t1")]))

    c = client_for(handler)
    assert cs.request_refresh(c, token="good") is True and seen["token"] == "good"
    assert cs.request_refresh(c, token="bad") is False
    assert cs.request_refresh(c, token=None) is None


def test_notify_published_never_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(cs, "DEFAULT_MD_PATH", str(tmp_path / "x.md"))
    boom = client_for(lambda r: (_ for _ in ()).throw(httpx.ConnectError("down")))
    out = cs.notify_published([cs.Expected("t1")], client=boom)
    assert out["ok"] is False and out["problems"]
