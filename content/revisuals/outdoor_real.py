"""Move the surface-level outdoor scenes of redesigned reels into a real photographed place (look `field_real`).

Only scenes with the synthetic outdoor look and a flat ground slab change; underground cutaways, tabletops, labs and space
stay as they are. Animals get fur and plants get wind sway. Writes content/revisuals/designs_real/<job>.json and leaves the
current designs untouched as the rollback.
    venv/bin/python content/revisuals/outdoor_real.py 1302c154 2a08b424 43b64abe
"""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Scenes whose authored camera sat at grass level: in a photographed place that smears the near ground, so stand up.
CAMERA = {("2a08b424", "1"): {"position": [0, 1.25, 8.6], "target": [0.1, 0.35, 0]},
          ("2a08b424", "2"): {"position": [0.2, 1.2, 8.3], "target": [0.1, 0.35, 0]}}
PLANTS = ("potted_plant", "fern", "plant", "shrub", "tree", "grass")


def surface_scene(sc, look):
    if (sc.get("look") or look) != "outdoor_daylight":
        return False
    ids = {o.get("id"): o for o in sc.get("objects", [])}
    g = ids.get("ground")
    return bool(g and g.get("type") == "box" and (g.get("size") or [0])[0] >= 20 and "soilbed" not in ids
                and (g.get("material") or {}).get("texture", "grass") == "grass")   # a grass slab, not a tabletop


def upgrade(design, job=""):
    out, changed = copy.deepcopy(design), []
    for beat, sc in out["scenes"].items():
        if not surface_scene(sc, design.get("look")):
            continue
        sc["look"] = "field_real"
        if (job, beat) in CAMERA:
            sc["camera"] = {**sc["camera"], **CAMERA[(job, beat)]}
        sc["objects"] = [o for o in sc["objects"] if o.get("id") != "ground"]
        for o in sc["objects"]:
            a = str(o.get("asset", ""))
            if a.startswith("animal_") and "fur" not in o:
                o["fur"] = True
            if o.get("type") == "model" and any(p in a for p in PLANTS) and "sway" not in o:
                o["sway"] = {"amount": 0.025, "speed": 1.5}
        changed.append(beat)
    return out, changed


if __name__ == "__main__":
    for job in sys.argv[1:]:
        d = json.load(open(os.path.join(HERE, "designs", f"{job}.json")))
        new, changed = upgrade(d, job)
        json.dump(new, open(os.path.join(HERE, "designs_real", f"{job}.json"), "w"), indent=1)
        print(job, "beats moved outdoors:", changed)
