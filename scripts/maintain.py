"""Housekeeping for the output folder and the database. Nothing is deleted unless you pass --apply; the default is a report.

  venv/bin/python scripts/maintain.py cleanup            show what would be removed and how much space it frees
  venv/bin/python scripts/maintain.py cleanup --apply    remove it
  venv/bin/python scripts/maintain.py backup-db          copy the database to output/backups (keeps the newest 7)

What is kept for ever: the final video, poster, script and shot-plan checkpoints, saved narration timing. What goes (config/retention.json):
re-creatable intermediates of old jobs, whole folders of old failed or never-finished jobs, and folders that no job in the database owns.
"""
import argparse
import datetime
import json
import os
import shutil
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _size(path):
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def plan(jobs_dir, job_status, cfg, now=None):
    """Returns [(path, bytes, reason)] of what would be removed. `job_status` maps job id -> status for the jobs the database knows."""
    now = now or time.time(); out = []
    if not os.path.isdir(jobs_dir):
        return out
    day = 86400.0
    for name in sorted(os.listdir(jobs_dir)):
        folder = os.path.join(jobs_dir, name)
        if not os.path.isdir(folder):
            continue
        age = (now - os.path.getmtime(folder)) / day
        status = job_status.get(name)
        if status is None and age >= cfg["orphan_days"]:
            out.append((folder, _size(folder), "no job in the database owns this folder")); continue
        if status in ("FAILED", "PENDING") and age >= cfg["unfinished_days"]:
            out.append((folder, _size(folder), f"{status.lower()} job older than {cfg['unfinished_days']} days")); continue
        if age >= cfg["intermediates_days"]:
            for rel in cfg["intermediates"]:
                path = os.path.join(folder, rel)
                if os.path.exists(path):
                    out.append((path, _size(path), "re-creatable intermediate of an old job"))
            assets = os.path.join(folder, "assets")
            if os.path.isdir(assets):
                for sub in sorted(os.listdir(assets)):   # extracted clip frames: the raw clip stays, the frames can be cut again for free
                    p = os.path.join(assets, sub)
                    if os.path.isdir(p) and sub.startswith("clip_") and sub != "clips_raw":
                        out.append((p, _size(p), "extracted clip frames (the raw clip is kept)"))
    return out


def apply(items, root):
    """Removes only paths that sit inside `root`; anything else is refused."""
    root = os.path.realpath(root); freed = 0
    for path, size, _ in items:
        real = os.path.realpath(path)
        if not real.startswith(root + os.sep):
            print(f"refused (outside {root}): {path}"); continue
        shutil.rmtree(real) if os.path.isdir(real) else os.remove(real)
        freed += size
    return freed


def backup_db(db_path, backup_dir, keep=7, now=None):
    os.makedirs(backup_dir, exist_ok=True)
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(backup_dir, f"conceptly_{stamp}.db")
    src, dst = sqlite3.connect(db_path), sqlite3.connect(dest)
    try:
        src.backup(dst)   # a consistent copy even while the app is writing
    finally:
        dst.close(); src.close()
    old = sorted(f for f in os.listdir(backup_dir) if f.startswith("conceptly_") and f.endswith(".db"))
    for f in old[:-keep]:
        os.remove(os.path.join(backup_dir, f))
    return dest


def main():
    from src.core.config import settings
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cleanup"); c.add_argument("--apply", action="store_true")
    sub.add_parser("backup-db")
    a = ap.parse_args()
    out_dir = settings.LOCAL_STORAGE_DIR
    if a.cmd == "backup-db":
        db_file = settings.DATABASE_URL.replace("sqlite:///", "")
        print("backup written:", backup_db(db_file, os.path.join(out_dir, "backups"))); return
    from sqlalchemy import text
    from src.database.session import SessionLocal
    db = SessionLocal(); status = {r[0]: r[1] for r in db.execute(text("select id, status from reel_jobs")).fetchall()}; db.close()
    cfg = json.load(open(os.path.join("config", "retention.json")))
    items = plan(os.path.join(out_dir, "jobs"), status, cfg)
    total = sum(s for _, s, _ in items)
    by = {}
    for _, s, why in items:
        by[why] = by.get(why, 0) + s
    for why, s in sorted(by.items(), key=lambda x: -x[1]):
        print(f"{s / 1e6:9.1f} MB  {why}")
    print(f"{total / 1e6:9.1f} MB  total in {len(items)} items" + ("" if a.apply else "   (dry run: nothing removed; pass --apply to remove)"))
    if a.apply:
        print(f"freed {apply(items, os.path.join(out_dir, 'jobs')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
