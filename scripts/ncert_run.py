"""Turn NCERT prompt packs into reel jobs on the local engine.

  venv/bin/python scripts/ncert_run.py --class 6 --subject maths --chapter 3            show what would run (free, no jobs created)
  venv/bin/python scripts/ncert_run.py --class 6 --subject maths --chapter 3 --apply    create the jobs and queue them
  venv/bin/python scripts/ncert_run.py --class 6 --subject maths --apply --work          also run the queue here until the jobs finish

Safe to repeat: a pack that already has a job (not failed) is skipped, so a rerun only does what is missing.
The existing budget gate still applies: a job that would start past the daily or monthly cap waits instead of failing.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services import ncert_packs  # noqa: E402
from src.services.tiers import get_tier  # noqa: E402

DONE = ("GATE_3_READY", "PUBLISHED", "FAILED")


def select(args):
    packs = list(ncert_packs.iter_packs(args.cls, args.subject, args.chapter))
    return packs[: args.limit] if args.limit else packs


def plan(packs, tier, db=None):
    """[(pack, skip_reason or None)]"""
    out = []
    for p in packs:
        job = ncert_packs.existing_job(db, p) if db is not None else None
        out.append((p, f"already has job {job.id[:8]} ({job.status})" if job else None))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--class", dest="cls", type=int, help="NCERT class 1 to 10")
    ap.add_argument("--subject", choices=["science", "maths", "physics", "chemistry"])
    ap.add_argument("--chapter", type=int)
    ap.add_argument("--limit", type=int, help="at most this many packs")
    ap.add_argument("--tier", default="FREE", help="studio tier (default FREE)")
    ap.add_argument("--engine", default="AUTO", help="script and design engine for the jobs: AUTO (paid APIs first) or CLAUDE_CODE (the signed-in Claude Code, no API cost)")
    ap.add_argument("--max-spend", type=float, help="refuse to queue more than this many dollars at the tier's estimated cost per reel")
    ap.add_argument("--apply", action="store_true", help="create and queue the jobs (default: only show them)")
    ap.add_argument("--work", action="store_true", help="with --apply: run the queue in this process until the jobs finish")
    a = ap.parse_args(argv)

    tier = get_tier(a.tier)
    packs = select(a)
    if not packs:
        print("no packs match"); return 1
    from src.database.session import SessionLocal
    db = SessionLocal()
    rows = plan(packs, tier, db)
    todo = [p for p, why in rows if not why]
    est = len(todo) * float(tier.get("est_cost_usd") or 0)
    for p, why in rows:
        n = p["ncert"]
        print(f"{'skip' if why else 'run '}  C{n['class']} {n['subject']:7s} ch{n['chapter_no']:02d} {p['topic']['title']}" + (f"   ({why})" if why else ""))
    print(f"\n{len(todo)} to run, {len(rows) - len(todo)} skipped; tier {tier['key']} estimated ${est:.2f} (cap per reel ${tier.get('cost_cap_usd')})")
    if a.max_spend is not None and est > a.max_spend:
        print(f"refusing: estimate ${est:.2f} is above --max-spend ${a.max_spend:.2f}"); return 2
    if not a.apply:
        print("dry run: nothing created. Add --apply to create and queue these jobs."); return 0
    if not todo:
        return 0

    from src.models.entities import JobStage, ReelJob, User
    from src.models.schemas import JobStatus
    from src.services import queue
    from src.services.tiers import require_available
    require_available(a.tier)
    owner = db.query(User).order_by(User.created_at).first()
    ids = []
    for p in todo:
        job = ReelJob(user_id=owner.id if owner else None, status=JobStatus.PENDING.value, **{**ncert_packs.job_fields(p, a.tier.upper()), "script_generator": a.engine.upper()})
        db.add(job); db.commit(); db.refresh(job)
        for name in ("CURRICULUM_DISCOVERY", "CONCEPT_EXTRACTION", "SCRIPTWRITING", "GATE_1_REVIEW", "QUIZ_GENERATION", "GATE_2_REVIEW", "VOICE_SYNTHESIS",
                     "KINETIC_SUBTITLES", "VIDEO_COMPOSITING", "GATE_3_REVIEW", "PUBLISHING"):
            db.add(JobStage(job_id=job.id, stage_name=name, status="PENDING"))
        db.commit()
        queue.enqueue(db, job.id, "end_to_end", {"avatar_id": "AUTO"})
        ids.append(job.id)
    print(f"queued {len(ids)} jobs")
    if not a.work:
        print("start the server (scripts/run_local.sh) or rerun with --work to process them"); return 0

    queue.start_worker()
    seen = {}
    while True:
        db.expire_all()
        jobs = db.query(ReelJob).filter(ReelJob.id.in_(ids)).all()
        for j in jobs:
            if seen.get(j.id) != j.status:
                seen[j.id] = j.status; print(f"  {j.topic_title}: {j.status}" + (f" | {j.error_message[:140]}" if j.status == "FAILED" and j.error_message else ""))
        if all(j.status in DONE for j in jobs):
            break
        time.sleep(5)
    print(f"finished: {sum(j.status != 'FAILED' for j in jobs)} ready, {sum(j.status == 'FAILED' for j in jobs)} failed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
