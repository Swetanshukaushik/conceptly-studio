"""Give a finished reel new visuals while keeping its approved script, recorded voice, word timings and captions.

  venv/bin/python scripts/revisualize_job.py <job id or prefix> <scenes.json> [--out path.mp4] [--stills 2,9,15] [--sheet]

scenes.json: {"look": ..., "layout": ..., "units_per_metre": ..., "keywords": [...], "scenes": {"<beat>": {camera, objects, overlays, look, floor, ...}}}
Every beat of the reel must have a scene; start and end times always come from the reel itself, so the visuals stay
in sync with the voice. Reads the job only (no model calls, no database writes).
"""
import argparse
import copy
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rerender_job  # noqa: E402

KEEP = ("start", "end", "beat")


def apply(spec, design):
    out = copy.deepcopy(spec)
    for k in ("look", "layout", "units_per_metre", "km_per_unit", "keywords"):
        if k in design:
            out[k] = design[k]
    if design.get("layout") and design["layout"] != spec.get("layout"):
        out.pop("header", None) if design["layout"] == "full" else None
    if design.get("narrator") is False:   # redesigned scenes use the whole frame; an on-screen narrator character would cover them
        out.pop("narrator", None)
    elif isinstance(design.get("narrator"), dict):   # scenes that bring the presenter into the set need his character
        out["narrator"] = design["narrator"]
    missing = [s.get("beat") for s in out["scenes"] if str(s.get("beat")) not in design["scenes"]]
    if missing:
        raise SystemExit(f"scenes.json has no scene for beat(s) {missing}")
    for i, s in enumerate(out["scenes"]):
        new = copy.deepcopy(design["scenes"][str(s.get("beat"))])
        out["scenes"][i] = {**new, **{k: s[k] for k in KEEP if k in s}}
    resolve_words(out)
    if design.get("autosync", True):
        autosync(out)
    return out


def _norm(w):
    return re.sub(r"[^a-z0-9]", "", str(w).lower())


def _word_time(words, scene, spec):
    """Scene-local time when `spec["word"]` is spoken (this beat first, then anywhere), or None."""
    want, n = _norm(spec["word"]), max(1, int(spec.get("occurrence", 1)))
    inside = [w for w in words if scene["start"] - 0.3 <= w["t0"] < scene["end"]]
    for pool in (inside, words):
        hits = [w for w in pool if _norm(w["w"]) == want or (len(want) >= 4 and _norm(w["w"]).startswith(want))]
        if hits:
            w = hits[min(n, len(hits)) - 1]
            return max(0.0, round((w["t1"] if spec.get("edge") == "end" else w["t0"]) - scene["start"] + spec.get("offset", -0.05), 3))
    return None


def resolve_words(spec):
    """Replace {"word": ...} time anchors in objects and overlays with the moment that word is spoken."""
    words = spec.get("captions", [])
    def walk(o, scene):
        if isinstance(o, list):
            for x in o: walk(x, scene)
        elif isinstance(o, dict):
            for k, v in list(o.items()):
                if isinstance(v, dict) and isinstance(v.get("word"), str) and k in ("at", "until", "from", "start"):
                    t = _word_time(words, scene, v)
                    o[k] = t if t is not None else 0.0
                else:
                    walk(v, scene)
    for sc in spec["scenes"]:
        walk(sc.get("objects", []), sc); walk(sc.get("overlays", []), sc)


STOP = {"this", "that", "with", "from", "they", "them", "their", "into", "your", "what", "when", "only", "each", "then", "also", "have", "make", "makes", "every", "some"}


def autosync(spec):
    """Snap each tag and card to the first moment, inside its beat, that one of its key words is spoken (titles and stickers keep their time).
    Keeps the card's on-screen length; never moves a card later than 75% of the beat."""
    words = spec.get("captions", [])
    for sc in spec["scenes"]:
        dur = sc["end"] - sc["start"]
        spoken = [(_norm(w["w"]), w["t0"] - sc["start"]) for w in words if sc["start"] - 0.3 <= w["t0"] < sc["end"]]
        for o in sc.get("overlays", []):
            if o.get("kind") not in ("tag", "callout") or not isinstance(o.get("at", 0), (int, float)) or not o.get("text"):
                continue
            keys = [k for k in (_norm(x) for x in o["text"].split()) if len(k) >= 4 and k not in STOP]
            times = [t for w, t in spoken if any(w == k or (len(k) >= 5 and (w.startswith(k[:5]) or k.startswith(w[:5]) and len(w) >= 5)) for k in keys)]
            if not times:
                continue
            t = max(0.0, min(times) - 0.1)
            if t > 0.75 * dur:
                continue
            length = (o["until"] - o.get("at", 0)) if isinstance(o.get("until"), (int, float)) else None
            o["at"] = round(t, 3)
            if length is not None:
                o["until"] = round(min(dur, max(t + 1.5, t + length)), 3)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("job"); ap.add_argument("scenes")
    ap.add_argument("--out"); ap.add_argument("--stills"); ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args(argv)
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    job = rerender_job.load(a.job)
    spec, folder = rerender_job.build(job)
    spec = apply(spec, json.load(open(a.scenes, encoding="utf-8")))
    out = a.out or os.path.join(folder, "revisual.mp4")
    problems = Studio3DEngine.lint(spec, assets_dir=os.path.join(folder, "assets"))
    print(json.dumps({"lint": problems}, indent=1))
    if a.stills:
        files = Studio3DEngine.render_stills(spec, [float(x) for x in a.stills.split(",")], os.path.splitext(out)[0] + "_stills", assets_dir=os.path.join(folder, "assets"))
        print(json.dumps({"stills": files})); return 0
    info = Studio3DEngine.render_reel(spec, out, audio_path=os.path.join(folder, "audio_mixed.wav"), assets_dir=os.path.join(folder, "assets"))
    print(json.dumps({"out": out, "frames": info.get("frames"), "seconds": info.get("seconds"), "warnings": info.get("warnings", [])}))
    if a.sheet:
        print("sheet", rerender_job.contact_sheet(spec, out, os.path.splitext(out)[0] + "_sheet.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
