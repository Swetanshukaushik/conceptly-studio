"""Engine scorecard: one number for how good the local engine's reels are, so every improvement is measured.

  venv/bin/python scripts/engine_scorecard.py                 score the bench reels, print a table, append to output/scorecard.jsonl
  venv/bin/python scripts/engine_scorecard.py --label "after dof"
  venv/bin/python scripts/engine_scorecard.py --real --jobs 1302c154,2a08b424    designs_real where present; any reels

Realism = share of real assets (library models, planets, molecules, water, weather) against primitive shapes, plus credit for a
photographed environment. Science = the renderer's accuracy checks ("accuracy:" -3 each, "accuracy (check):" -1) and missing assets.

Bench = finished live reels with their redesigned scenes (content/revisuals/designs). Ten metrics, 0-10 each (100 total):
measured from renders and audio where possible, otherwise from the features the scenes actually use. Free and local.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rerender_job  # noqa: E402
import revisualize_job  # noqa: E402

BENCH = ["1302c154", "93ccafee", "2edb20a2"]
DESIGNS = os.path.join(ROOT, "content", "revisuals", "designs")
DESIGNS_REAL = os.path.join(ROOT, "content", "revisuals", "designs_real")
REAL = {"model", "planet", "molecule", "water", "atmosphere", "image"}
PRIM = {"box", "sphere", "cylinder", "cone", "torus", "capsule", "lathe", "extrude", "ring"}


def words_of(spec):
    out = []
    for c in spec.get("captions", []):
        for w in c.get("words", [c]) if isinstance(c, dict) else []:
            text = w.get("w") or w.get("word") or w.get("text")
            if text is not None and "t0" in w:
                out.append((re.sub(r"[^a-z]", "", text.lower()), float(w["t0"])))
    return out


def sync_score(spec):
    """Share of tags and cards whose key word is spoken within 0.4 s of the moment the card appears."""
    words = words_of(spec); hits = total = 0
    for s in spec["scenes"]:
        for o in s.get("overlays", []):
            text = (o.get("text") or "").lower(); at = o.get("at", 0)
            if not text or not isinstance(at, (int, float)):
                continue
            keys = [re.sub(r"[^a-z]", "", w) for w in text.split() if len(re.sub(r"[^a-z]", "", w)) >= 4]
            times = [t for w, t in words if w in keys and s["start"] - 0.5 <= t <= s["end"]]
            if not times:
                continue
            total += 1
            if min(abs(t - (s["start"] + at)) for t in times) <= 0.4:
                hits += 1
    return 10 * hits / total if total else 0.0


def framing_score(spec, lint):
    beats = len(spec["scenes"])
    bad = {int(m.group(1)) for p in lint for m in [re.match(r"scene (\d+)", p)] if m and ("cropped" in p or "covers" in p)}
    return 10 * (1 - len(bad) / beats)


def motion_score(spec, folder):
    """Mean pixel change between two frames 0.4 s apart in the middle of each beat (more change = more motion), mapped to 0-10."""
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    from PIL import Image, ImageChops, ImageStat
    times = []
    for s in spec["scenes"]:
        m = (s["start"] + s["end"]) / 2; times += [m - 0.2, m + 0.2]
    with tempfile.TemporaryDirectory() as tmp:
        files = Studio3DEngine.render_stills(spec, times, tmp, assets_dir=os.path.join(folder, "assets"))
        diffs = []
        for a, b in zip(files[::2], files[1::2]):
            A, B = Image.open(a).convert("L").resize((270, 480)), Image.open(b).convert("L").resize((270, 480))
            diffs.append(ImageStat.Stat(ImageChops.difference(A, B)).mean[0])
    moving = sum(1 for d in diffs if d > 0.8) / len(diffs)
    return min(10.0, 10 * moving)


def loudness_score(folder):
    from src.services.config_loader import load_json
    norm = load_json("render.json")["encode"].get("loudnorm")   # measure what the viewer hears: the render applies this filter
    chain = f"{norm},ebur128" if norm else "ebur128"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", os.path.join(folder, "audio_mixed.wav"), "-af", chain, "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    lufs = float(m[-1]) if m else -40
    return max(0.0, 10 - 2.5 * max(0.0, abs(lufs + 14) - 1)), lufs


def feature_scores(spec, looks):
    look = lambda n: looks.get(n or spec["look"], {})
    scenes = spec["scenes"]
    objs = [o for s in scenes for o in s.get("objects", [])]
    post = [look(s.get("look")).get("post", {}) for s in scenes]
    depth = 10 * sum(1 for p in post if (p.get("dof") or {}).get("enabled")) / len(scenes)
    textured = [o for o in objs if o.get("type") in ("box", "plane") and isinstance(o.get("material"), dict) and o["material"].get("texture")]
    big_flat = [o for o in objs if o.get("type") in ("box", "plane")]
    surface = 10 * len(textured) / len(big_flat) if big_flat else 5.0
    hdri = sum(1 for s in scenes if (look(s.get("look")).get("environment") or {}).get("hdri") or s.get("sky")) / len(scenes)
    ao = sum(1 for p in post if (p.get("ao") or {}).get("enabled")) / len(scenes)
    lighting = 10 * (0.6 * hdri + 0.4 * ao)
    narr = spec.get("narrator") or {}
    narrator = 10 if narr.get("kind") == "vrm" and narr.get("visemes") else (3 if narr else 0)
    from src.services.config_loader import load_json
    from src.services import sfx as sfx_mod
    sfx = 10 if (load_json("audio.json").get("sfx") or {}).get("enabled") and sfx_mod.events(spec) else 0
    real_s = []
    for sc in scenes:
        os_ = sc.get("objects", []); r = sum(1 for o in os_ if o.get("type") in REAL); p = sum(1 for o in os_ if o.get("type") in PRIM and not o.get("helper"))
        env = look(sc.get("look")).get("environment") or {}
        v = 10 * r / (r + p) if r + p else 5.0
        real_s.append(min(10.0, v + (2 if env.get("ground") else 1 if env.get("hdri") else 0)))
    realism = sum(real_s) / len(real_s)
    return {"depth": depth, "surface": surface, "lighting": lighting, "narrator": narrator, "sfx": sfx, "realism": realism}


def score(job, real=False):
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    from src.services.config_loader import CONFIG_DIR
    looks = {}
    for f in os.listdir(os.path.join(CONFIG_DIR, "looks")):
        d = json.load(open(os.path.join(CONFIG_DIR, "looks", f))); looks[d.get("name", f[:-5])] = d
    j = rerender_job.load(job); spec, folder = rerender_job.build(j)
    design = os.path.join(DESIGNS_REAL, f"{job}.json") if real and os.path.exists(os.path.join(DESIGNS_REAL, f"{job}.json")) else os.path.join(DESIGNS, f"{job}.json")
    if os.path.exists(design):
        spec = revisualize_job.apply(spec, json.load(open(design)))
    lint = Studio3DEngine.lint(spec, assets_dir=os.path.join(folder, "assets"))
    f = feature_scores(spec, looks)
    loud, lufs = loudness_score(folder)
    audio = 0.6 * loud + 0.4 * f["sfx"]
    uniq = {re.sub(r"^scene \d+ \(beat [^)]*\): ", "", p) for p in lint}   # the same issue in several beats counts once
    hard = sum(1 for p in uniq if "accuracy:" in p); check = sum(1 for p in uniq if "accuracy (check)" in p)
    science = 10 - min(10, 2 * sum(1 for p in uniq if "not found" in p or "Unknown" in p) + 3 * hard + min(4, 0.5 * check))
    readable = 10 if spec.get("layout") == "full" else 7
    s = {"framing": framing_score(spec, lint), "sync": sync_score(spec), "motion": motion_score(spec, folder), "depth": f["depth"],
         "surface": f["surface"], "lighting": f["lighting"], "audio": audio, "realism": f["realism"], "readability": readable, "science": science}   # narrator dropped: none is built yet
    return {k: round(v, 1) for k, v in s.items()}, lufs


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--label", default="run"); ap.add_argument("--real", action="store_true"); ap.add_argument("--jobs")
    a = ap.parse_args(argv)
    rows = {}
    for job in (a.jobs.split(",") if a.jobs else BENCH):
        rows[job], lufs = score(job, a.real)
        print(f"{job}: total {sum(rows[job].values()):5.1f}  {rows[job]}  (voice {lufs:.1f} LUFS)")
    keys = list(next(iter(rows.values())).keys())
    mean = {k: round(sum(r[k] for r in rows.values()) / len(rows), 1) for k in keys}
    total = round(sum(mean.values()), 1)
    print(f"\nMEAN  total {total}/100  {mean}")
    os.makedirs(os.path.join(ROOT, "output"), exist_ok=True)
    with open(os.path.join(ROOT, "output", "scorecard.jsonl"), "a") as f:
        f.write(json.dumps({"when": datetime.datetime.now().isoformat(timespec="seconds"), "label": a.label, "metrics": "v2 (realism replaces narrator; science uses accuracy checks)", "total": total, "mean": mean, "reels": rows}) + "\n")


if __name__ == "__main__":
    main()
