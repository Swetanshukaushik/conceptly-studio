"""Run scripts/redesign_live.py over every live Class 6 reel, a few at a time; a reel with a verdict already is skipped, so it is safe to rerun.
  venv/bin/python scripts/redesign_live_batch.py [--apply] [--jobs 2]
Stops starting new reels once the Claude Code usage limit is hit. One line per reel goes to output/redesign/batch.jsonl.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def publish_winners():
    """One at a time: each winning, unpublished redesign goes through scripts/publish_revisual.py --apply; its verdict records the result."""
    import glob
    for vp in sorted(glob.glob(os.path.join(ROOT, "output", "redesign", "*", "verdict.json"))):
        v = json.load(open(vp)); pub = os.path.join(os.path.dirname(vp), "publish_design.json")
        if not v.get("wins") or v.get("result") == "published" or not os.path.exists(pub):
            continue
        p = subprocess.run([sys.executable, "scripts/publish_revisual.py", v["job"], "--design", pub, "--apply"], cwd=ROOT, capture_output=True, text=True,
                           env={**os.environ, "PYTHONPATH": ROOT})
        v["publish_exit"] = p.returncode; v["result"] = "published" if p.returncode == 0 else "publish refused"
        v["publish_log"] = (p.stdout or p.stderr)[-600:]
        json.dump(v, open(vp, "w"), ensure_ascii=False, indent=1)
        print(json.dumps({"job": v["job"], "title": v.get("title"), "result": v["result"]}), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--apply", action="store_true"); ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--publish-winners", action="store_true", help="publish every reel whose redesign won but is not live yet (no design calls)")
    a = ap.parse_args(argv)
    if a.publish_winners:
        return publish_winners()
    b = json.load(open(os.path.join(ROOT, "output", "class6_app_bundle.json")))
    jobs = [t["studioJobId"][:8] for c in b["chapters"] for t in c["topics"]]
    log, stop, lock = os.path.join(ROOT, "output", "redesign", "batch.jsonl"), threading.Event(), threading.Lock()
    os.makedirs(os.path.dirname(log), exist_ok=True)

    def one(j):
        if stop.is_set() or os.path.exists(os.path.join(ROOT, "output", "redesign", j, "verdict.json")):
            return
        p = subprocess.run([sys.executable, "scripts/redesign_live.py", j] + (["--apply"] if a.apply else []), cwd=ROOT, capture_output=True, text=True,
                           env={**os.environ, "PYTHONPATH": ROOT})
        line = next((l for l in reversed(p.stdout.splitlines()) if l.startswith("{\"job\"")), None)
        rec = json.loads(line) if line else {"job": j, "result": "crashed", "error": (p.stderr or p.stdout)[-400:]}
        if "usage limit" in (p.stderr + p.stdout) or "Credits Finished" in (p.stderr + p.stdout):
            stop.set(); rec["result"] = "stopped: usage limit"
        with lock:
            open(log, "a").write(json.dumps(rec) + "\n"); print(json.dumps(rec), flush=True)

    with ThreadPoolExecutor(max(1, a.jobs)) as ex:
        list(ex.map(one, jobs))
    print("STOPPED at the usage limit: rerun to continue" if stop.is_set() else "DONE", flush=True)


if __name__ == "__main__":
    main()
