"""Lab and plant teaching pieces for things the designer used to build from plain cylinders and blobs (the reviewer's
"glasses look empty and white", "the leaf is a green blob", "the thermometer is a stick"): real see-through glassware with
what happens inside it (dissolving, settling, sinking, floating, stirring, heating), a thermometer whose column rises to a
reading, and a plant with its parts (roots, stem, leaves, flower) that can grow from a seed and bend toward light."""
from __future__ import annotations

import math
from typing import Any, Dict, List

from src.services.teach_kit import GLASS, Obj, _f, _label, _mat, _p, _r

# Inner wall of each vessel, bottom to top, as [radius, y] (y from the vessel's base): the glass is drawn on this profile
# and the liquid fills it up to its level.
SHAPES: Dict[str, List[List[float]]] = {
    "glass": [[0.0, 0.03], [0.22, 0.03], [0.235, 0.2], [0.26, 0.72]],
    "beaker": [[0.0, 0.02], [0.25, 0.02], [0.25, 0.66]],
    "jar": [[0.0, 0.03], [0.27, 0.03], [0.29, 0.1], [0.29, 0.56], [0.24, 0.62], [0.22, 0.66]],
    "test_tube": [[0.0, 0.0], [0.05, 0.012], [0.085, 0.06], [0.095, 0.12], [0.095, 0.9]],
    "flask": [[0.0, 0.02], [0.3, 0.02], [0.31, 0.06], [0.2, 0.32], [0.085, 0.5], [0.08, 0.72]],
    "bowl": [[0.0, 0.03], [0.18, 0.04], [0.3, 0.1], [0.38, 0.22], [0.4, 0.26]],
    "cup": [[0.0, 0.04], [0.2, 0.04], [0.22, 0.2], [0.25, 0.5]],
}
SOLIDS = {"sugar": "#f7f4ec", "salt": "#ffffff", "sand": "#a87e45", "chalk": "#f0eee6", "mud": "#7a5532", "soil": "#6b4a2b",
          "copper sulphate": "#2f7fd8", "potassium permanganate": "#7b2a8a", "ink": "#2a3fa0", "oil": "#e8c547"}
LIQUIDS = {"water": "#9fd3f5", "milk": "#f6f3ea", "oil": "#e8c547", "juice": "#f39a2b", "tea": "#a0602a", "vinegar": "#f3efd6"}


def _wall_r(shape: List[List[float]], y: float) -> float:
    """The inner radius of a vessel at height y (linear between profile points)."""
    for (r0, y0), (r1, y1) in zip(shape, shape[1:]):
        if y0 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / max(1e-6, y1 - y0)
    return shape[-1][0]


def _liquid_profile(shape: List[List[float]], level_y: float) -> List[List[float]]:
    """A closed solid of revolution: the vessel's inner wall (inset a little) up to the liquid's surface."""
    pts = [[0.0, shape[0][1] + 0.004]]
    for r, y in shape[1:]:
        if y >= level_y:
            break
        pts.append([_r(max(0.0, r - 0.008)), _r(y + 0.004)])
    pts.append([_r(max(0.0, _wall_r(shape, level_y) - 0.008)), _r(level_y)])
    pts.append([0.0, _r(level_y)])
    return pts


def _color(v: Any, table: Dict[str, str], default: str) -> str:
    s = str(v or "").strip().lower()
    return table.get(s, v if s.startswith("#") else default)


def _vessel_one(vid: str, x: float, it: Dict[str, Any], default_shape: str, row: int = 0) -> List[Obj]:
    shape_name = it.get("shape", default_shape)
    shape = SHAPES.get(shape_name, SHAPES["glass"])
    top = shape[-1][1]; out: List[Obj] = []
    outer = [[_r(r + 0.012), _r(max(0.0, y - (0.02 if i == 0 else 0.0)))] for i, (r, y) in enumerate(shape)]
    outer[0][0] = 0.0
    if shape_name == "cup":   # a china cup: opaque, with a handle; what is inside shows from above
        out.append({"type": "lathe", "id": vid, "profile": outer, "position": _p(x, 0, 0), "material": _mat(it.get("color", "#f4f1ea"), roughness=0.35)})
        out.append({"type": "torus", "id": f"{vid}_handle", "radius": 0.11, "tube": 0.025, "position": _p(x + 0.27, 0.3, 0), "material": _mat(it.get("color", "#f4f1ea"), roughness=0.35)})
    else:
        out.append({"type": "lathe", "id": vid, "profile": outer, "position": _p(x, 0, 0), "material": GLASS, "renderOrder": 3})
        out.append({"type": "torus", "id": f"{vid}_rim", "radius": _r(shape[-1][0] + 0.012), "tube": 0.008, "position": _p(x, _r(top), 0), "rotation": [90, 0, 0],
                    "material": {"color": "#f2f8ff", "opacity": 0.55, "roughness": 0.05}, "renderOrder": 3})
    if shape_name == "beaker":   # graduation marks: a lab beaker, not a drinking glass
        for k in range(1, 5):
            out.append({"type": "box", "id": f"{vid}_mark{k}", "size": [0.07 if k % 2 == 0 else 0.045, 0.006, 0.004], "position": _p(x - 0.11, _r(top * k / 5.5), _r(shape[-1][0] + 0.016)),
                        "material": {"color": "#ffffff", "opacity": 0.85}})
    level = float(it.get("level", 0.65)); a0 = 0.0
    liq_c = _color(it.get("liquid", "water"), LIQUIDS, LIQUIDS["water"])
    fill = it.get("fill") if isinstance(it.get("fill"), dict) else None
    if level > 0 or fill:
        lv_y = shape[0][1] + (top - shape[0][1]) * max(level, float((fill or {}).get("to", level)))
        scale_y: Any = 1
        if fill:   # pouring in: the level rises from `level` (default empty) to `to`
            f0, f1 = float(fill.get("at", 0.5)), float(fill.get("at", 0.5)) + float(fill.get("dur", 1.6))
            lo = level / max(1e-3, float(fill.get("to", level)))
            scale_y = f"max(0.01,{_r(lo)}+{_r(1 - lo)}*smooth({_r(f0)},{_r(f1)},t))"
            out.append({"type": "flow", "id": f"{vid}_pour", "points": [_p(x + 0.04, top + 0.55, 0), _p(x + 0.02, top * 0.8, 0), _p(x, lv_y * 0.5, 0)], "color": liq_c, "count": 40,
                        "visible": f"pulse({_r(f0)},{_r(f1)},t)"})
        out.append({"type": "group", "id": f"{vid}_liquid", "position": _p(x, 0, 0), "scale": [1, scale_y, 1] if scale_y != 1 else 1, "children": [
            {"type": "lathe", "id": f"{vid}_liquid_body", "profile": _liquid_profile(shape, lv_y), "position": [0, 0, 0],
             "material": {"color": liq_c, "opacity": float(it.get("opacity", 0.48)), "roughness": 0.08}},
            {"type": "cylinder", "id": f"{vid}_surface", "radius": _r(_wall_r(shape, lv_y) - 0.01), "height": 0.004, "position": [0, _r(lv_y), 0],
             "material": {"color": "#ffffff", "opacity": 0.12, "roughness": 0.02}}]})
        for c_i, ch in enumerate(it.get("changes") or []):   # the liquid turns another colour (an indicator, a dye spreading)
            at = float(ch.get("at", 1.0))
            out.append({"type": "lathe", "id": f"{vid}_tint{c_i}", "profile": _liquid_profile(shape, lv_y), "position": _p(x, 0.001, 0),
                        "material": {"color": ch.get("color", "#d6332b"), "opacity": f"0.8*smooth({_r(at)},{_r(at + float(ch.get('dur', 1.2)))},t)", "roughness": 0.08}})
            if ch.get("label"):
                out.append(_label(f"{vid}_tintl{c_i}", ch["label"], [x, top + 0.3, 0], at + 0.6, size=0.13, color="warn"))
    else:
        lv_y = shape[0][1]
    R_in = _wall_r(shape, max(shape[0][1], lv_y * 0.5))
    ly = -0.14 - 0.24 * row   # what happened is written under the vessel; neighbours alternate rows so their words never collide
    for k, ad in enumerate(it.get("add") or []):   # something put in: what happens to it is the lesson
        kind = ad.get("kind", "dissolve"); at = float(ad.get("at", 0.8)); what = str(ad.get("what", "sugar"))
        col = _color(ad.get("color") or what, SOLIDS, "#f7f4ec"); n = int(ad.get("count", 60)); gid = f"{vid}_add{k}"
        land = f"{_r(shape[0][1] + 0.02)}+{_r(max(0.02, lv_y - shape[0][1] - 0.04))}*hash(i*2.9)"
        fall = f"smooth({_r(at)}+0.3*hash(i*1.7),{_r(at + 0.7)}+0.3*hash(i*1.7),t)"
        spread = f"{_r(R_in * 0.8)}*(hash(i*3.1)*2-1)"
        if kind == "dissolve":   # grains fall in, then shrink away while the liquid takes on a faint tint
            d = float(ad.get("dur", 2.2))
            out.append({"type": "particles", "id": gid, "count": n, "position": _p(x, 0, 0), "x": f"{spread}*{fall}", "z": f"{_r(R_in * 0.5)}*(hash(i*7.7)*2-1)*{fall}",
                        "y": f"mix({_r(top + 0.45)},{land},{fall})", "radius": f"0.014*(1-smooth({_r(at + 0.9)}+0.8*hash(i*4.3),{_r(at + 0.9 + d)},t))+0.0001", "color": col,
                        "visible": f"t-{_r(at)}"})
            if ad.get("tint", True) and lv_y > shape[0][1]:
                out.append({"type": "lathe", "id": f"{gid}_tint", "profile": _liquid_profile(shape, lv_y), "position": _p(x, 0.001, 0),
                            "material": {"color": col if col.lower() not in ("#ffffff", "#f7f4ec", "#f0eee6") else "#eaf6ff", "opacity": f"0.3*smooth({_r(at + 1)},{_r(at + 1 + d)},t)", "roughness": 0.08}})
            out.append(_label(f"{gid}_l", ad.get("label", f"{what} dissolves"), [x, ly, 0.3], at + d * 0.7, size=0.13, color="good"))
        elif kind == "settle":   # grains fall in, stay whole and drift down into a layer at the bottom
            out.append({"type": "particles", "id": gid, "count": n, "position": _p(x, 0, 0), "x": spread, "z": f"{_r(R_in * 0.5)}*(hash(i*7.7)*2-1)",
                        "y": f"mix(mix({_r(top + 0.45)},{land},{fall}),{_r(shape[0][1] + 0.012)}+0.03*hash(i*9.1),smooth({_r(at + 0.8)}+0.5*hash(i),{_r(at + 2.4)}+0.5*hash(i),t))",
                        "radius": "0.016*(0.7+0.6*hash(i*5.1))", "color": col, "visible": f"t-{_r(at)}"})
            out.append({"type": "group", "id": f"{gid}_layer", "position": _p(x, _r(shape[0][1] + 0.004), 0), "scale": [1, f"max(0.02,smooth({_r(at + 1.2)},{_r(at + 2.6)},t))", 1], "children": [
                {"type": "cylinder", "id": f"{gid}_layer_c", "radius": _r(_wall_r(shape, shape[0][1] + 0.03) - 0.01), "height": 0.07, "position": [0, 0.035, 0], "material": _mat(col, roughness=0.95)}]})
            out.append(_label(f"{gid}_l", ad.get("label", f"{what} settles at the bottom"), [x, ly, 0.3], at + 2.0, size=0.13, color="warn"))
        elif kind in ("sink", "float"):   # a solid object dropped in: it sinks to the bottom, or stops at the surface and bobs
            size = float(ad.get("size", min(0.12, R_in * 0.55))); y0 = top + 0.5
            y1 = (shape[0][1] + size) if kind == "sink" else (lv_y + size * 0.25)
            bob = "" if kind == "sink" else f"+0.012*sin(6*t)*smooth({_r(at + 0.8)},{_r(at + 1.2)},t)"
            obj_shape = ad.get("object", "sphere" if kind == "float" else "box")
            o: Obj = {"type": obj_shape, "id": gid, "position": [_r(x), f"mix({_r(y0)},{_r(y1)},smooth({_r(at)},{_r(at + (0.9 if kind == 'sink' else 0.5))},t)){bob}", 0],
                      "material": _mat(col, roughness=0.6), "appear": {"at": _r(at - 0.2), "duration": 0.2}}
            if obj_shape == "box":
                o["size"] = [_r(size * 1.6)] * 3
            else:
                o["radius"] = _r(size)
            out.append(o)
            out.append({"type": "ring", "id": f"{gid}_ripple", "position": _p(x, _r(lv_y + 0.006), 0), "rotation": [-90, 0, 0], "inner": 0.85, "outer": 1,
                        "scale": [f"0.03+{_r(R_in * 0.9)}*smooth({_r(at + 0.4)},{_r(at + 1.2)},t)"] * 3, "material": {"color": "#ffffff", "opacity": f"0.7*(1-smooth({_r(at + 0.5)},{_r(at + 1.3)},t))"},
                        "visible": f"pulse({_r(at + 0.35)},{_r(at + 1.3)},t)"})
            out.append(_label(f"{gid}_l", ad.get("label", f"{what} {'sinks' if kind == 'sink' else 'floats'}"), [x, ly, 0.3], at + 1.1, size=0.13, color="warn" if kind == "sink" else "good"))
    if it.get("stir"):   # a glass rod going round inside: tilted against the rim, its foot circling the bottom
        st = it["stir"] if isinstance(it["stir"], dict) else {}; s0, s1 = float(st.get("at", 0.6)), float(st.get("until", 3.0))
        out.append({"type": "group", "id": f"{vid}_stir", "position": _p(x, 0, 0), "rotation": [0, f"360*1.2*max(0,min(t,{_r(s1)})-{_r(s0)})", 0], "visible": f"pulse({_r(s0 - 0.3)},{_r(s1 + 0.3)},t)",
                    "children": [{"type": "cylinder", "id": f"{vid}_rod", "radius": 0.012, "height": _r(top + 0.35), "position": [_r(R_in * 0.35), _r((top + 0.35) / 2 + 0.03), 0],
                                  "rotation": [0, 0, -12], "material": {"color": "#e9f2ff", "opacity": 0.75, "roughness": 0.05}}]})
    if it.get("heat"):   # a burner flame under the vessel; the liquid bubbles once it is hot
        ht = it["heat"] if isinstance(it["heat"], dict) else {}; h0 = float(ht.get("at", 0.5))
        out += [{"type": "cylinder", "id": f"{vid}_burner", "radius": 0.07, "height": 0.28, "position": _p(x, -0.42, 0), "material": _mat("#4a4f5c", metalness=0.6, roughness=0.35)},
                {"type": "flame", "id": f"{vid}_flame", "kind": "burner", "size": 0.2, "position": _p(x, -0.28, 0), "appear": {"at": _r(h0), "duration": 0.3}},
                {"type": "atmosphere", "id": f"{vid}_steam", "preset": "steam", "position": _p(x, 0, 0), "source": [0, _r(top), 0], "area": [_r(R_in * 3), 0.9, _r(R_in * 3)],
                 "visible": f"t-{_r(h0 + float(ht.get('boil_after', 1.5)))}"},
                {"type": "particles", "id": f"{vid}_boil", "count": 30, "position": _p(x, 0, 0), "x": f"{_r(R_in * 0.8)}*(hash(i*3.1)*2-1)", "z": f"{_r(R_in * 0.5)}*(hash(i*7.7)*2-1)",
                 "y": f"{_r(shape[0][1] + 0.02)}+{_r(max(0.02, lv_y - shape[0][1] - 0.04))}*mod(t*0.7+hash(i*1.3),1)", "radius": "0.01+0.01*hash(i*5.3)", "color": "#ffffff",
                 "visible": f"t-{_r(h0 + float(ht.get('boil_after', 1.5)))}"}]
    if it.get("label"):
        out.append(_label(f"{vid}_name", it["label"], [x, top + 0.24, 0], float(it.get("label_at", 0.2)), size=0.14, color="ink"))
    return out


def vessel(t: Dict[str, Any]) -> List[Obj]:
    """See-through glassware side by side, each with its liquid and what happens to what is put in it."""
    gid, items = t["id"], t.get("items") or [t]
    items = [it if isinstance(it, dict) else ({"shape": it} if str(it) in SHAPES else {"label": str(it)}) for it in items]   # ["beaker", "flask"] or ["sugar water", ...]
    gap = _f(t, "spacing", 0.68); out: List[Obj] = []
    for k, it in enumerate(items):
        out += _vessel_one(f"{gid}_v{k}", (k - (len(items) - 1) / 2) * gap, it, t.get("shape", "glass"), k % 2)
    return out


def thermometer(t: Dict[str, Any]) -> List[Obj]:
    """A laboratory (or clinical) thermometer: a bulb and a thin column that rises or falls to the reading on its scale."""
    gid = t["id"]; lo, hi = (t.get("range") or [-10, 110])[:2]; lo, hi = float(lo), float(hi)
    a, d = _f(t, "at", 0.6), _f(t, "dur", 2.0); v0, v1 = float(t.get("from", lo + (hi - lo) * 0.2)), float(t.get("to", lo + (hi - lo) * 0.6))
    unit = t.get("unit", "°C"); col = t.get("liquid", "#d6332b"); H, y0 = 1.6, 0.16
    frac = lambda v: max(0.0, min(1.0, (v - lo) / (hi - lo)))
    hcol = f"{_r(H)}*mix({_r(frac(v0))},{_r(frac(v1))},smooth({_r(a)},{_r(a + d)},t))+0.002"
    out: List[Obj] = [
        {"type": "capsule", "id": f"{gid}_tube", "radius": 0.055, "length": _r(H + 0.1), "position": _p(0, y0 + (H + 0.1) / 2, 0), "material": {**GLASS, "opacity": 0.35}, "renderOrder": 3},
        {"type": "sphere", "id": f"{gid}_bulb", "radius": 0.085, "position": _p(0, y0 - 0.04, 0), "material": _mat(col, roughness=0.2)},
        {"type": "group", "id": f"{gid}_column", "position": _p(0, y0, 0), "children": [
            {"type": "cylinder", "id": f"{gid}_thread", "radius": 0.018, "height": 1, "position": [0, 0.5, 0], "material": _mat(col, roughness=0.2)}],
         "scale": [1, hcol, 1]},
        {"type": "box", "id": f"{gid}_scale", "size": [0.32, _r(H + 0.1), 0.02], "position": _p(-0.21, y0 + H / 2, -0.04), "material": _mat("#f6f4ee", roughness=0.7)},
    ]
    step = float(t.get("step", (hi - lo) / 6)); k = 0; v = lo
    while v <= hi + 1e-6 and k < 14:
        y = y0 + H * frac(v)
        out.append({"type": "box", "id": f"{gid}_tick{k}", "size": [0.06, 0.008, 0.004], "position": _p(-0.09, _r(y), -0.025), "material": _mat("#1d2433")})
        out.append(_label(f"{gid}_n{k}", f"{v:g}", [-0.22, _r(y), -0.025], None, size=0.1, color="#1d2433", plate=False, billboard=False, autosize=False))
        v += step; k += 1
    out.append(_label(f"{gid}_reading", t.get("label", f"{v1:g} {unit}"), [0.36, _r(y0 + H * frac(v1)), 0], a + d, size=0.15, color="warn"))
    return out


def _leaf(lid: str, length: float, width: float, color: str, **kw: Any) -> Obj:
    """A leaf: a pointed oval blade with a midrib, lying along +x from where it joins the stem."""
    n = 14
    top = [[_r(length * i / n), _r(width * math.sin(math.pi * i / n) * (1 - 0.25 * i / n))] for i in range(n + 1)]
    shape = top + [[x, -y] for x, y in reversed(top[1:-1])]
    o = {"type": "group", "id": lid, "children": [
        {"type": "extrude", "id": f"{lid}_blade", "shape": shape, "depth": 0.006, "bevel": 0.003, "rotation": [90, 0, 0], "material": _mat(color, roughness=0.55)},
        {"type": "box", "id": f"{lid}_rib", "size": [_r(length * 0.92), 0.006, 0.008], "position": [_r(length * 0.46), 0.006, 0], "material": _mat("#cfe3a0", roughness=0.6)}]}
    o.update(kw)
    return o


def plant(t: Dict[str, Any]) -> List[Obj]:
    """A plant with its parts (roots in a cut-away of soil, stem, leaves, flower), optionally growing from a seed and
    bending toward light."""
    gid = t["id"]; stage = t.get("stage", "plant"); a = _f(t, "at", 0.4); d = _f(t, "grow", 0.0)
    H = _f(t, "height", 1.2); lean = float(t.get("toward_light", 0.0))   # degrees the shoot bends toward the light (+ toward +x)
    green, leaf_c = t.get("stem_color", "#5f9a3a"), t.get("leaf_color", "#4e9a32")
    g = (lambda k0, k1: f"smooth({_r(a + d * k0)},{_r(a + d * k1)},t)") if d > 0 else (lambda k0, k1: "1")
    labels = t.get("labels", True); out: List[Obj] = []
    soil = t.get("soil", True)
    if soil:   # a cut-away block of soil so the roots show
        out.append({"type": "box", "id": f"{gid}_soil", "size": [0.8, 0.45, 0.4], "position": _p(0, -0.225, 0), "material": _mat("#6b4a2b", roughness=0.95, opacity=0.55)})
        out.append({"type": "box", "id": f"{gid}_soiltop", "size": [0.8, 0.02, 0.4], "position": _p(0, 0.0, 0), "material": _mat("#4e3520", roughness=1)})
    out.append({"type": "sphere", "id": f"{gid}_seed", "radius": 0.07, "scale": [1.3, 0.8, 1], "position": _p(0, -0.09, 0.2), "material": _mat("#a67c45", roughness=0.7),
                **({"vanish": {"at": _r(a + d * 0.5), "duration": 0.4}} if d > 0 and stage != "seed" else {})})
    if stage == "seed":
        if labels:
            out.append(_label(f"{gid}_l_seed", "seed", [0.3, -0.06, 0.3], a, size=0.13))
        return out
    roots = []
    for k, (dx, dy) in enumerate([(0, -0.42), (-0.22, -0.34), (0.24, -0.36), (-0.1, -0.2), (0.12, -0.24)]):
        roots.append({"type": "tube", "id": f"{gid}_root{k}", "points": [[0, -0.04, 0], [dx * 0.4, dy * 0.45, 0.02], [dx, dy, 0]], "radius": 0.016 if k else 0.024,
                      "material": _mat("#f1e4c2", roughness=0.8, emissive="#3a3020")})
    out.append({"type": "group", "id": f"{gid}_roots", "position": _p(0, 0, 0), "scale": [1, g(0.0, 0.45), 1] if d > 0 else 1, "children": roots})
    sh = {"sprout": 0.3, "seedling": 0.55}.get(stage, 1.0) * H
    bend = f"{_r(-lean)}*smooth({_r(a + d)},{_r(a + d + 1.5)},t)" if lean else 0
    shoot: List[Obj] = [{"type": "tube", "id": f"{gid}_stem", "points": [[0, 0, 0], [0.01, sh * 0.5, 0], [0, sh, 0]], "radius": 0.032, "material": _mat(green, roughness=0.6)}]
    n_leaves = {"sprout": 2, "seedling": 4}.get(stage, int(t.get("leaves", 6)))
    for k in range(n_leaves):
        y = sh * (0.35 + 0.6 * k / max(1, n_leaves - 1)) if stage != "sprout" else sh * 0.92
        side = 1 if k % 2 == 0 else -1; ln = (0.36 if stage != "sprout" else 0.16) * (1.1 - 0.4 * k / max(1, n_leaves))
        shoot.append(_leaf(f"{gid}_leaf{k}", ln, ln * 0.38, leaf_c, position=[0, _r(y), 0], rotation=[0, 0 if side > 0 else 180, 25],
                           scale=[g(0.45 + 0.4 * k / max(1, n_leaves), 0.6 + 0.4 * k / max(1, n_leaves))] * 3 if d > 0 else 1))
    if stage == "flowering":
        petals = [{"type": "sphere", "id": f"{gid}_petal{k}", "radius": 0.085, "scale": [1.6, 0.35, 0.8], "position": [_r(0.11 * math.cos(k * math.tau / 6)), 0, _r(0.11 * math.sin(k * math.tau / 6))],
                   "rotation": [0, _r(-math.degrees(k * math.tau / 6)), 0], "material": _mat(t.get("flower_color", "#f2c230"), roughness=0.5)} for k in range(6)]
        petals.append({"type": "sphere", "id": f"{gid}_centre", "radius": 0.06, "position": [0, 0.02, 0], "material": _mat("#8a5a1c", roughness=0.8)})
        shoot.append({"type": "group", "id": f"{gid}_flower", "position": [0, _r(sh + 0.03), 0], "children": petals, "scale": [g(0.85, 1.0)] * 3 if d > 0 else 1})
    out.append({"type": "group", "id": f"{gid}_shoot", "position": _p(0, 0, 0), "rotation": [0, 0, bend], "scale": [1, g(0.3, 0.8), 1] if d > 0 else 1, "children": shoot})
    if lean:
        lx = 0.75 if lean > 0 else -0.75   # the light the shoot turns to: a small lamp with its glow
        out += [{"type": "sphere", "id": f"{gid}_lamp", "radius": 0.07, "position": _p(lx, H * 0.95, 0), "material": {"color": "#fff6c8", "emissive": "#ffe680", "emissiveIntensity": 2.2}},
                {"type": "glow", "id": f"{gid}_light", "position": _p(lx, H * 0.95, 0), "size": 0.45, "color": "#fff2b0", "intensity": 0.8}]
    if labels:
        at_l = a + d + 0.3
        out += [_label(f"{gid}_l_root", "root", [-0.5, -0.3, 0.3], at_l, size=0.13),
                _label(f"{gid}_l_stem", "stem", [0.32, _r(sh * 0.3), 0.2], at_l + 0.3, size=0.13),
                _label(f"{gid}_l_leaf", "leaf", [-0.5, _r(sh * 0.75), 0.2], at_l + 0.6, size=0.13)]
        if stage == "flowering":
            out.append(_label(f"{gid}_l_flower", "flower", [0.4, _r(sh + 0.15), 0.2], at_l + 0.9, size=0.13))
    return out



# ------------------------------------------------------------------ heat conduction
# How fast heat creeps along a material, relative to copper (enough to tell metals from poor conductors at a glance).
CONDUCT = {"copper": 1.0, "aluminium": 0.8, "aluminum": 0.8, "steel": 0.45, "iron": 0.5, "metal": 0.6, "brass": 0.65, "glass": 0.07,
           "wood": 0.03, "plastic": 0.025, "rubber": 0.02, "clay": 0.06, "stone": 0.08, "ceramic": 0.06}
SURFACE_OF = {"copper": None, "aluminium": "aluminium", "aluminum": "aluminium", "steel": "steel", "iron": "iron", "metal": "steel", "brass": None,
              "glass": None, "wood": "wood", "plastic": "plastic", "rubber": None, "clay": None, "stone": "rock", "ceramic": None}
COLOR_OF = {"copper": "#b8733f", "brass": "#c9a24a", "glass": "#dcecf2", "rubber": "#2a2a2a", "clay": "#a4573a", "ceramic": "#ece8df", "plastic": "#2f7bd6"}


def _heat_mat(material: str, heat_expr: str) -> Dict[str, Any]:
    m = {"preset": "metal" if CONDUCT.get(material, 0) >= 0.3 else "matte", "emissive": "#ff4a12", "emissiveIntensity": heat_expr}
    if SURFACE_OF.get(material):
        m["surface"] = SURFACE_OF[material]
    if material in COLOR_OF:
        m["color"] = COLOR_OF[material]
    return m


def conduction(t: Dict[str, Any]) -> List[Obj]:
    """Heat travelling through solids from a flame, at each material's own pace: metals glow along their length quickly, wood and
    plastic stay cool. kind rod (default): items are rods side by side, each with wax beads that drop off when the heat reaches
    them; kind pan: a pan on a flame whose metal body heats fast while its handle (handle: wood | plastic | steel) stays cool."""
    gid, kind = t["id"], t.get("kind", "rod")
    at, dur = _f(t, "at", 0.6), _f(t, "dur", 4.0)
    out: List[Obj] = []
    def heat(k: float, d: float, peak: float = 1.6) -> str:   # glow at distance d (0 = the hot end, 1 = the far end) for conductivity k
        return f"{_r(peak)}*smooth(0,0.18,(t-{_r(at)})/{_r(dur)}*{_r(1.6 * k / max(0.03, k) ** 0.5)}-{_r(d)})"
    if kind == "pan":
        hm = str(t.get("handle", "wood")).lower(); pm = str(t.get("material", "steel")).lower()
        kp, kh = CONDUCT.get(pm, 0.5), CONDUCT.get(hm, 0.03)
        out += [{"type": "cylinder", "id": f"{gid}_burner", "radius": 0.2, "height": 0.06, "position": [0, 0.03, 0], "material": {"preset": "metal", "color": "#30343a"}},
                {"type": "torus", "id": f"{gid}_ring", "radius": 0.13, "tube": 0.015, "rotation": [90, 0, 0], "position": [0, 0.065, 0], "material": {"preset": "metal", "color": "#6b7079"}},
                {"type": "flame", "id": f"{gid}_flame", "kind": "burner", "size": 0.2, "position": [0, 0.065, 0], **({"appear": {"at": _r(at * 0.5), "duration": 0.3}} if at > 0.1 else {})},
                {"type": "lathe", "id": f"{gid}_pan", "profile": [[0, 0], [0.31, 0], [0.38, 0.09], [0.37, 0.095], [0.3, 0.015], [0, 0.015]], "position": [0, 0.3, 0],
                 "material": {**_heat_mat(pm, heat(kp, 0.25, 0.22)), "doubleSided": True}},   # a shallow frying pan, its sides only faintly warm
                *[{"type": "cylinder", "id": f"{gid}_base{i}", "radius": r_, "height": 0.012, "position": [0, _r(0.322 + 0.002 * (2 - i)), 0],
                   "material": _heat_mat(pm, heat(kp, 0.05 + 0.2 * i, 1.1))} for i, r_ in enumerate((0.11, 0.2, 0.3))],   # the floor heats from the centre outwards, ring by ring
                *[{"type": "box", "id": f"{gid}_prong{i}", "size": [0.025, 0.24, 0.025], "position": [_r(0.17 * math.cos(a_)), 0.18, _r(0.17 * math.sin(a_))],
                   "material": {"preset": "metal", "color": "#2a2d33"}} for i, a_ in enumerate((0.5, 2.6, 4.7))]]   # a pan stand: the pan rests on it, over the flame
        n = 6
        for i in range(n):   # the handle in pieces, so the glow can be seen stopping near the pan
            d = (i + 0.5) / n
            m_ = _heat_mat(hm, heat(kh, 0.3 + 0.7 * d))
            if hm == "wood":
                m_["color"] = "#5a3a22"   # dark wood stands out from a light counter
            out.append({"type": "box", "id": f"{gid}_handle{i}", "size": [_r(0.7 / n + 0.002), 0.09, 0.11], "position": [_r(0.37 + 0.7 * d), 0.37, 0], "material": m_})
        out.append({"type": "sphere", "id": f"{gid}_handle_end", "radius": 0.06, "position": [1.08, 0.37, 0], "material": {**_heat_mat(hm, "0"), **({"color": "#5a3a22"} if hm == "wood" else {})}})
        if t.get("labels", True):
            out += [_label(f"{gid}_panl", t.get("pan_label", f"{pm}: heat spreads fast"), [-0.05, 0.62, 0], at + dur * 0.35, size=0.1, color="warn"),
                    _label(f"{gid}_handlel", t.get("handle_label", f"{hm} handle: stays cool"), [0.85, 0.55, 0], at + dur * 0.7, size=0.1, color="primary")]
        return out
    items = t.get("items") or ["copper", "steel", "wood"]
    items = [it if isinstance(it, dict) else {"material": str(it)} for it in items]
    L, gap = _f(t, "length", 1.2), _f(t, "spacing", 0.34)
    y0 = (len(items) - 1) * gap / 2
    out += [{"type": "cylinder", "id": f"{gid}_burner", "radius": 0.09, "height": 0.3, "position": [_r(-L / 2 - 0.05), _r(-y0 - 0.42), 0], "material": {"preset": "metal", "color": "#30343a"}},
            {"type": "flame", "id": f"{gid}_flame", "kind": "burner", "size": _r(max(0.22, y0 + 0.12)), "position": [_r(-L / 2 - 0.05), _r(-y0 - 0.27), 0]}]
    seg = 10
    for k, it in enumerate(items):
        m = str(it.get("material", "steel")).lower(); c = CONDUCT.get(m, 0.4); y = y0 - k * gap
        for i in range(seg):
            d = (i + 0.5) / seg
            out.append({"type": "cylinder", "id": f"{gid}_r{k}_{i}", "radius": 0.055, "height": _r(L / seg + 0.002), "rotation": [0, 0, 90],
                        "position": [_r(-L / 2 + L * d), _r(y), 0], "material": _heat_mat(m, heat(c, d))})
        for j, d in enumerate((0.3, 0.55, 0.8)):   # wax beads stuck on the rod melt off when the heat arrives
            x = -L / 2 + L * d; melt = f"smooth(0,0.12,(t-{_r(at)})/{_r(dur)}*{_r(1.6 * c / max(0.03, c) ** 0.5)}-{_r(d)})"
            out.append({"type": "sphere", "id": f"{gid}_wax{k}_{j}", "radius": 0.028, "position": [_r(x), f"{_r(y - 0.055)}-0.9*{melt}*{melt}", 0],
                        "material": {"preset": "matte", "color": "#f1e6c8"}, "visible": f"0.98-{melt}"})
        out.append(_label(f"{gid}_l{k}", it.get("label", m), [_r(L / 2 + 0.42), _r(y), 0], at * 0.5, size=0.08, color="ink"))
    return out


# ------------------------------------------------------------------ light through materials
OPACITY_KINDS = {"transparent": 1.0, "translucent": 0.35, "opaque": 0.0}
PANEL = {"transparent": {"preset": "glass", "color": "#e8f6ff", "opacity": 0.25, "transmission": 0.9, "roughness": 0.05},
         "translucent": {"preset": "glass", "color": "#f4f6f8", "opacity": 0.7, "roughness": 0.65},
         "opaque": {"preset": "matte", "surface": "wood"}}
NAMES = {"transparent": "clear glass", "translucent": "frosted glass", "opaque": "wood"}


def light_through(t: Dict[str, Any]) -> List[Obj]:
    """A torch shines on each material in turn: a transparent one lets the beam straight through to a bright spot on the wall, a
    translucent one lets some through, dim and spread, an opaque one stops it and leaves a shadow. items: [{kind, label}] or kind
    words (default transparent, translucent, opaque)."""
    gid, at, step = t["id"], _f(t, "at", 0.5), _f(t, "step", 1.1)
    items = t.get("items") or ["transparent", "translucent", "opaque"]
    items = [it if isinstance(it, dict) else {"kind": str(it)} for it in items]
    gap = _f(t, "spacing", 0.5); y0 = (len(items) - 1) * gap / 2; out: List[Obj] = []
    out.append({"type": "box", "id": f"{gid}_wall", "size": [0.05, _r(2 * y0 + 0.5), 0.5], "position": [0.95, 0, 0], "material": {"preset": "matte", "color": "#ece9e2"}})
    def beam(oid, x0, x1, y, r, a, kw):   # a ray of light, drawn like the rays of a ray diagram (thicker and fainter when scattered)
        o = {"type": "curve", "id": oid, "points": [[_r(x0), _r(y), 0], [_r(x1), _r(y), 0]], "color": "#ffd84a", "width": _r(8 + 260 * r), "opacity": _r(0.95 * min(1.0, a / 0.16) ** 0.5)}
        if "appear" in kw:
            o["draw"] = f"clamp((t-{kw['appear']['at']})/0.4,0,1)"
        return o
    for k, it in enumerate(items):
        kd = it.get("kind", "transparent"); f = OPACITY_KINDS.get(kd, 1.0); y = y0 - k * gap; on = at + step * k
        app = {"appear": {"at": _r(on), "duration": 0.35, "style": "fade"}}
        out += [{"type": "cylinder", "id": f"{gid}_torch{k}", "radius": 0.07, "height": 0.3, "rotation": [0, 0, 90], "position": [-0.95, _r(y), 0], "material": {"preset": "metal", "color": "#3a3f47"}},
                {"type": "cone", "id": f"{gid}_head{k}", "radius": 0.1, "height": 0.1, "rotation": [0, 0, -90], "position": [-0.78, _r(y), 0], "material": {"preset": "metal", "color": "#c9ccd1"}},
                beam(f"{gid}_in{k}", -0.74, -0.05, y, 0.035, 0.16, app),
                {"type": "box", "id": f"{gid}_panel{k}", "size": [0.05, 0.4, 0.4], "position": [0, _r(y), 0], "material": PANEL.get(kd, PANEL["transparent"])}]
        if f > 0:
            out.append(beam(f"{gid}_out{k}", 0.05, 0.92, y, 0.035 if f >= 1 else 0.08, 0.16 * f, {"appear": {"at": _r(on + 0.3), "duration": 0.35, "style": "fade"}}))
            out.append({"type": "glow", "id": f"{gid}_spot{k}", "position": [0.9, _r(y), 0], "size": _r(0.22 if f >= 1 else 0.4), "color": "#fff3b0", "intensity": _r(0.9 * f), "appear": {"at": _r(on + 0.5), "duration": 0.3}})
        else:
            out.append({"type": "box", "id": f"{gid}_shadow{k}", "size": [0.005, 0.3, 0.3], "position": [0.92, _r(y), 0], "material": {"color": "#3a3a3a", "opacity": 0.45}, "appear": {"at": _r(on + 0.5), "duration": 0.3}})
        word = {"transparent": "lets light through", "translucent": "lets some light through", "opaque": "stops light"}.get(kd, "")
        out.append(_label(f"{gid}_l{k}", it.get("label", f"{NAMES.get(kd, kd)}: {word}"), [0, _r(y + 0.25), 0], on + 0.6, size=0.075, color="ink"))
    return out


MOVES = {"vessel": vessel, "thermometer": thermometer, "plant": plant, "conduction": conduction, "light_through": light_through}
DOCS = {
    "conduction": "kind rod | pan, items (rods: material words such as \"copper\", \"steel\", \"wood\", \"plastic\", \"glass\" or [{material, label}]), material and handle (pan), at, dur, labels: heat travelling through solids from a flame at each material's real pace; metal rods glow along their length and drop their wax beads quickly, wood and plastic stay cool; pan: a hot metal pan with a cool handle",
    "light_through": "items (kind words \"transparent\", \"translucent\", \"opaque\" or [{kind, label}]), at, step: a torch shines on each material in turn: clear glass lets the beam through to a bright spot, frosted glass lets some through dim and spread, wood stops it and leaves a shadow",
    "vessel": "shape glass | beaker | test_tube | flask | jar | bowl | cup, items [{shape, liquid (\"water\", \"milk\", \"oil\" or a colour), level 0..1, fill {to, at, dur}, "
              "changes [{at, color, label}], add [{kind dissolve | settle | sink | float, what (\"sugar\", \"salt\", \"sand\", \"chalk\", ...), at, color, label, object sphere|box}], "
              "stir {at, until}, heat {at, boil_after}, label}], spacing: real see-through glassware with the liquid inside and what happens to what is put in it "
              "(sugar dissolving and vanishing, sand settling at the bottom, a stone sinking, a cork floating, stirring, heating to boiling)",
    "thermometer": "range [min, max], from, to, at, dur, step, unit, liquid (colour), label: a thermometer whose column rises or falls to its reading on a numbered scale",
    "plant": "stage seed | sprout | seedling | plant | flowering, at, grow (seconds to grow from the seed; 0 = already grown), height, leaves, toward_light (degrees the shoot "
             "bends toward a light, + toward +x), soil (cut-away showing roots, default true), labels (root, stem, leaf, flower), flower_color: a plant with its parts",
}
WRITER_MENU = {
    "conduction": "heat travelling through metal fast and through wood or plastic slowly (rods with melting wax, or a hot pan with a cool handle)",
    "light_through": "transparent, translucent and opaque materials: a torch beam through clear glass, frosted glass and wood",
    "vessel": "glassware with what happens inside: dissolving vs settling, sinking vs floating, stirring, heating, filling, colour changes",
    "thermometer": "a thermometer reading rising or falling on its scale",
    "plant": "a plant with roots, stem, leaves and flower; growing from a seed; bending toward light",
}
