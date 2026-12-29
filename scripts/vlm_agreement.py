"""How far the local vision model agrees with the Claude Code reviewer on frames it already scored.
  venv/bin/python scripts/vlm_agreement.py --class 2 [--n 60]     writes output/vlm_agreement.json and prints the summary
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--class", dest="cls", type=int, default=2); ap.add_argument("--n", type=int, default=60)
    a = ap.parse_args(argv)
    from src.database.session import SessionLocal
    from src.models.entities import ReelJob
    from src.services import local_vlm
    db = SessionLocal(); items, ref = [], {}
    for j in db.query(ReelJob).filter(ReelJob.class_level == a.cls, ReelJob.status == "PUBLISHED").order_by(ReelJob.created_at).all():
        rv = os.path.join("output", "reviews", f"{j.id}.json")
        if not os.path.exists(rv):
            continue
        scores = json.load(open(rv))["scores"]; scenes = json.loads(j.script_data)["storyboard"]["scenes"]
        for k, s in scores.items():
            img = os.path.join("output", "reviews", j.id, f"scene_{int(k):02d}.jpg")
            if os.path.exists(img) and int(k) <= len(scenes):
                key = len(items); sc = scenes[int(k) - 1]
                items.append({"beat": key, "path": img, "narration": sc.get("spoken_line", ""), "intent": (sc.get("scene3d") or {}).get("intent", "")}); ref[key] = s
    items = items[:: max(1, len(items) // a.n)][: a.n]
    got = local_vlm.judge_frames(items)
    pairs = [(ref[b], got[b]["score"]) for b in got]
    n = len(pairs); mae = sum(abs(x - y) for x, y in pairs) / max(1, n)
    mx, my = sum(x for x, _ in pairs) / max(1, n), sum(y for _, y in pairs) / max(1, n)
    cov = sum((x - mx) * (y - my) for x, y in pairs); vx = sum((x - mx) ** 2 for x, _ in pairs) ** 0.5; vy = sum((y - my) ** 2 for _, y in pairs) ** 0.5
    r = cov / (vx * vy) if vx and vy else 0.0
    weak = sum((x < 6) == (y < 6) for x, y in pairs) / max(1, n)
    res = {"frames": n, "mean_claude": round(mx, 2), "mean_local": round(my, 2), "mae": round(mae, 2), "pearson": round(r, 2), "weak_agreement": round(weak, 2),
           "samples": [{"ref": ref[b], **got[b], "narration": next(i["narration"] for i in items if i["beat"] == b)[:80]} for b in list(got)[:12]]}
    json.dump(res, open("output/vlm_agreement.json", "w"), indent=1, ensure_ascii=False)
    print({k: v for k, v in res.items() if k != "samples"})


if __name__ == "__main__":
    main()
