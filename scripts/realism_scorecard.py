"""Realism scorecard: eight fixed real-world test scenes rendered as stills and scored by the vision reviewer for how much they
look like photographs of real things. Run it after each engine realism upgrade and compare with the last run, so every
upgrade is shown to help without re-rendering any reel.

    venv/bin/python scripts/realism_scorecard.py --label baseline
    venv/bin/python scripts/realism_scorecard.py --label materials --against baseline
    venv/bin/python scripts/realism_scorecard.py --label x --no-judge          # render only

Output: output/realism/<label>/ (one still per scene, sheet.jpg, scores.json) and, with --against, compare.jpg.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engines.render.tier_free.studio3d_engine import Studio3DEngine  # noqa: E402
from src.services import framing, teach  # noqa: E402

OUT = "output/realism"
M = lambda asset, x=0.0, z=0.0, y=0.0, **kw: {"type": "model", "id": kw.pop("id", asset), "asset": asset, "position": [x, y, z], **kw}

# name: (look, units per metre, objects, camera extras, what a photo of it would show)
SCENES = {
    "lab_bench": ("lab_photoreal", 1, [
        M("table"), M("bunsen_burner", -0.3, 0, 0.76), M("chemistry_set", 0.32, 0.05, 0.76),
        {"type": "teach", "move": "vessel", "id": "beakers", "position": [0.0, 0.76, 0.1], "scale": 0.2,
         "items": [{"shape": "beaker", "liquid": "#2f7fd8"}, {"shape": "flask", "liquid": "#d6332b", "level": 0.4}]}],
        {"elevation": 22}, "glassware and a burner on a laboratory bench"),
    "kitchen": ("warm_archive", 1, [
        M("kitchen_counter"), M("cooking_pot", -0.25, 0, 0.9), M("bread_loaf", 0.15, 0.05, 0.9), M("tomato", 0.35, 0.1, 0.9), M("mug", 0.0, 0.15, 0.9)],
        {"elevation": 18}, "a kitchen counter with a pot, bread, a tomato and a mug"),
    "garden": ("field_real", 1, [
        M("potted_plant_01"), M("watering_can_metal_01", 0.45, 0.1), M("rock_07", -0.45, 0.15), M("small_plant", 0.2, 0.4)],
        {"elevation": 16}, "a potted plant, a watering can and a rock on a lawn"),
    "pond": ("garden_real", 1, [
        {"type": "water", "id": "pond", "position": [0, 0.02, 0], "size": [1.4, 1.0]},
        {"type": "teach", "move": "creature", "id": "frog", "kind": "frog", "position": [0.15, 0.05, 0.62], "scale": 0.6},
        M("boulder_01", -0.6, 0.6, size=0.3), M("fern_02", 0.75, 0.5)],
        {"elevation": 20}, "a frog at the edge of a garden pond with a stone and a fern"),
    "classroom": ("hall_real", 1, [
        M("standing_chalkboard_01", 0, -0.6), M("desk", 0, 0.5), M("chair", 0, 1.0), M("books", -0.15, 0.45, 0.76)],
        {"elevation": 12}, "a classroom with a chalkboard, a desk, a chair and books"),
    "night_sky": ("deep_space", 1, [
        {"type": "teach", "move": "constellation", "id": "sky", "name": "big_dipper", "pole_star": True, "position": [0, 1.5, 0]}],
        {"elevation": 8}, "the Big Dipper and the Pole Star in a real night sky"),
    "animals": ("field_real", 1, [M("animal_cow", 0, 0), M("animal_sheep", 1.4, 0.6)], {"elevation": 10}, "a cow and a sheep standing in a field"),
    "materials": ("daylight_studio", 1, [
        {"type": "box", "id": "wood_block", "size": [0.3, 0.2, 0.2], "position": [-0.45, 0.1, 0], "material": {"texture": "wood"}},
        {"type": "sphere", "id": "steel_ball", "radius": 0.12, "position": [-0.1, 0.12, 0.05], "material": "metal"},
        {"type": "cylinder", "id": "plastic_cup", "radius": 0.09, "height": 0.22, "position": [0.2, 0.11, 0], "material": {"preset": "plastic", "color": "#d6332b"}},
        {"type": "torus", "id": "ceramic_ring", "radius": 0.09, "tube": 0.035, "position": [0.48, 0.035, 0.05], "rotation": [90, 0, 0], "material": "ceramic"},
        {"type": "box", "id": "paper_box", "size": [0.25, 0.12, 0.18], "position": [0.05, 0.06, 0.35], "material": {"color": "#d9c9a3", "roughness": 0.9}}],
        {"elevation": 24}, "a wooden block, a steel ball, a plastic cup, a ceramic ring and a cardboard box on a table top"),
}


def build_spec(name: str) -> dict:
    look, upm, objs, cam, _ = SCENES[name]
    d = {"objects": json.loads(json.dumps(objs)), "camera": {"fit": [o["id"] for o in objs], **cam}}
    teach.expand(d)
    framing.normalize(d)
    return {"version": 1, "look": look, "layout": "full", "fps": 30, "duration": 4, "units_per_metre": upm, "captions": [],
            "scenes": [{"beat": 1, "start": 0, "end": 4, "camera": d["camera"], "objects": d["objects"], "overlays": []}]}


def render(label: str, names: list) -> dict:
    out = os.path.join(OUT, label); os.makedirs(out, exist_ok=True); paths = {}
    for name in names:   # one at a time: two renderers at once crash this machine
        files = Studio3DEngine.render_stills(build_spec(name), [2.0], os.path.join(out, name))
        dst = os.path.join(out, f"{name}.png"); os.replace(files[0], dst); paths[name] = dst
        print(f"  rendered {name}")
    return paths


def sheet(paths: dict, dst: str, width: int = 360) -> str:
    from PIL import Image, ImageDraw
    ims = [(n, Image.open(p).convert("RGB")) for n, p in paths.items()]
    h = int(width * ims[0][1].height / ims[0][1].width); cols = 4; rows = (len(ims) + cols - 1) // cols
    sh = Image.new("RGB", (cols * width, rows * (h + 24)), "white"); d = ImageDraw.Draw(sh)
    for i, (n, im) in enumerate(ims):
        x, y = (i % cols) * width, (i // cols) * (h + 24); d.text((x + 6, y + 5), n, fill="black"); sh.paste(im.resize((width, h)), (x, y + 24))
    sh.save(dst, quality=85)
    return dst


def judge(paths: dict) -> dict:
    from src.services.frame_qa import judge_frames
    names = list(paths)
    items = [{"beat": i + 1, "path": paths[n], "narration": f"Realism test scene: {SCENES[n][4]}.", "intent": SCENES[n][4]} for i, n in enumerate(names)]
    res = judge_frames(items, "", prompt_key="realism_prompt")
    return {n: res.get(i + 1, {"score": None, "issues": ["not scored"]}) for i, n in enumerate(names)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True); ap.add_argument("--against"); ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--scenes", help="comma-separated subset")
    a = ap.parse_args()
    names = a.scenes.split(",") if a.scenes else list(SCENES)
    out = os.path.join(OUT, a.label)
    paths = render(a.label, names)
    sheet(paths, os.path.join(out, "sheet.jpg"))
    scores = {} if a.no_judge else judge(paths)
    if scores:
        json.dump(scores, open(os.path.join(out, "scores.json"), "w"), indent=1)
        vals = [s["score"] for s in scores.values() if isinstance(s.get("score"), (int, float))]
        print(f"\nRealism ({a.label}): mean {sum(vals) / max(1, len(vals)):.2f}")
        old = json.load(open(os.path.join(OUT, a.against, "scores.json"))) if a.against and os.path.exists(os.path.join(OUT, a.against, "scores.json")) else {}
        for n, s in scores.items():
            was = old.get(n, {}).get("score")
            print(f"  {n:<11} {s['score']}" + (f"  (was {was})" if was is not None else "") + "  " + " | ".join(s["issues"][:2])[:160])
    if a.against:
        prev = {n: os.path.join(OUT, a.against, f"{n}.png") for n in names if os.path.exists(os.path.join(OUT, a.against, f"{n}.png"))}
        from PIL import Image
        top, bot = Image.open(sheet(prev, os.path.join(out, "_prev.jpg"))), Image.open(os.path.join(out, "sheet.jpg"))
        c = Image.new("RGB", (max(top.width, bot.width), top.height + bot.height + 10), "black"); c.paste(top, (0, 0)); c.paste(bot, (0, top.height + 10))
        c.save(os.path.join(out, "compare.jpg"), quality=85); print(f"compare: {os.path.join(out, 'compare.jpg')} (top: {a.against}, bottom: {a.label})")


if __name__ == "__main__":
    main()
