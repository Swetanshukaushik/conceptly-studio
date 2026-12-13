"""Publish the finished Class 6 NCERT Science reels (video, text, quiz) to Conceptly Core.

  venv/bin/python scripts/publish_class6.py              dry run: checks all 48 payloads, sends nothing, touches nothing
  venv/bin/python scripts/publish_class6.py --apply      uploads each video to cloud storage, then posts reel + quiz to Core
  venv/bin/python scripts/publish_class6.py --apply --limit 1     the same for one reel first (recommended)

It refuses to run with --apply until CONCEPTLY_API_KEY and the R2 storage settings are in .env (values are never printed). A video is
uploaded only if it has no public URL yet, and only through real R2: it never falls back to a local path. A reel that Core already
accepted is not posted again, and a half-published reel (reel accepted, quiz not) sends only the missing part.
"""
import argparse
import json
import os
import sys

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.config import settings  # noqa: E402
from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import ReelJob  # noqa: E402
from src.models.schemas import JobStatus  # noqa: E402
from src.agents.publisher_agent import PublishError, build_payloads, publisher_agent, validate_payloads  # noqa: E402


def class6_jobs(db):
    jobs = db.query(ReelJob).filter(ReelJob.class_level == 6, ReelJob.exam_type == "NCERT",
                                    ReelJob.status.in_([JobStatus.GATE_3_READY.value, JobStatus.PUBLISHED.value])).all()
    return sorted(jobs, key=lambda j: (j.topic_id or "", j.topic_title))


def missing_settings():
    need = {"CONCEPTLY_API_KEY": settings.CONCEPTLY_API_KEY, "R2_ACCOUNT_ID": settings.R2_ACCOUNT_ID,
            "R2_ACCESS_KEY_ID": settings.R2_ACCESS_KEY_ID, "R2_SECRET_ACCESS_KEY": settings.R2_SECRET_ACCESS_KEY}
    out = [k for k, v in need.items() if not v]
    if settings.STORAGE_PROVIDER != "r2":
        out.append("STORAGE_PROVIDER=r2")
    return out


def prospective_url(job):
    return f"{settings.R2_PUBLIC_URL.rstrip('/')}/reels/{job.id}/{os.path.basename(job.local_video_path or 'reel.mp4')}"


def check_all(jobs):
    bad = 0
    for j in jobs:
        script, quiz = json.loads(j.script_data), json.loads(j.quiz_data)
        reel, qz = build_payloads(j, script, quiz)
        if not reel["videoUrl"].startswith("http"):
            reel["videoUrl"] = prospective_url(j)
        problems = validate_payloads(reel, qz)
        if not (j.local_video_path and os.path.exists(j.local_video_path)):
            problems.append("the local video file is missing")
        gate = (script.get("quality_gate") or {})
        if not gate.get("passed"):
            problems.append("quality gate not passed")
        if problems:
            bad += 1
        print(f"{'OK  ' if not problems else 'FAIL'} {j.topic_title[:52]:52s} {reel['durationSec']:3d}s  notes={len(reel['summaryNotes'])}  quiz={len(qz['questions'])}  {'; '.join(problems)}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    db = SessionLocal()
    jobs = class6_jobs(db)
    print(f"{len(jobs)} Class 6 reels, target {publisher_agent.base_url}")
    bad = check_all(jobs)
    miss = missing_settings()
    print(f"\npayload problems: {bad} of {len(jobs)} reels")
    if miss:
        print("not configured in .env:", ", ".join(miss))
    if not a.apply:
        print("dry run: nothing was uploaded or sent. Pass --apply when everything above is clean.")
        return
    if bad or miss:
        sys.exit("refusing to publish until the problems above are fixed")
    from src.engines.storage.storage_service import R2StorageService
    storage = R2StorageService()   # real R2 only; no silent fallback to local files
    done = failed = 0
    published = []
    for j in jobs[: a.limit or None]:
        try:
            if not (j.video_url or "").startswith("http"):
                j.video_url = storage.upload_file(j.local_video_path, f"reels/{j.id}/{os.path.basename(j.local_video_path)}")
                db.commit()
            head = httpx.head(j.video_url, timeout=20, follow_redirects=True)
            if head.status_code >= 400:
                raise PublishError(f"uploaded video is not publicly reachable (HTTP {head.status_code}): {j.video_url}")
            try:
                record = publisher_agent.publish_reel(j)
            except PublishError as e:
                if e.result:
                    sd = json.loads(j.script_data); sd["publish"] = e.result; j.script_data = json.dumps(sd); db.commit()
                raise
            sd = json.loads(j.script_data); sd["publish"] = record; j.script_data = json.dumps(sd)
            j.status = JobStatus.PUBLISHED.value
            db.commit(); done += 1
            published.append(j)
            print("published", j.topic_title)
        except Exception as e:  # report and continue; a re-run resumes where this stopped
            db.rollback(); failed += 1
            print("FAILED   ", j.topic_title, "->", str(e)[:300])
    print(f"\npublished {done}, failed {failed}")
    if published:   # the app only shows what its catalog index lists: confirm it is visible there
        from src.services import catalog_sync
        res = catalog_sync.notify_published([catalog_sync.expected_from_job(j) for j in published], wait_sec=60)
        print("live catalog:", "all published topics are visible" if res["ok"] else f"NOT confirmed: {res.get('error') or res['problems']}")


if __name__ == "__main__":
    main()
