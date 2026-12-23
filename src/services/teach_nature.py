"""Nature and everyday-science teaching pieces that were drawn as shapeless stand-ins before: separating a mixture (mud
settling, pouring off, filtering, evaporating), star patterns with their joining lines (the Big Dipper pointing to the Pole
Star), small animals built recognisably (insects, frog and tadpole, fish, bird, snail, earthworm) and cloth that dries."""
from __future__ import annotations

import math

from typing import Any, Dict, List, Sequence

from src.services.teach_kit import GLASS, Obj, _appear, _draw, _f, _label, _mat, _p, _r, _seg

WATER = "#9fd3f5"


def _lvl(gid: str, x: float, radius: float, height: float, color: str, scale_y: Any = 1, opacity: Any = 0.8, y0: float = 0.02, **kw: Any) -> Obj:
    """A liquid (or layer) in a beaker whose level grows or falls from the bottom: a group at the base scaled in y."""
    g = {"type": "group", "id": gid, "position": _p(x, y0, 0), "scale": [1, scale_y, 1] if scale_y != 1 else 1,
         "children": [{"type": "cylinder", "id": f"{gid}_c", "radius": _r(radius), "height": _r(height), "position": [0, _r(height / 2), 0],
                       "material": {"color": color, "opacity": opacity, "roughness": 0.15}}]}
    g.update(kw)
    return g


def _beaker(bid: str, x: float, R: float = 0.26, H: float = 0.62, **kw: Any) -> Obj:
    o = {"type": "lathe", "id": bid, "profile": [[_r(R * 0.96), 0], [_r(R), 0.02], [_r(R), H], [_r(R * 1.1), H + 0.03]], "position": _p(x, 0, 0), "material": GLASS}
    o.update(kw)
    return o


def _grains(gid: str, x: float, R: float, count: int, y_from: str, y_to: str, a: float, d: float, color: str, size: float = 0.016, **kw: Any) -> Obj:
    """Solid bits spread through a liquid that drift down into a layer between a and a+d (each a little late or early)."""
    o = {"type": "particles", "id": gid, "count": count, "position": _p(x, 0, 0), "x": f"{_r(R * 0.85)}*(hash(i*3.1)*2-1)", "z": f"{_r(R * 0.85)}*(hash(i*7.7)*2-1)*0.5",
         "y": f"mix({y_from},{y_to},smooth({_r(a)}+0.4*hash(i*1.9),{_r(a + d)}+0.4*hash(i*2.3),t))", "radius": f"{_r(size)}*(0.7+0.6*hash(i*5.1))", "color": color}
    o.update(kw)
    return o


def separation(t: Dict[str, Any]) -> List[Obj]:
    """Separating a mixture in glassware, one method per piece. kind settle (muddy water stands; the mud sinks into a
    sediment layer and the water above clears), decant (the clear water is poured off into a second beaker, the sediment
    stays), filter (muddy water through filter paper in a funnel: the mud stays on the paper as residue, clear filtrate
    drips into the beaker), evaporate (salty water heated in a dish: the water leaves as vapour and the salt is left)."""
    gid, kind = t["id"], t.get("kind", "settle"); a, d = _f(t, "at", 0.6), _f(t, "dur", 2.4)
    solid, sc = str(t.get("solid", "mud")), t.get("solid_color", "#7a5532"); mixc = t.get("mix_color", "#9c7a52")
    R, H = 0.26, 0.62; lv = H * 0.82; out: List[Obj] = []
    if kind == "settle":
        out += [_beaker(f"{gid}_beaker", 0, R, H),
                _lvl(f"{gid}_water", 0, R * 0.93, lv, WATER, opacity=0.32),
                _lvl(f"{gid}_muddy", 0, R * 0.935, lv, mixc, opacity=f"0.85*(1-smooth({_r(a)},{_r(a + d)},t))"),
                _grains(f"{gid}_bits", 0, R, int(t.get("count", 140)), f"{_r(0.05 + lv * 0.9)}*hash(i*2.9)", f"0.03+0.05*hash(i*9.1)", a, d, sc),
                _lvl(f"{gid}_sediment", 0, R * 0.92, 0.11, sc, scale_y=f"max(0.02,smooth({_r(a + d * 0.4)},{_r(a + d)},t))", opacity=1),
                _label(f"{gid}_l_sed", t.get("label", f"{solid} settles: sediment"), [0, -0.2, 0.3], a + d * 0.8, size=0.13, color="warn"),
                _label(f"{gid}_l_clear", "clear water above", [0, H + 0.3, 0], a + d, size=0.13, color="primary")]
        return out
    if kind == "decant":
        x0, x1 = -0.5, 0.55; tip = [x0 + R + 0.02, H + 0.03]
        tilt = f"-62*smooth({_r(a)},{_r(a + 0.9)},t)*(1-smooth({_r(a + d)},{_r(a + d + 0.7)},t))"
        out += [{"type": "group", "id": f"{gid}_pourer", "position": _p(tip[0], tip[1], 0), "rotation": [0, 0, tilt], "children": [
                    _beaker(f"{gid}_a", 0, R, H, position=_p(x0 - tip[0], -tip[1], 0)),
                    _lvl(f"{gid}_a_water", x0 - tip[0], R * 0.93, lv * 0.8, WATER, y0=0.1 - tip[1], opacity=0.55, scale_y=f"1-0.85*smooth({_r(a + 0.6)},{_r(a + d)},t)"),
                    _lvl(f"{gid}_a_sed", x0 - tip[0], R * 0.92, 0.08, sc, y0=0.02 - tip[1], opacity=1)]},
                _beaker(f"{gid}_b", x1, R, H),
                _lvl(f"{gid}_b_water", x1, R * 0.93, lv * 0.7, WATER, opacity=0.55, scale_y=f"max(0.02,smooth({_r(a + 0.7)},{_r(a + d)},t))"),
                {"type": "flow", "id": f"{gid}_stream", "points": [_p(tip[0] + 0.02, tip[1], 0), _p(x1 - 0.12, tip[1] - 0.05, 0), _p(x1 - 0.05, 0.25, 0)], "count": 40, "size": 0.022,
                 "speed": 0.9, "color": WATER, "visible": f"pulse({_r(a + 0.7)},{_r(a + d)},t)"},
                _label(f"{gid}_l_sed", "sediment stays behind", [x0, -0.22, 0], a + 0.4, size=0.12, color="warn"),
                _label(f"{gid}_l_clear", "clear water poured off", [x1, H + 0.35, 0], a + 1.0, size=0.12, color="primary"),
                _label(f"{gid}_l_name", t.get("label", "decantation"), [0, H + 0.75, 0], a + d * 0.6, size=0.15, color="good")]
        return out
    if kind == "filter":
        fy = H + 0.12   # funnel tip just inside the beaker
        cone = [[0.02, 0], [0.025, 0.18], [0.3, 0.55], [0.32, 0.58]]
        out += [_beaker(f"{gid}_beaker", 0, R, H),
                {"type": "lathe", "id": f"{gid}_funnel", "profile": cone, "position": _p(0, fy - 0.18, 0), "material": GLASS},
                {"type": "lathe", "id": f"{gid}_paper", "profile": [[0.01, 0.2], [0.27, 0.53]], "position": _p(0, fy - 0.18, 0), "material": _mat("#f4f1e8", doubleSided=True, roughness=0.9)},
                {"type": "lathe", "id": f"{gid}_mudpool", "profile": [[0.01, 0.22], [0.2, 0.43]], "position": _p(0, fy - 0.18, 0),
                 "material": {"color": mixc, "opacity": f"0.9*(1-smooth({_r(a + d * 0.5)},{_r(a + d)},t))", "doubleSided": True}},
                {"type": "particles", "id": f"{gid}_residue", "count": 60, "position": _p(0, fy - 0.18, 0), "x": "0.16*(hash(i*3.1)*2-1)", "z": "0.16*(hash(i*7.7)*2-1)*0.5",
                 "y": "0.24+0.1*hash(i*2.2)", "radius": "0.014+0.008*hash(i*5.3)", "color": sc, "visible": f"t-{_r(a + d * 0.3)}"},
                {"type": "flow", "id": f"{gid}_drops", "points": [_p(0, fy - 0.18, 0), _p(0, 0.08, 0)], "count": 6, "size": 0.025, "speed": 0.7, "color": WATER, "visible": f"pulse({_r(a)},{_r(a + d)},t)"},
                _lvl(f"{gid}_filtrate", 0, R * 0.93, lv * 0.5, WATER, opacity=0.55, scale_y=f"max(0.02,smooth({_r(a)},{_r(a + d)},t))"),
                _label(f"{gid}_l_res", f"{solid} stays on the paper: residue", [0, fy + 0.62, 0], a + d * 0.5, size=0.12, color="warn"),
                _label(f"{gid}_l_fil", "clear water: filtrate", [0, -0.2, 0.3], a + d * 0.7, size=0.12, color="primary"),
                _label(f"{gid}_l_name", t.get("label", "filtration"), [0, fy + 1.0, 0], a + 0.3, size=0.15, color="good")]
        return out
    # evaporate: a shallow dish over a flame; the water level falls, vapour rises, crystals are left
    salt = str(t.get("dissolved", "salt")); dish = [[0.0, 0.0], [0.42, 0.02], [0.5, 0.14], [0.52, 0.16]]
    out += [{"type": "cylinder", "id": f"{gid}_stand", "radius": 0.06, "height": 0.5, "position": [0, 0.25, 0], "material": _mat("#555b66")},
            {"type": "cone", "id": f"{gid}_flame", "radius": 0.07, "height": 0.2, "position": [0, 0.58, 0], "material": {"color": "#ff9a2a", "emissive": "#ff7a00", "emissiveIntensity": 1.4},
             "scale": [1, "1+0.15*sin(t*14)", 1]},
            {"type": "lathe", "id": f"{gid}_dish", "profile": dish, "position": [0, 0.72, 0], "material": _mat("#e9edf2", doubleSided=True)},
            {"type": "group", "id": f"{gid}_water", "position": [0, 0.73, 0], "scale": [1, f"max(0.03,1-smooth({_r(a)},{_r(a + d)},t))", 1],
             "children": [{"type": "cylinder", "id": f"{gid}_water_c", "radius": 0.44, "height": 0.1, "position": [0, 0.05, 0], "material": {"color": WATER, "opacity": 0.6}}]},
            {"type": "particles", "id": f"{gid}_vapour", "count": 36, "position": [0, 0.85, 0], "x": "0.35*(hash(i*3.1)*2-1)+0.1*sin(t*2+i)", "z": "0.2*(hash(i*7.7)*2-1)",
             "y": "0.9*mod(t*0.35+hash(i*1.3),1)", "radius": "0.03+0.03*mod(t*0.35+hash(i*1.3),1)", "color": "#ffffff",
             "material": {"color": "#ffffff", "opacity": 0.35}, "visible": f"pulse({_r(a)},{_r(a + d)},t)"},
            {"type": "particles", "id": f"{gid}_crystals", "count": 70, "position": [0, 0.74, 0], "x": "0.38*(hash(i*3.1)*2-1)", "z": "0.38*(hash(i*7.7)*2-1)",
             "y": "0.01", "radius": f"0.018*smooth({_r(a + d * 0.6)},{_r(a + d)},t)+0.001", "color": "#ffffff"},
            _label(f"{gid}_l_vap", "water leaves as vapour", [0, 1.85, 0], a + 0.5, size=0.12, color="primary"),
            _label(f"{gid}_l_salt", f"{salt} is left behind", [0, 0.45, 0.6], a + d * 0.9, size=0.12, color="warn"),
            _label(f"{gid}_l_name", t.get("label", "evaporation"), [0, 2.2, 0], a + 0.2, size=0.15, color="good")]
    return out


# ------------------------------------------------------------------ star patterns
# 2D shapes as seen from India on a dark night (x to the right, y up), unit about 1 = the bowl's height
PATTERNS = {
    "big_dipper": {"stars": [("Dubhe", 0.95, 0.55, 1.8), ("Merak", 0.95, 0.05, 2.3), ("Phecda", 0.35, -0.05, 2.4), ("Megrez", 0.25, 0.38, 3.3),
                             ("Alioth", -0.25, 0.5, 1.8), ("Mizar", -0.7, 0.55, 2.2), ("Alkaid", -1.15, 0.35, 1.9)],
                   "lines": [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4), (4, 5), (5, 6)], "name": "Big Dipper (Saptarishi)"},
    "orion": {"stars": [("Betelgeuse", -0.55, 0.8, 0.5), ("Bellatrix", 0.45, 0.7, 1.6), ("Alnitak", -0.2, 0.0, 1.8), ("Alnilam", 0.0, 0.05, 1.7),
                        ("Mintaka", 0.2, 0.1, 2.2), ("Saiph", -0.45, -0.75, 2.1), ("Rigel", 0.5, -0.65, 0.1)],
              "lines": [(0, 1), (0, 2), (1, 4), (2, 3), (3, 4), (2, 5), (4, 6)], "name": "Orion (Mriga)"},
    "cassiopeia": {"stars": [("Caph", 0.9, 0.2, 2.3), ("Schedar", 0.45, -0.25, 2.2), ("Navi", 0.0, 0.1, 2.4), ("Ruchbah", -0.45, -0.3, 2.7), ("Segin", -0.9, 0.15, 3.4)],
                   "lines": [(0, 1), (1, 2), (2, 3), (3, 4)], "name": "Cassiopeia"},
}


def constellation(t: Dict[str, Any]) -> List[Obj]:
    """A star pattern drawn on a night sky: bright stars (bigger for brighter), the joining lines drawn one by one, the
    pattern's name; big_dipper with pole_star: true extends the two pointer stars (Merak to Dubhe) about five times their
    gap to the Pole Star, which is labelled; turn: degrees the pattern swings round the Pole Star over the beat (the sky
    turns, the Pole Star stays put). custom: stars [[name, x, y, magnitude]], lines [[i, j]]."""
    gid = t["id"]; name = str(t.get("name", "big_dipper")).lower().replace(" ", "_"); a, step = _f(t, "at", 0.4), _f(t, "step", 0.35)
    pat = PATTERNS.get(name) or {"stars": [tuple(s) for s in t.get("stars") or []], "lines": [tuple(x) for x in t.get("lines") or []], "name": t.get("label", "")}
    k = _f(t, "size", 1.0); pole = bool(t.get("pole_star")) and name == "big_dipper"
    ox, oy = (0.0, -0.9) if pole else (0.0, 0.0)
    pts = [(nm, ox + x * k, oy + y * k, m) for nm, x, y, m in pat["stars"]]
    out: List[Obj] = []
    n_sky = int(t.get("sky_stars", 45))
    if n_sky:
        out.append({"type": "particles", "id": f"{gid}_sky", "count": n_sky, "x": "(hash(i*3.1)-0.5)*3.6", "y": "(hash(i*7.7)-0.5)*4.2", "z": -0.3,
                    "radius": "0.008+0.01*hash(i*5.3)", "helper": True,   # (helper: not framed by the camera)
                    "material": {"color": "#c9d6ff", "emissive": "#c9d6ff", "emissiveIntensity": 0.4}})
    turn = _f(t, "turn", 0.0); pivot = (0.0, 0.0)
    if pole:   # Merak -> Dubhe, about five times the gap beyond Dubhe
        dx, dy = pts[0][1] - pts[1][1], pts[0][2] - pts[1][2]; px, py = pts[0][1] + 5 * dx, pts[0][2] + 5 * dy
        pivot = (px, py)
    body: List[Obj] = []
    for i, (nm, x, y, m) in enumerate(pts):
        r = _r(0.02 + 0.014 * max(0.0, 3.0 - m)); at = a + 0.08 * i   # real stars are points: small bright cores, brighter for lower magnitude
        body.append({"type": "sphere", "id": f"{gid}_s{i}", "radius": r, "position": _p(x - pivot[0], y - pivot[1], 0),
                     "material": {"color": "#fff6dc", "emissive": "#fff2c8", "emissiveIntensity": _r(1.4 + 0.25 * max(0.0, 3.0 - m))}, **_appear(at, "pop", 0.25)})
        if t.get("star_names"):
            body.append(_label(f"{gid}_n{i}", nm, [x - pivot[0], y - pivot[1] - 0.16, 0], at + 0.3, size=0.08, color="muted"))
    for j, (p, q) in enumerate(pat["lines"]):
        at = a + 0.6 + step * j
        body.append(_seg(f"{gid}_ln{j}", [pts[p][1] - pivot[0], pts[p][2] - pivot[1], -0.01], [pts[q][1] - pivot[0], pts[q][2] - pivot[1], -0.01], color="#7f9fd8", width=2.5,
                         draw=_draw(at, step * 0.9)))
    cx = sum(p[1] for p in pts) / len(pts) - pivot[0]; cy = min(p[2] for p in pts) - pivot[1] - 0.3
    t_name = a + 0.6 + step * len(pat["lines"])
    if pat.get("name"):
        body.append(_label(f"{gid}_name", t.get("label", pat["name"]), [cx, cy, 0], t_name, size=0.14, color="accent"))
    rot = [0, 0, f"{_r(turn)}*smooth({_r(t_name + 0.4)},{_r(t_name + 0.4 + _f(t, 'turn_dur', 3.0))},t)"] if turn else [0, 0, 0]
    out.append({"type": "group", "id": f"{gid}_pattern", "position": _p(pivot[0], pivot[1], 0), "rotation": rot, "children": body})
    if t.get("horizon", True):   # the dark land below the sky, as every real night photo has: hills, a few trees, a faint glow low in the sky
        yb = min(min(p[2] for p in pts), (pivot[1] if pole else 0)) - 1.15; xs = [-3.2 + 0.4 * i for i in range(17)]
        ridge = [[_r(x), _r(yb + 0.18 * math.sin(1.3 * x + 0.7) + 0.1 * math.sin(3.1 * x))] for x in xs]
        out += [{"type": "extrude", "id": f"{gid}_land", "depth": 0.05, "position": [0, 0, 0.3], "helper": True, "settle": False,
                 "shape": [[-3.2, _r(yb - 3)]] + ridge + [[3.2, _r(yb - 3)]], "material": {"color": "#05070a", "roughness": 1, "clean": True}},
                {"type": "glow", "id": f"{gid}_horizon_glow", "position": [0, _r(yb + 0.2), 0.1], "size": 5, "color": "#2b3f73", "intensity": 0.35, "helper": True}]
        for i, x in enumerate((-2.3, -1.9, 1.7, 2.4)):
            h = 0.35 + 0.15 * (i % 2); y0 = yb + 0.18 * math.sin(1.3 * x + 0.7) + 0.1 * math.sin(3.1 * x) - 0.02
            out.append({"type": "cone", "id": f"{gid}_tree{i}", "radius": _r(h * 0.32), "height": _r(h), "position": _p(x, y0 + h / 2, 0.32), "helper": True, "settle": False,
                        "material": {"color": "#05070a", "roughness": 1, "clean": True}})
    if pole:
        tp = t_name + 0.3
        out += [_seg(f"{gid}_pointer", [pts[1][1], pts[1][2], -0.01], [pivot[0], pivot[1], -0.01], color="#ffd166", width=3, dashed=True, draw=_draw(tp, 1.2)),
                {"type": "sphere", "id": f"{gid}_pole", "radius": 0.07, "position": _p(pivot[0], pivot[1], 0),
                 "material": {"color": "#ffffff", "emissive": "#fff6d8", "emissiveIntensity": 1.6}, **_appear(tp + 1.1, "pop", 0.3)},
                _label(f"{gid}_pole_l", t.get("pole_label", "Pole Star (Dhruva tara): due north"), [pivot[0], pivot[1] + 0.25, 0], tp + 1.3, size=0.13, color="good"),
                _label(f"{gid}_ptr_l", "pointer stars", [pts[0][1] + 0.45, (pts[0][2] + pts[1][2]) / 2, 0], tp, size=0.1, color="accent")]
    return out


# ------------------------------------------------------------------ small animals
def _leg(oid: str, a: Sequence[float], b: Sequence[float], c: Sequence[float], color: str, w: float = 3) -> Obj:
    return {"type": "curve", "id": oid, "points": [_p(*a), _p(*b), _p(*c)], "color": color, "width": w}


def creature(t: Dict[str, Any]) -> List[Obj]:
    """A small animal built so it is recognised at a glance (no library model exists for these): kind ant | bee | butterfly |
    grasshopper | spider | frog | tadpole | fish | bird | snail | earthworm. Faces +x. Wings flap, tails swim, legs show. size
    scales it (default 1 = about 0.6 units long); color overrides the main colour. Move it with do/path on the teach object."""
    gid, kind = t["id"], t.get("kind", "ant"); col = t.get("color")
    out: List[Obj] = []
    sph = lambda i, r, p, c, **kw: {"type": "sphere", "id": f"{gid}_{i}", "radius": _r(r), "position": _p(*p), "material": _mat(c, roughness=0.5), **kw}
    eye = lambda i, p, r=0.03: sph(i, r, p, "#111111")
    flap = lambda deg, sp=16: f"{deg}*sin(t*{sp})"
    if kind in ("ant", "bee", "grasshopper", "butterfly"):
        c = col or {"ant": "#3a2418", "bee": "#f2b705", "grasshopper": "#6aa84f", "butterfly": "#2b2b2b"}[kind]
        body = [("head", 0.07, [0.24, 0.12, 0]), ("thorax", 0.075, [0.1, 0.12, 0]), ("abdomen", 0.12 if kind != "butterfly" else 0.06, [-0.12, 0.12, 0])]
        for nm, r, p in body:
            o = sph(nm, r, p, c)
            if nm == "abdomen" and kind in ("grasshopper", "butterfly"):
                o["scale"] = [2.2 if kind == "grasshopper" else 2.6, 0.75, 0.75]
            out.append(o)
        if kind == "bee":
            out += [{"type": "torus", "id": f"{gid}_stripe{k}", "radius": 0.105, "tube": 0.02, "position": _p(-0.1 - 0.07 * k, 0.12, 0), "rotation": [0, 90, 0], "material": _mat("#1d1d1d")} for k in range(2)]
        out += [eye("eye", [0.29, 0.15, 0.04]), eye("eye2", [0.29, 0.15, -0.04])]
        out += [_leg(f"{gid}_ant{s}", [0.28, 0.17, 0.02 * s], [0.36, 0.3, 0.06 * s], [0.42, 0.33, 0.1 * s], c, 2) for s in (-1, 1)]   # antennae
        for k, x in enumerate((0.16, 0.1, 0.04)):   # six legs: three each side
            for s in (-1, 1):
                reach = 0.12 if not (kind == "grasshopper" and k == 2) else 0.26
                knee_y = 0.18 if kind == "grasshopper" and k == 2 else 0.1
                out.append(_leg(f"{gid}_leg{k}{'lr'[s > 0]}", [x, 0.08, 0.03 * s], [x - 0.04 * (k - 1) - (0.1 if reach > 0.2 else 0), knee_y, 0.1 * s], [x - 0.06 * (k - 1) - (0.16 if reach > 0.2 else 0), 0.0, 0.14 * s], c, 3))
        if kind in ("bee", "butterfly"):
            wc = "#e8f4ff" if kind == "bee" else (t.get("wing_color", "#ff8c1a"))
            ws = 0.22 if kind == "bee" else 0.42; op = 0.55 if kind == "bee" else 1
            shape = [[0, 0], [ws * 0.4, ws * 0.9], [ws, ws * 0.8], [ws * 0.9, ws * 0.2], [ws * 0.5, -ws * 0.3]] if kind == "butterfly" else [[0, 0], [ws * 0.3, ws * 0.7], [ws * 0.9, ws * 0.6], [ws * 0.6, 0]]
            for s in (-1, 1):
                out.append({"type": "group", "id": f"{gid}_wing{'lr'[s > 0]}", "position": _p(0.08, 0.17, 0.02 * s), "rotation": [f"{90 * s}+{s}*{flap(35 if kind == 'bee' else 50, 40 if kind == 'bee' else 7)}", 0, 0],
                            "children": [{"type": "extrude", "id": f"{gid}_wingm{'lr'[s > 0]}", "shape": [_p(-x, y) for x, y in shape], "depth": 0.004, "bevel": 0,
                                          "material": {"color": wc, "opacity": op, "doubleSided": True, "roughness": 0.4}}]})
        return out
    if kind == "spider":
        c = col or "#2a2a2a"
        out += [sph("head", 0.08, [0.12, 0.1, 0], c), sph("abdomen", 0.14, [-0.1, 0.13, 0], c), eye("eye", [0.19, 0.14, 0.03], 0.02), eye("eye2", [0.19, 0.14, -0.03], 0.02)]
        for k in range(4):   # eight legs
            for s in (-1, 1):
                x = 0.16 - 0.06 * k
                out.append(_leg(f"{gid}_leg{k}{'lr'[s > 0]}", [x, 0.1, 0.03 * s], [x + 0.05 * (1.5 - k), 0.22, 0.16 * s], [x + 0.1 * (1.5 - k), 0.0, 0.28 * s], c, 3))
        return out
    if kind in ("frog", "tadpole"):
        c = col or ("#4f9a3a" if kind == "frog" else "#3b3326")
        if kind == "tadpole":
            out += [sph("body", 0.09, [0.05, 0.1, 0], c, scale=[1.3, 1, 1]), eye("eye", [0.13, 0.13, 0.05], 0.02), eye("eye2", [0.13, 0.13, -0.05], 0.02),
                    {"type": "curve", "id": f"{gid}_tail", "x": "0.05-0.35*u", "y": "0.1", "z": "0.05*u*sin(u*7-t*12)", "color": c, "width": 9}]
            if t.get("legs"):   # a tadpole growing back legs
                out += [_leg(f"{gid}_hleg{s}", [-0.06, 0.07, 0.05 * s], [-0.12, 0.04, 0.11 * s], [-0.08, 0.0, 0.15 * s], c, 4) for s in (-1, 1)]
            return out
        out += [sph("body", 0.17, [0, 0.13, 0], c, scale=[1.25, 0.8, 1]), sph("head", 0.11, [0.17, 0.2, 0], c, scale=[1.1, 0.8, 1.2]),
                sph("belly", 0.15, [0.02, 0.1, 0], "#d9e8a8", scale=[1.15, 0.6, 0.85])]
        for s in (-1, 1):
            out += [sph(f"eyeball{s}", 0.05, [0.2, 0.3, 0.07 * s], c), sph(f"eye{s}", 0.03, [0.23, 0.32, 0.09 * s], "#111111"),
                    _leg(f"{gid}_back{s}", [-0.1, 0.1, 0.12 * s], [-0.02, 0.18, 0.24 * s], [-0.2, 0.0, 0.26 * s], c, 9),   # folded back legs
                    _leg(f"{gid}_front{s}", [0.12, 0.08, 0.1 * s], [0.2, 0.04, 0.16 * s], [0.24, 0.0, 0.18 * s], c, 6)]
        return out
    if kind == "fish":
        c = col or "#f08a24"
        out += [sph("body", 0.16, [0, 0.2, 0], c, scale=[1.6, 0.9, 0.45]), eye("eye", [0.18, 0.24, 0.06], 0.025), eye("eye2", [0.18, 0.24, -0.06], 0.025),
                {"type": "group", "id": f"{gid}_tailg", "position": [-0.24, 0.2, 0], "rotation": [0, f"{flap(25, 9)}", 0],
                 "children": [{"type": "extrude", "id": f"{gid}_tail", "shape": [[0, 0], [-0.18, 0.13], [-0.14, 0], [-0.18, -0.13]], "depth": 0.01, "bevel": 0, "material": _mat(c, doubleSided=True)}]},
                {"type": "extrude", "id": f"{gid}_fin", "shape": [[-0.08, 0.13], [0.06, 0.13], [-0.04, 0.24]], "depth": 0.01, "bevel": 0, "position": [0, 0.2, 0], "material": _mat(c, doubleSided=True)}]
        return out
    if kind == "bird":
        c = col or "#8a5a3c"
        out += [sph("body", 0.13, [0, 0.22, 0], c, scale=[1.45, 1, 0.95]), sph("head", 0.08, [0.17, 0.33, 0], c), sph("breast", 0.1, [0.07, 0.18, 0], "#e7c9a0", scale=[1, 1, 0.9]),
                eye("eye", [0.22, 0.36, 0.05], 0.018), eye("eye2", [0.22, 0.36, -0.05], 0.018),
                {"type": "cone", "id": f"{gid}_beak", "radius": 0.025, "height": 0.09, "position": [0.27, 0.32, 0], "rotation": [0, 0, -90], "material": _mat("#f2b33d")},
                {"type": "extrude", "id": f"{gid}_tail", "shape": [[-0.15, 0.25], [-0.34, 0.33], [-0.34, 0.24], [-0.15, 0.19]], "depth": 0.04, "bevel": 0, "position": [0, 0, -0.02], "material": _mat(c)},
                _leg(f"{gid}_legl", [0.02, 0.12, 0.04], [0.03, 0.05, 0.04], [0.07, 0.0, 0.05], "#c98a2b", 3), _leg(f"{gid}_legr", [0.02, 0.12, -0.04], [0.03, 0.05, -0.04], [0.07, 0.0, -0.05], "#c98a2b", 3)]
        fly = bool(t.get("flying"))
        for s in (-1, 1):
            out.append({"type": "group", "id": f"{gid}_wing{'lr'[s > 0]}", "position": _p(0.0, 0.27, 0.1 * s), "rotation": [f"{s}*({flap(40, 10) if fly else '8'})", 0, 0],
                        "children": [{"type": "extrude", "id": f"{gid}_wingm{'lr'[s > 0]}", "shape": [[0.1, 0], [-0.05, 0.02 * s], [-0.2, 0.0], [-0.02, 0.14 * s]] if fly else [[0.1, 0], [-0.16, 0.0], [-0.02, -0.08]],
                                      "depth": 0.01, "bevel": 0, "rotation": [90 if fly else 0, 0, 0], "material": _mat("#5e3c27", doubleSided=True)}]})
        return out
    if kind == "snail":
        c = col or "#b98a5a"
        out += [{"type": "torus", "id": f"{gid}_shell", "radius": 0.11, "tube": 0.07, "position": [-0.02, 0.2, 0], "material": _mat(c)},
                sph("shellc", 0.07, [-0.02, 0.2, 0], "#8e6236", scale=[1, 1, 1.5]),
                sph("foot", 0.08, [0.02, 0.05, 0], "#a8a27a", scale=[3, 0.6, 1]),
                _leg(f"{gid}_st1", [0.2, 0.07, 0.02], [0.24, 0.17, 0.03], [0.26, 0.24, 0.04], "#a8a27a", 4), _leg(f"{gid}_st2", [0.2, 0.07, -0.02], [0.24, 0.17, -0.03], [0.26, 0.24, -0.04], "#a8a27a", 4),
                eye("eye", [0.26, 0.25, 0.04], 0.015), eye("eye2", [0.26, 0.25, -0.04], 0.015)]
        out[0]["rotation"] = [0, 0, 0]
        return out
    # earthworm: a wriggling pink tube with rings
    c = col or "#c96f72"
    out.append({"type": "curve", "id": f"{gid}_body", "x": "0.3-0.6*u", "y": "0.04+0.02*sin(u*9-t*5)", "z": "0.06*sin(u*6-t*3)", "color": c, "width": 16})
    out.append(sph("head", 0.03, [0.3, 0.04, 0], c))
    return out


# ------------------------------------------------------------------ cloth
def _shirt(w: float = 0.8, h: float = 0.9) -> List[List[float]]:
    s, n = w / 2, w * 0.16
    return [_p(-n, h / 2), _p(-s, h * 0.42), _p(-s - 0.22 * w, h * 0.18), _p(-s - 0.1 * w, h * 0.05), _p(-s, h * 0.15), _p(-s, -h / 2),
            _p(s, -h / 2), _p(s, h * 0.15), _p(s + 0.1 * w, h * 0.05), _p(s + 0.22 * w, h * 0.18), _p(s, h * 0.42), _p(n, h / 2), _p(0, h * 0.4)]


def cloth(t: Dict[str, Any]) -> List[Obj]:
    """Cloth that dries (evaporation): kind shirt | towel; the wet cloth is darker and drips, then lightens as the water leaves
    it as vapour. items: list of {spread: open | folded, x, dry_at, dry_dur, label} to compare (an open cloth dries faster
    than a folded one; dry_dur sets how long each takes); line: true hangs them on a clothesline between two poles;
    sun: true adds the sunshine that speeds it up."""
    gid, kind, col = t["id"], t.get("kind", "shirt"), t.get("color", "#3f7fd6")
    items = [it if isinstance(it, dict) else {"spread": str(it)} for it in (t.get("items") or [{"spread": "open"}])]   # ["open", "folded"] works too
    a = _f(t, "at", 0.5); out: List[Obj] = []
    xs = [float(it.get("x", (k - (len(items) - 1) / 2) * 1.25)) for k, it in enumerate(items)]
    top = 1.45
    if t.get("line", True):
        x0, x1 = min(xs) - 0.8, max(xs) + 0.8
        out += [{"type": "cylinder", "id": f"{gid}_pole{k}", "radius": 0.03, "height": top + 0.05, "position": _p(x, (top + 0.05) / 2, 0), "material": _mat("#8a6a4a")} for k, x in enumerate((x0, x1))]
        out.append(_seg(f"{gid}_line", [x0, top, 0], [x1, top, 0], color="#d9d2c3", width=3))
    if t.get("sun"):
        out.append({"type": "glow", "id": f"{gid}_sun", "position": _p(max(xs) + 1.0, top + 0.7, -0.5), "size": 1.0, "color": "#ffd166", "intensity": 0.8})
    for k, (it, x) in enumerate(zip(items, xs)):
        folded = it.get("spread") == "folded"; d0 = float(it.get("dry_at", a)); dd = float(it.get("dry_dur", 6.0 if folded else 2.5))
        wet = f"1-smooth({_r(d0)},{_r(d0 + dd)},t)"
        w, h = (0.75, 0.85) if kind == "shirt" else (0.8, 1.0)
        shape = _shirt(w, h) if kind == "shirt" else [_p(-w / 2, h / 2), _p(w / 2, h / 2), _p(w / 2, -h / 2), _p(-w / 2, -h / 2)]
        if folded:
            w, h = 0.36, 0.3; shape = [_p(-w / 2, h / 2), _p(w / 2, h / 2), _p(w / 2, -h / 2), _p(-w / 2, -h / 2)]
        cy = top - h / 2 - 0.02
        out.append({"type": "extrude", "id": f"{gid}_c{k}", "shape": shape, "depth": 0.05 if not folded else 0.18, "bevel": 0.01, "position": _p(x, cy, 0), "material": _mat(col, roughness=0.95)})
        out.append({"type": "extrude", "id": f"{gid}_wet{k}", "shape": shape, "depth": 0.004, "bevel": 0, "position": _p(x, cy, 0.06 if not folded else 0.19),
                    "material": {"color": "#0e1a33", "opacity": f"0.45*({wet})", "roughness": 0.3}})   # the wet darkening, fading as it dries
        out.append({"type": "particles", "id": f"{gid}_drip{k}", "count": 8, "position": _p(x, cy - h / 2, 0.02), "x": f"{_r(w * 0.8)}*(hash(i*3.1)-0.5)",
                    "y": "-0.9*mod(t*0.8+hash(i*1.7),1)", "z": "0", "radius": "0.018", "color": WATER, "visible": f"{wet}-0.5"})
        out.append({"type": "particles", "id": f"{gid}_vap{k}", "count": 18, "position": _p(x, cy, 0.1), "x": f"{_r(w * 0.8)}*(hash(i*3.1)-0.5)+0.06*sin(t*2+i)",
                    "y": "0.8*mod(t*0.3+hash(i*1.3),1)", "z": "0.05*(hash(i*7.7)-0.5)", "radius": "0.02+0.03*mod(t*0.3+hash(i*1.3),1)",
                    "material": {"color": "#ffffff", "opacity": 0.3}, "visible": f"{wet}-0.08"})
        lab = it.get("label") or ("folded: dries slowly" if folded else "spread out: dries fast" if len(items) > 1 else "")
        if lab:
            out.append(_label(f"{gid}_l{k}", lab, [x, cy - h / 2 - 0.25, 0.1], a + 0.3, size=0.12, color="warn" if folded else "good"))
    return out


MOVES = {"separation": separation, "constellation": constellation, "creature": creature, "cloth": cloth}
DOCS = {
    "separation": "kind settle | decant | filter | evaporate, solid (\"mud\", \"sand\", \"chalk\"), dissolved (\"salt\"), at, dur, label: separating a mixture in real glassware (mud sinking into sediment; clear water poured off; mud left on filter paper as residue with clear filtrate below; water evaporating from a heated dish leaving the salt)",
    "constellation": "name big_dipper | orion | cassiopeia (or stars [[name,x,y,magnitude]] and lines [[i,j]]), at, step, pole_star: true (Big Dipper: the pointer stars lead about five gaps on to the Pole Star), turn (degrees the pattern swings round the Pole Star), star_names, label: a star pattern on a night sky with its joining lines drawn one by one",
    "creature": "kind ant | bee | butterfly | grasshopper | spider | frog | tadpole (legs: true) | fish | bird (flying: true) | snail | earthworm, size, color: a small animal built so it is recognised at a glance; faces +x; move it with do or path on the teach object",
    "cloth": "kind shirt | towel, color, items [{spread: open | folded, dry_at, dry_dur, label}], line (clothesline, default true), sun, at: wet cloth (darker, dripping, giving off vapour) that lightens as it dries; open and folded side by side show surface area",
}
WRITER_MENU = {
    "separation": "separating a mixture: muddy water settling into sediment, decanting, filtering (residue and filtrate), evaporating salty water",
    "constellation": "a star pattern (Big Dipper, Orion, Cassiopeia) with its lines drawn, and the Big Dipper's pointer stars leading to the Pole Star",
    "creature": "a small animal shown recognisably: ant, bee, butterfly, grasshopper, spider, frog, tadpole, fish, bird, snail, earthworm",
    "cloth": "wet clothes drying: darker and dripping, then lighter as water evaporates; spread out versus folded",
}
