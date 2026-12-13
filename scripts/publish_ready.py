"""Publish finished reels of one book to the Conceptly app as they become ready (same steps as the Publish button).

  venv/bin/python scripts/publish_ready.py --class 7 --subject Mathematics            list what is ready, publish nothing
  venv/bin/python scripts/publish_ready.py --class 7 --subject Mathematics --apply    publish every finished, unpublished reel
  ... --apply --watch     keep going until no reel of that book is left in the queue (checks every 60 s)

Only reels at Gate 3 (rendered and checked by the pipeline) are published; failed reels are listed, never published.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import QueuedTask, ReelJob  # noqa: E402
from src.services import app_publish  # noqa: E402


def book(db, cls, subject):
    return db.query(ReelJob).filter(ReelJob.class_level == cls, ReelJob.subject == subject).all()


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--class", dest="cls", type=int, required=True); ap.add_argument("--subject", required=True)
    ap.add_argument("--apply", action="store_true"); ap.add_argument("--watch", action="store_true")
    a = ap.parse_args(argv)
    done, failed = set(), set()
    while True:
        db = SessionLocal()
        jobs = book(db, a.cls, a.subject)
        ready = [j for j in jobs if j.status == "GATE_3_READY" and j.id not in failed]
        for j in ready:
            if not a.apply:
                print(f"ready: {j.topic_title}"); continue
            try:
                r = app_publish.publish_and_mark(db, j); done.add(j.id)
                print(f"PUBLISHED {j.topic_title} -> {r['where']} (catalog {'ok' if r['catalog_visible'] else 'not yet'})", flush=True)
                try:   # also into the local "For Youtube" folder (video + description)
                    import export_youtube
                    export_youtube.main(["--class", str(a.cls), "--subject", a.subject])
                except Exception as ex:
                    print(f"  (For Youtube export skipped: {ex})", flush=True)
            except Exception as e:
                failed.add(j.id); print(f"PUBLISH FAILED {j.topic_title}: {e}", flush=True)
        ids = [j.id for j in jobs]
        busy = db.query(QueuedTask).filter(QueuedTask.job_id.in_(ids), QueuedTask.state.in_(["queued", "running"])).count() if ids else 0
        counts = {s: sum(1 for j in jobs if j.status == s) for s in ("PUBLISHED", "GATE_3_READY", "FAILED")}
        print(f"[{time.strftime('%H:%M')}] {a.subject} {a.cls}: {len(jobs)} reels, {counts}, {busy} still in the queue", flush=True)
        db.close()
        if not (a.watch and a.apply) or (busy == 0 and not [j for j in ready if j.id not in done and j.id not in failed]):
            break
        time.sleep(60)


if __name__ == "__main__":
    main()
