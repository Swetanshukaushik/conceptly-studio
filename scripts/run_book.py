"""Make and publish a whole NCERT book in one command, unattended: smoke test, queue every missing reel, run the queue until it is
empty, publish each reel as soon as it is ready, retry failed reels (a new job for the pack), and write a report.
  ENGINE=CLAUDE_CODE venv/bin/python scripts/run_book.py --class 3 --subject maths
  ... --retries 2 --skip-smoke --no-publish
Report: output/class<N>/report.md (one row per reel: status, the first line of its error).
Publishing still needs the creator's OK for the book: pass --no-publish to only make the reels.
"""
import argparse
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
PY = os.path.join(ROOT, "venv", "bin", "python")
BOOK = {"maths": "Mathematics", "science": "Science", "physics": "Physics", "chemistry": "Chemistry"}


def run(args, log):
    with open(log, "a") as f:
        return subprocess.call([PY] + args, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, "ENGINE": os.environ.get("ENGINE", "CLAUDE_CODE")})


def busy(db, cls):
    from src.models.entities import QueuedTask, ReelJob
    db.expire_all()
    return (db.query(QueuedTask).join(ReelJob, ReelJob.id == QueuedTask.job_id)
            .filter(ReelJob.class_level == cls, QueuedTask.state.in_(["queued", "running"])).count())


def report(db, cls, subject, path):
    from src.models.entities import ReelJob
    db.expire_all()
    jobs = db.query(ReelJob).filter(ReelJob.class_level == cls).order_by(ReelJob.created_at).all()
    latest = {}
    for j in jobs:   # a retried pack keeps only its newest job
        latest[j.topic_title] = j
    rows = sorted(latest.values(), key=lambda j: j.created_at)
    done = sum(j.status == "PUBLISHED" for j in rows)
    lines = [f"# Class {cls} {BOOK.get(subject, subject)}: batch report", "", f"{done} of {len(rows)} reels published ({time.strftime('%Y-%m-%d %H:%M')}).", "",
             "| Reel | Status | Job | Problem |", "|---|---|---|---|"]
    for j in rows:
        err = (j.error_message or "").strip().splitlines()
        lines.append(f"| {j.topic_title} | {j.status} | {j.id[:8]} | {(err[0] if err else '')[:160].replace('|', '/')} |")
    open(path, "w").write("\n".join(lines) + "\n")
    return done, len(rows), [j for j in rows if j.status == "FAILED"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--class", dest="cls", type=int, required=True); ap.add_argument("--subject", default="maths")
    ap.add_argument("--retries", type=int, default=2); ap.add_argument("--skip-smoke", action="store_true"); ap.add_argument("--no-publish", action="store_true")
    a = ap.parse_args(argv)
    out = os.path.join(ROOT, "output", f"class{a.cls}"); os.makedirs(out, exist_ok=True); log = os.path.join(out, "book.log")
    if not a.skip_smoke and run(["scripts/smoke_test.py"], log) != 0:
        print(f"smoke test failed: nothing queued (see {log})"); return 1
    from src.database.session import SessionLocal
    from src.services import queue
    db = SessionLocal(); queue.start_worker()
    for attempt in range(a.retries + 1):
        run(["scripts/ncert_run.py", "--class", str(a.cls), "--subject", a.subject, "--engine", os.environ.get("ENGINE", "CLAUDE_CODE"), "--apply"], log)   # queues missing and failed packs
        idle_since = None
        while True:
            time.sleep(60)
            if not a.no_publish:
                run(["scripts/publish_ready.py", "--class", str(a.cls), "--subject", BOOK.get(a.subject, a.subject), "--apply"], log)
            n = busy(db, a.cls)
            print(time.strftime("%H:%M"), f"attempt {attempt + 1}: {n} tasks queued or running", flush=True)
            idle_since = (idle_since or time.time()) if n == 0 else None
            if idle_since and time.time() - idle_since > 120:
                break
        done, total, failed = report(db, a.cls, a.subject, os.path.join(out, "report.md"))
        print(f"after attempt {attempt + 1}: {done}/{total} published, {len(failed)} failed", flush=True)
        if not failed:
            break
    run(["scripts/audio_report.py", "--class", str(a.cls)], log)   # loudness, music under the voice, words heard: output/class<N>/audio.md
    print(f"report: {os.path.join(out, 'report.md')} and audio.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
