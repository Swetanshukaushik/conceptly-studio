"""Studio tools API: syllabus browser, quality panel, regeneration control and asset library (page: /tools).

Heavy work (renders, lint, thumbnails) runs as background tasks, one at a time, so the server stays responsive. Each task is
a command line of an existing script or a local function; its log and result are kept in memory and shown by the page.
Publishing and rollback change what the live app shows, so the page asks the user to confirm them first.
"""
import json
import os
import subprocess
import sys
import threading
import time
import uuid
from collections import deque
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.api.auth import get_current_user
from src.database.session import SessionLocal, get_db
from src.models.entities import User

router = APIRouter(prefix="/tools", tags=["Studio tools"])
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable
OUT = os.path.join(ROOT, "output")
QUALITY = os.path.join(OUT, "quality")
THUMBS = os.path.join(OUT, "thumbs")
REPUBLISH = os.path.join(OUT, "republish")
BUNDLE = os.path.join(OUT, "class6_app_bundle.json")
DESIGN_DIRS = [("real", os.path.join(ROOT, "content", "revisuals", "designs_real")), ("redesign", os.path.join(ROOT, "content", "revisuals", "designs"))]


# ---------------------------------------------------------------- background tasks (one at a time)

class _Tasks:
    def __init__(self):
        self.items: Dict[str, Dict[str, Any]] = {}
        self.order: deque = deque(maxlen=200)
        self.todo: deque = deque()
        self.lock = threading.Lock()
        self.wake = threading.Event()
        threading.Thread(target=self._run, daemon=True, name="studio-tools").start()

    def add(self, kind: str, label: str, key: str, work: Callable[[Dict[str, Any]], Any]) -> Dict[str, Any]:
        with self.lock:
            for t in self.items.values():   # the same work already waiting or running: do not queue it twice
                if t["key"] == key and t["state"] in ("queued", "running"):
                    return t
            t = {"id": uuid.uuid4().hex[:10], "kind": kind, "label": label, "key": key, "state": "queued", "log": "", "result": None,
                 "queued_at": time.time(), "started_at": None, "ended_at": None}
            self.items[t["id"]] = t; self.order.append(t["id"]); self.todo.append((t, work))
        self.wake.set()
        return t

    def _run(self):
        while True:
            self.wake.wait(); self.wake.clear()
            while self.todo:
                t, work = self.todo.popleft()
                t["state"], t["started_at"] = "running", time.time()
                try:
                    t["result"] = work(t); t["state"] = "done"
                except Exception as e:   # the page shows the failure; the next task still runs
                    t["state"], t["log"] = "failed", (t["log"] + f"\n{type(e).__name__}: {e}")[-20000:]
                t["ended_at"] = time.time()

    def list(self) -> List[Dict[str, Any]]:
        return [self.items[i] for i in reversed(self.order) if i in self.items]


TASKS = _Tasks()


def _script(t: Dict[str, Any], args: List[str]) -> Dict[str, Any]:
    """Runs a repo script, streams its output into the task log, returns the last JSON object it printed (if any)."""
    p = subprocess.Popen([PY, *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "PYTHONUNBUFFERED": "1"})
    for line in p.stdout:
        t["log"] = (t["log"] + line)[-20000:]
    code = p.wait()
    out, depth, buf = None, 0, []
    for line in t["log"].splitlines():   # the scripts print one indented JSON report at the end
        if line.startswith("{"): depth, buf = 1, [line]
        elif depth: buf.append(line)
        if depth and line.startswith("}"):
            try: out = json.loads("\n".join(buf))
            except ValueError: pass
            depth = 0
    if code != 0 and not out:
        raise RuntimeError(f"exited with {code}")
    return {"code": code, "report": out}


@router.get("/tasks")
def tasks(current_user: User = Depends(get_current_user)):
    return {"tasks": [{k: v for k, v in t.items() if k != "log"} | {"log_tail": t["log"][-1500:]} for t in TASKS.list()[:60]]}


@router.get("/tasks/{task_id}")
def task(task_id: str, current_user: User = Depends(get_current_user)):
    t = TASKS.items.get(task_id)
    if not t: raise HTTPException(404, "no such task")
    return t


# ---------------------------------------------------------------- 1. syllabus browser

_SYL: Dict[str, Any] = {"stamp": None, "tree": None, "packs": {}}


def _packs():
    from src.services import ncert_packs
    stamp = os.path.getmtime(os.path.join(ncert_packs.BASE, "index.json")) if os.path.exists(os.path.join(ncert_packs.BASE, "index.json")) else 0
    if _SYL["stamp"] != stamp:
        packs = list(ncert_packs.iter_packs())
        tree: Dict[int, Dict[str, Dict[int, Dict[str, Any]]]] = {}
        for p in packs:
            n = p["ncert"]
            ch = tree.setdefault(n["class"], {}).setdefault(n["subject"], {}).setdefault(n["chapter_no"], {"no": n["chapter_no"], "title": n.get("chapter_title", ""), "topics": []})
            ch["topics"].append({"id": p["id"], "title": p["topic"]["title"], "fact": (p.get("learning") or {}).get("core_fact", ""), "seconds": p.get("duration_sec"), "live": bool(p.get("existing_reel"))})
        _SYL.update(stamp=stamp, packs={p["id"]: p for p in packs},
                    tree=[{"class": c, "subjects": [{"subject": s, "chapters": [tree[c][s][k] for k in sorted(tree[c][s])]} for s in sorted(tree[c])]} for c in sorted(tree)])
    return _SYL


@router.get("/syllabus")
def syllabus(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from src.models.entities import ReelJob
    s = _packs()
    jobs = {}
    for j in db.query(ReelJob.topic_id, ReelJob.status, ReelJob.id).filter(ReelJob.topic_id.isnot(None)).all():
        if j[0] in s["packs"] and (j[0] not in jobs or j[1] != "FAILED"):
            jobs[j[0]] = {"status": j[1], "job_id": j[2]}
    return {"tree": s["tree"], "jobs": jobs, "count": len(s["packs"])}


@router.get("/syllabus/topic/{topic_id}")
def syllabus_topic(topic_id: str, current_user: User = Depends(get_current_user)):
    from src.services import ncert_packs
    p = _packs()["packs"].get(topic_id)
    if not p: raise HTTPException(404, "unknown topic")
    out = {"id": p["id"], "ncert": p["ncert"], "topic": p["topic"], "learning": p.get("learning"), "seconds": p.get("duration_sec"), "storyboard": p.get("storyboard"), "brief": ncert_packs.brief(p)}
    try:   # grounding from the local NCERT corpus, when it has been built
        out["syllabus"] = ncert_packs.syllabus_text(p)
    except Exception as e:
        out["syllabus"] = ""; out["syllabus_note"] = f"no local syllabus text yet ({type(e).__name__})"
    return out


class GenerateRequest(BaseModel):
    topic_ids: List[str] = []
    tier: str = "free"
    scope: Optional[Dict[str, Any]] = None        # {"class": 6, "subject": "science", "chapter": 8}; no chapter = the whole book
    options: Optional[Dict[str, Any]] = None       # the New reel form's options (look, quiz, keywords, camera, grounding)
    script_generator: str = "CLAUDE"
    avatar_id: str = "AUTO"
    sequential: bool = True                        # one reel at a time, chapter by chapter, topic by topic
    dry_run: bool = False                          # only count what would be queued


def _scope_packs(scope: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Packs of one chapter, or of a whole book (every chapter), in syllabus order."""
    from src.services import ncert_packs
    ch = scope.get("chapter")
    return list(ncert_packs.iter_packs(cls=int(scope["class"]), subject=str(scope["subject"]), chapter=int(ch) if ch not in (None, "", "all") else None))


@router.post("/syllabus/generate")
def syllabus_generate(req: GenerateRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Creates and queues reel jobs for chosen topics, a whole chapter or a whole book, skipping topics that already have a
    live or running job. A chapter or book is one batch: with `sequential` the queue makes its reels one at a time, in order."""
    from src.models.entities import JobStage, ReelJob
    from src.models.schemas import JobStatus
    from src.services import ncert_packs, queue, reel_options
    from src.services.llm_factory import LLMFactory
    from src.services.tiers import require_available
    try:
        require_available(req.tier)
    except RuntimeError as e:
        raise HTTPException(400, str(e))
    engine = (req.script_generator or "CLAUDE").upper()
    if engine == "CLAUDE_CODE" and not req.dry_run:
        cc = LLMFactory.claude_code_status()
        if not cc["installed"] or not cc["logged_in"]:
            raise HTTPException(400, "Claude Code (developer mode) is not ready: " + ("install Claude Code" if not cc["installed"] else "run `claude` in a terminal and sign in with /login") + ", then try again.")
    if engine in ("CLAUDE", "ANTHROPIC") and not LLMFactory.claude_available() and not req.dry_run:
        raise HTTPException(400, "Missing Claude credentials: set ANTHROPIC_API_KEY in .env (or sign in with `ant auth login`), or pick another Script Generator.")
    packs_by_id = _packs()["packs"]
    packs = _scope_packs(req.scope) if req.scope else [packs_by_id[t] for t in req.topic_ids if t in packs_by_id]
    if len(packs) > 400: raise HTTPException(400, "Too many topics in one request (400 at most)")
    todo, skipped = [], []
    from src.models.entities import ReelJob as _RJ
    made = {(j.class_level, (j.subject or "").lower(), (j.topic_title or "").strip().lower())   # jobs whose topic id was replaced by the pipeline
            for j in db.query(_RJ.class_level, _RJ.subject, _RJ.topic_title).filter(_RJ.status != "FAILED").all()}
    def has_job(p):
        n = p["ncert"]
        return bool(ncert_packs.existing_job(db, p)) or (n["class"], ncert_packs.SUBJECT_LABEL.get(n["subject"], n["subject"]).lower(), p["topic"]["title"].strip().lower()) in made
    for p in packs:   # a topic with a live reel in the app, or a job made or running here, is not made again
        (skipped if (p.get("existing_reel") or has_job(p)) else todo).append(p)
    label = ""
    if req.scope:
        n = todo[0]["ncert"] if todo else (packs[0]["ncert"] if packs else {})
        label = f"Class {req.scope['class']} {ncert_packs.SUBJECT_LABEL.get(req.scope['subject'], req.scope['subject'])}" + (f" · Ch {req.scope['chapter']} {n.get('chapter_title', '')}" if req.scope.get("chapter") not in (None, "", "all") else f" · {n.get('book', 'whole book')}")
    if req.dry_run:
        return {"would_queue": len(todo), "already_have": len(skipped), "chapters": len({p["ncert"]["chapter_no"] for p in todo}), "label": label}
    batch_id = uuid.uuid4().hex[:12] if len(todo) > 1 else None
    made = []
    for i, p in enumerate(todo):
        opts = dict(req.options or {})
        if batch_id:
            opts["batch"] = {"id": batch_id, "index": i, "size": len(todo), "label": label, "sequential": req.sequential}
        fields = ncert_packs.job_fields(p, req.tier.upper()); fields["script_generator"] = engine
        job = ReelJob(user_id=current_user.id, status=JobStatus.PENDING.value, options=reel_options.clean_json(opts), **fields)
        db.add(job); db.commit(); db.refresh(job)
        for name in ("CURRICULUM_DISCOVERY", "CONCEPT_EXTRACTION", "SCRIPTWRITING", "GATE_1_REVIEW", "QUIZ_GENERATION", "GATE_2_REVIEW", "VOICE_SYNTHESIS",
                     "KINETIC_SUBTITLES", "VIDEO_COMPOSITING", "GATE_3_REVIEW", "PUBLISHING"):
            db.add(JobStage(job_id=job.id, stage_name=name, status="PENDING"))
        db.commit()
        queue.enqueue(db, job.id, "end_to_end", {"avatar_id": req.avatar_id or "AUTO"})
        made.append({"id": p["id"], "job_id": job.id})
    return {"queued": made, "skipped": [{"id": p["id"], "why": "already live in the app" if p.get("existing_reel") else "already has a job"} for p in skipped], "batch": batch_id, "label": label}


# ---------------------------------------------------------------- 2. live reels (shared by quality and regeneration)

def _live() -> List[Dict[str, Any]]:
    if not os.path.exists(BUNDLE): return []
    b = json.load(open(BUNDLE, encoding="utf-8")); out = []
    last = {}
    rb = os.path.join(REPUBLISH, "rollback.jsonl")
    if os.path.exists(rb):
        for line in open(rb, encoding="utf-8"):
            try: e = json.loads(line); last[e["reel"]] = e
            except ValueError: pass
    for c in b.get("chapters", []):
        for t in c.get("topics", []):
            job = t.get("studioJobId", ""); reel = (t.get("reel") or {}).get("id")
            design = next(({"kind": k, "path": os.path.relpath(os.path.join(d, f"{job[:8]}.json"), ROOT)} for k, d in DESIGN_DIRS if os.path.exists(os.path.join(d, f"{job[:8]}.json"))), None)
            base = os.path.splitext(t.get("videoFile", ""))[0]
            previews = sorted([f for f in os.listdir(REPUBLISH) if f.startswith(base + "_v") and f.endswith(".mp4")]) if base and os.path.isdir(REPUBLISH) else []
            e = last.get(reel)
            out.append({"job": job, "short": job[:8], "title": t.get("title"), "chapter": c.get("titleEn") or c.get("title"), "topic_id": t.get("id"), "reel_id": reel,
                        "live_url": (e or {}).get("new") or (f"{_supabase()}/storage/v1/object/public/reels/class6/{t['videoFile']}" if _supabase() and t.get("videoFile") else None),
                        "previous_url": (e or {}).get("previous"), "design": design, "previews": previews,
                        "quality": _quality_summary(job[:8])})
    return out


def _supabase() -> str:
    """The project URL (public: it is part of every video link). Read from the environment or .env; never the keys."""
    url = os.environ.get("SUPABASE_URL", "")
    if not url and os.path.exists(os.path.join(ROOT, ".env")):
        for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
            if line.startswith("SUPABASE_URL="): url = line.split("=", 1)[1].strip().strip('"').strip("'")
    return url.rstrip("/")


def _quality_summary(short: str) -> Optional[Dict[str, Any]]:
    f = os.path.join(QUALITY, f"{short}.json")
    if not os.path.exists(f): return None
    q = json.load(open(f, encoding="utf-8"))
    return {"total": q.get("total"), "hard": len(q.get("hard", [])), "advisory": len(q.get("advisory", [])), "when": q.get("when")}


@router.get("/live")
def live(current_user: User = Depends(get_current_user)):
    return {"reels": _live(), "tasks_running": sum(1 for t in TASKS.list() if t["state"] in ("queued", "running"))}


# ---------------------------------------------------------------- 3. quality panel

def _quality_work(short: str, video: Optional[str]):
    def work(t):
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import engine_scorecard, rerender_job, revisualize_job
        from src.agents.scene3d_director import Scene3DDirector
        from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
        t["log"] += f"scoring {short}…\n"
        scores, lufs = engine_scorecard.score(short, real=True)
        job = rerender_job.load(short); spec, folder = rerender_job.build(job)
        d = next((os.path.join(dd, f"{short}.json") for _, dd in DESIGN_DIRS if os.path.exists(os.path.join(dd, f"{short}.json"))), None)
        if d: spec = revisualize_job.apply(spec, json.load(open(d)))
        t["log"] += "checking accuracy and layout…\n"
        lint = Studio3DEngine.lint(spec, assets_dir=os.path.join(folder, "assets"))
        hard = [p for p in lint if not Scene3DDirector._is_soft(p)]; soft = [p for p in lint if Scene3DDirector._is_soft(p)]
        os.makedirs(QUALITY, exist_ok=True); stills = []
        src = video or os.path.join(folder, "final.mp4")
        if src and (src.startswith("http") or os.path.exists(src)):
            dur = float(spec.get("duration") or 30)
            for i, k in enumerate((0.15, 0.4, 0.65, 0.9)):
                name = f"{short}_{i}.jpg"
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{dur * k:.2f}", "-i", src, "-frames:v", "1", "-vf", "scale=270:-1", os.path.join(QUALITY, name)], timeout=120)
                if os.path.exists(os.path.join(QUALITY, name)): stills.append(name)
        res = {"job": short, "when": time.strftime("%Y-%m-%d %H:%M"), "scores": scores, "total": round(sum(scores.values()), 1), "voice_lufs": lufs,
               "hard": hard, "advisory": soft, "stills": stills, "design": d and os.path.relpath(d, ROOT)}
        json.dump(res, open(os.path.join(QUALITY, f"{short}.json"), "w"), indent=1)
        return {"total": res["total"], "hard": len(hard)}
    return work


@router.post("/quality/{job}/run")
def quality_run(job: str, current_user: User = Depends(get_current_user)):
    short = job[:8]; entry = next((r for r in _live() if r["short"] == short), None)
    video = os.path.join(REPUBLISH, entry["previews"][-1]) if entry and entry["previews"] else (entry or {}).get("live_url")
    return TASKS.add("quality", f"Quality check {short}", f"quality:{short}", _quality_work(short, video))


@router.get("/quality/{job}")
def quality(job: str, current_user: User = Depends(get_current_user)):
    f = os.path.join(QUALITY, f"{job[:8]}.json")
    if not os.path.exists(f): return {"job": job[:8], "missing": True}
    return json.load(open(f, encoding="utf-8"))


# ---------------------------------------------------------------- 4. regeneration control

class RegenRequest(BaseModel):
    jobs: List[str]
    confirm: bool = False   # publishing/rollback only: the page sets it after the user confirms


@router.post("/regen/preview")
def regen_preview(req: RegenRequest, current_user: User = Depends(get_current_user)):
    """Re-renders each reel with the current engine and its design, runs every check, and keeps the video locally (nothing goes live)."""
    live_by = {r["short"]: r for r in _live()}; out = []
    for j in req.jobs:
        r = live_by.get(j[:8])
        if not r: raise HTTPException(404, f"{j} is not a live reel")
        args = ["scripts/publish_revisual.py", r["short"]] + (["--design", r["design"]["path"]] if r["design"] else [])
        out.append(TASKS.add("preview", f"Preview {r['short']} {r['title']}", f"preview:{r['short']}", lambda t, a=args: _script(t, a)))
    return {"tasks": out}


@router.post("/regen/publish")
def regen_publish(req: RegenRequest, current_user: User = Depends(get_current_user)):
    """Renders, checks and publishes (uploads a new file, repoints the live reel, logs the rollback). Needs confirm=true."""
    if not req.confirm: raise HTTPException(400, "publishing changes the live app: confirm first")
    live_by = {r["short"]: r for r in _live()}; out = []
    for j in req.jobs:
        r = live_by.get(j[:8])
        if not r: raise HTTPException(404, f"{j} is not a live reel")
        args = ["scripts/publish_revisual.py", r["short"]] + (["--design", r["design"]["path"]] if r["design"] else []) + ["--apply"]
        out.append(TASKS.add("publish", f"Publish {r['short']} {r['title']}", f"publish:{r['short']}", lambda t, a=args: _script(t, a)))
    return {"tasks": out}


@router.post("/regen/rollback")
def regen_rollback(req: RegenRequest, current_user: User = Depends(get_current_user)):
    """Points each live reel back at the video it showed before its last republish. Needs confirm=true."""
    if not req.confirm: raise HTTPException(400, "rollback changes the live app: confirm first")
    live_by = {r["short"]: r for r in _live()}; out = []
    for j in req.jobs:
        r = live_by.get(j[:8])
        if not r or not r["previous_url"]: raise HTTPException(400, f"{j} has no earlier version to go back to")
        args = ["scripts/publish_revisual.py", r["short"], "--rollback"]
        out.append(TASKS.add("rollback", f"Rollback {r['short']} {r['title']}", f"rollback:{r['short']}", lambda t, a=args: _script(t, a)))
    return {"tasks": out}


# ---------------------------------------------------------------- 5. asset library

@router.get("/assets")
def assets(current_user: User = Depends(get_current_user)):
    lib = json.load(open(os.path.join(ROOT, "config", "assets", "library.json"), encoding="utf-8"))
    have = set(os.listdir(THUMBS)) if os.path.isdir(THUMBS) else set()
    def ph(src):   # Poly Haven publishes a thumbnail for each of its assets
        return f"https://cdn.polyhaven.com/asset_img/thumbs/{src.rstrip('/').split('/')[-1]}.png?width=256" if src and "polyhaven.com/a/" in src else None
    models = [{"id": m["id"], "name": m.get("name"), "about": m.get("about"), "tags": m.get("tags", []), "licence": m.get("licence"), "source": m.get("source"),
               "attribution": m.get("attribution"), "real_height_m": m.get("real_height_m"), "real_size_m": m.get("real_size_m"), "clips": m.get("clips"),
               "thumb": f"/thumbs/{m['id']}.png" if f"{m['id']}.png" in have else ph(m.get("source"))} for m in lib.get("models", [])]
    hdri = [{"id": h["id"], "use": h.get("use"), "licence": h.get("licence"), "source": h.get("source"), "thumb": ph(h.get("source"))} for h in lib.get("hdri", [])]
    tex = [{"id": t["id"], "about": t.get("about") or t.get("use"), "licence": t.get("licence"), "source": t.get("source"), "thumb": ph(t.get("source"))} for t in lib.get("textures", []) + lib.get("surfaces", [])]
    return {"models": models, "hdri": hdri, "textures": tex, "missing_thumbs": [m["id"] for m in models if not m["thumb"]]}


def _thumb_work(ids: List[str], look: str = "workshop_blue"):
    def work(t):
        import tempfile
        os.makedirs(THUMBS, exist_ok=True); done = 0
        for mid in ids:
            spec = {"version": 1, "look": look, "layout": "full", "fps": 30, "duration": 1,
                    "captions": [], "scenes": [{"beat": 1, "start": 0, "end": 1, "camera": {"fit": "all", "elevation": 16, "azimuth": 25, "margin": 1.15},
                                                "objects": [{"id": "m", "type": "model", "asset": mid, "rotation": [0, -30, 0], "clip": "idle" if mid.startswith("animal_") and mid != "animal_piranha" else "swimming" if mid == "animal_piranha" else None}], "overlays": []}]}
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(spec, f)
            png = os.path.join(THUMBS, f"{mid}_full.png")
            r = subprocess.run(["node", "render.mjs", "--spec", f.name, "--still", "0.5", "--png", png], cwd=os.path.join(ROOT, "studio3d"), capture_output=True, text=True, timeout=300)
            os.unlink(f.name)
            if os.path.exists(png):
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", png, "-vf", "crop=820:820:130:500,scale=256:256", os.path.join(THUMBS, f"{mid}.png")]); os.unlink(png); done += 1
            t["log"] += f"{mid}: {'ok' if os.path.exists(os.path.join(THUMBS, mid + '.png')) else 'failed ' + r.stderr[-200:]}\n"
        return {"made": done}
    return work


@router.post("/assets/thumbs")
def make_thumbs(current_user: User = Depends(get_current_user)):
    ids = assets(current_user)["missing_thumbs"]
    if not ids: return {"message": "every model has a thumbnail"}
    return TASKS.add("thumbs", f"Render {len(ids)} model thumbnails", "thumbs", _thumb_work(ids))


# ---------------------------------------------------------------- New reel form: visual worlds and defaults

@router.get("/create-options")
def create_options(current_user: User = Depends(get_current_user)):
    """What the New reel form offers: every look (visual world) with its description and preview, and the option defaults."""
    from src.services import reel_options
    from src.services.config_loader import load_looks
    nice = {"field_real": "Real field", "garden_real": "Real garden", "hall_real": "School hall", "outdoor_daylight": "Open sky", "lab_photoreal": "Photoreal lab",
            "daylight_studio": "Bright studio", "obsidian_lab": "Dark studio", "workshop_blue": "Workshop", "maths_navy": "Maths board", "deep_space": "Space",
            "warm_archive": "History archive"}
    looks = [{"name": n, "label": l.get("label") or nice.get(n) or n.replace("_", " ").title(), "description": l.get("description", ""),
              "photographed": bool((l.get("environment") or {}).get("ground")),
              "thumb": f"/thumbs/look_{n}.png" if os.path.exists(os.path.join(THUMBS, f"look_{n}.png")) else None} for n, l in load_looks().items()]
    return {"looks": looks, "defaults": reel_options.DEFAULTS, "classes": list(range(1, 13))}


def _look_thumb_work(names: List[str]):
    def work(t):
        import tempfile
        os.makedirs(THUMBS, exist_ok=True)
        for n in names:   # the same small subject in every world, so the cards compare the worlds themselves
            spec = {"version": 1, "look": n, "layout": "full", "fps": 30, "duration": 1, "captions": [],
                    "scenes": [{"beat": 1, "start": 0, "end": 1, "camera": {"fit": ["p"], "elevation": 12, "azimuth": 20, "margin": 1.6},
                                "objects": [{"id": "p", "type": "model", "asset": "potted_plant_01", "height": 2}], "overlays": []}]}
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(spec, f)
            png = os.path.join(THUMBS, f"look_{n}_full.png")
            subprocess.run(["node", "render.mjs", "--spec", f.name, "--still", "0.5", "--png", png], cwd=os.path.join(ROOT, "studio3d"), capture_output=True, text=True, timeout=300)
            os.unlink(f.name)
            if os.path.exists(png):
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", png, "-vf", "crop=1080:1080:0:300,scale=240:240", os.path.join(THUMBS, f"look_{n}.png")]); os.unlink(png)
            t["log"] += f"{n}: {'ok' if os.path.exists(os.path.join(THUMBS, f'look_{n}.png')) else 'failed'}\n"
        return {"looks": len(names)}
    return work


@router.post("/create-options/thumbs")
def make_look_thumbs(current_user: User = Depends(get_current_user)):
    from src.services.config_loader import load_looks
    names = [n for n in load_looks() if not os.path.exists(os.path.join(THUMBS, f"look_{n}.png"))]
    if not names: return {"message": "every look has a preview"}
    return TASKS.add("thumbs", f"Render {len(names)} look previews", "look-thumbs", _look_thumb_work(names))
