"""Visual review of reels that are already published (they went out when the frame review could not run).

  venv/bin/python scripts/review_published.py [--limit N] [--job PREFIX ...]

For each published reel: the start and the end of every scene side by side, taken from the FINAL video (what students saw), judged in one
request on one contact sheet (Gemini if it has credit, otherwise the signed-in Claude Code). Results are saved per reel in
output/reviews/<job>.json (a rerun skips reels already reviewed) and summarised in docs/published_review.md, worst first.
"""
import argparse
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import ReelJob  # noqa: E402
from src.services import frame_qa  # noqa: E402
from src.services.config_loader import load_json  # noqa: E402

OUT = os.path.join(ROOT, "output", "reviews")


def frames(job, folder):
    sb = (json.loads(job.script_data or "{}").get("storyboard") or {})
    video = sorted(glob.glob(os.path.join(ROOT, "output", "jobs", job.id, "reel_*.mp4")))
    video = [v for v in video if not v.endswith("_hi.mp4")]
    if not video or not sb.get("scenes"):
        return []
    items = []
    for sc in sb["scenes"]:
        d = sc["end_sec"] - sc["start_sec"]   # the START (left) and the END (right) of the beat, as the review prompt describes: what changes is judged too
        path = os.path.join(folder, f"scene_{sc['scene_number']:02d}.jpg")
        parts = []
        for k, f in enumerate((0.18, 0.9)):
            pp = os.path.join(folder, f"_s{sc['scene_number']:02d}_{k}.jpg"); parts.append(pp)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{sc['start_sec'] + f * d:.2f}", "-i", video[0], "-frames:v", "1", "-vf", "scale=360:-1", pp], check=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", parts[0], "-i", parts[1], "-filter_complex", "hstack=inputs=2", path], check=True)
        for pp in parts:
            os.remove(pp)
        items.append({"beat": sc["scene_number"], "path": path, "narration": sc.get("spoken_line", ""), "intent": (sc.get("scene3d") or {}).get("intent", "")})
    return items


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int); ap.add_argument("--job", nargs="*")
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    db = SessionLocal()
    jobs = db.query(ReelJob).filter(ReelJob.status == "PUBLISHED").order_by(ReelJob.class_level, ReelJob.topic_title).all()
    if a.job:
        jobs = [j for j in jobs if any(j.id.startswith(p) for p in a.job)]
    todo = [j for j in jobs if not os.path.exists(os.path.join(OUT, f"{j.id}.json"))][: a.limit or None]
    pass_score = int(load_json("qa.json")["pass_score"])
    print(f"{len(jobs)} published, {len(todo)} to review", flush=True)
    for j in todo:
        folder = os.path.join(OUT, j.id); os.makedirs(folder, exist_ok=True)
        items = frames(j, folder)
        if not items:
            print(f"  skip {j.topic_title}: no video or storyboard", flush=True); continue
        try:
            v = frame_qa.judge_frames(items, "")
        except Exception as e:
            print(f"  STOP at {j.topic_title}: {type(e).__name__}: {str(e)[:160]}", flush=True)   # usage limit or no reviewer: rerun later to continue
            break
        weak = {b: x for b, x in v.items() if x["score"] < pass_score}
        rec = {"job": j.id, "topic": j.topic_title, "class": j.class_level, "subject": j.subject, "scores": {b: x["score"] for b, x in v.items()},
               "mean": round(sum(x["score"] for x in v.values()) / len(v), 1), "weak": weak}
        json.dump(rec, open(os.path.join(OUT, f"{j.id}.json"), "w"), ensure_ascii=False, indent=1)
        print(f"  {j.topic_title}: mean {rec['mean']}/10, {len(weak)} weak of {len(v)}", flush=True)
    recs = sorted((json.load(open(p)) for p in glob.glob(os.path.join(OUT, "*.json"))), key=lambda r: r["mean"])
    md = ["# Visual review of published reels", "", f"{len(recs)} of {len(jobs)} published reels reviewed (pass score {pass_score}/10). Worst first.", "",
          "| Reel | Class | Mean /10 | Weak scenes |", "|---|---|---|---|"]
    md += [f"| {r['topic']} | {r['class']} | {r['mean']} | {len(r['weak'])} of {len(r['scores'])} |" for r in recs]
    md += ["", "## Problems found (reels with weak scenes)"]
    for r in recs:
        if r["weak"]:
            md += ["", f"### {r['topic']} (Class {r['class']}, `{r['job'][:8]}`)"] + [f"- scene {b}: {x['score']}/10: " + "; ".join(x["issues"][:3]) for b, x in r["weak"].items()]
    open(os.path.join(ROOT, "docs", "published_review.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("wrote docs/published_review.md", flush=True)


if __name__ == "__main__":
    main()
