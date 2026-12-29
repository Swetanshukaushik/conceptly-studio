"""Visual test set: the scene designer on fixed topics, scored by the vision reviewer, so every change to the designer or the
renderer shows a number before and after.
  venv/bin/python scripts/eval_visual.py --label baseline [--engine CLAUDE_CODE] [--n 10]
  venv/bin/python scripts/eval_visual.py --report            (rewrite docs/visual_eval.md from saved runs)

Topics: config/visual_eval.json. Each topic's script is written once (writer v2 + fact check) and cached in
output/visual_eval/scripts/, so later runs spend calls only on the designer and one review per topic. A run designs every beat
(the designer's own renderer checks and fixes included, without the vision retry, so the number measures the designer itself),
renders one frame per beat, and scores all frames of the topic in one review call. Results: output/visual_eval/runs/<label>/.
A run stopped by a usage limit continues where it stopped.
"""
import argparse
import glob
import json
import os
import re
import statistics
import sys
from typing import Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.agents.factcheck_agent import FactCheckAgent  # noqa: E402
from src.agents.scene3d_director import Scene3DDirector  # noqa: E402
from src.agents.writer_v2 import WriterV2  # noqa: E402
from src.engines.render.tier_free.studio3d_engine import Studio3DEngine  # noqa: E402
from src.models.schemas import ReelGenerationTier, ReelScript, Storyboard  # noqa: E402
from src.services import frame_qa, framing  # noqa: E402
from src.services.config_loader import load_json  # noqa: E402

OUT = os.path.join(ROOT, "output", "visual_eval")
TIER = ReelGenerationTier.FREE


def slug(t: Dict) -> str:
    return re.sub(r"[^a-z0-9]+", "_", f"{t['class']}_{t['topic']}".lower()).strip("_")


def script_for(t: Dict, engine: str, duration: int) -> ReelScript:
    path = os.path.join(OUT, "scripts", slug(t) + ".json")
    if os.path.exists(path):
        return ReelScript.model_validate(json.load(open(path)))
    _, script, _ = WriterV2.write(topic_title=t["topic"], exam_type="NCERT", class_level=t["class"], subject=t["subject"], tier=TIER,
                                  provider=engine, target_duration_sec=duration)
    _, _, script = FactCheckAgent.verify_and_clean_script(script)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(script.model_dump(), open(path, "w"), ensure_ascii=False, indent=1)
    return script


def run_topic(t: Dict, label: str, engine: str, duration: int, reuse: str = "") -> Dict:
    folder = os.path.join(OUT, "runs", label, slug(t))
    path = folder + ".json"
    if os.path.exists(path):
        return json.load(open(path))
    os.makedirs(folder, exist_ok=True)
    import time
    t0 = time.time()
    if reuse:   # engine-only check: the scene designs of an earlier run, re-prepared by today's code and re-rendered (no designer calls)
        raw = json.load(open(os.path.join(OUT, "runs", reuse, slug(t), "storyboard.json")))["storyboard"]
        for sc in raw["scenes"]:
            if sc.get("scene3d"):
                framing.normalize(sc["scene3d"])
        sb = Storyboard.model_validate(raw)
    else:
        script = script_for(t, engine, duration)
        sb = Scene3DDirector.direct_storyboard(script=script, subject=t["subject"], class_level=t["class"], exam_type="NCERT",
                                               assets_dir=folder, tier=TIER, provider=engine)
    t_design = time.time() - t0
    stills = frame_qa.render_beat_pairs(Studio3DEngine.build_spec(sb, look=sb.style_bible), sb.scenes, folder, assets_dir=folder)   # start beside end
    t_render = time.time() - t0 - t_design
    items = [{"beat": sc.scene_number, "path": p, "narration": sc.spoken_line, "intent": (sc.scene3d or {}).get("intent", "")} for sc, p in zip(sb.scenes, stills)]
    items = [{**it, "must_show": [str(m.get("what", "")) for m in (sc.scene3d or {}).get("must_show", []) if isinstance(m, dict)]} for it, sc in zip(items, sb.scenes)]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as ex:   # looks and correctness are judged at the same time (each on its own contact sheet)
        f_look = ex.submit(frame_qa.judge_frames, items, "")
        f_acc = ex.submit(frame_qa.judge_frames, items, "", prompt_key="accuracy_prompt")
        verdict = f_look.result()
        try:
            acc = f_acc.result()
        except Exception as e:
            acc = {}; print(f"  accuracy review failed: {e}")
    scores = {int(b): v["score"] for b, v in verdict.items()}
    rec = {"topic": t["topic"], "class": t["class"], "subject": t["subject"], "label": label, "scores": scores,
           "mean": round(statistics.mean(scores.values()), 2) if scores else 0, "issues": {int(b): v["issues"][:3] for b, v in verdict.items()},
           "design_notes": (sb.qa or [])[:6],
           "accuracy": {int(b): v["score"] for b, v in acc.items()}, "accuracy_issues": {int(b): v["issues"][:3] for b, v in acc.items()}}
    rec["minutes"] = {"design": round(t_design / 60, 1), "render": round(t_render / 60, 1), "review": round((time.time() - t0 - t_design - t_render) / 60, 1)}
    rec["accuracy_mean"] = round(statistics.mean(rec["accuracy"].values()), 2) if rec["accuracy"] else None
    json.dump({"storyboard": sb.model_dump()}, open(os.path.join(folder, "storyboard.json"), "w"), ensure_ascii=False)
    json.dump(rec, open(path, "w"), ensure_ascii=False, indent=1)
    return rec


def report() -> None:
    pass_score = int(load_json("qa.json")["pass_score"])
    runs: Dict[str, Dict[str, Dict]] = {}
    for p in sorted(glob.glob(os.path.join(OUT, "runs", "*", "*.json"))):
        r = json.load(open(p)); runs.setdefault(r["label"], {})[r["topic"]] = r
    if not runs:
        return
    labels = sorted(runs, key=lambda lb: min(os.path.getmtime(p) for p in glob.glob(os.path.join(OUT, "runs", lb, "*.json"))))
    cfg = load_json("visual_eval.json")
    topics = [t["topic"] for t in cfg["topics"] + cfg.get("subject_topics", [])]
    md = ["# Visual test set", "", f"Scene designer on fixed topics (config/visual_eval.json), one frame per beat scored out of 10 by the vision reviewer "
          f"(pass score {pass_score}). Runs in the order they were made; written by scripts/eval_visual.py.", "",
          "| Run | Topics | Mean | Scenes passing | Accuracy |", "|---|---|---|---|---|"]
    for lb in labels:
        rs = list(runs[lb].values()); allsc = [s for r in rs for s in r["scores"].values()]
        if allsc:
            acc = [s for r in rs for s in (r.get("accuracy") or {}).values()]
            md.append(f"| {lb} | {len(rs)} | {statistics.mean(allsc):.2f} | {sum(s >= pass_score for s in allsc)} of {len(allsc)} | {f'{statistics.mean(acc):.2f}' if acc else ''} |")
    md += ["", "| Topic | " + " | ".join(labels) + " |", "|---|" + "---|" * len(labels)]
    for tp in topics:
        if not any(tp in runs[lb] for lb in labels):
            continue
        md.append(f"| {tp} | " + " | ".join(str(runs[lb][tp]["mean"]) if tp in runs[lb] else "" for lb in labels) + " |")
    last = runs[labels[-1]]
    md += ["", f"## Weakest scenes in `{labels[-1]}`", ""]
    weak = sorted(((s, r["topic"], b, r["issues"].get(str(b)) or r["issues"].get(b) or []) for r in last.values() for b, s in r["scores"].items()), key=lambda x: x[0])[:12]
    md += [f"- {tp}, beat {b}: {s}/10: " + "; ".join(iss) for s, tp, b, iss in weak]
    open(os.path.join(ROOT, "docs", "visual_eval.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


def rescore(label: str) -> None:
    """Score the same saved frames again and compare: the typical per-beat difference is the reviewer's noise, so a change
    between runs smaller than that is not a real improvement."""
    diffs, means = [], []
    for path in sorted(glob.glob(os.path.join(OUT, "runs", label, "*.json"))):
        r = json.load(open(path)); folder = path[:-5]
        sb = json.load(open(os.path.join(folder, "storyboard.json")))["storyboard"]
        imgs = sorted(glob.glob(os.path.join(folder, "beat_*.png"))) or sorted(glob.glob(os.path.join(folder, "still_*.png")))
        if len(imgs) != len(sb["scenes"]):
            continue
        items = [{"beat": sc["scene_number"], "path": p, "narration": sc["spoken_line"], "intent": (sc.get("scene3d") or {}).get("intent", "")} for sc, p in zip(sb["scenes"], imgs)]
        again = frame_qa.judge_frames(items, "")
        for b, v in again.items():
            old = r["scores"].get(str(b), r["scores"].get(b))
            if old is not None:
                diffs.append(abs(v["score"] - old))
        means.append((r["topic"], r["mean"], round(statistics.mean(v["score"] for v in again.values()), 2)))
        print(f"{r['topic']}: {means[-1][1]} then {means[-1][2]}", flush=True)
    if diffs:
        print(f"per-beat difference: mean {statistics.mean(diffs):.2f}, {sum(d >= 2 for d in diffs)} of {len(diffs)} beats moved by 2 or more")
        print(f"run mean: {statistics.mean(m[1] for m in means):.2f} then {statistics.mean(m[2] for m in means):.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="run")
    ap.add_argument("--engine", default=os.environ.get("ENGINE", "CLAUDE_CODE"))
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--jobs", type=int, default=4, help="topics designed, rendered and reviewed at the same time")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--set", default="core", choices=["core", "subjects", "dev", "dev2", "class1", "young"], help="core: the fixed 10 topics; subjects: 5 per subject; dev: 4 quick topics")
    ap.add_argument("--rescore", default="", help="re-judge the saved frames of this run (no design, no render) to measure how much the reviewer's scores vary")
    ap.add_argument("--reuse", default="", help="re-render and re-score the scene designs of this earlier run (tests engine changes only)")
    a = ap.parse_args(argv)
    if not a.report:
        cfg = load_json("visual_eval.json")
        if a.rescore:
            rescore(a.rescore); return
        import threading
        from concurrent.futures import ThreadPoolExecutor
        topics = {"core": cfg["topics"], "subjects": cfg["subject_topics"], "dev": cfg["dev_topics"], "dev2": cfg["dev2_topics"], "class1": cfg["class1_topics"], "young": cfg["young_topics"]}[a.set][: a.n]
        stop, lock = threading.Event(), threading.Lock()

        def one(t: Dict) -> None:
            if stop.is_set():
                return
            try:
                r = run_topic(t, a.label, a.engine, int(cfg.get("duration_sec", 45)), a.reuse)
                print(f"{r['mean']:>5}  {t['topic']}", flush=True)
            except Exception as e:   # one topic failing (a bad plan) must not lose the others
                print(f"FAILED {t['topic']}: {type(e).__name__}: {str(e)[:160]}", flush=True)
                os.makedirs(os.path.join(OUT, "runs", a.label, "debug"), exist_ok=True)   # the whole message, for diagnosis
                with open(os.path.join(OUT, "runs", a.label, "debug", "failures.log"), "a", encoding="utf-8") as fh:
                    fh.write(f"== {t['topic']}: {type(e).__name__}\n{e}\n\n")
                if "usage limit" in str(e) or "Credits Finished" in str(e):   # nothing more can run until the limit resets
                    print("stopping: usage limit reached; rerun with the same --label to continue", flush=True)
                    stop.set()
            with lock:
                report()

        with ThreadPoolExecutor(max(1, a.jobs)) as ex:   # topics are independent: several run at once
            list(ex.map(one, topics))
    report()
    print("wrote docs/visual_eval.md")


if __name__ == "__main__":
    main()
