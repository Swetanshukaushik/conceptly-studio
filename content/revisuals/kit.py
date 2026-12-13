"""Small helpers for writing reel scene designs (content/revisuals/designs/<job>.json).

Portrait framing rule used throughout: at fov 34 the visible height is about 0.61 x distance and the visible width about
0.34 x distance, so `dist_for(width, height)` gives the camera distance that shows a subject whole with a margin.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGNS = os.path.join(HERE, "designs")
FOV = 34


def dist_for(width, height, margin=1.25):
    vis_h = 2 * math.tan(math.radians(FOV / 2)); vis_w = vis_h * 9 / 16
    return round(max(height / vis_h, width / vis_w) * margin, 2)


def push(p0, p1, target, fov=FOV):
    return {"position": [f"mix({a},{b},smooth(0,1,p))" for a, b in zip(p0, p1)], "target": target, "fov": fov}


def orbit(r, h, ty, speed=0.1, phase=0.3, fov=FOV):
    return {"position": [f"{r}*sin({phase}+{speed}*t)", h, f"{r}*cos({phase}+{speed}*t)"], "target": [0, ty, 0], "fov": fov}


def model(id, asset, pos=(0, 0, 0), rot=0, **k):
    return {"id": id, "type": "model", "asset": asset, "position": list(pos), "rotation": [0, rot, 0], **k}


def planet(id, body, pos=(0, 0, 0), **k):
    return {"id": id, "type": "planet", "body": body, "position": list(pos), **k}


def molecule(id, mol, pos=(0, 1.2, 0), size=2, spin=25, **k):
    return {"id": id, "type": "molecule", "molecule": mol, "size": size, "position": list(pos), "rotation": [0, f"t*{spin}", 0], **k}


def glow(id, pos, color="#fff3cf", size=1.5, **k):
    return {"id": id, "type": "glow", "color": color, "size": size, "position": list(pos), **k}


SURFACE_FOR = {"#5b7c3c": ("grass", "#c9e0a8"), "#1c2a1a": ("grass", "#5d6e52"), "#24331f": ("grass", "#6f8263"), "#7a6a58": ("wood", None), "#1a1f27": ("concrete", "#8b93a0")}


def ground(color="#5b7c3c", preset="organic", size=80, texture=None, tile=2.2):
    """A large ground. Known colours map to real CC0 surfaces (grass, wood, concrete); pass texture=None and an unknown colour for plain."""
    tex, tint = (texture, None) if texture else SURFACE_FOR.get(color, (None, None))
    mat = {"texture": tex, "tile": tile, **({"color": tint} if tint else {})} if tex else {"preset": preset, "color": color, "roughness": 0.95}
    return {"id": "ground", "type": "box", "size": [size, 0.1, size], "bevel": 0, "material": mat, "position": [0, -0.05, 0]}


def title(text, at=0.2, until=None, anchor="top"):
    return {"kind": "title", "text": text, "anchor": anchor, "at": at, **({"until": until} if until else {})}


def callout(text, at=0.4, until=None, anchor="upper"):
    return {"kind": "callout", "text": text, "anchor": anchor, "at": at, **({"until": until} if until else {})}


def tag(target, text, at=0.5, until=None, side="up"):
    return {"kind": "tag", "target": target, "text": text, "style": "pin", "side": side, "at": at, **({"until": until} if until else {})}


def sticker(text, at, until=None):
    return {"kind": "sticker", "text": text, "anchor": "upper", "at": at, **({"until": until} if until else {})}


def scene(camera, objects, overlays=(), **k):
    return {"floor": False, "camera": camera, "objects": list(objects), "overlays": list(overlays), **k}


def save(job, title_, scenes, look, layout="full", **k):
    os.makedirs(DESIGNS, exist_ok=True)
    path = os.path.join(DESIGNS, f"{job}.json")
    json.dump({"title": title_, "look": look, "layout": layout, "narrator": k.pop("narrator", False), "scenes": {str(i + 1): s for i, s in enumerate(scenes)}, **k}, open(path, "w"), indent=1)
    return path


def seedling(i, x, z, h, bend="0", base_y=0.08, grow="1", leaf_color="#67b34f", stem_color="#8fcf63"):
    """A stem that curves sideways by `bend` (an expression, + = towards +x) with two leaves at its tip; `grow` (0..1 expression) scales its height.
    The sideways offset grows with the square of height, so the tip leans most, as in phototropism."""
    hh = f"({h})*({grow})"
    pts = [[f"{x}+({bend})*{hh}*{(k / 8) ** 2:.4f}", f"{base_y}+{hh}*{k / 8:.4f}", z] for k in range(9)]
    tipx, tipy = f"{x}+({bend})*{hh}", f"{base_y}+{hh}+0.02"
    leaf = lambda s: {"id": f"leaf{i}{'ab'[s > 0]}", "type": "sphere", "radius": f"0.075*({grow})", "scale": [1.25, 0.18, 0.6], "material": {"preset": "organic", "color": leaf_color},
                      "position": [f"{tipx}+{0.07 * s}*({grow})", tipy, z], "rotation": [0, 0, f"{-18 * s}-35*({bend})"]}
    return [{"id": f"stem{i}", "type": "rope", "points": pts, "radius": 0.03, "material": {"preset": "organic", "color": stem_color}}, leaf(1), leaf(-1)]


def root(i, x, z, depth, grow="1", spread=0.0, base_y=0.0, color="#e3d3b4", radius=0.012):
    """A thin, slightly wavy root growing downward from base_y; `spread` sends it sideways as it deepens."""
    import math
    seed = sum(ord(c) for c in str(i)) % 17   # a number for the wobble, whatever the id is
    dd = f"({depth})*({grow})"
    pts = [[f"{x}+({spread}*{(k / 10) ** 1.3:.4f}+{0.025 * math.sin(1.7 * k + seed):.4f})*({grow})", f"{base_y}-{dd}*{k / 10:.4f}", round(z + 0.02 * math.sin(k + 2 * seed), 3)] for k in range(11)]
    return {"id": f"root{i}", "type": "rope", "points": pts, "radius": radius, "material": {"preset": "matte", "color": color}}


def root_system(prefix, x, z, base_y, grow="1", depth=1.0):
    """A main tap-like root and side roots at different angles and depths, as a real seedling has."""
    spec = [(0.0, 1.0, 0.016), (-0.32, 0.7, 0.011), (0.3, 0.75, 0.011), (-0.15, 0.85, 0.01), (0.18, 0.6, 0.01), (-0.45, 0.5, 0.009)]
    return [{**root(f"{prefix}{k}", x, z, f"{depth * d}", grow, sp, base_y, radius=r), "id": f"root{prefix}{k}"} for k, (sp, d, r) in enumerate(spec)]
