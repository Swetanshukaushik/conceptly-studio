"""Make the Hindi version of finished reels (same scenes; Hindi narration, captions, texts and quiz; teacher voice).

  venv/bin/python scripts/make_hindi.py <job id prefix> [...]
  venv/bin/python scripts/make_hindi.py --class 7 --subject Mathematics      every finished reel of a book
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import ReelJob  # noqa: E402
from src.services.hindi import make_hindi  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("jobs", nargs="*"); ap.add_argument("--class", dest="cls", type=int); ap.add_argument("--subject")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--revoice", action="store_true", help="new voice and render, keep the saved Hindi text")
    a = ap.parse_args(argv)
    ids = list(a.jobs)
    if a.cls:
        db = SessionLocal()
        ids += [j.id for j in db.query(ReelJob).filter(ReelJob.class_level == a.cls, ReelJob.subject == a.subject, ReelJob.status.in_(["GATE_3_READY", "PUBLISHED"])).all()]
    for jid in ids:
        try:
            r = make_hindi(jid, force=a.force, revoice=a.revoice)
            print(json.dumps({"job": jid[:8], "video": r["video"], "title": r["title"], "duration": r["duration"], "notes": r["notes"], "warnings": r["warnings"][:3]}, ensure_ascii=False), flush=True)
        except Exception as e:
            print(json.dumps({"job": jid[:8], "error": f"{type(e).__name__}: {e}"[:500]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
