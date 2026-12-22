"""Geometry teaching pieces: exact shapes with their measures, the classic rearrangement proofs, symmetry, the parts of a
circle, the unit circle, and solids that unfold or fill. Everything is computed here, so lengths, angles and areas shown on
screen are true. Flat pieces stand in the x-y plane facing the camera; solids sit on the floor (x-z plane)."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence

from src.services.teach_kit import Obj, _appear, _box, _draw, _f, _label, _mat, _num, _p, _r, _seg, _vanish

FILL = "#9ec1ea"


def _poly_points(t: Dict[str, Any]) -> List[List[float]]:
    """Vertices (counter-clockwise) of the named shape, centred near the origin, about 1.6 units across."""
    if t.get("points"):
        return [[float(p[0]), float(p[1])] for p in t["points"]]
    k = t.get("kind", "triangle"); w, h = _f(t, "width", 1.6), _f(t, "height", 1.1)
    if k == "right_triangle":
        return [[-w / 2, -h / 2], [w / 2, -h / 2], [-w / 2, h / 2]]
    if k == "rectangle":
        return [[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]
    if k == "square":
        return [[-h / 2, -h / 2], [h / 2, -h / 2], [h / 2, h / 2], [-h / 2, h / 2]]
    if k == "parallelogram":
        s = _f(t, "slant", 0.4)
        return [[-w / 2 - s / 2, -h / 2], [w / 2 - s / 2, -h / 2], [w / 2 + s / 2, h / 2], [-w / 2 + s / 2, h / 2]]
    if k == "rhombus":
        return [[0, -h / 2], [w / 2, 0], [0, h / 2], [-w / 2, 0]]
    if k == "trapezium":
        top = _f(t, "top", w * 0.55)
        return [[-w / 2, -h / 2], [w / 2, -h / 2], [top / 2, h / 2], [-top / 2, h / 2]]
    if k == "regular":
        n = max(3, int(t.get("sides_count", 6))); r = _f(t, "radius", 0.8)
        return [[r * math.cos(math.pi / 2 + 2 * math.pi * i / n), r * math.sin(math.pi / 2 + 2 * math.pi * i / n)] for i in range(n)]
    # scalene triangle with a flat base
    return [[-w / 2, -h / 2], [w / 2, -h / 2], [w * 0.15, h / 2]]


def _interior(pts: List[List[float]], i: int) -> float:
    a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
    v1, v2 = [a[0] - b[0], a[1] - b[1]], [c[0] - b[0], c[1] - b[1]]
    cos = (v1[0] * v2[0] + v1[1] * v2[1]) / (math.hypot(*v1) * math.hypot(*v2))
    return math.degrees(math.acos(max(-1, min(1, cos))))


def shape_2d(t: Dict[str, Any]) -> List[Obj]:
    """A polygon with its vertices named, sides measured (given labels or computed with `unit`), interior angles with arcs and
    degrees, an optional altitude with its right-angle mark, diagonals, and parts that light up in turn."""
    gid = t["id"]; pts = _poly_points(t); n = len(pts); at0 = _f(t, "at", 0.3); col = t.get("color", "primary")
    unit = _f(t, "unit", 0)   # >0: side labels are the true lengths in this unit per scene unit (e.g. 5 means 1 unit = 5 cm)
    out: List[Obj] = [{"type": "extrude", "id": f"{gid}_fill", "shape": [_p(*p) for p in pts], "depth": 0.01, "bevel": 0, "position": [0, 0, -0.06],   # well behind the outline: a see-through fill must not veil it
                       "material": _mat(t.get("fill", FILL), opacity=0.55), **_appear(at0, "fade")}]
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        out.append(_seg(f"{gid}_side{i}", [*a, 0.01], [*b, 0.01], color=col, width=5, draw=_draw(at0 + 0.15 * i, 0.4)))
    names = t.get("names") or ([chr(65 + i) for i in range(n)] if t.get("names", True) is not False else [])
    cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    for i, nm in enumerate(names[:n]):
        p = pts[i]; d = math.hypot(p[0] - cx, p[1] - cy) or 1
        out.append(_label(f"{gid}_v{i}", nm, [p[0] + (p[0] - cx) / d * 0.17, p[1] + (p[1] - cy) / d * 0.17, 0.02], at0 + 0.2, size=0.15, color="ink"))
    sides = t.get("sides")
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        txt = (sides[i] if isinstance(sides, list) and i < len(sides) else None)
        if txt is None and unit:
            txt = f"{_num(round(math.hypot(b[0] - a[0], b[1] - a[1]) * unit, 2))} {t.get('unit_name', 'cm')}"
        if not txt:
            continue
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; d = math.hypot(mx - cx, my - cy) or 1
        out.append(_label(f"{gid}_s{i}", txt, [mx + (mx - cx) / d * 0.2, my + (my - cy) / d * 0.2, 0.02], at0 + 0.5, size=0.14, color=col))
    if t.get("angles"):
        for i in range(n):
            ang = _interior(pts, i); p = pts[i]; a, c = pts[i - 1], pts[(i + 1) % n]
            a0, a1 = math.atan2(a[1] - p[1], a[0] - p[0]), math.atan2(c[1] - p[1], c[0] - p[0])
            if (a1 - a0) % (2 * math.pi) > math.pi:
                a0, a1 = a1, a0
            span = (a1 - a0) % (2 * math.pi); r = 0.18; at = at0 + 0.9 + 0.3 * i
            if abs(ang - 90) < 0.5:   # a right angle gets its square mark
                u = [math.cos(a0) * 0.13, math.sin(a0) * 0.13]; v = [math.cos(a1) * 0.13, math.sin(a1) * 0.13]
                out.append({"type": "curve", "id": f"{gid}_a{i}", "points": [_p(p[0] + u[0], p[1] + u[1], 0.02), _p(p[0] + u[0] + v[0], p[1] + u[1] + v[1], 0.02), _p(p[0] + v[0], p[1] + v[1], 0.02)],
                            "color": "warn", "width": 3, "draw": _draw(at, 0.3)})
            else:
                out.append({"type": "curve", "id": f"{gid}_a{i}", "x": f"{_r(p[0])}+{r}*cos({_r(a0)}+{_r(span)}*u)", "y": f"{_r(p[1])}+{r}*sin({_r(a0)}+{_r(span)}*u)", "z": "0.02",
                            "color": "warn", "width": 3, "draw": _draw(at, 0.3)})
            mid = a0 + span / 2
            out.append(_label(f"{gid}_ad{i}", f"{_num(round(ang))}°", [p[0] + 0.36 * math.cos(mid), p[1] + 0.36 * math.sin(mid), 0.03], at + 0.2, size=0.12, color="warn"))
        if t.get("angle_sum", n == 3):
            out.append(_label(f"{gid}_sum", f"{' + '.join(_num(round(_interior(pts, i))) + '°' for i in range(n))} = {_num(round(sum(_interior(pts, i) for i in range(n))))}°",
                              [cx, min(p[1] for p in pts) - 0.45, 0.03], at0 + 1.0 + 0.3 * n, size=0.15, color="good"))
    if t.get("altitude") is not None:   # from vertex k to the line through the opposite base (side `base`, default 0)
        k = int(t["altitude"]); bi = int(t.get("base", 0)); a, b = pts[bi], pts[(bi + 1) % n]; p = pts[k]
        dx, dy = b[0] - a[0], b[1] - a[1]; s = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)
        foot = [a[0] + s * dx, a[1] + s * dy]; at = _f(t, "altitude_at", at0 + 1.2)
        out.append(_seg(f"{gid}_h", [*p, 0.02], [*foot, 0.02], color="#ff4d4d", width=3, dashed=True, draw=_draw(at, 0.4)))
        hl = math.hypot(p[0] - foot[0], p[1] - foot[1])
        out.append(_label(f"{gid}_hl", t.get("altitude_label", f"h = {_num(round(hl * unit, 2))} {t.get('unit_name', 'cm')}" if unit else "height"),
                          [(p[0] + foot[0]) / 2 + 0.25, (p[1] + foot[1]) / 2, 0.03], at + 0.3, size=0.13, color="#ff4d4d"))
    for j, (i, k) in enumerate(t.get("diagonals") or []):
        out.append(_seg(f"{gid}_d{j}", [*pts[int(i)], 0.015], [*pts[int(k)], 0.015], color="muted", width=2, dashed=True, draw=_draw(_f(t, "diagonals_at", at0 + 1.5), 0.4)))
    for j, hl in enumerate(t.get("highlight") or []):   # {side: i} or {angle: i}, at, until, color
        at, until = float(hl.get("at", at0 + 2 + j)), hl.get("until")
        if "side" in hl:
            i = int(hl["side"]); a, b = pts[i], pts[(i + 1) % n]
            o = _seg(f"{gid}_hl{j}", [*a, 0.03], [*b, 0.03], color=hl.get("color", "#ff4d4d"), width=9, draw=_draw(at, 0.3))
        else:
            p = pts[int(hl.get("angle", 0))]
            o = {"type": "sphere", "id": f"{gid}_hl{j}", "radius": 0.06, "position": _p(*p, 0.03), "material": _mat(hl.get("color", "#ff4d4d")), **_appear(at, "pop", 0.25)}
        if until is not None:
            o["visible"] = f"pulse({_r(at)},{_r(float(until))},t)"
        out.append(o)
    if t.get("label"):
        out.append(_label(f"{gid}_label", t["label"], [cx, max(p[1] for p in pts) + 0.4, 0.03], _f(t, "label_at", at0 + 2.5), size=0.18, color="good"))
    return out


def rearrange(t: Dict[str, Any]) -> List[Obj]:
    """The classic cut-and-move proofs, animated: kind triangle_half_rectangle (two copies of a triangle make a rectangle:
    area = 1/2 x base x height), parallelogram_to_rectangle (a corner triangle slides across: area = base x height),
    circle_to_rectangle (a circle cut into sectors laid alternately becomes a near-rectangle pi r by r: area = pi r^2),
    pythagoras (the unit squares of a^2 and b^2 fly into c^2 for a 3-4-5 triangle)."""
    gid, kind = t["id"], t.get("kind", "triangle_half_rectangle"); at, dur = _f(t, "at", 0.5), _f(t, "dur", 1.4)
    out: List[Obj] = []
    if kind in ("triangle_half_rectangle", "parallelogram_to_rectangle"):
        b, h = _f(t, "base", 1.6), _f(t, "height", 1.0)
        out.append({"type": "box", "id": f"{gid}_outline", "size": _p(b, h, 0.005), "position": [0, 0, -0.03], "material": _mat("#ffffff", opacity=0.25), "wireframe": False})
        if kind == "triangle_half_rectangle":   # triangle (0,0)(b,0)(apex) and its copy turned half round about the midpoint of the long side
            ax = _f(t, "apex", 0.35) * b
            tri = [_p(-b / 2, -h / 2), _p(b / 2, -h / 2), _p(-b / 2 + ax, h / 2)]
            out.append({"type": "extrude", "id": f"{gid}_tri", "shape": tri, "depth": 0.03, "material": _mat(t.get("color", "#2f7bff"))})
            # the two left-over pieces of the rectangle are exactly a copy of the triangle cut along its height: show them filling in
            out.append({"type": "extrude", "id": f"{gid}_left", "shape": [_p(-b / 2, -h / 2), _p(-b / 2 + ax, h / 2), _p(-b / 2, h / 2)], "depth": 0.03,
                        "position": [-0.5, 0.6, 0], "material": _mat("#ff6aa2"), "do": [{"move": [0, 0, 0], "at": _r(at), "dur": _r(dur)}], **_appear(at - 0.3, "pop", 0.3)})
            out.append({"type": "extrude", "id": f"{gid}_right", "shape": [_p(b / 2, -h / 2), _p(b / 2, h / 2), _p(-b / 2 + ax, h / 2)], "depth": 0.03,
                        "position": [0.5, 0.6, 0], "material": _mat("#ff6aa2"), "do": [{"move": [0, 0, 0], "at": _r(at + 0.3), "dur": _r(dur)}], **_appear(at - 0.3, "pop", 0.3)})
            out.append(_label(f"{gid}_l1", t.get("label", "triangle = ½ × base × height"), [0, -h / 2 - 0.35, 0.05], at + dur + 0.5, size=0.17, color="good"))
        else:
            s = _f(t, "slant", 0.45)
            out.append({"type": "extrude", "id": f"{gid}_body", "shape": [_p(-b / 2 + s, -h / 2), _p(b / 2, -h / 2), _p(b / 2, h / 2), _p(-b / 2 + s, h / 2)], "depth": 0.03, "material": _mat(t.get("color", "#2f7bff"))})
            out.append({"type": "extrude", "id": f"{gid}_corner", "shape": [_p(-b / 2, -h / 2), _p(-b / 2 + s, -h / 2), _p(-b / 2 + s, h / 2)], "depth": 0.03,
                        "material": _mat("#ff6aa2"), "position": [0, 0, 0.005], "do": [{"move": _p(b, 0, 0.005), "at": _r(at), "dur": _r(dur)}]})
            out.append({"type": "extrude", "id": f"{gid}_ghost", "shape": [_p(-b / 2, -h / 2), _p(-b / 2 + s, -h / 2), _p(-b / 2 + s, h / 2)], "depth": 0.005,
                        "position": [0, 0, -0.01], "material": _mat("#ff6aa2", opacity=0.25), "vanish": {"at": _r(at + dur), "duration": 0.4}})
            out.append(_label(f"{gid}_l1", t.get("label", "parallelogram = base × height"), [s / 2, -h / 2 - 0.35, 0.05], at + dur + 0.4, size=0.17, color="good"))
        out.append(_label(f"{gid}_b", t.get("base_label", "base"), [0, -h / 2 - 0.13, 0.05], None, size=0.12, color="muted"))
        out.append(_label(f"{gid}_h", t.get("height_label", "height"), [b / 2 + 0.3, 0, 0.05], None, size=0.12, color="muted"))
        return out
    if kind == "circle_to_rectangle":
        n = max(8, int(t.get("sectors", 16))); r = _f(t, "radius", 0.6); wid = math.pi * r; dx = wid / (n / 2)
        cy0 = 0.75   # circle above, rectangle below
        for i in range(n):
            a0 = 2 * math.pi * i / n; a1 = 2 * math.pi * (i + 1) / n
            wedge = [[0.0, 0.0]] + [[_r(r * math.cos(a0 + (a1 - a0) * k / 10)), _r(r * math.sin(a0 + (a1 - a0) * k / 10))] for k in range(11)]
            up = i % 2 == 0; j = i // 2   # alternate sectors point up and down, side by side
            tx = -wid / 2 + dx * (j + (0.5 if up else 1.0)); ty = -0.6 + (-r / 2 if up else r / 2)
            mid = (a0 + a1) / 2; turn = (90 if up else -90) - math.degrees(mid)
            out.append({"type": "group", "id": f"{gid}_g{i}", "position": _p(0, cy0, 0.002 * i), "rotation": [0, 0, 0],
                        "do": [{"move": _p(tx, ty + (r / 2 if up else -r / 2) * 0, 0.002 * i), "at": _r(at + 0.04 * i), "dur": _r(dur)}],
                        "children": [{"type": "group", "id": f"{gid}_r{i}", "rotation": [0, 0, f"mix(0,{_r(turn)},smooth({_r(at + 0.04 * i)},{_r(at + 0.04 * i + dur)},t))"],
                                      "children": [{"type": "extrude", "id": f"{gid}_s{i}", "shape": wedge, "depth": 0.03, "position": _p(0, 0, 0),
                                                    "material": _mat("#2f7bff" if i % 2 else "#ffb02e")}]}]})
        out.append(_label(f"{gid}_l1", t.get("label", "length = πr, height = r → area = πr²"), [0, -1.25, 0.05], at + dur + 0.04 * n + 0.3, size=0.15, color="good"))
        out.append(_label(f"{gid}_lr", "r", [r / 2, cy0 + 0.08, 0.05], None, size=0.12, color="ink"))
        return out
    if kind == "pythagoras":   # 3-4-5: legs a=3, b=4 units, hypotenuse 5; unit squares of a^2 and b^2 move into c^2
        u = _f(t, "cell", 0.13); a, b = 3, 4
        A, B, C = [0, 0], [b * u, 0], [0, a * u]   # right angle at A
        out.append({"type": "extrude", "id": f"{gid}_tri", "shape": [_p(*A), _p(*B), _p(*C)], "depth": 0.02, "material": _mat("#ffffff", opacity=0.8)})
        cells_a = [[-u * (i + 0.5), u * (j + 0.5)] for i in range(a) for j in range(a)]          # square on side AC (left)
        cells_b = [[u * (i + 0.5), -u * (j + 0.5)] for i in range(b) for j in range(b)]          # square on side AB (below)
        ux, uy = (C[0] - B[0]) / 5, (C[1] - B[1]) / 5; nx, ny = uy, -ux                          # along and outward from BC
        cells_c = [[B[0] + ux * u / u * (i + 0.5) + nx * (j + 0.5), B[1] + uy * (i + 0.5) + ny * (j + 0.5)] for i in range(5) for j in range(5)]
        for k, p in enumerate(cells_c):
            out.append(_box(f"{gid}_c{k}", [u * 0.9, u * 0.9, 0.01], [*p, -0.01], "#ffffff", rotation=[0, 0, _r(math.degrees(math.atan2(uy, ux)))], material=_mat("#dfe8f5", opacity=0.6)))
        src = [(p, "#2f7bff") for p in cells_a] + [(p, "#ffb02e") for p in cells_b]
        for k, (p, c) in enumerate(src):
            tgt = cells_c[k]
            a0 = at + 0.05 * k
            out.append(_box(f"{gid}_m{k}", [u * 0.9, u * 0.9, 0.02], [*p, 0.01], c, do=[{"move": _p(*tgt, 0.02), "at": _r(a0), "dur": _r(dur)}],
                            rotation=[0, 0, f"mix(0,{_r(math.degrees(math.atan2(uy, ux)))},smooth({_r(a0)},{_r(a0 + dur)},t))"]))   # turns to sit square on the hypotenuse
        out.append(_label(f"{gid}_la", "a² = 9", [-a * u / 2, a * u + 0.2, 0.05], None, size=0.14, color="#2f7bff"))
        out.append(_label(f"{gid}_lb", "b² = 16", [b * u / 2, -b * u - 0.2, 0.05], None, size=0.14, color="accent"))
        out.append(_label(f"{gid}_lc", t.get("label", "a² + b² = c²  (9 + 16 = 25)"), [0.6, 1.2, 0.05], at + 0.05 * len(src) + dur, size=0.16, color="good"))
        return out
    return out


def _clip_left(pts: List[List[float]]) -> List[List[float]]:
    """The polygon cut to x <= 0 (Sutherland-Hodgman against one line)."""
    out = []
    for i in range(len(pts)):
        a, b = pts[i - 1], pts[i]
        ina, inb = a[0] <= 1e-9, b[0] <= 1e-9
        if ina != inb:
            k = a[0] / (a[0] - b[0]); out.append([0.0, a[1] + (b[1] - a[1]) * k])
        if inb:
            out.append(b)
    return out


def symmetry(t: Dict[str, Any]) -> List[Obj]:
    """A shape and its mirror line: one half folds over the line onto the other half (line of symmetry)."""
    gid = t["id"]; pts = _poly_points({**t, "kind": t.get("kind", "regular")}); at, dur = _f(t, "at", 0.6), _f(t, "dur", 1.4)
    half = _clip_left(pts)   # the part left of the mirror line x = 0
    right = [[-p[0], p[1]] for p in half]
    out: List[Obj] = [{"type": "extrude", "id": f"{gid}_left", "shape": [_p(*p) for p in half], "depth": 0.02, "material": _mat(t.get("color", "#2f7bff"))},
                      {"type": "group", "id": f"{gid}_fold", "rotation": [0, f"mix(0,-180,smooth({_r(at)},{_r(at + dur)},t))", 0],
                       "children": [{"type": "extrude", "id": f"{gid}_right", "shape": [_p(*p) for p in reversed(right)],
                                     "depth": 0.02, "position": [0, 0, 0.01], "material": _mat("#ffb02e", opacity=0.85)}]},
                      _seg(f"{gid}_line", [0, max(p[1] for p in pts) + 0.25, 0.04], [0, min(p[1] for p in pts) - 0.25, 0.04], color="#ff4d4d", width=3, dashed=True)]
    out.append(_label(f"{gid}_l", t.get("label", "line of symmetry"), [0, min(p[1] for p in pts) - 0.45, 0.05], at + dur, size=0.15, color="#ff4d4d"))
    return out


def circle_parts(t: Dict[str, Any]) -> List[Obj]:
    """A circle whose parts are drawn and named one by one (labels outside with pointer lines): centre, radius, diameter,
    chord, arc, sector, tangent."""
    from src.services.teach_kit import _arc, _callouts
    gid, R, at0, step = t["id"], _f(t, "radius", 0.8), _f(t, "at", 0.4), _f(t, "step", 0.8)
    parts = t.get("parts") or ["centre", "radius", "diameter", "chord", "arc", "sector", "tangent"]
    out: List[Obj] = [{"type": "curve", "id": f"{gid}_circle", "x": f"{R}*cos(2*pi*u)", "y": f"{R}*sin(2*pi*u)", "z": "0", "color": "ink", "width": 4, "draw": _draw(at0 - 0.3, 0.5)}]
    calls = []
    for k, part in enumerate(parts):
        at = at0 + step * (k + 0.5)
        if part == "centre":
            out.append({"type": "sphere", "id": f"{gid}_O", "radius": 0.035, "position": [0, 0, 0.01], "material": _mat("#16213a"), **_appear(at, "pop", 0.2)})
            calls.append({"point": [0, 0, 0.02], "text": "centre O", "at": at, "side": "l"})
        elif part == "radius":
            a = 0.5
            out.append(_seg(f"{gid}_rad", [0, 0, 0.01], [R * math.cos(a), R * math.sin(a), 0.01], color="#2f7bff", width=4, draw=_draw(at, 0.4)))
            calls.append({"point": [R * 0.6 * math.cos(a), R * 0.6 * math.sin(a), 0.02], "text": "radius", "at": at + 0.3, "side": "r"})
        elif part == "diameter":
            out.append(_seg(f"{gid}_dia", [-R, -0.25, 0.01], [R, -0.25, 0.01], color="#17b978", width=4, draw=_draw(at, 0.4))) if False else \
                out.append(_seg(f"{gid}_dia", [-R * math.cos(0.3), -R * math.sin(0.3), 0.01], [R * math.cos(0.3), R * math.sin(0.3), 0.01], color="#17b978", width=4, draw=_draw(at, 0.4)))
            calls.append({"point": [-R * 0.55 * math.cos(0.3), -R * 0.55 * math.sin(0.3), 0.02], "text": "diameter = 2 × radius", "at": at + 0.3, "side": "l"})
        elif part == "chord":
            a, b = math.radians(205), math.radians(300)
            out.append(_seg(f"{gid}_ch", [R * math.cos(a), R * math.sin(a), 0.01], [R * math.cos(b), R * math.sin(b), 0.01], color="#ff6aa2", width=4, draw=_draw(at, 0.4)))
            calls.append({"point": [R * (math.cos(a) + math.cos(b)) / 2, R * (math.sin(a) + math.sin(b)) / 2, 0.02], "text": "chord", "at": at + 0.3, "side": "l"})
        elif part == "arc":
            out.append({"type": "curve", "id": f"{gid}_arc", "x": f"{R}*cos(1.9+0.9*u)", "y": f"{R}*sin(1.9+0.9*u)", "z": "0.012", "color": "#ffb02e", "width": 9, "draw": _draw(at, 0.4)})
            calls.append({"point": [R * math.cos(2.35), R * math.sin(2.35), 0.02], "text": "arc", "at": at + 0.3, "side": "l"})
        elif part == "sector":
            out.append({"type": "extrude", "id": f"{gid}_sec", "shape": _arc(0, R, 0.7, 1.5), "depth": 0.005, "bevel": 0, "position": [0, 0, -0.05], "material": _mat("#2f7bff", opacity=0.35), **_appear(at, "fade")})
            calls.append({"point": [R * 0.7 * math.cos(1.1), R * 0.7 * math.sin(1.1), 0.02], "text": "sector", "at": at + 0.3, "side": "r"})
        elif part == "tangent":
            a = math.radians(-35); px, py = R * math.cos(a), R * math.sin(a); tx, ty = -math.sin(a), math.cos(a)
            out.append(_seg(f"{gid}_tan", [px - tx * 0.7, py - ty * 0.7, 0.01], [px + tx * 0.7, py + ty * 0.7, 0.01], color="#ff4d4d", width=4, draw=_draw(at, 0.4)))
            calls.append({"point": [px, py, 0.02], "text": "tangent (touches once)", "at": at + 0.3, "side": "r"})
    return out + _callouts(gid, calls, R, at0, step, size=_f(t, "label_size", 0.13))


def unit_circle(t: Dict[str, Any]) -> List[Obj]:
    """Trigonometry on the unit circle: the angle sweeps to its value; the point's horizontal leg is cos and vertical leg is sin,
    with their true values."""
    gid = t["id"]; deg = _f(t, "degrees", 30); R = _f(t, "radius", 0.9); at, dur = _f(t, "at", 0.5), _f(t, "dur", 1.5)
    th = f"(mix(0,{_r(math.radians(deg))},smooth({_r(at)},{_r(at + dur)},t)))"
    px, py = f"{R}*cos{th}", f"{R}*sin{th}"
    out: List[Obj] = [{"type": "curve", "id": f"{gid}_circle", "x": f"{R}*cos(2*pi*u)", "y": f"{R}*sin(2*pi*u)", "z": "0", "color": "#8a97ad", "width": 3},
                      {"type": "arrow", "id": f"{gid}_x", "from": _p(-R - 0.2, 0, 0), "to": _p(R + 0.3, 0, 0), "color": "ink", "thickness": 0.008},
                      {"type": "arrow", "id": f"{gid}_y", "from": _p(0, -R - 0.2, 0), "to": _p(0, R + 0.3, 0), "color": "ink", "thickness": 0.008},
                      {"type": "curve", "id": f"{gid}_r", "points": [[0, 0, 0.01], [px, py, "0.01"]], "color": "ink", "width": 4},
                      {"type": "curve", "id": f"{gid}_cos", "points": [[0, 0, 0.02], [px, 0, "0.02"]], "color": "#2f7bff", "width": 7},
                      {"type": "curve", "id": f"{gid}_sin", "points": [[px, 0, 0.02], [px, py, "0.02"]], "color": "#ff4d4d", "width": 7},
                      {"type": "sphere", "id": f"{gid}_P", "radius": 0.04, "position": [px, py, "0.03"], "material": _mat("#16213a")},
                      {"type": "curve", "id": f"{gid}_ang", "x": f"0.2*cos(u*{th})", "y": f"0.2*sin(u*{th})", "z": "0.02", "color": "warn", "width": 3}]
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    out.append(_label(f"{gid}_deg", f"{_num(deg)}°", [0.33 * math.cos(math.radians(deg / 2)), 0.33 * math.sin(math.radians(deg / 2)), 0.03], at + dur, size=0.13, color="warn"))
    out.append(_label(f"{gid}_cosl", f"cos {_num(deg)}° = {c:.3f}".rstrip("0").rstrip("."), [R * c / 2, -0.17, 0.03], at + dur + 0.3, size=0.13, color="#2f7bff"))
    out.append(_label(f"{gid}_sinl", f"sin {_num(deg)}° = {s:.3f}".rstrip("0").rstrip("."), [R * c + 0.45, R * s / 2, 0.03], at + dur + 0.6, size=0.13, color="#ff4d4d"))
    out.append(_label(f"{gid}_one", "1", [R * c / 2 - 0.08, R * s / 2 + 0.1, 0.03], at + dur, size=0.12, color="ink"))
    return out


def solid(t: Dict[str, Any]) -> List[Obj]:
    """A 3D solid on the floor with its dimensions: kind cube | cuboid | cylinder | cone | sphere. `unfold_at`: a cube or cuboid
    opens into its net (faces hinge flat; total surface area shown). `fill_at`: a cuboid fills with unit cubes layer by layer
    (volume = l x b x h). Dimensions in units; the labels use `unit_name`."""
    gid, kind = t["id"], t.get("kind", "cuboid"); un = t.get("unit_name", "cm")
    l, b, h = _f(t, "length", 3), _f(t, "breadth", 2), _f(t, "height", 2); s = _f(t, "cell", 0.25)   # scene size of one unit
    L, B, Hh = l * s, b * s, h * s
    if kind == "cube":
        b = h = l; B = Hh = L
    out: List[Obj] = []
    col = t.get("color", "#9ec1ea")
    if kind in ("cube", "cuboid"):
        ua = t.get("unfold_at")
        if ua is None:
            if t.get("fill_at") is not None:   # an outline box filling with unit cubes
                fa = float(t["fill_at"]); n = 0; per_layer = int(l) * int(b)
                out.append({"type": "box", "id": f"{gid}_box", "size": _p(L, Hh, B), "position": _p(0, Hh / 2, 0), "material": _mat(col, opacity=0.18)})
                for z in range(int(h)):
                    for i in range(int(l)):
                        for j in range(int(b)):
                            out.append(_box(f"{gid}_u{n}", [s * 0.94, s * 0.94, s * 0.94], [-L / 2 + s * (i + 0.5), s * (z + 0.5), -B / 2 + s * (j + 0.5)], "#ffb02e",
                                            **_appear(fa + 0.6 * z + 0.02 * (i * int(b) + j), "pop", 0.2)))
                            n += 1
                out.append(_label(f"{gid}_vol", t.get("label", f"volume = {_num(l)} × {_num(b)} × {_num(h)} = {_num(l * b * h)} {un}³"), [0, Hh + 0.35, 0], fa + 0.6 * h + 0.4, size=0.17, color="good"))
            else:
                out.append({"type": "box", "id": f"{gid}_box", "size": _p(L, Hh, B), "position": _p(0, Hh / 2, 0), "material": _mat(col)})
        else:   # the net: bottom on the floor, four sides hinged on its edges, the top hinged on the back side
            ua = float(ua); dur = _f(t, "dur", 1.5)
            k = lambda deg: f"mix({deg},0,smooth({_r(ua)},{_r(ua + dur)},t))"
            face = lambda fid, w, d, c: {"type": "box", "id": fid, "size": _p(w, 0.01, d), "material": _mat(c), "position": [0, 0, 0]}
            out.append({**face(f"{gid}_bottom", L, B, col), "position": [0, 0.005, 0]})
            out.append({"type": "group", "id": f"{gid}_front_h", "position": _p(0, 0, B / 2), "rotation": [k(-90), 0, 0], "children": [{**face(f"{gid}_front", L, Hh, "#ffb02e"), "position": _p(0, 0, Hh / 2)}]})
            out.append({"type": "group", "id": f"{gid}_back_h", "position": _p(0, 0, -B / 2), "rotation": [k(90), 0, 0], "children": [
                {**face(f"{gid}_back", L, Hh, "#ffb02e"), "position": _p(0, 0, -Hh / 2)},
                {"type": "group", "id": f"{gid}_top_h", "position": _p(0, 0, -Hh), "rotation": [k(90), 0, 0], "children": [{**face(f"{gid}_top", L, B, col), "position": _p(0, 0, -B / 2)}]}]})
            out.append({"type": "group", "id": f"{gid}_left_h", "position": _p(-L / 2, 0, 0), "rotation": [0, 0, k(-90)], "children": [{**face(f"{gid}_left", Hh, B, "#17b978"), "position": _p(-Hh / 2, 0, 0)}]})
            out.append({"type": "group", "id": f"{gid}_right_h", "position": _p(L / 2, 0, 0), "rotation": [0, 0, k(90)], "children": [{**face(f"{gid}_right", Hh, B, "#17b978"), "position": _p(Hh / 2, 0, 0)}]})
            area = 2 * (l * b + b * h + l * h)
            out.append(_label(f"{gid}_tsa", t.get("label", f"surface area = 2(lb + bh + lh) = {_num(area)} {un}²"), [0, 0.5, B / 2 + Hh + 0.2], ua + dur + 0.3, size=0.16, color="good"))
        out.append(_label(f"{gid}_ll", f"l = {_num(l)} {un}", [0, 0.02, B / 2 + 0.2], None, size=0.12, color="ink"))
        out.append(_label(f"{gid}_bl", f"b = {_num(b)} {un}", [L / 2 + 0.3, 0.02, 0], None, size=0.12, color="ink"))
        if ua is None:
            out.append(_label(f"{gid}_hl", f"h = {_num(h)} {un}", [-L / 2 - 0.3, Hh / 2, B / 2], None, size=0.12, color="ink"))
        return out
    r = _f(t, "radius", 1) * s
    if kind == "cylinder":
        out.append({"type": "cylinder", "id": f"{gid}_body", "radius": _r(r), "height": _r(Hh), "position": _p(0, Hh / 2, 0), "material": _mat(col)})
        if t.get("unroll_at") is not None:   # its curved surface is a rectangle 2*pi*r by h; the two ends are circles
            ua = float(t["unroll_at"]); W = 2 * math.pi * r
            out.append({"type": "box", "id": f"{gid}_curved", "size": _p(W, Hh, 0.01), "position": _p(0, Hh / 2 + 0.05, -r - 0.3), "material": _mat("#ffb02e"), **_appear(ua, "fade", 0.6)})
            out.append(_label(f"{gid}_csa", t.get("label", f"curved surface = 2πrh = {_num(round(2 * math.pi * _f(t, 'radius', 1) * h, 2))} {un}²"), [0, Hh + 0.4, -r - 0.3], ua + 0.8, size=0.15, color="good"))
        out.append(_label(f"{gid}_rl", f"r = {_num(_f(t, 'radius', 1))} {un}", [0, Hh + 0.12, r + 0.1], None, size=0.12, color="ink"))
        out.append(_label(f"{gid}_hl", f"h = {_num(h)} {un}", [r + 0.35, Hh / 2, 0], None, size=0.12, color="ink"))
    elif kind == "cone":
        out.append({"type": "cone", "id": f"{gid}_body", "radius": _r(r), "height": _r(Hh), "position": _p(0, Hh / 2, 0), "material": _mat(col)})
        out.append(_label(f"{gid}_vl", t.get("label", f"volume = ⅓πr²h = {_num(round(math.pi * _f(t, 'radius', 1) ** 2 * h / 3, 2))} {un}³"), [0, Hh + 0.3, 0], _f(t, "label_at", 1.0), size=0.15, color="good"))
    else:
        out.append({"type": "sphere", "id": f"{gid}_body", "radius": _r(r), "position": _p(0, r, 0), "material": _mat(col)})
        out.append(_label(f"{gid}_vl", t.get("label", f"volume = 4/3 πr³ = {_num(round(4 / 3 * math.pi * _f(t, 'radius', 1) ** 3, 2))} {un}³"), [0, 2 * r + 0.3, 0], _f(t, "label_at", 1.0), size=0.15, color="good"))
    return out


MOVES = {"shape_2d": shape_2d, "rearrange": rearrange, "symmetry": symmetry, "circle_parts": circle_parts, "unit_circle": unit_circle, "solid": solid}
DOCS = {
    "shape_2d": "kind triangle|right_triangle|rectangle|square|parallelogram|rhombus|trapezium|regular (sides_count) or points [[x,y],...]; width, height; names (vertex letters); sides [labels] or unit (true lengths, unit_name); angles true (arcs, degrees, triangle sum); altitude (vertex index) with base; diagonals [[i,k]]; highlight [{side|angle: i, at, until}]; label",
    "rearrange": "kind triangle_half_rectangle | parallelogram_to_rectangle | circle_to_rectangle (sectors) | pythagoras (3-4-5 unit squares); base, height, radius; at, dur; label: cut-and-move proofs of area formulas and Pythagoras",
    "symmetry": "kind (regular with sides_count, rectangle, rhombus, ...), at, dur, label: one half folds over the mirror line onto the other",
    "circle_parts": "parts [centre, radius, diameter, chord, arc, sector, tangent] drawn and named in order; radius, at, step",
    "unit_circle": "degrees, at, dur: the angle sweeps; cos (horizontal) and sin (vertical) legs with their true values",
    "solid": "kind cube|cuboid|cylinder|cone|sphere; length, breadth, height, radius (units), unit_name; unfold_at (cube/cuboid net opens, surface area), fill_at (unit cubes fill, volume), unroll_at (cylinder curved surface as a rectangle)",
}
WRITER_MENU = {
    "shape_2d": "any triangle or quadrilateral or polygon with named vertices, true side lengths, angle arcs and degrees (angle sum), an altitude, diagonals, parts lighting up",
    "rearrange": "cut-and-move proofs: a triangle is half a rectangle, a parallelogram becomes a rectangle, a circle's sectors become a rectangle (πr²), Pythagoras with unit squares",
    "symmetry": "a shape folding along its line of symmetry",
    "circle_parts": "a circle with centre, radius, diameter, chord, arc, sector and tangent drawn and named in turn",
    "unit_circle": "an angle on the unit circle with its sin and cos shown as lengths with true values",
    "solid": "a cube, cuboid, cylinder, cone or sphere with dimensions; a box unfolding into its net (surface area), filling with unit cubes (volume), a cylinder's curved surface unrolled",
}
