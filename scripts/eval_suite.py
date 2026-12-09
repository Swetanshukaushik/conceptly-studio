"""Measures the engine on a fixed topic set so every change can be compared with a baseline (cost, pass rate, quality notes, time).

  venv/bin/python scripts/eval_suite.py run --tier free --limit 5 --out scratch/eval/free_base.json     (makes real reels: spends real money)
  venv/bin/python scripts/eval_suite.py compare scratch/eval/free_base.json scratch/eval/free_new.json
  venv/bin/python scripts/eval_suite.py show scratch/eval/free_base.json

A result file is a list of per-reel records plus a summary. `compare` exits 1 when the new run is clearly worse (cost +20%, pass rate down, more layout notes).
"""
import argparse
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def topics(ids=None, subjects=None, limit=None):
    items = json.load(open(os.path.join("config", "eval_topics.json")))["topics"]
    if ids: items = [t for t in items if t["id"] in ids]
    if subjects: items = [t for t in items if t["subject"].lower() in {s.lower() for s in subjects}]
    if limit:   # spread across subjects instead of taking the first N of one
        by = {}
        for t in items: by.setdefault(t["subject"], []).append(t)
        picked = []
        while len(picked) < limit and any(by.values()):
            for k in list(by):
                if by[k] and len(picked) < limit: picked.append(by[k].pop(0))
        items = picked
    return items


def summarize(records):
    ok = [r for r in records if r.get("status") == "GATE_3_READY" or r.get("status") == "PUBLISHED"]
    costs = [r["cost_usd"] for r in ok if r.get("cost_usd") is not None]
    notes = [r["layout_notes"] for r in ok if r.get("layout_notes") is not None]
    blocking = [r for r in ok if r.get("blocked")]
    return {"reels": len(records), "finished": len(ok), "pass_rate": round(len(ok) / len(records), 3) if records else 0.0,
            "gate_clean": round(sum(1 for r in ok if not r.get("blocked")) / len(records), 3) if records else 0.0,
            "mean_cost_usd": round(statistics.mean(costs), 4) if costs else None, "max_cost_usd": round(max(costs), 4) if costs else None,
            "mean_layout_notes": round(statistics.mean(notes), 2) if notes else None, "mean_seconds": round(statistics.mean(r["seconds"] for r in ok), 1) if ok else None,
            "explains_why_pass": round(sum(1 for r in ok if "explains_why" not in r.get("failed_checks", [])) / len(ok), 3) if ok else None,
            "blocked": len(blocking), "failures": [{"id": r["id"], "error": (r.get("error") or "")[:120]} for r in records if r not in ok]}


def compare(base, new):
    """Returns (lines, worse). Same topics are compared by id; a metric that moved the wrong way beyond its tolerance marks the run worse."""
    b, n = base["summary"], new["summary"]; lines = []; worse = False
    def row(name, bv, nv, bad):
        nonlocal worse
        flag = "  WORSE" if bad else ""
        worse = worse or bad
        lines.append(f"{name:<22} {str(bv):>10} -> {str(nv):>10}{flag}")
    row("pass rate", b["pass_rate"], n["pass_rate"], n["pass_rate"] < b["pass_rate"] - 0.001)
    row("gate clean rate", b["gate_clean"], n["gate_clean"], n["gate_clean"] < b["gate_clean"] - 0.001)
    if b["mean_cost_usd"] and n["mean_cost_usd"]:
        row("mean cost usd", b["mean_cost_usd"], n["mean_cost_usd"], n["mean_cost_usd"] > b["mean_cost_usd"] * 1.2)
    if b["mean_layout_notes"] is not None and n["mean_layout_notes"] is not None:
        row("mean layout notes", b["mean_layout_notes"], n["mean_layout_notes"], n["mean_layout_notes"] > b["mean_layout_notes"] * 1.2 + 0.5)
    if b["explains_why_pass"] is not None and n["explains_why_pass"] is not None:
        row("explains-why pass", b["explains_why_pass"], n["explains_why_pass"], n["explains_why_pass"] < b["explains_why_pass"] - 0.1)
    if b["mean_seconds"] and n["mean_seconds"]:
        row("mean seconds", b["mean_seconds"], n["mean_seconds"], n["mean_seconds"] > b["mean_seconds"] * 1.5)
    return lines, worse


def run_one(t, tier):
    from src.database.session import SessionLocal
    from src.models.entities import ReelJob
    from src.pipeline.orchestrator import PipelineOrchestrator
    t0 = time.time(); rec = {"id": t["id"], "subject": t["subject"], "topic": t["topic"], "tier": tier}
    try:
        db = SessionLocal(); job = ReelJob(subject=t["subject"], topic_title=t["topic"], class_level=t["class_level"], exam_type="SCHOOL", generation_tier=tier.upper(), script_generator="AUTO")
        db.add(job); db.commit(); jid = job.id; db.close(); rec["job"] = jid
        for stage in (PipelineOrchestrator.run_stage1_blueprint, PipelineOrchestrator.run_stage2_quiz, PipelineOrchestrator.run_stage3_video_synthesis):
            stage(jid)
        db = SessionLocal(); job = db.query(ReelJob).filter(ReelJob.id == jid).first(); sd = json.loads(job.script_data or "{}")
        g = sd.get("quality_gate") or {}; cost = (sd.get("cost") or {}).get("spent_usd")
        sb = sd.get("storyboard") or {}
        rec.update(status=job.status, error=job.error_message, cost_usd=cost, gate=g.get("score"), blocked=not g.get("passed", False),
                   failed_checks=[c["id"] for c in g.get("checks", []) if not c["ok"]], layout_notes=len(sb.get("qa") or []), duration_sec=job.duration_sec)
        db.close()
    except Exception as e:
        rec.update(status="CRASH", error=f"{type(e).__name__}: {e}")
    rec["seconds"] = round(time.time() - t0)
    return rec


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--tier", default="free"); r.add_argument("--limit", type=int); r.add_argument("--ids", nargs="*"); r.add_argument("--subjects", nargs="*"); r.add_argument("--out", required=True)
    c = sub.add_parser("compare"); c.add_argument("base"); c.add_argument("new")
    s = sub.add_parser("show"); s.add_argument("file")
    a = ap.parse_args()
    if a.cmd == "run":
        items = topics(a.ids, a.subjects, a.limit); print(f"{len(items)} reels on the {a.tier} tier (real spend)", flush=True)
        records = []
        for t in items:
            rec = run_one(t, a.tier); records.append(rec)
            print(f"  {rec['id']:<6} {rec.get('status'):<14} gate {rec.get('gate')} ${rec.get('cost_usd')} {rec['seconds']}s notes {rec.get('layout_notes')}", flush=True)
            os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
            json.dump({"tier": a.tier, "records": records, "summary": summarize(records)}, open(a.out, "w"), indent=1)
        print(json.dumps(summarize(records), indent=1))
    elif a.cmd == "compare":
        lines, worse = compare(json.load(open(a.base)), json.load(open(a.new)))
        print("\n".join(lines)); print("RESULT:", "WORSE than baseline" if worse else "same or better"); sys.exit(1 if worse else 0)
    else:
        d = json.load(open(a.file)); print(json.dumps(d["summary"], indent=1))


if __name__ == "__main__":
    main()
