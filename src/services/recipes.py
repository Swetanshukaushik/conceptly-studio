"""Recipe-first scene design: the model picks a recipe and fills a few parameters per beat; this module expands that into a full, valid 3D scene.

Why: the scene-design call is most of a Free reel's cost and nearly all of it is output tokens (8k to 14k tokens of scene JSON). A compact spec is about a tenth of that,
and because the scenes are built by tested code they pass the renderer lint far more often. Beats no recipe fits are marked `freeform` and still go to the full designer.

Every recipe returns {intent, staging, params, camera, objects, overlays, floor}. Parameters are read defensively (wrong types fall back to defaults), so a sloppy
model answer still yields a valid scene.
"""
import json
import math
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

CARD_ANCHORS = ("top", "upper", "center", "lower")


class CompactScene(BaseModel):
    beat: int
    recipe: str
    intent: str = ""
    params: Dict[str, Any] = Field(default_factory=dict)
    overlays: List[Dict[str, Any]] = Field(default_factory=list)   # [{"kind": "title|formula|callout|stat|pop|tag", ...fields}]


class CompactPlan(BaseModel):
    look: str = "obsidian_lab"
    layout: str = "explainer_window"
    header: Optional[List[str]] = None
    scenes: List[CompactScene]


# ------------------------------------------------------------------ small readers
def _f(p: Dict[str, Any], k: str, d: float) -> float:
    try:
        return float(p.get(k, d))
    except (TypeError, ValueError):
        return d


def _s(p: Dict[str, Any], k: str, d: str = "") -> str:
    v = p.get(k, d)
    return str(v) if v is not None else d


def _list(p: Dict[str, Any], k: str, d: List[Any]) -> List[Any]:
    v = p.get(k, d)
    return v if isinstance(v, list) and v else d


def _glow(c: str) -> Dict[str, Any]:
    return {"preset": "glow", "color": c, "emissive": c}


def _cam(p0, p1, tgt, fov=40) -> Dict[str, Any]:
    return {"position": [f"mix({a},{b},smooth(0,1,p))" for a, b in zip(p0, p1)], "target": list(tgt), "fov": fov}


def _dust(n=70) -> Dict[str, Any]:
    return {"id": "dust", "type": "particles", "count": n, "x": "-6+12*hash(i*1.7)", "y": "mod(0.3+6*hash(i*3.1)-t*0.25*(0.4+hash(i)),6)", "z": "-4+5*hash(i*5.3)", "radius": 0.02, "color": "primary"}


def _scene(intent, staging, camera, objects, overlays, floor=False, extra=None) -> Dict[str, Any]:
    d = {"intent": intent or "Show the idea of this beat", "staging": staging, "params": {}, "camera": camera, "objects": objects, "overlays": overlays, "floor": floor}
    d.update(extra or {})
    return d


# ------------------------------------------------------------------ recipes
def field_charges(p: Dict[str, Any]) -> Dict[str, Any]:
    """Point charges with outward or inward field arrows. params: charges [{x, sign}] (sign +1 or -1), x in -3..3."""
    ch = _list(p, "charges", [{"x": 0, "sign": 1}])[:3]; objs = []; names = []
    for k, c in enumerate(ch):
        x = max(-3.5, min(3.5, float(c.get("x", 0) if isinstance(c, dict) else 0))); sg = 1 if (c.get("sign", 1) if isinstance(c, dict) else 1) >= 0 else -1
        col = "#ff5a4a" if sg > 0 else "#4aa8ff"; cy = 1.6; dx, dy = f"(x-({x}))", f"(y-({cy}))"; r2 = f"({dx}^2+{dy}^2+0.6)"
        objs += [{"id": f"c{k}", "type": "sphere", "radius": 0.4, "material": _glow(col), "position": [x, cy, 0], "appear": {"at": 0.2 * k, "duration": 0.4, "style": "pop"}},
                 {"id": f"cg{k}", "type": "glow", "color": col, "size": 2.4, "intensity": 0.9, "position": [x, cy, 0]},
                 {"id": f"cs{k}", "type": "label", "text": "+" if sg > 0 else "-", "size": 0.5, "color": "#ffffff", "position": [x, cy, 0.5]},
                 {"id": f"f{k}", "type": "vectorfield", "grid": [7, 7, 1], "bounds": [[x - 2.4, x + 2.4], [cy - 2.2, cy + 2.2], [0, 0]], "vx": f"{sg}*{dx}/{r2}*1.4", "vy": f"{sg}*{dy}/{r2}*1.4", "vz": 0,
                  "scale": 0.8, "color": "accent", "appear": {"at": 0.8, "duration": 0.6}}]
        for j in range(8):
            a = 6.2832 * j / 8
            objs.append({"id": f"r{k}{j}", "type": "curve", "x": f"{x}+u*{round(math.cos(a), 3)}", "y": f"{cy}+u*{round(math.sin(a), 3)}", "z": 0, "range": [0.6, 2.2], "samples": 24, "color": col, "width": 2, "draw": "clamp((t-0.8)/1.6,0,1)"})
        names.append(f"c{k}")
    objs.append(_dust())
    return _scene(_s(p, "intent"), "Charges with field arrows and lines drawing outward or inward; slow camera pull-back.", _cam([0, 1.9, 9], [0, 2.1, 12], [0, 1.6, 0]), objs, [])


def sim_motion(p: Dict[str, Any]) -> Dict[str, Any]:
    """The motion simulator with one of the worked recipes (config/sim_recipes.json). params: recipe (name), vectors (list of v/a/F)."""
    from src.services.config_loader import load_json
    recipes = load_json("sim_recipes.json"); name = _s(p, "recipe", "projectile")
    r = recipes.get(name) or recipes[next(iter(recipes))]
    sim = json.loads(json.dumps(r["sim"]))
    vec = [v for v in _list(p, "vectors", []) if v in ("v", "a", "F")]
    if vec:
        for b in sim.get("bodies", []):
            b["vectors"] = vec
    objs = [{"id": "glow", "type": "glow", "color": "#4aa8ff", "size": 9, "intensity": 0.3, "position": [0, 1, -1]}, _dust(50)]
    return _scene(_s(p, "intent"), f"Physics simulation: {name}.", {"position": [0, 2, 12], "target": [0, 1, 0], "fov": 40}, objs, [], extra={"sim": sim})


def cartesian(p: Dict[str, Any]) -> Dict[str, Any]:
    """A graph that draws itself. params: y1, y2 (expressions of X), xmin, xmax, ymin, ymax (integers, at most 13 ticks), cursor (0/1), point {x, y, label}."""
    xmin, xmax = int(_f(p, "xmin", -3)), int(_f(p, "xmax", 3)); ymin, ymax = int(_f(p, "ymin", -1)), int(_f(p, "ymax", 5))
    xmax = min(xmax, xmin + 12); ymax = min(ymax, ymin + 12)
    params = {"w": 3.4, "h": 3.4, "xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax, "nx": xmax - xmin + 1, "ny": ymax - ymin + 1, "y1": _s(p, "y1", "X^2"), "t0": 0.4, "dur": 3.5, "cursor": int(_f(p, "cursor", 0)),
              "xname": "x", "yname": "y"}
    if p.get("y2"):
        params.update({"y2": _s(p, "y2"), "s2": 1})
    pt = p.get("point")
    if isinstance(pt, dict):
        params.update({"ps": 1, "px": _f(pt, "x", 0), "py": _f(pt, "y", 0), "pt": 3.0, "plabel": _s(pt, "label", "P")})
    return _scene(_s(p, "intent"), "A graph draws itself with a moving point.", _cam([0, 0.6, 10.5], [0, 0.6, 9], [0, 0.6, 0]),
                  [{"id": "g", "type": "prop", "prefab": "cartesian", "position": [0, 0, 0], "params": params}, {"id": "dust", "type": "particles", "count": 40, "x": "-5+10*hash(i*1.7)", "y": "-3+6*hash(i*3.1)", "z": "-2", "radius": 0.025, "color": "primary"}], [])


def value_table(p: Dict[str, Any]) -> Dict[str, Any]:
    """A table of values filling in with the graph under it. params: xs (up to 5 numbers), ys (same length), y1 (graph expression), xmin/xmax/ymin/ymax."""
    xs = [str(x) for x in _list(p, "xs", [-2, -1, 0, 1, 2])[:5]]; ys = [str(y) for y in _list(p, "ys", [4, 1, 0, 1, 4])[:5]]; n = min(len(xs), len(ys))
    tp = {"n": n, "t0": 0.4, "step": 0.5, "xh": "x", "yh": _s(p, "yh", "y")}
    for i in range(n):
        tp[f"x{i + 1}"], tp[f"y{i + 1}"] = xs[i], ys[i]
    g = cartesian({**p, "cursor": 1})["objects"][0]; g["params"]["t0"] = 3.0; g["params"]["dur"] = 3.0; g["position"] = [0, -0.5, 0]
    return _scene(_s(p, "intent"), "A table fills in, then the graph draws.", _cam([0, 0.9, 11.3], [0, 0.9, 9.8], [0, 0.9, 0]),
                  [{"id": "tbl", "type": "prop", "prefab": "value_table", "position": [0, 3.4, 0], "params": tp}, g], [])


def mapping(p: Dict[str, Any]) -> Dict[str, Any]:
    """Inputs on the left, outputs on the right, one arrow per input. params: n_in (1-4), n_out (1-4), links [output index for each input]."""
    ni, no = max(1, min(4, int(_f(p, "n_in", 3)))), max(1, min(4, int(_f(p, "n_out", 2)))); links = [int(x) % no for x in _list(p, "links", [0] * ni)[:ni]]
    links += [0] * (ni - len(links)); yi = [(ni - 1) / 2 * 1.6 - 1.6 * k for k in range(ni)]; yo = [(no - 1) / 2 * 1.6 - 1.6 * k for k in range(no)]; objs = []
    for k, y in enumerate(yi):
        objs.append({"id": f"i{k}", "type": "sphere", "radius": 0.22, "material": _glow("#4aa8ff"), "position": [-2.6, y, 0], "appear": {"at": 0.2 + 0.2 * k, "duration": 0.3, "style": "pop"}})
    for k, y in enumerate(yo):
        objs.append({"id": f"o{k}", "type": "sphere", "radius": 0.22, "material": _glow("#ffb04a"), "position": [2.6, y, 0], "appear": {"at": 0.2 + 0.2 * k, "duration": 0.3, "style": "pop"}})
    for k, l in enumerate(links):
        objs.append({"id": f"a{k}", "type": "arrow", "from": [-2.35, yi[k], 0], "to": [2.35, yo[l], 0], "color": "accent", "thickness": 0.05, "appear": {"at": 1.0 + 0.4 * k, "duration": 0.4}})
    objs.append({"id": "dust", "type": "particles", "count": 40, "x": "-5+10*hash(i*1.7)", "y": "-3+6*hash(i*3.1)", "z": "-2", "radius": 0.025, "color": "primary"})
    return _scene(_s(p, "intent"), "Arrows link each input to its output.", _cam([0, 0.2, 11], [0, 0.2, 9.5], [0, 0.2, 0]), objs, [])


def matrix(p: Dict[str, Any]) -> Dict[str, Any]:
    """A grid of numbers in brackets. params: rows [[...]] (up to 4x5), highlight_row, highlight_col."""
    rows = [[str(v) for v in r[:5]] for r in _list(p, "rows", [[1, 2], [3, 4]])[:4] if isinstance(r, list)] or [["1"]]
    n, m = len(rows), max(len(r) for r in rows); gap, objs = 1.2, []
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            objs.append({"id": f"m{i}{j}", "type": "label", "text": v, "size": 0.7, "color": "ink", "position": [-(m - 1) * gap / 2 + j * gap, (n - 1) * 0.95 / 2 - i * 0.95 + 0.4, 0], "appear": {"at": 0.2 + 0.1 * (i * m + j), "duration": 0.3}})
    for side, dx in (("l", -m * gap / 2 - 0.1), ("r", m * gap / 2 + 0.1)):
        objs.append({"id": f"b{side}", "type": "box", "size": [0.07, n * 0.95 + 0.3, 0.07], "material": _glow("#4aa8ff"), "position": [dx, 0.4, 0]})
    hr = p.get("highlight_row")
    if hr is not None and 0 <= int(_f(p, "highlight_row", 0)) < n:
        objs.append({"id": "hl", "type": "box", "size": [m * gap, 0.7, 0.05], "material": {**_glow("#ffb04a"), "opacity": 0.35}, "position": [0, (n - 1) * 0.95 / 2 - int(_f(p, "highlight_row", 0)) * 0.95 + 0.4, -0.1], "appear": {"at": 1.5, "duration": 0.4}})
    objs.append({"id": "dust", "type": "particles", "count": 40, "x": "-5+10*hash(i*1.7)", "y": "-3+6*hash(i*3.1)", "z": "-2", "radius": 0.025, "color": "primary"})
    return _scene(_s(p, "intent"), "A matrix appears element by element.", _cam([0, 0.6, 10.5], [0, 0.6, 9], [0, 0.6, 0]), objs, [])


def particle_lab(p: Dict[str, Any]) -> Dict[str, Any]:
    """The gas-phase lab. params: recipe (a name from config/chem_recipes.json) or vol/spd/dA/dB expressions."""
    from src.services.config_loader import load_json
    recipes = load_json("chem_recipes.json"); r = recipes.get(_s(p, "recipe", ""))
    params = dict(r["params"]) if r else {"a": 1, "b": 1, "c": 1, "d": 0, "nA": 22, "nB": 22, "nC": 8, "nD": 0, "cA": "#2f7de1", "cB": "#e8453c", "cC": "#7a3fc9", "lA": "A", "lB": "B", "lC": "AB", "legend": 1}
    for k in ("vol", "spd", "dA", "dB", "Kt"):
        if isinstance(p.get(k), (str, int, float)):
            params[k] = p[k]
    return _scene(_s(p, "intent"), "A glass chamber of coloured particles; the plunger and temperature change as narrated.", _cam([0.4, 2.0, 11], [0.6, 2.1, 9.6], [0.2, 1.6, 0]),
                  [{"id": "lab", "type": "prop", "prefab": "particle_lab", "position": [-0.4, 0, 0], "params": params}, _dust(50)], [])


def molecule(p: Dict[str, Any]) -> Dict[str, Any]:
    """One molecule. params: name (h2o, nh3, ch4, co2), tags [atom names]."""
    pref = {"h2o": "molecule_h2o", "nh3": "molecule_nh3", "ch4": "molecule_ch4", "co2": "molecule_co2"}.get(_s(p, "name", "h2o").lower(), "molecule_h2o")
    return _scene(_s(p, "intent"), "The molecule turns slowly.", _cam([0, 1.2, 6], [0, 1.2, 5], [0, 0, 0]),
                  [{"id": "mol", "type": "prop", "prefab": pref, "position": [0, 0, 0], "params": {"size": 1.4, "spin": 25}}, {"id": "gl", "type": "glow", "color": "#9ec8ff", "size": 5, "intensity": 0.3, "position": [0, 0, -1]}, _dust(40)],
                  [{"kind": "tag", "target": "mol", "text": t, "style": "pin", "side": "up", "at": 1.0 + 0.6 * i} for i, t in enumerate([str(x) for x in _list(p, "tags", [])[:3]])])


RECIPES: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {
    "field_charges": field_charges, "sim": sim_motion, "graph": cartesian, "table_graph": value_table, "mapping": mapping, "matrix": matrix, "lab": particle_lab, "molecule": molecule}

DOCS = {
    "field_charges": "Point charges with field arrows and lines. params: charges [{x: -3..3, sign: 1 or -1}] (up to 3).",
    "sim": "Physics motion simulator (real Newton laws). params: recipe (one of the sim recipe names listed below), vectors (list of v, a, F).",
    "graph": "A graph that draws itself with an optional moving point. params: y1, y2 (expressions of X), xmin, xmax, ymin, ymax (integers, at most 13 ticks), cursor (0 or 1), point {x, y, label}.",
    "table_graph": "A value table filling in, then the graph. params: xs (up to 5 numbers), ys (same length, computed from the function), y1 (expression of X), xmin, xmax, ymin, ymax.",
    "mapping": "Inputs on the left, outputs on the right, one arrow per input. params: n_in (1-4), n_out (1-4), links (output index for each input).",
    "matrix": "A grid of numbers. params: rows (list of lists, up to 4x5), highlight_row (index).",
    "lab": "Gas particle chamber. params: recipe (a chemistry recipe name listed below) or vol/spd/dA/dB expressions of t.",
    "molecule": "A molecule turning slowly. params: name (h2o, nh3, ch4, co2), tags (up to 3 atom names).",
}


def compile_scene(spec: CompactScene) -> Optional[Dict[str, Any]]:
    """The full scene for one compact spec, or None when the recipe is `freeform` or unknown (the full designer handles that beat)."""
    fn = RECIPES.get(spec.recipe)
    if fn is None:
        return None
    try:
        scene = fn({**spec.params, "intent": spec.intent})
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("recipes.compile_scene", _e)
        return None
    overlays = []
    for ov in spec.overlays:
        if len(overlays) >= 3:
            break
        kind = ov.get("kind")
        if kind in ("title", "formula", "callout", "stat", "pop", "tag", "derivation", "sticker"):
            o = {k: v for k, v in ov.items() if k in ("kind", "text", "latex", "caption", "value", "label", "word", "anchor", "at", "until", "target", "style", "side", "lines", "step", "occurrence")}
            if o.get("anchor") not in (None, *CARD_ANCHORS):
                o.pop("anchor")
            if kind == "tag" and not o.get("target"):
                continue
            overlays.append(o)
    scene["overlays"] = overlays
    scene["beat"] = spec.beat
    return scene
