"""Keeps the studio in step with the app's catalog index (Conceptly/CATALOG_INDEX.md).

The app backend maintains one versioned document, GET /catalog, listing every track > course > chapter > topic that has a playable reel.
After a publish the studio uses this module to (1) ask the backend to rebuild it now (optional, needs CATALOG_ADMIN_TOKEN),
(2) check that everything just published really is in the index, and (3) mirror the index into docs/LIVE_CATALOG.md and
output/live_catalog.json so "what is live" is readable without calling the app.

Nothing here writes to the app's database; a publish that is not visible in the index is reported as a failure, never hidden.
"""
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional

import httpx

from src.core.config import settings

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_MD_PATH = os.path.join(ROOT, "docs", "LIVE_CATALOG.md")
DEFAULT_JSON_PATH = os.path.join(ROOT, "output", "live_catalog.json")


@dataclass
class Expected:
    """One topic a publish promised: it must appear in the index with this reel and at least this many quiz questions."""
    topic_id: str
    reel_id: Optional[str] = None
    quiz_count: int = 0


@dataclass
class SyncResult:
    ok: bool
    version: str = ""
    stats: Dict[str, Any] = field(default_factory=dict)
    hidden: Dict[str, Any] = field(default_factory=dict)
    problems: List[str] = field(default_factory=list)
    refreshed: Optional[bool] = None   # None: not attempted (no token) / True: backend answered / False: attempt failed
    waited_sec: float = 0.0
    index: Dict[str, Any] = field(default_factory=dict)


def base_url() -> str:
    return settings.CONCEPTLY_API_BASE_URL.rstrip("/")


def fetch_catalog(client: Optional[httpx.Client] = None, include_demo: bool = False, url: Optional[str] = None) -> Dict[str, Any]:
    """The live catalog index. Raises on any HTTP or network problem; a missing /catalog (older backend) is an error too."""
    c = client or httpx.Client(timeout=60.0)
    res = c.get(f"{url or base_url()}/catalog", params={"includeDemo": "true"} if include_demo else None, headers={"Cache-Control": "no-cache"})
    res.raise_for_status()
    return res.json()


def request_refresh(client: Optional[httpx.Client] = None, token: Optional[str] = None, url: Optional[str] = None) -> Optional[bool]:
    """Asks the backend to rebuild now. None when no token is configured, False when the backend refused or was unreachable."""
    token = token if token is not None else settings.CATALOG_ADMIN_TOKEN
    if not token:
        return None
    c = client or httpx.Client(timeout=60.0)
    try:
        res = c.post(f"{url or base_url()}/catalog/refresh", headers={"x-admin-token": token})
    except httpx.HTTPError:
        return False
    return res.status_code < 300


def iter_topics(index: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for track in index.get("tracks", []):
        for course in track.get("courses", []):
            for chapter in course.get("chapters", []):
                yield from chapter.get("topics", [])


def expected_from_bundle(path: str) -> List[Expected]:
    """Topics a publish promised. Accepts output/class6_app_bundle.json (every topic in it) or a {"topics": [{id, reelId, quizCount}]}
    file, which the seeder writes for a partial run (--limit) so only what was really written is expected."""
    doc = json.load(open(path, encoding="utf-8"))
    if "chapters" in doc:
        return [Expected(t["id"], t["reel"]["id"], len(t.get("quiz", []))) for ch in doc["chapters"] for t in ch["topics"]]
    return [Expected(t["id"], t.get("reelId"), int(t.get("quizCount", 0))) for t in doc["topics"]]


def expected_from_job(job: Any) -> Expected:
    quiz = json.loads(job.quiz_data) if getattr(job, "quiz_data", None) else {}
    return Expected(job.topic_id or f"topic-{job.id}", None, len(quiz.get("questions", [])))


def verify(index: Dict[str, Any], expected: List[Expected]) -> List[str]:
    """What the index is missing compared with what was published; empty means everything is visible to the app."""
    by_id = {t["id"]: t for t in iter_topics(index)}
    problems: List[str] = []
    for e in expected:
        t = by_id.get(e.topic_id)
        if not t:
            problems.append(f"{e.topic_id}: not in the live catalog (no playable reel yet)")
            continue
        if e.reel_id and e.reel_id not in {r["id"] for r in t.get("reels", [])}:
            problems.append(f"{e.topic_id}: reel {e.reel_id} is not listed")
        if t.get("quizCount", 0) < e.quiz_count:
            problems.append(f"{e.topic_id}: expected {e.quiz_count} quiz questions, the catalog has {t.get('quizCount', 0)}")
    return problems


def _duration(sec: int) -> str:
    m, s = divmod(int(sec), 60)
    return f"{m}m {s:02d}s" if m else f"{s}s"


def render_markdown(index: Dict[str, Any]) -> str:
    """A readable mirror of the index. It carries the content version but no timestamp, so unchanged content gives an unchanged file."""
    st, hid = index.get("stats", {}), index.get("hidden", {})
    out = [
        "# Live catalog",
        "",
        "Generated by `scripts/sync_catalog.py` from the app backend's `GET /v1/catalog` (see Conceptly/CATALOG_INDEX.md). Do not edit.",
        "",
        f"- Catalog version: `{index.get('version')}`",
        f"- {st.get('tracks', 0)} track(s), {st.get('courses', 0)} course(s), {st.get('chapters', 0)} chapter(s), {st.get('topics', 0)} topic(s), "
        f"{st.get('reels', 0)} reel(s), {st.get('quizQuestions', 0)} quiz question(s), {_duration(st.get('durationSec', 0))} of video",
        f"- Hidden from the app because they have no playable video: {hid.get('placeholderReels', 0)} placeholder reel(s), "
        f"{hid.get('topicsWithoutPlayableReels', 0)} topic(s), {hid.get('chaptersWithoutPlayableTopics', 0)} chapter(s), "
        f"{hid.get('coursesWithoutPlayableChapters', 0)} course(s)",
        "",
        "Hierarchy: track > course (a subject) > chapter > topic (one concept: reels + quiz).",
        "",
    ]
    for track in index.get("tracks", []):
        out += [f"## {track['id']}: {track['label']}", ""]
        for c in track["courses"]:
            level = f"class {c['classLevel']}, " if c.get("classLevel") else ""
            out += [f"### {c['name']} (`{c['id']}`)", "",
                    f"{level}{c['chapterCount']} chapters, {c['topicCount']} topics, {c['reelCount']} reels, {c['quizCount']} quiz questions, {_duration(c['durationSec'])}", ""]
            for ch in c["chapters"]:
                out.append(f"{ch['order']}. **{ch['title']['en']}** (`{ch['id']}`): {ch['topicCount']} topics")
                for t in ch["topics"]:
                    out.append(f"   - {t['title']} (`{t['id']}`): {t['reelCount']} reel, {t['quizCount']} quiz, {_duration(t['durationSec'])}")
            out.append("")
    if index.get("youtube"):
        out += ["## YouTube catalogs", ""]
        for y in index["youtube"]:
            out.append(f"- **{y['title']}** (`{y['id']}`): {y['chapterCount']} chapters, {y['curatedTopicCount']} of {y['topicCount']} topics curated, {y['reelCount']} reels")
        out.append("")
    return "\n".join(out)


def write_snapshot(index: Dict[str, Any], md_path: str = DEFAULT_MD_PATH, json_path: str = DEFAULT_JSON_PATH) -> None:
    for path, text in ((md_path, render_markdown(index)), (json_path, json.dumps(index, indent=1, ensure_ascii=False))):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text + ("\n" if not text.endswith("\n") else ""))


def sync(expected: Optional[List[Expected]] = None, wait_sec: float = 0, refresh: bool = True, write: bool = True,
         client: Optional[httpx.Client] = None, sleep: Callable[[float], None] = time.sleep, poll_sec: float = 5.0,
         md_path: str = DEFAULT_MD_PATH, json_path: str = DEFAULT_JSON_PATH) -> SyncResult:
    """Refresh (optional), fetch, verify what was published (waiting up to wait_sec for it to appear), then mirror the index."""
    c = client or httpx.Client(timeout=60.0)
    refreshed = request_refresh(c) if refresh else None
    started = time.monotonic()
    while True:
        try:
            index = fetch_catalog(c)
        except (httpx.HTTPError, ValueError) as e:
            if time.monotonic() - started >= wait_sec:
                return SyncResult(False, problems=[f"could not read the live catalog: {type(e).__name__}: {e}"], refreshed=refreshed, waited_sec=time.monotonic() - started)
            sleep(poll_sec)
            continue
        problems = verify(index, expected or [])
        if not problems or time.monotonic() - started >= wait_sec:
            break
        sleep(poll_sec)
    if write:
        write_snapshot(index, md_path, json_path)
    return SyncResult(not problems, index.get("version", ""), index.get("stats", {}), index.get("hidden", {}), problems, refreshed,
                      time.monotonic() - started, index)


def notify_published(expected: List[Expected], wait_sec: float = 0, client: Optional[httpx.Client] = None) -> Dict[str, Any]:
    """For publish hooks: refresh, verify and mirror, and describe the outcome as a small dict that can be stored on the job. Never raises."""
    try:
        res = sync(expected, wait_sec=wait_sec, client=client)
    except Exception as e:  # a catalog problem must never turn a successful publish into an error
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
    return {"ok": res.ok, "version": res.version, "refreshed": res.refreshed, "problems": res.problems[:10]}
