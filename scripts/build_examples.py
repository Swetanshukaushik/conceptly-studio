"""Collects the best-reviewed beats of published reels (score >= --min, default 8) as worked examples for the designer:
config/knowledge/design_examples.json, grouped by class band (1-3, 4-5, 6-8, 9-12). The designer is shown up to two examples
of its band, so what worked is repeated. Nothing is written for a band with no beat at the bar.
  venv/bin/python scripts/build_examples.py [--min 8] [--max-chars 2600]
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
BANDS = [(1, 3), (4, 5), (6, 8), (9, 12)]
KEEP = ("look", "set", "objects", "camera", "overlays", "must_show", "intent")


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--min", type=int, default=8); ap.add_argument("--max-chars", type=int, default=2600)
    a = ap.parse_args(argv)
    from src.database.session import SessionLocal
    from src.models.entities import ReelJob
    db = SessionLocal(); ex = {f"{lo}-{hi}": [] for lo, hi in BANDS}
    for j in db.query(ReelJob).filter(ReelJob.status == "PUBLISHED").all():
        f = os.path.join(ROOT, "output", "reviews", f"{j.id}.json")
        if not os.path.exists(f) or not j.class_level:
            continue
        scores = json.load(open(f))["scores"]; scenes = (json.loads(j.script_data or "{}").get("storyboard") or {}).get("scenes") or []
        band = next((f"{lo}-{hi}" for lo, hi in BANDS if lo <= int(j.class_level) <= hi), None)
        for k, v in scores.items():
            if v < a.min or int(k) > len(scenes):
                continue
            sc = scenes[int(k) - 1]; d = {x: sc["scene3d"][x] for x in KEEP if x in (sc.get("scene3d") or {})}
            body = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
            if len(body) <= a.max_chars:
                ex[band].append({"score": v, "topic": j.topic_title, "narration": sc.get("spoken_line", ""), "design": d})
    for b in ex:
        ex[b] = sorted(ex[b], key=lambda e: (-e["score"], len(json.dumps(e["design"]))))[:6]
    path = os.path.join(ROOT, "config", "knowledge", "design_examples.json")
    json.dump(ex, open(path, "w"), ensure_ascii=False, indent=1)
    print({b: len(v) for b, v in ex.items()}, "->", path)


if __name__ == "__main__":
    main()
