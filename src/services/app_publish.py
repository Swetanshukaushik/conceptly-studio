"""Publish a finished reel to the Conceptly app, the way the live Class 6 reels went out (the app has no ingest API):
1. upload the video to Supabase storage (public bucket `reels`, folder `class<N>/`) and check the public link,
2. build the app's rows (Subject > Chapter > Topic > Reel + QuizQuestion) from the reel and its NCERT topic pack,
3. write them through the app's Prisma client in one transaction (scripts/seed_class6_app_db.js with BUNDLE_FILE), which
   also asks the app to rebuild its catalog and checks the topic is visible.
Credentials: SUPABASE_URL / SUPABASE_SERVICE_KEY from the studio's .env, the database from the app's apps/backend/.env.
Nothing is printed or logged with a secret in it.
"""
import json
import os
import re
import subprocess
import urllib.request
from typing import Any, Dict, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP_BACKEND = os.environ.get("APP_BACKEND_DIR", os.path.join(os.path.dirname(ROOT), "Conceptly", "apps", "backend"))
OUT = os.path.join(ROOT, "output", "publish")
SUBJECT = {   # key -> (English name, Hindi name, icon)
    "science": ("Science", "विज्ञान", "flask-outline"), "maths": ("Mathematics", "गणित", "calculator-outline"),
    "physics": ("Physics", "भौतिकी", "magnet-outline"), "chemistry": ("Chemistry", "रसायन विज्ञान", "beaker-outline"),
}
SUBJECT_KEY = {"science": "science", "mathematics": "maths", "maths": "maths", "physics": "physics", "chemistry": "chemistry",
               "biology": "science", "environmental science": "science"}


def _env(key: str) -> str:
    v = os.environ.get(key, "")
    if not v and os.path.exists(os.path.join(ROOT, ".env")):
        for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
            if line.startswith(key + "="):
                v = line.split("=", 1)[1].strip().strip('"').strip("'")
    return v


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:60] or "topic"


def find_pack(job) -> Optional[Dict[str, Any]]:
    """The NCERT topic pack this reel was made from: by pack id, else by class + subject + title."""
    from src.services import ncert_packs
    subj = SUBJECT_KEY.get((job.subject or "").strip().lower())
    if not job.class_level or not subj:
        return None
    want = slug(job.topic_title)
    for p in ncert_packs.iter_packs(cls=int(job.class_level), subject=subj):
        if p["id"] == job.topic_id or slug(p["topic"]["title"]) == want:
            return p
    return None


def bundle_for(job) -> Dict[str, Any]:
    """The app rows for one reel, with stable ids (re-publishing updates the same rows)."""
    from src.agents.publisher_agent import build_payloads
    script, quiz = json.loads(job.script_data or "{}"), json.loads(job.quiz_data or "{}")
    reel, quizp = build_payloads(job, script, quiz)
    cls = int(job.class_level or 0)
    pack = find_pack(job)
    key = pack["ncert"]["subject"] if pack else SUBJECT_KEY.get((job.subject or "").strip().lower(), slug(job.subject))
    en, hi, icon = SUBJECT.get(key, (job.subject, job.subject, "book-outline"))
    ch_no = int(pack["ncert"]["chapter_no"]) if pack else 99
    ch_title = pack["ncert"].get("chapter_title", "") if pack else "More topics"
    base = f"{key}{cls}-{ch_no:02d}-{slug(job.topic_title)}"
    file = f"reel_{job.id}.mp4"
    return {
        "subject": {"id": f"{key}-{cls}", "name": f"Class {cls} {en}", "labelEn": f"{en} (Class {cls})", "labelHi": f"{hi} (कक्षा {cls})",
                    "examType": "SCHOOL", "classLevel": cls, "iconName": icon},
        "chapters": [{"id": f"chap-{key}{cls}-{ch_no:02d}", "titleEn": ch_title, "titleHi": ch_title, "order": ch_no, "topics": [{
            "id": f"topic-{base}", "title": job.topic_title, "difficulty": "easy" if cls <= 8 else "medium",
            "cheatSheet": reel.get("summaryNotes") or [], "studioJobId": job.id, "videoFile": file, "videoUrl": None,
            "reel": {"id": f"reel-{base}-1", "title": reel.get("title") or job.topic_title, "durationSec": int(reel.get("durationSec") or job.duration_sec or 45),
                     "keyTakeaway": reel.get("keyTakeaway", ""), "summaryNotes": reel.get("summaryNotes") or [], "interviewPitch": reel.get("interviewPitch", "")},
            "quiz": [{"id": f"quiz-{base}-{i + 1}", "text": q["text"], "options": [{"id": o["id"], "text": o["text"]} for o in q["options"]],
                      "correctOptionId": q["correctOptionId"], "explanation": q.get("explanation", ""), "order": i + 1}
                     for i, q in enumerate(quizp.get("questions") or [])],
        }]}],
    }


def local_video(job) -> Optional[str]:
    for p in (job.local_video_path, os.path.join(ROOT, "output", "reels", job.id, f"reel_{job.id}.mp4"), os.path.join(ROOT, "output", "jobs", job.id, f"reel_{job.id}.mp4")):
        if p and os.path.exists(p if os.path.isabs(p) else os.path.join(ROOT, p)):
            return p if os.path.isabs(p) else os.path.join(ROOT, p)
    return None


def preflight(job) -> Dict[str, Any]:
    """Same shape as publisher_agent.preflight: what would go out, and what stops it."""
    problems, warnings = [], []
    if not local_video(job): problems.append("the rendered video file is missing on this Mac")
    if not (_env("SUPABASE_URL") and _env("SUPABASE_SERVICE_KEY")): problems.append("SUPABASE_URL / SUPABASE_SERVICE_KEY are not set in .env (needed to upload the video)")
    if not os.path.exists(os.path.join(APP_BACKEND, ".env")): problems.append(f"the app backend was not found at {APP_BACKEND} (needed to write the app's database)")
    if not job.quiz_data: problems.append("the reel has no quiz yet")
    b = bundle_for(job) if not problems else None
    if b and not find_pack(job): warnings.append("no NCERT topic pack matches this reel, so it goes under the chapter 'More topics'")
    t = b["chapters"][0]["topics"][0] if b else {}
    reel = {**t.get("reel", {}), "topicId": t.get("id"), "videoUrl": t.get("videoUrl") or f"(uploaded to Supabase reels/class{job.class_level}/{t.get('videoFile')})"} if b else {}
    return {"ready": not problems, "problems": problems, "warnings": warnings, "reel": reel,
            "quiz": {"topicId": t.get("id"), "questions": t.get("quiz", [])} if b else {}, "already_published": job.status == "PUBLISHED",
            "route": "Supabase storage + app database (as the live Class 6 reels)",
            "where": f"{b['subject']['name']} › Ch {b['chapters'][0]['order']} {b['chapters'][0]['titleEn']}" if b else ""}


def upload(job, path: str) -> str:
    """Uploads the mp4 (overwriting an earlier upload of the same reel) and returns its checked public URL."""
    url, key = _env("SUPABASE_URL").rstrip("/"), _env("SUPABASE_SERVICE_KEY")
    name = f"class{int(job.class_level or 0)}/reel_{job.id}.mp4"
    req = urllib.request.Request(f"{url}/storage/v1/object/reels/{name}", data=open(path, "rb").read(), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "apikey": key, "Content-Type": "video/mp4", "x-upsert": "true", "Cache-Control": "public, max-age=31536000"})
    urllib.request.urlopen(req, timeout=600)
    public = f"{url}/storage/v1/object/public/reels/{name}"
    head = urllib.request.urlopen(urllib.request.Request(public, method="HEAD"), timeout=60)
    if head.status != 200 or int(head.headers.get("Content-Length", 0)) != os.path.getsize(path):
        raise RuntimeError("the uploaded video is not publicly reachable intact")
    return public


def publish(job) -> Dict[str, Any]:
    """Uploads, writes the app rows, confirms the catalog. Raises RuntimeError with a readable reason on failure."""
    from src.services.media import usage
    usage.check_live("app publish (Supabase upload + app database)")   # tests can never publish for real
    pf = preflight(job)
    if not pf["ready"]:
        raise RuntimeError("; ".join(pf["problems"]))
    b = bundle_for(job)
    public = upload(job, local_video(job))
    b["chapters"][0]["topics"][0]["videoUrl"] = public
    os.makedirs(OUT, exist_ok=True)
    bf = os.path.join(OUT, f"bundle_{job.id}.json")
    json.dump(b, open(bf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run(["node", os.path.join(ROOT, "scripts", "seed_class6_app_db.js"), "--apply"], cwd=ROOT, capture_output=True, text=True, timeout=600,
                       env={**os.environ, "BUNDLE_FILE": bf, "APP_BACKEND_DIR": APP_BACKEND})
    log = (r.stdout + r.stderr)[-3000:]
    if r.returncode not in (0, 3):
        raise RuntimeError("writing to the app database failed: " + (log.strip().splitlines() or ["(no output)"])[-1][:300])
    t = b["chapters"][0]["topics"][0]
    return {"videoUrl": public, "topicId": t["id"], "reelId": t["reel"]["id"], "quizCount": len(t["quiz"]), "where": pf["where"],
            "catalog_visible": r.returncode == 0, "log_tail": log[-800:]}


def publish_and_mark(db, job) -> Dict[str, Any]:
    """Publish one job and record it exactly as the Studio's Publish button does (stage, status, video link)."""
    from src.models.schemas import JobStatus
    from src.pipeline.orchestrator import PipelineOrchestrator
    record = publish(job)
    script = json.loads(job.script_data or "{}"); script["publish"] = record; job.script_data = json.dumps(script)
    job.video_url = record["videoUrl"]
    PipelineOrchestrator._update_stage(db, job.id, "PUBLISHING", "COMPLETED", 100,
                                       f"Live in the app: {record['where']} ({record['quizCount']} quiz questions)" + ("" if record["catalog_visible"] else "; the app's catalog has not shown it yet"))
    PipelineOrchestrator._update_stage(db, job.id, "GATE_3_REVIEW", "COMPLETED", 100, "Approved and published by creator.")
    job.status = JobStatus.PUBLISHED.value
    db.commit()
    from src.services import live_folder
    live_folder.sync_quietly()   # ~/Desktop/Conceptly live always holds what the app serves
    return record
