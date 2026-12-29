"""Teaching kit: ready-made, exact teaching pieces for maths, chemistry, physics and biology.

Each function takes the designer's `teach` object (`{"type": "teach", "move": "<name>", "id": ..., ...}`) and returns real
scene objects (boxes, extrusions, curves, particles, flows, labels...) with ids `<id>_<part>`, timed reveals and motions.
Geometry that must be right (fraction parts, number-line positions, lens images, pH colours) is computed here in code, so
the picture is correct by construction. Diagram pieces stand in the x-y plane facing the camera (+z), centred on the
group's position, about 2 units wide; set `scale` on the teach object to resize.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

Obj = Dict[str, Any]
PALE = "#f4efe6"
LENS = {"color": "#9fd0ff", "opacity": 0.55, "roughness": 0.05, "doubleSided": True}
GLASS = {"color": "#e8f3ff", "opacity": 0.28, "transmission": 0.6, "roughness": 0.05, "doubleSided": True}


# ------------------------------------------------------------------ small helpers
def _r(x: float) -> float:
    return round(float(x), 4)


def _p(*v: float) -> List[float]:
    return [_r(x) for x in v]


def _mat(color: str, **kw: Any) -> Dict[str, Any]:
    m = {"preset": "matte", "color": color}
    m.update(kw)
    return m


def _appear(at: Optional[float], style: str = "fade", dur: float = 0.35) -> Dict[str, Any]:
    return {"appear": {"at": _r(at), "duration": dur, "style": style}} if at is not None and at > 0 else {}


def _vanish(at: Optional[float], dur: float = 0.3) -> Dict[str, Any]:
    return {"vanish": {"at": _r(at), "duration": dur}} if at is not None else {}


def _label(oid: str, text: Any, pos: Sequence[float], at: Optional[float] = None, size: float = 0.17, color: str = "ink",
           until: Optional[float] = None, **kw: Any) -> Obj:
    o = {"type": "label", "id": oid, "text": str(text), "size": size, "color": color, "position": _p(*pos)}
    o.update(_appear(at, "pop", 0.3)); o.update(_vanish(until)); o.update(kw)
    return o


def _box(oid: str, size: Sequence[float], pos: Sequence[float], color: str, **kw: Any) -> Obj:
    o = {"type": "box", "id": oid, "size": _p(*size), "position": _p(*pos), "material": _mat(color)}
    o.update(kw)
    return o


def _seg(oid: str, a: Sequence[float], b: Sequence[float], color: str = "ink", width: float = 3, **kw: Any) -> Obj:
    """A straight line drawn as a curve through two points."""
    o = {"type": "curve", "id": oid, "points": [_p(*a), _p(*b)], "color": color, "width": width}
    o.update(kw)
    return o


def _draw(at: float, dur: float = 0.6) -> str:
    return f"clamp((t-{_r(at)})/{_r(max(0.05, dur))},0,1)"


def _num(v: float) -> str:
    return str(int(round(v))) if abs(v - round(v)) < 1e-6 else f"{v:g}"


def _f(t: Dict[str, Any], k: str, d: float) -> float:
    return float(t.get(k, d))


def _arc(r0: float, r1: float, a0: float, a1: float, n: int = 28) -> List[List[float]]:
    """Polygon of an annular sector (r0 = 0: a pie wedge); angles in radians."""
    out = [[_r(r1 * math.cos(a0 + (a1 - a0) * k / n)), _r(r1 * math.sin(a0 + (a1 - a0) * k / n))] for k in range(n + 1)]
    if r0 <= 1e-6:
        return out + [[0.0, 0.0]]
    return out + [[_r(r0 * math.cos(a1 - (a1 - a0) * k / n)), _r(r0 * math.sin(a1 - (a1 - a0) * k / n))] for k in range(n + 1)]


def _callouts(gid: str, items: List[Dict[str, Any]], half_w: float, default_at: float, step: float = 0.6, size: float = 0.15) -> List[Obj]:
    """Labels outside a diagram with leader lines to their points; left or right by the point's side, spaced so they never collide."""
    out: List[Obj] = []
    sides = {"l": [], "r": []}
    for k, c in enumerate(items):
        pt = [float(v) for v in (list(c.get("point", [0, 0, 0])) + [0, 0, 0])[:3]]
        side = c.get("side") or ("l" if pt[0] < 0 else "r")
        sides["l" if side.startswith("l") else "r"].append((k, c, pt))
    for side, lst in sides.items():
        lst.sort(key=lambda e: -e[2][1])
        gap = max(0.26, size * 1.9)
        ys = [lst[0][2][1] if lst else 0]
        for _, _, pt in lst[1:]:
            ys.append(min(pt[1], ys[-1] - gap))
        sx = (-1 if side == "l" else 1) * (half_w + 0.35)
        for (k, c, pt), y in zip(lst, ys):
            at = float(c.get("at", default_at + step * k))
            out.append(_seg(f"{gid}_lead{k}", [sx * 0.86, y, pt[2]], pt, color="ink", width=2, draw=_draw(at, 0.35)))
            out.append({"type": "sphere", "id": f"{gid}_dot{k}", "radius": 0.022, "position": _p(*pt), "material": _mat("#16213a"), **_appear(at, "pop", 0.2)})
            out.append(_label(f"{gid}_c{k}", c.get("text", ""), [sx + (-1 if side == "l" else 1) * 0.1 * len(str(c.get("text", ""))) * size / 0.3, y, pt[2]], at + 0.2, size=size))
    return out


# ------------------------------------------------------------------ MATHS
def fraction_shape(t: Dict[str, Any]) -> List[Obj]:
    """A circle (roti, pizza), rectangle (chocolate, field) or bar cut into equal parts with some shaded, in stages
    (1/2 -> 2/4 -> 3/6), each with its fraction label and an optional note such as "x2"."""
    gid, shape = t["id"], t.get("shape", "circle")
    stages = t.get("stages") or [{"parts": t.get("parts", 4), "shaded": t.get("shaded", 1), "at": t.get("at", 0.6), "label": t.get("label")}]
    color, base = t.get("color", "accent"), t.get("base", PALE)
    R = _f(t, "radius", 0.7); Wd = _f(t, "width", 2.0 if shape == "bar" else 1.6); Ht = _f(t, "height", 0.36 if shape == "bar" else 1.0)
    out: List[Obj] = []
    first = float(stages[0].get("at", 0.6))
    whole = ({"type": "cylinder", "radius": R, "height": 0.05, "rotation": [90, 0, 0], "position": [0, 0, 0]} if shape == "circle"
             else {"type": "box", "size": _p(Wd, Ht, 0.05), "position": [0, 0, 0]})
    out.append({**whole, "id": f"{gid}_whole", "material": _mat(base), **_vanish(first)})
    lab_y = -(R if shape == "circle" else Ht / 2) - 0.32
    for j, s in enumerate(stages):
        n, k = max(1, int(s.get("parts", 2))), max(0, int(s.get("shaded", 0)))
        at = float(s.get("at", first + 1.6 * j)); nxt = float(stages[j + 1]["at"]) if j + 1 < len(stages) and "at" in stages[j + 1] else (first + 1.6 * (j + 1) if j + 1 < len(stages) else None)
        shade_at = at + float(s.get("shade_after", 0.5))
        for q in range(n):
            if shape == "circle":
                gap = 0.07   # radians: the cuts must read at a glance
                a1 = math.pi / 2 - 2 * math.pi * q / n - gap / 2; a0 = math.pi / 2 - 2 * math.pi * (q + 1) / n + gap / 2
                geo = {"type": "extrude", "shape": _arc(0, R, a0, a1), "depth": 0.05}
                geo_s = {"type": "extrude", "shape": _arc(0, R * 0.995, a0, a1), "depth": 0.05}
                pos, pos_s = [0, 0, -0.025], [0, 0, 0.012]
            else:
                w = Wd / n; x = -Wd / 2 + w * (q + 0.5)
                geo = {"type": "box", "size": _p(w - 0.05, Ht, 0.05)}; geo_s = {"type": "box", "size": _p(w - 0.05, Ht, 0.05)}
                pos, pos_s = [x, 0, 0], [x, 0, 0.012]
            out.append({**geo, "id": f"{gid}_s{j}_p{q}", "position": _p(*pos), "material": _mat(base), **_appear(at, "pop", 0.25), **_vanish(nxt)})
            if q < k:
                out.append({**geo_s, "id": f"{gid}_s{j}_sh{q}", "position": _p(*pos_s), "material": _mat(color), **_appear(shade_at + 0.08 * q, "pop", 0.25), **_vanish(nxt)})
        text = s.get("label") or (f"{k}/{n}" if k else f"{n} equal parts")
        out.append(_label(f"{gid}_s{j}_label", text, [0, lab_y, 0.05], shade_at + 0.1 * k + 0.2, size=0.3, color="ink", until=nxt))
        if s.get("note"):
            out.append(_label(f"{gid}_s{j}_note", s["note"], [Wd / 2 + 0.45 if shape != "circle" else R + 0.45, 0.1, 0.05], at, size=0.26, color="warn", until=nxt))
    return out


def number_line(t: Dict[str, Any]) -> List[Obj]:
    """Number line with ticks and numbers, marked points that pop in, and jumps drawn as arcs (adding, counting on, fractions)."""
    gid, a, b = t["id"], _f(t, "from", 0), _f(t, "to", 10)
    step = _f(t, "step", 1); L = _f(t, "length", 2.6); at0 = _f(t, "at", 0.3)
    den = int(t.get("fractions", 0) or 0)
    X = lambda v: -L / 2 + L * (v - a) / (b - a)
    out: List[Obj] = [_box(f"{gid}_line", [L + 0.2, 0.03, 0.03], [0, 0, 0], "#16213a", **_appear(at0, "fade")),
                      {"type": "cone", "id": f"{gid}_end", "radius": 0.05, "height": 0.12, "rotation": [0, 0, -90], "position": _p(L / 2 + 0.15, 0, 0), "material": _mat("#16213a"), **_appear(at0, "fade")}]
    n = int(round((b - a) / step))
    every = max(1, int(round(_f(t, "label_every", step) / step)))
    for i in range(n + 1):
        v = a + i * step
        out.append(_box(f"{gid}_tick{i}", [0.02, 0.12, 0.03], [X(v), 0, 0], "#16213a", **_appear(at0, "fade")))
        if i % every == 0:
            txt = (f"{int(round(v * den))}/{den}" if den and abs(v * den - round(v * den)) < 1e-6 and abs(v - round(v)) > 1e-6 else _num(v))
            out.append(_label(f"{gid}_n{i}", txt, [X(v), -0.2, 0], at0, size=0.14, color="muted"))
    for k, m in enumerate(t.get("marks") or []):
        v, at = float(m["value"]), float(m.get("at", at0 + 0.6 + 0.6 * k))
        out.append({"type": "sphere", "id": m.get("id", f"{gid}_mark{k}"), "radius": 0.065, "position": _p(X(v), 0, 0.02), "material": _mat(m.get("color", "warn")), **_appear(at, "pop", 0.3), "do": [{"pulse": 0.25, "at": _r(at + 0.3)}]})
        if m.get("label"):
            out.append(_label(f"{gid}_markl{k}", m["label"], [X(v), 0.26, 0], at + 0.1, size=0.17, color=m.get("color", "warn")))
    for k, j in enumerate(t.get("jumps") or []):
        v0, v1, at = float(j["from"]), float(j["to"]), float(j.get("at", at0 + 1 + 0.8 * k)); h = _f(j, "height", 0.35 + 0.05 * abs(v1 - v0) / max(step, 1e-6) ** 0.5)
        x0, x1 = X(v0), X(v1)
        out.append({"type": "curve", "id": f"{gid}_jump{k}", "x": f"{_r(x0)}+({_r(x1 - x0)})*u", "y": f"{_r(h)}*sin(pi*u)", "z": "0.02", "color": j.get("color", "primary"), "width": 4, "draw": _draw(at, 0.55)})
        out.append({"type": "cone", "id": f"{gid}_jumph{k}", "radius": 0.04, "height": 0.1, "rotation": [0, 0, 180], "position": _p(x1, 0.07, 0.02), "material": _mat("#2f7bff"), **_appear(at + 0.5, "pop", 0.2)})
        if j.get("label"):
            out.append(_label(f"{gid}_jumpl{k}", j["label"], [(x0 + x1) / 2, h + 0.15, 0], at + 0.3, size=0.15, color=j.get("color", "primary")))
    return out


def area_grid(t: Dict[str, Any]) -> List[Obj]:
    """Unit squares in rows and columns, filled square by square (area by counting); optional half-triangle shading (area of a triangle)."""
    gid, cols, rows = t["id"], max(1, int(t.get("cols", 4))), max(1, int(t.get("rows", 3)))
    s = _f(t, "cell", min(2.0 / cols, 1.6 / rows)); at0 = _f(t, "at", 0.3)
    W, H = cols * s, rows * s
    pos = lambda c, r: [-W / 2 + s * (c + 0.5), -H / 2 + s * (r + 0.5)]
    out: List[Obj] = []
    for r in range(rows):
        for c in range(cols):
            out.append(_box(f"{gid}_c{r}_{c}", [s * 0.93, s * 0.93, 0.03], [*pos(c, r), 0], PALE, **_appear(at0 + 0.02 * (r * cols + c), "pop", 0.2)))
    k0 = 0
    for f_i, fl in enumerate(t.get("fill") or []):
        n, at, st = int(fl.get("count", cols * rows)), float(fl.get("at", at0 + 1.0)), float(fl.get("step", min(0.12, 2.0 / max(1, int(fl.get("count", cols * rows))))))
        for q in range(n):
            idx = k0 + q
            if idx >= cols * rows:
                break
            r, c = divmod(idx, cols)
            out.append(_box(f"{gid}_f{f_i}_{q}", [s * 0.93, s * 0.93, 0.03], [*pos(c, r), 0.02], fl.get("color", "primary"), **_appear(at + st * q, "pop", 0.18)))
        if fl.get("label"):
            out.append(_label(f"{gid}_fl{f_i}", fl["label"], [0, H / 2 + 0.28 + 0.3 * f_i, 0.05], at + st * n + 0.2, size=0.24, color=fl.get("color", "primary")))
        k0 += n
    if t.get("triangle"):
        tr = t["triangle"] if isinstance(t["triangle"], dict) else {}
        at = float(tr.get("at", at0 + 1.5))
        out.append({"type": "extrude", "id": f"{gid}_tri", "shape": [_p(-W / 2, -H / 2), _p(W / 2, -H / 2), _p(-W / 2, H / 2)], "depth": 0.02, "position": [0, 0, 0.04],
                    "material": _mat(tr.get("color", "#ff6aa2"), opacity=0.7), **_appear(at, "fade", 0.5)})
        if tr.get("label"):
            out.append(_label(f"{gid}_tril", tr["label"], [-W / 6, -H / 6, 0.08], at + 0.5, size=0.2, color="ink"))
    out.append(_label(f"{gid}_w", t.get("width_label", f"{cols}"), [0, -H / 2 - 0.2, 0], at0 + 0.4, size=0.17, color="muted"))
    out.append(_label(f"{gid}_h", t.get("height_label", f"{rows}"), [-W / 2 - 0.22, 0, 0], at0 + 0.4, size=0.17, color="muted"))
    if t.get("label"):
        out.append(_label(f"{gid}_label", t["label"], [0, -H / 2 - 0.5, 0.05], float(t.get("label_at", at0 + 2.2)), size=0.26, color="good"))
    return out


def working(t: Dict[str, Any]) -> List[Obj]:
    """A small chalkboard on which a worked sum appears line by line (the last line, the answer, in green)."""
    gid, lines = t["id"], t.get("lines") or t.get("steps") or []
    at0, step, sz = _f(t, "at", 0.4), _f(t, "step", 1.0), _f(t, "size", 0.2)
    W = _f(t, "width", max(1.6, 0.13 * sz / 0.2 * max([len(str(l.get("text", l) if isinstance(l, dict) else l)) for l in lines] or [8]) + 0.5))
    H = 0.35 + len(lines) * sz * 1.7
    out: List[Obj] = [_box(f"{gid}_board", [W, H, 0.04], [0, 0, -0.03], t.get("board", "#24413a"), bevel=0.02)]
    for k, l in enumerate(lines):
        d = l if isinstance(l, dict) else {"text": l}
        y = H / 2 - 0.25 - k * sz * 1.7
        last = k == len(lines) - 1
        out.append(_label(f"{gid}_l{k}", d["text"], [0, y, 0.02], float(d.get("at", at0 + step * k)), size=sz, color=d.get("color", "good" if last else "#ffffff"),
                          autosize=False))   # lines on a board are one layout: they never grow into each other or wander off in order
    return out


def angle(t: Dict[str, Any]) -> List[Obj]:
    """An angle that opens from `start` (default 0) to its size, with a filled wedge, its arc and its measure (and the name of the
    kind of angle if given). `clock`: drawn on a clock dial (numbers, ticks), the fixed hand at 12 and the moving hand turning
    clockwise; `hours` sets the size as hours past 12 (30 degrees each). `reference`: a faint wedge of that size to compare with."""
    gid, L = t["id"], _f(t, "arm", 1.2)
    clock = bool(t.get("clock"))
    if isinstance(t.get("angles"), list) and t["angles"]:   # several angles side by side, opening one after another
        subs, out = t["angles"], []
        base = {k: v for k, v in t.items() if k not in ("angles", "slide_at", "id", "label", "name", "fit_label", "stagger")}
        widths = [(_f({**base, **a}, "arm", L) * (2.6 if (a.get("clock", clock)) else 1.7)) for a in subs]
        x, xs = -sum(widths) / 2, []
        for w in widths:
            xs.append(x + w / 2); x += w
        slide = t.get("slide_at")
        for k, a in enumerate(subs):
            sub = {**base, **({"color": "#e0303a", "fill_color": "#ff6aa2"} if slide is not None and k else {}), **a, "id": f"{gid}_{k}"}
            sub.setdefault("at", _f(t, "at", 0.5) + _f(t, "stagger", 0.6) * k)
            arm = _f(sub, "arm", L); ox = 0 if sub.get("clock") else -arm / 2   # a plain angle's vertex sits left of its middle
            kids = angle(sub)
            if slide is not None and k:   # once on top of the first, its own measure would sit on the first one's
                for c in kids:
                    if c.get("id") == f"{gid}_{k}_deg":
                        c.update(_vanish(float(slide)))
            g: Obj = {"type": "group", "id": f"{gid}_g{k}", "position": _p(xs[k] + ox, 0, 0.0), "children": kids}
            if slide is not None and k:   # slide this angle onto the first: vertex on vertex, arm on arm
                g["do"] = [{"move": _p(xs[0] + (0 if subs[0].get("clock", clock) else -_f({**base, **subs[0]}, "arm", L) / 2), 0, 0.05 * k), "at": _r(float(slide)), "dur": 1.0}]
            out.append(g)
        if slide is not None and t.get("fit_label", "same angle: they fit exactly"):
            out.append(_label(f"{gid}_fit", t.get("fit_label", "same angle: they fit exactly"), [0, -0.55, 0.06], float(slide) + 1.1, size=0.2, color="good"))
        return out
    deg = _f(t, "hours", 0) * 30 if t.get("hours") is not None else _f(t, "degrees", 60)
    d0 = _f(t, "start", 0)
    at, dur = _f(t, "at", 0.5), _f(t, "dur", 1.2)
    th = f"(mix({_r(d0)},{_r(deg)},smooth({_r(at)},{_r(at + dur)},t)))"
    R = L * 1.12          # clock dial radius; its hands stop short of the numbers
    if clock:
        L = R * 0.66
    rad, W = (0.36 if clock else 0.35), L * (0.9 if clock else 0.62)
    # angle a measured counterclockwise from +x, or clockwise from 12 on a clock
    P = (lambda r, a: [r * math.sin(a), r * math.cos(a)]) if clock else (lambda r, a: [r * math.cos(a), r * math.sin(a)])
    ex = (lambda r, a: (f"{r}*sin({a})", f"{r}*cos({a})")) if clock else (lambda r, a: (f"{r}*cos({a})", f"{r}*sin({a})"))
    arm = (lambda oid, c: _box(oid, [0.08, L, 0.04], [0, L / 2, 0.02], c)) if clock else (lambda oid, c: _box(oid, [L, 0.04, 0.03], [L / 2, 0, 0.02], c))
    out: List[Obj] = []
    if clock:
        out.append({"type": "cylinder", "id": f"{gid}_dial", "radius": _r(R), "height": 0.04, "rotation": [90, 0, 0], "position": [0, 0, -0.04], "material": _mat("#fbf7ec")})
        out.append({"type": "curve", "id": f"{gid}_rim", "x": f"{_r(R)}*cos(2*pi*u)", "y": f"{_r(R)}*sin(2*pi*u)", "z": "0", "color": "ink", "width": 5})
        for h in range(12):
            a = math.radians(h * 30)
            out.append(_seg(f"{gid}_tk{h}", P(R * 0.9, a) + [0.0], P(R * 0.98, a) + [0.0], color="ink", width=4 if h % 3 == 0 else 2))
            out.append(_label(f"{gid}_n{h}", str(h or 12), P(R * 0.78, a) + [0.01], None, size=_r(0.15 * min(1.0, R / 1.34)), color="ink", autosize=False))   # dial numbers scale with the dial
    if t.get("reference"):
        rx, ry = ex(_r(W), f"u*{_r(float(t['reference']))}*pi/180")
        out.append({"type": "surface", "id": f"{gid}_ref", "x": rx.replace(f"{_r(W)}*", f"v*{_r(W)}*", 1), "y": ry.replace(f"{_r(W)}*", f"v*{_r(W)}*", 1), "z": "0.005",
                    "uRange": [0, 1], "vRange": [0, 1], "resolution": [32, 2], "material": {"preset": "glow", "color": "#ffd34d", "opacity": 0.3, "doubleSided": True}})
    if t.get("fill", True):
        fx, fy = ex(_r(W), f"u*{th}*pi/180")
        out.append({"type": "surface", "id": f"{gid}_fill", "x": fx.replace(f"{_r(W)}*", f"v*{_r(W)}*", 1), "y": fy.replace(f"{_r(W)}*", f"v*{_r(W)}*", 1), "z": "0.01",
                    "uRange": [0, 1], "vRange": [0, 1], "resolution": [48, 2], "material": {"preset": "glow", "color": t.get("fill_color", "warn"), "opacity": 0.6 if clock else 0.45, "doubleSided": True}})
    ax, ay = ex(rad, f"u*{th}*pi/180")
    out += [arm(f"{gid}_arm0", "#16213a"),
            {"type": "sphere", "id": f"{gid}_vertex", "radius": 0.05, "position": [0, 0, 0.03], "material": _mat("#16213a")},
            {"type": "group", "id": f"{gid}_arm1g", "rotation": [0, 0, f"(-{th})" if clock else th], "children": [arm(f"{gid}_arm1", t.get("color", "#e0303a" if clock else "primary"))]},
            {"type": "curve", "id": f"{gid}_arc", "x": ax, "y": ay, "z": "0.025", "color": "warn", "width": 4}]
    mid = math.radians(deg / 2)
    lp = P(rad + 0.28, mid)
    out.append(_label(f"{gid}_deg", t.get("label", f"{_num(deg)}°"), [lp[0], lp[1], 0.04], at + dur, size=_f(t, "size", 0.22), color="warn"))
    if t.get("name"):
        out.append(_label(f"{gid}_name", t["name"], [0, -R - 0.25, 0.04] if clock else [L * 0.45, -0.3, 0.03], at + dur + 0.3, size=0.22, color="ink"))
    return out


def measure(t: Dict[str, Any]) -> List[Obj]:
    """A length marking between two points: double-headed arrow, end stops and the length written beside it."""
    gid = t["id"]; a = [float(v) for v in t["from"]]; b = [float(v) for v in t["to"]]
    at = _f(t, "at", 0.5); off = _f(t, "offset", 0.15)
    d = [b[0] - a[0], b[1] - a[1]]; ln = math.hypot(*d) or 1; nrm = [-d[1] / ln * off, d[0] / ln * off]
    A = [a[0] + nrm[0], a[1] + nrm[1], (a[2] if len(a) > 2 else 0) + 0.03]; B = [b[0] + nrm[0], b[1] + nrm[1], (b[2] if len(b) > 2 else 0) + 0.03]
    M = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2, A[2]]
    col = t.get("color", "#ff4d4d")
    out = [{"type": "arrow", "id": f"{gid}_a", "from": _p(*M), "to": _p(*A), "color": col, "thickness": 0.012, **_appear(at, "fade")},
           {"type": "arrow", "id": f"{gid}_b", "from": _p(*M), "to": _p(*B), "color": col, "thickness": 0.012, **_appear(at, "fade")}]
    out.append(_label(f"{gid}_label", t.get("label", ""), [M[0] + nrm[0] * 2.2, M[1] + nrm[1] * 2.2, M[2]], at + 0.3, size=_f(t, "size", 0.17), color=col))
    return out


def coordinate_plane(t: Dict[str, Any]) -> List[Obj]:
    """Axes with a light grid and numbers, points that pop in with labels, segments between points and a plotted curve y = f(X)."""
    gid = t["id"]; x0, x1 = [float(v) for v in t.get("x", [-5, 5])]; y0, y1 = [float(v) for v in t.get("y", [-5, 5])]
    W, H, st, at0 = _f(t, "width", 2.2), _f(t, "height", 2.2), _f(t, "step", 1), _f(t, "at", 0.3)
    X = lambda v: -W / 2 + W * (v - x0) / (x1 - x0); Y = lambda v: -H / 2 + H * (v - y0) / (y1 - y0)
    ox, oy = X(min(max(0, x0), x1)), Y(min(max(0, y0), y1))
    out: List[Obj] = [{"type": "arrow", "id": f"{gid}_xaxis", "from": _p(-W / 2 - 0.05, oy, 0), "to": _p(W / 2 + 0.15, oy, 0), "color": "ink", "thickness": 0.01},
                      {"type": "arrow", "id": f"{gid}_yaxis", "from": _p(ox, -H / 2 - 0.05, 0), "to": _p(ox, H / 2 + 0.15, 0), "color": "ink", "thickness": 0.01},
                      _label(f"{gid}_xl", t.get("xlabel", "x"), [W / 2 + 0.25, oy - 0.12, 0], None, size=0.16, color="ink"),
                      _label(f"{gid}_yl", t.get("ylabel", "y"), [ox + 0.15, H / 2 + 0.25, 0], None, size=0.16, color="ink")]
    k = 0
    v = math.ceil(x0 / st) * st
    while v <= x1 + 1e-9:
        if abs(v) > 1e-9:
            out.append(_seg(f"{gid}_gx{k}", [X(v), -H / 2, -0.01], [X(v), H / 2, -0.01], color="#c9d3e3", width=1))
            out.append(_label(f"{gid}_nx{k}", _num(v), [X(v), oy - 0.14, 0], None, size=0.11, color="muted"))
        v += st; k += 1
    v = math.ceil(y0 / st) * st
    while v <= y1 + 1e-9:
        if abs(v) > 1e-9:
            out.append(_seg(f"{gid}_gy{k}", [-W / 2, Y(v), -0.01], [W / 2, Y(v), -0.01], color="#c9d3e3", width=1))
            out.append(_label(f"{gid}_ny{k}", _num(v), [ox - 0.14, Y(v), 0], None, size=0.11, color="muted"))
        v += st; k += 1
    for i, pt in enumerate(t.get("points") or []):
        at = float(pt.get("at", at0 + 0.8 + 0.6 * i)); px, py = X(float(pt["x"])), Y(float(pt["y"]))
        out.append({"type": "sphere", "id": pt.get("id", f"{gid}_pt{i}"), "radius": 0.05, "position": _p(px, py, 0.03), "material": _mat(pt.get("color", "warn")), **_appear(at, "pop", 0.25)})
        if pt.get("guides", True):
            out.append(_seg(f"{gid}_gdx{i}", [px, py, 0.01], [px, oy, 0.01], color="#ff4d4d", width=2, dashed=True, draw=_draw(at, 0.4)))
            out.append(_seg(f"{gid}_gdy{i}", [px, py, 0.01], [ox, py, 0.01], color="#ff4d4d", width=2, dashed=True, draw=_draw(at, 0.4)))
        out.append(_label(f"{gid}_ptl{i}", pt.get("label", f"({_num(float(pt['x']))}, {_num(float(pt['y']))})"), [px + 0.05, py + 0.17, 0.03], at + 0.2, size=0.14, color=pt.get("color", "warn")))
    for i, sgm in enumerate(t.get("segments") or []):
        a, b = sgm["from"], sgm["to"]; at = float(sgm.get("at", at0 + 2))
        out.append(_seg(f"{gid}_seg{i}", [X(a[0]), Y(a[1]), 0.02], [X(b[0]), Y(b[1]), 0.02], color=sgm.get("color", "primary"), width=4, draw=_draw(at, 0.6)))
    if t.get("plot"):
        pl = t["plot"] if isinstance(t["plot"], dict) else {"y": t["plot"]}
        at = float(pl.get("at", at0 + 1)); dur = float(pl.get("dur", 1.5))
        Xu = f"({_r(x0)}+({_r(x1 - x0)})*u)"
        expr = _sub_var(str(pl["y"]), "X", Xu)
        out.append({"type": "curve", "id": f"{gid}_plot", "x": f"{_r(-W / 2)}+{_r(W)}*u", "y": f"clamp({_r(-H / 2)}+{_r(H)}*(({expr})-({_r(y0)}))/{_r(y1 - y0)},{_r(-H / 2 - 0.05)},{_r(H / 2 + 0.05)})", "z": "0.02",
                    "color": pl.get("color", "primary"), "width": 4, "samples": 200, "draw": _draw(at, dur)})
        if pl.get("label"):
            out.append(_label(f"{gid}_plotl", pl["label"], [W / 2 - 0.3, H / 2 - 0.15, 0.03], at + dur, size=0.16, color=pl.get("color", "primary")))
    return out


def _sub_var(expr: str, var: str, repl: str) -> str:
    import re
    return re.sub(rf"(?<![A-Za-z_0-9]){var}(?![A-Za-z_0-9(])", repl, expr)


# ------------------------------------------------------------------ CHEMISTRY
PH_COLOURS = ["#e01f26", "#ee3a23", "#f56b20", "#fba81a", "#fdd615", "#d7e021", "#8ec63f", "#3ab54a", "#0c9d6b", "#0e9db7", "#1e78bd", "#2856a6", "#3b3a95", "#4b2c86", "#5a1f74"]


def beakers(t: Dict[str, Any]) -> List[Obj]:
    """A row of glass beakers with liquids that change colour, bubble, form a settling solid, or take a dipped indicator strip."""
    gid, items = t["id"], t.get("beakers") or [{}]
    gap = _f(t, "spacing", 1.0); R, Hb = 0.22, 0.52
    out: List[Obj] = []
    xs = [(k - (len(items) - 1) / 2) * gap for k in range(len(items))]
    profile = [[_r(R * 0.96), 0], [_r(R), 0.02], [_r(R), Hb], [_r(R * 1.08), Hb + 0.02]]
    for k, (b, x) in enumerate(zip(items, xs)):
        bid = f"{gid}_b{k}"
        level = float(b.get("level", 0.6)); lh = (Hb - 0.04) * level; liq_y = 0.02 + lh / 2
        out.append({"type": "lathe", "id": bid, "profile": profile, "position": _p(x, 0, 0), "material": GLASS})
        changes = [{"at": 0, "color": b.get("liquid", "#cfe8ff")}] + list(b.get("changes") or [])
        for c_i, ch in enumerate(changes):
            nxt = changes[c_i + 1]["at"] if c_i + 1 < len(changes) else None
            o = {"type": "cylinder", "id": f"{bid}_liquid" if c_i == 0 else f"{bid}_liquid{c_i}", "radius": _r(R * 0.93), "height": _r(lh), "position": _p(x, liq_y, 0),
                 "material": {"color": ch["color"], "opacity": float(b.get("opacity", 0.82)), "roughness": 0.15}}
            if c_i:
                o["appear"] = {"at": _r(float(ch["at"])), "duration": 0.7, "style": "fade"}
            if nxt is not None:
                o["vanish"] = {"at": _r(float(nxt) + 0.7), "duration": 0.3}
            out.append(o)
            if c_i and ch.get("label"):
                out.append(_label(f"{bid}_chl{c_i}", ch["label"], [x, Hb + 0.42, 0], float(ch["at"]) + 0.5, size=0.15, color="warn", until=float(changes[c_i + 1]["at"]) if c_i + 1 < len(changes) else None))
        if b.get("bubbles"):
            bb = b["bubbles"] if isinstance(b["bubbles"], dict) else {}
            a0, a1 = float(bb.get("at", 0.5)), float(bb.get("until", 999))
            out.append({"type": "particles", "id": f"{bid}_bubbles", "count": int(bb.get("count", 26)), "position": _p(x, 0.03, 0),
                        "x": f"{_r(R * 0.8)}*(hash(i*3.1)*2-1)", "z": f"{_r(R * 0.8)}*(hash(i*7.7)*2-1)*0.6",
                        "y": f"{_r(lh)}*mod(t*{_r(bb.get('speed', 0.6))}+hash(i*1.3),1)", "radius": "0.012+0.01*hash(i*5.3)",
                        "color": "#ffffff", "visible": f"pulse({_r(a0)},{_r(a1)},t)"})
        if b.get("precipitate"):
            pp = b["precipitate"] if isinstance(b["precipitate"], dict) else {}
            a0 = float(pp.get("at", 1.0))
            out.append({"type": "particles", "id": f"{bid}_solid", "count": int(pp.get("count", 90)), "position": _p(x, 0.03, 0),
                        "x": f"{_r(R * 0.82)}*(hash(i*3.1)*2-1)", "z": f"{_r(R * 0.82)}*(hash(i*7.7)*2-1)*0.6",
                        "y": f"mix({_r(lh * 0.9)}*hash(i*2.9),0.012*hash(i*9.1),smooth({_r(a0)},{_r(a0)}+1.5+hash(i)*1.2,t))",
                        "radius": "0.012", "color": pp.get("color", "#ffffff"), "visible": f"t-{_r(a0)}"})
            if pp.get("label"):
                out.append(_label(f"{bid}_ppl", pp["label"], [x + R + 0.2, 0.08, 0], a0 + 1.6, size=0.13, color="ink"))
        if b.get("strip"):
            sp = b["strip"]; a0 = float(sp.get("at", 1.0)); top = Hb + 0.42
            strip = {"type": "group", "id": f"{bid}_strip", "position": _p(x + 0.05, top, 0.03),
                     "do": [{"move": _p(x + 0.05, liq_y + lh / 2 + 0.02, 0.03), "at": _r(a0), "dur": 0.7},
                            {"move": _p(x + 0.05, top, 0.03), "at": _r(a0 + 1.6), "dur": 0.6}],   # dip, wait, lift out: the wet end shows its colour
                     "children": [{"type": "box", "id": f"{bid}_strip_dry", "size": [0.08, 0.44, 0.012], "position": [0, 0, 0], "material": _mat(sp.get("color", "#f2d34a"))},
                                  {"type": "box", "id": f"{bid}_strip_wet", "size": [0.084, 0.2, 0.014], "position": [0, -0.12, 0.002], "material": _mat(sp.get("to", "#d6332b")),
                                   "appear": {"at": _r(a0 + 0.8), "duration": 0.6, "style": "fade"}}]}
            out.append(strip)
            if sp.get("label"):
                out.append(_label(f"{bid}_stl", sp["label"], [x + 0.05, Hb + 0.85, 0], a0 + 2.2, size=0.14, color="warn"))
        if b.get("label"):
            out.append(_label(f"{bid}_label", b["label"], [x, -0.14 - 0.22 * (k % 2), 0.15], float(b.get("label_at", 0.3)), size=0.12, color="ink"))   # alternate rows: neighbours never collide
    return out


def particle_box(t: Dict[str, Any]) -> List[Obj]:
    """Particles in a glass box as a solid (vibrating in a lattice), liquid (sliding at the bottom) or gas (flying, bouncing);
    `heat_at` turns on a flame and speeds them up smoothly."""
    gid, state = t["id"], t.get("state", "gas")
    W, H, D = _f(t, "width", 1.3), _f(t, "height", 1.0), 0.5
    v0, v1, ha = _f(t, "speed", 0.35), _f(t, "hot_speed", 1.1), t.get("heat_at")
    ph = f"({_r(v0)}*t" + (f"+{_r(v1 - v0)}*max(0,t-{_r(float(ha))})" if ha is not None else "") + ")"
    out: List[Obj] = [{"type": "box", "id": f"{gid}_box", "size": _p(W, H, D), "position": _p(0, H / 2, 0), "material": GLASS}]
    col = t.get("color", "primary"); r = _f(t, "radius", 0.05)
    if state == "solid":
        nx, ny = 6, 5
        amp = f"(0.012+{0.03 if ha is not None else 0}*smooth({_r(float(ha or 0))},{_r(float(ha or 0) + 1.5)},t))"
        out.append({"type": "particles", "id": f"{gid}_p", "count": nx * ny, "position": [0, 0, 0], "radius": r, "color": col,
                    "x": f"{_r(-W * 0.35)}+{_r(W * 0.7 / (nx - 1))}*mod(i,{nx})+{amp}*sin(t*23+i*1.7)",
                    "y": f"{_r(r + 0.04)}+{_r(2 * r + 0.015)}*floor(i/{nx})+{amp}*cos(t*19+i*2.3)", "z": f"{amp}*sin(t*17+i)"})
    else:
        n = int(t.get("count", 40 if state == "gas" else 45)); hh = H * (0.4 if state == "liquid" else 0.9)
        tri = lambda s: f"abs(mod({s},2)-1)"
        out.append({"type": "particles", "id": f"{gid}_p", "count": n, "position": [0, 0, 0], "radius": r, "color": col,
                    "x": f"{_r(-W / 2 + r)}+{_r(W - 2 * r)}*{tri(f'hash(i*3.3)*2+{ph}*(0.6+hash(i*1.9))*1.3')}",
                    "y": f"{_r(r)}+{_r(hh - 2 * r)}*{tri(f'hash(i*5.1)*2+{ph}*(0.5+hash(i*2.7))*1.1')}",
                    "z": f"{_r(D * 0.35)}*(hash(i*7.7)*2-1)"})
    if ha is not None:
        out.append({"type": "glow", "id": f"{gid}_flame", "size": 0.6, "color": "#ff7a1a", "intensity": 0.9, "position": _p(0, -0.12, 0), "appear": {"at": _r(float(ha)), "duration": 0.4, "style": "fade"}})
        out.append(_label(f"{gid}_heat", t.get("heat_label", "heat"), [0, -0.42, 0.1], float(ha) + 0.2, size=0.17, color="warn"))
    if t.get("label"):
        out.append(_label(f"{gid}_label", t["label"], [0, H + 0.25, 0], float(t.get("label_at", 0.4)), size=0.2, color="ink"))
    return out


def ph_scale(t: Dict[str, Any]) -> List[Obj]:
    """The pH scale 0 to 14 in the universal-indicator colours with acid / neutral / base, and pointers to given substances."""
    gid, L, at0 = t["id"], _f(t, "length", 2.4), _f(t, "at", 0.3)
    w = L / 15; X = lambda v: -L / 2 + w * (v + 0.5)
    out: List[Obj] = []
    for k in range(15):
        out.append(_box(f"{gid}_c{k}", [w * 0.96, 0.22, 0.05], [X(k), 0, 0], PH_COLOURS[k], **_appear(at0 + 0.03 * k, "pop", 0.2)))
        out.append(_label(f"{gid}_n{k}", str(k), [X(k), -0.2, 0], at0 + 0.03 * k, size=0.1, color="ink"))
    for txt, v in (("acid", 2.5), ("neutral", 7), ("base", 11.5)):
        out.append(_label(f"{gid}_{txt}", txt, [X(v), -0.4, 0], at0 + 0.6, size=0.15, color="muted"))
    for k, m in enumerate(t.get("marks") or []):
        v, at = float(m["value"]), float(m.get("at", at0 + 1 + 0.7 * k)); y = 0.42 + 0.3 * (k % 2)
        out.append({"type": "arrow", "id": f"{gid}_m{k}", "from": _p(X(v), y, 0.03), "to": _p(X(v), 0.13, 0.03), "color": "ink", "thickness": 0.01, **_appear(at, "pop", 0.25)})
        out.append(_label(f"{gid}_ml{k}", f"{m.get('label', '')} {_num(v)}".strip(), [X(v), y + 0.14, 0.03], at, size=0.13, color="ink"))
    return out


# ------------------------------------------------------------------ PHYSICS
def forces(t: Dict[str, Any]) -> List[Obj]:
    """Force arrows that ride on a simulated body (`on`: its id in sim.bodies): fixed `size`, or an expression such as
    "sim(12,0,ts)/20" (net force y of body 0), with labels at their tips."""
    gid, idx = t["id"], int(t.get("_body_index", 0))
    bx, by = f"sim(0,{idx},ts)", f"sim(1,{idx},ts)"
    out: List[Obj] = []
    for k, a in enumerate(t.get("arrows") or []):
        d = [float(v) for v in (list(a.get("dir", [0, -1])) + [0])[:2]]; n = math.hypot(*d) or 1; d = [d[0] / n, d[1] / n]
        size = a.get("size", 0.6); at = a.get("at")
        tip = [f"{bx}+({_r(d[0])})*({size})", f"{by}+({_r(d[1])})*({size})", "0.05"]
        o = {"type": "arrow", "id": f"{gid}_f{k}", "from": [bx, by, "0.05"], "to": tip, "color": a.get("color", "warn"), "thickness": _f(a, "thickness", 0.025)}
        if at is not None:
            o["visible"] = f"t-{_r(float(at))}"
        out.append(o)
        if a.get("label"):
            lo = {"type": "label", "id": f"{gid}_fl{k}", "text": a["label"], "size": _f(a, "label_size", 0.18), "color": a.get("color", "warn"),
                  "position": [f"{bx}+({_r(d[0])})*(({size})+0.2)", f"{by}+({_r(d[1])})*(({size})+0.2)", "0.06"]}
            if at is not None:
                lo["visible"] = f"t-{_r(float(at))}"
            out.append(lo)
    return out


def rays(t: Dict[str, Any]) -> List[Obj]:
    """Ray diagram for a thin lens or a mirror, computed exactly: principal rays from the object's tip, the image where they
    meet (real: solid; virtual: dashed back-extensions), with F, 2F, object and image labels.
    kind: convex_lens | concave_lens | concave_mirror | convex_mirror | plane_mirror; f focal length; object distance and height;
    object "candle" draws a real candle and flame instead of the arrow; screen true puts a white screen where a real image forms."""
    gid, kind = t["id"], t.get("kind", "convex_lens")
    f = abs(_f(t, "f", 0.6)); do = _f(t, "distance", 1.5); h0 = _f(t, "height", 0.45); at0, step = _f(t, "at", 0.4), _f(t, "step", 0.9)
    mirror = "mirror" in kind
    if kind in ("concave_lens", "convex_mirror"):
        f = -f
    xo = -do
    if kind == "plane_mirror":
        di = -do
    else:
        inv = (1 / f - 1 / do)
        di = math.inf if abs(inv) < 1e-9 else 1 / inv   # real (in front of a mirror / behind a lens) when > 0
    real = di > 0 and math.isfinite(di)
    xi = (-di if mirror else di) if math.isfinite(di) else None
    hi = (-h0 * di / do) if math.isfinite(di) else None
    xs = [xo, 0.0] + ([xi] if xi is not None else []) + ([-2 * f, 2 * f] if kind != "plane_mirror" and not mirror else [-2 * f] if mirror and kind != "plane_mirror" else [])
    left, right = min(xs) - 0.3, max(xs) + 0.4   # only as wide as the diagram needs: it must read in a tall frame
    span = max(-left, right)
    out: List[Obj] = [_seg(f"{gid}_axis", [left, 0, 0], [right, 0, 0], color="#8a97ad", width=2, dashed=True)]
    Hl = max(h0, abs(hi) if hi is not None else 0) * 1.4 + 0.25
    if not mirror:
        if f > 0:
            out.append({"type": "sphere", "id": f"{gid}_lens", "radius": 1, "scale": _p(0.07, Hl, 0.07), "position": [0, 0, 0], "material": LENS})
        else:
            out.append({"type": "extrude", "id": f"{gid}_lens", "depth": 0.06, "position": [0, 0, -0.03], "material": LENS,
                        "shape": [_p(-0.1, -Hl), _p(0.1, -Hl), _p(0.03, 0), _p(0.1, Hl), _p(-0.1, Hl), _p(-0.03, 0)]})
    else:
        bend = 0 if kind == "plane_mirror" else (0.12 if f > 0 else -0.12)
        out.append({"type": "curve", "id": f"{gid}_mirror", "x": f"{_r(bend)}*(1-(2*u-1)^2)", "y": f"{_r(Hl)}*(2*u-1)", "z": "0", "color": "#3d5a80", "width": 6})
    for nm, xv in ((("F", -f if not mirror else -f), ("F'", f)) if not mirror else (("F", -f), ("C", -2 * f))):
        if kind == "plane_mirror":
            break
        out.append({"type": "sphere", "id": f"{gid}_{nm.replace(chr(39), 'p')}", "radius": 0.035, "position": _p(xv, 0, 0), "material": _mat("#16213a")})
        out.append(_label(f"{gid}_{nm.replace(chr(39), 'p')}l", nm, [xv, -0.16, 0], None, size=0.13, color="ink"))
    if not mirror and kind != "plane_mirror":
        for nm, xv in (("2F", -2 * f), ("2F'", 2 * f)):
            out.append(_label(f"{gid}_{nm.replace(chr(39), 'p')}l", nm, [xv, -0.16, 0], None, size=0.11, color="muted"))
    if t.get("object") == "candle" and h0 > 0:   # the real thing the lesson uses: a candle whose flame tip is the object's top
        fl = h0 * 0.28
        out += [{"type": "cylinder", "id": f"{gid}_candle", "radius": _r(h0 * 0.09), "height": _r(h0 - fl), "position": _p(xo, (h0 - fl) / 2, 0), "material": {"preset": "matte", "color": "#f2ead8"}},
                {"type": "flame", "id": f"{gid}_flame", "kind": "candle", "size": _r(fl), "position": _p(xo, h0 - fl, 0)}]
    else:
        out.append({"type": "arrow", "id": f"{gid}_object", "from": _p(xo, 0, 0), "to": _p(xo, h0, 0), "color": "primary", "thickness": 0.02})
    out.append(_label(f"{gid}_objl", t.get("object_label", "object"), [xo, h0 + 0.2, 0], None, size=0.15, color="primary"))
    O = (xo, h0)
    hits = [h0, 0.0]
    if kind != "plane_mirror" and abs(do - abs(f)) > 1e-3:
        xf = -f   # the ray through (or aimed at) the focal point on the object's side leaves parallel to the axis
        if abs(xo - xf) > 1e-6:
            hits.append(h0 * (0 - xf) / (xo - xf))
    cols = ["#ff4d4d", "#17b978", "#2f7bff"]
    for k, yh in enumerate(hits):
        at = at0 + step * k; c = cols[k % 3]
        out.append(_seg(f"{gid}_in{k}", [O[0], O[1], 0.01], [0, yh, 0.01], color=c, width=4, draw=_draw(at, 0.5)))
        if xi is None:
            out.append(_seg(f"{gid}_out{k}", [0, yh, 0.01], [(left if mirror else right), yh, 0.01], color=c, width=4, draw=_draw(at + 0.5, 0.5)))
            continue
        dx, dy = xi - 0, hi - yh
        if not real:
            dx, dy = -dx, -dy
        n = math.hypot(dx, dy) or 1; L = (right if not mirror else -left) * 0.9 if not real else max(n * 1.2, 0.5)
        end = [dx / n * L, yh + dy / n * L]
        out.append(_seg(f"{gid}_out{k}", [0, yh, 0.01], [end[0], end[1], 0.01], color=c, width=4, draw=_draw(at + 0.5, 0.5)))
        if not real:
            out.append(_seg(f"{gid}_back{k}", [0, yh, 0.01], [xi, hi, 0.01], color=c, width=2, dashed=True, draw=_draw(at + 1.0, 0.4)))
    img_at = at0 + step * len(hits) + 0.4
    if xi is not None:
        out.append({"type": "arrow", "id": f"{gid}_image", "from": _p(xi, 0, 0.02), "to": _p(xi, hi, 0.02), "color": "accent", "thickness": 0.02, **_appear(img_at, "pop", 0.3)})
        if t.get("screen") and real and not mirror:   # a white screen where the real image forms, turned so its face shows
            Hs = abs(hi) * 1.5 + 0.2
            out.append({"type": "box", "id": f"{gid}_screen", "size": [0.02, _r(Hs), _r(max(0.4, Hs * 0.8))], "position": _p(xi + 0.03, hi / 2, -0.05), "rotation": [0, -40, 0],
                        "material": {"preset": "matte", "surface": "paper", "color": "#f1efe9"}})
        desc = t.get("image_label") or ("image (real, " if real else "image (virtual, ") + ("inverted" if hi < 0 else "upright") + (", larger)" if abs(hi) > h0 * 1.02 else ", smaller)" if abs(hi) < h0 * 0.98 else ", same size)")
        out.append(_label(f"{gid}_imgl", desc, [(xi + xo) / 2 if mirror else xi / 2, min(hi, -h0) - 0.45, 0.02], img_at + 0.2, size=0.14, color="accent"))   # below the diagram: never over the rays
    else:
        out.append(_label(f"{gid}_imgl", "image at infinity (rays leave parallel)", [0, -Hl - 0.2, 0], img_at, size=0.12, color="accent"))
    return out


def circuit(t: Dict[str, Any]) -> List[Obj]:
    """A simple series circuit: cell, switch, bulb (and an optional resistor); when the switch closes (`close_at`) current
    flows as moving dots from + round to - and the bulb lights."""
    gid, W, H = t["id"], _f(t, "width", 1.8), _f(t, "height", 1.2)
    ca = _f(t, "close_at", 1.0); cells = max(1, int(t.get("cells", 1)))
    out: List[Obj] = [{"type": "tube", "id": f"{gid}_wire", "points": [_p(-W / 2, -H / 2, 0), _p(W / 2, -H / 2, 0), _p(W / 2, H / 2, 0), _p(-W / 2, H / 2, 0)], "closed": True, "radius": 0.012, "material": _mat("#b87333", metalness=0.6)}]
    for c in range(cells):   # cell on the left side: long thin plate (+) and short thick plate (-)
        y = (c - (cells - 1) / 2) * 0.2
        out.append(_box(f"{gid}_cellp{c}", [0.03, 0.26, 0.05], [-W / 2 - 0.03, y + 0.04, 0.01], "#16213a"))
        out.append(_box(f"{gid}_celln{c}", [0.06, 0.13, 0.05], [-W / 2 + 0.04, y + 0.04, 0.01], "#16213a"))
    out.append(_box(f"{gid}_cellgap", [0.14, 0.2 * cells + 0.08, 0.02], [-W / 2, 0.04, -0.02], "#ffffff"))
    out.append(_label(f"{gid}_plus", "+", [-W / 2 - 0.16, 0.25, 0.02], None, size=0.16, color="warn"))
    out.append(_label(f"{gid}_minus", "−", [-W / 2 + 0.17, 0.25, 0.02], None, size=0.16, color="primary"))
    out.append(_label(f"{gid}_celll", t.get("cell_label", "cell"), [-W / 2 - 0.35, -0.1, 0], None, size=0.13, color="ink"))
    # switch at the top: a lever that swings shut
    out.append(_box(f"{gid}_gap", [0.36, 0.05, 0.02], [0, H / 2, -0.02], "#ffffff"))
    out.append({"type": "group", "id": f"{gid}_switch", "position": _p(-0.18, H / 2, 0.02), "rotation": [0, 0, f"mix(32,0,smooth({_r(ca)},{_r(ca + 0.35)},t))"],
                "children": [_box(f"{gid}_lever", [0.38, 0.025, 0.02], [0.19, 0, 0], "#3d5a80")]})
    out.append(_label(f"{gid}_swl", t.get("switch_label", "switch"), [0, H / 2 + 0.28, 0], None, size=0.13, color="ink"))
    # bulb on the right
    out.append({"type": "sphere", "id": f"{gid}_bulb", "radius": 0.14, "position": _p(W / 2, 0.05, 0.02), "material": {"color": "#fff6d5", "opacity": 0.6, "roughness": 0.1}})
    out.append({"type": "glow", "id": f"{gid}_light", "size": 0.9, "color": "#ffd27a", "intensity": 1, "position": _p(W / 2, 0.05, 0.05), "visible": f"t-{_r(ca + 0.25)}"})
    out.append(_label(f"{gid}_bulbl", t.get("bulb_label", "bulb"), [W / 2 + 0.38, 0.05, 0], None, size=0.13, color="ink"))
    if t.get("resistor"):
        out.append(_box(f"{gid}_res", [0.34, 0.1, 0.06], [0, -H / 2, 0.01], "#c8a26b"))
        out.append(_label(f"{gid}_resl", t.get("resistor") if isinstance(t.get("resistor"), str) else "resistor", [0, -H / 2 - 0.2, 0], None, size=0.13, color="ink"))
    if t.get("current", True):   # conventional current leaves the + terminal (top-left) and goes round clockwise to the - terminal
        pts = [_p(-W / 2, 0.15, 0.03), _p(-W / 2, H / 2, 0.03), _p(W / 2, H / 2, 0.03), _p(W / 2, -H / 2, 0.03), _p(-W / 2, -H / 2, 0.03), _p(-W / 2, -0.05, 0.03)]
        if t.get("electrons"):
            pts = list(reversed(pts))
        out.append({"type": "flow", "id": f"{gid}_current", "points": pts, "count": 26, "speed": _f(t, "speed", 0.22), "size": 0.03,
                    "color": "#2f7bff" if t.get("electrons") else "#ffb02e", "visible": f"t-{_r(ca + 0.3)}"})
        out.append(_label(f"{gid}_curl", "electrons" if t.get("electrons") else "current", [0, 0.05, 0], ca + 0.6, size=0.15, color="#2f7bff" if t.get("electrons") else "accent"))
    return out


def graph_live(t: Dict[str, Any]) -> List[Obj]:
    """A graph drawn as time passes: axes with numbers and titles, y = f(X) traced over [at, at+dur] with a dot at its tip.
    f may use sim(k, body, X) to graph the simulator's motion (X is simulated time)."""
    gid = t["id"]; x0, x1 = [float(v) for v in t.get("x", [0, 4])]; y0, y1 = [float(v) for v in t.get("y", [0, 10])]
    W, H, at, dur = _f(t, "width", 2.0), _f(t, "height", 1.4), _f(t, "at", 0.5), _f(t, "dur", 3.0)
    k = _draw(at, dur)
    Xu = f"({_r(x0)}+({_r(x1 - x0)})*u)"; Xk = f"({_r(x0)}+({_r(x1 - x0)})*{k})"
    yexpr = str(t["y_expr"] if "y_expr" in t else t.get("expr", "X"))
    mapy = lambda e: f"clamp({_r(H)}*(({e})-({_r(y0)}))/{_r(y1 - y0)},-0.05,{_r(H + 0.05)})"
    out: List[Obj] = [{"type": "arrow", "id": f"{gid}_xa", "from": [0, 0, 0], "to": _p(W + 0.15, 0, 0), "color": "ink", "thickness": 0.01},
                      {"type": "arrow", "id": f"{gid}_ya", "from": [0, 0, 0], "to": _p(0, H + 0.15, 0), "color": "ink", "thickness": 0.01},
                      _label(f"{gid}_xt", t.get("xlabel", "time (s)"), [W / 2, -0.3, 0], None, size=0.13, color="ink"),
                      _label(f"{gid}_yt", t.get("ylabel", ""), [0.05, H + 0.3, 0], None, size=0.13, color="ink"),
                      _label(f"{gid}_x0", _num(x0), [0, -0.12, 0], None, size=0.1, color="muted"), _label(f"{gid}_x1", _num(x1), [W, -0.12, 0], None, size=0.1, color="muted"),
                      _label(f"{gid}_y1", _num(y1), [-0.14, H, 0], None, size=0.1, color="muted"),
                      {"type": "curve", "id": f"{gid}_line", "x": f"{_r(W)}*u", "y": mapy(_sub_var(yexpr, "X", Xu)), "z": "0.02", "color": t.get("color", "primary"), "width": 4, "samples": 200, "draw": k},
                      {"type": "sphere", "id": f"{gid}_tip", "radius": 0.04, "position": [f"{_r(W)}*{k}", mapy(_sub_var(yexpr, "X", Xk)), "0.03"], "material": _mat("#ff4d4d"), "visible": f"t-{_r(at)}"}]
    if t.get("label"):
        out.append(_label(f"{gid}_label", t["label"], [W * 0.75, H + 0.05, 0], at + dur, size=0.15, color=t.get("color", "primary")))
    return out


# ------------------------------------------------------------------ BIOLOGY
def cell(t: Dict[str, Any]) -> List[Obj]:
    """An animal or plant cell with its parts (membrane, nucleus with nucleolus, mitochondria, ribosomes, ER; a plant cell
    adds the wall, chloroplasts and a large vacuole), named one by one with leader-line labels (`reveal` order and times)."""
    gid, plant = t["id"], t.get("kind", "animal") == "plant"
    R = 0.95; out: List[Obj] = []
    pts: Dict[str, List[float]] = {}
    if plant:
        out.append({"type": "box", "id": f"{gid}_wall", "size": [2.1, 1.5, 0.4], "bevel": 0.12, "position": [0, 0, -0.05], "material": _mat("#6fb64a", opacity=0.55)})
        out.append({"type": "box", "id": f"{gid}_membrane", "size": [1.95, 1.36, 0.36], "bevel": 0.1, "position": [0, 0, -0.03], "material": _mat("#e7f5d0", opacity=0.6)})
        out.append({"type": "box", "id": f"{gid}_vacuole", "size": [1.0, 0.8, 0.2], "bevel": 0.25, "position": [0.25, -0.05, 0.05], "material": _mat("#a9d8f5", opacity=0.75)})
        pts.update({"cell wall": [-1.02, 0.55, 0.15], "cell membrane": [-0.9, -0.45, 0.16], "vacuole": [0.45, -0.2, 0.16]})
        for k, (x, y) in enumerate([(-0.75, 0.45), (-0.55, -0.45), (0.85, 0.5), (0.85, -0.5), (-0.2, 0.5), (0.3, 0.5)]):
            out.append({"type": "capsule", "id": f"{gid}_chloro{k}", "radius": 0.06, "length": 0.12, "rotation": [0, 0, 30 * k], "position": _p(x, y, 0.1), "material": _mat("#2f8f3a")})
        pts["chloroplast"] = [0.85, 0.5, 0.16]
        nuc = [-0.55, 0.05, 0.1]
    else:
        out.append({"type": "sphere", "id": f"{gid}_membrane", "radius": 1, "scale": _p(R * 1.15, R * 0.82, 0.25), "position": [0, 0, 0], "material": _mat("#ffd9cf", opacity=0.65)})
        pts["cell membrane"] = [-R * 1.08, -0.3, 0.1]
        nuc = [0.05, 0.05, 0.12]
    out.append({"type": "sphere", "id": f"{gid}_nucleus", "radius": 0.27, "scale": [1, 1, 0.5], "position": _p(*nuc), "material": _mat("#7d5ba6", opacity=0.9)})
    out.append({"type": "sphere", "id": f"{gid}_nucleolus", "radius": 0.09, "scale": [1, 1, 0.6], "position": _p(nuc[0] + 0.05, nuc[1] + 0.04, nuc[2] + 0.08), "material": _mat("#4a2f73")})
    pts.update({"nucleus": [nuc[0] - 0.2, nuc[1] + 0.15, 0.2], "nucleolus": [nuc[0] + 0.05, nuc[1] + 0.04, 0.24]})
    mito = [(-0.55, -0.35), (0.55, 0.3), (0.45, -0.35)] if not plant else [(-0.2, -0.45), (-0.85, 0.05)]
    for k, (x, y) in enumerate(mito):
        out.append({"type": "capsule", "id": f"{gid}_mito{k}", "radius": 0.055, "length": 0.18, "rotation": [0, 0, 60 * k + 20], "position": _p(x, y, 0.1), "material": _mat("#f08a3c")})
    pts["mitochondrion"] = [mito[0][0], mito[0][1], 0.16]
    out.append({"type": "particles", "id": f"{gid}_ribosomes", "count": 60, "position": [0, 0, 0.12], "radius": 0.012, "color": "#3b3a95",
                "x": f"{0.8 if plant else 0.85}*(hash(i*3.7)*2-1)", "y": f"{0.55 if plant else 0.55}*(hash(i*9.1)*2-1)", "z": "0"})
    out.append({"type": "torus", "id": f"{gid}_er", "radius": 0.4, "tube": 0.02, "scale": [1, 1, 0.3], "position": _p(*nuc), "material": _mat("#c76fa0")})
    pts.update({"ribosomes": [0.6 if not plant else -0.3, -0.1 if not plant else -0.25, 0.12], "endoplasmic reticulum": [nuc[0] + 0.4, nuc[1], 0.14]})
    reveal = t.get("reveal") or [{"part": p} for p in (["cell wall", "cell membrane", "nucleus", "chloroplast", "vacuole"] if plant else ["cell membrane", "nucleus", "mitochondrion", "ribosomes"])]
    at0, step = _f(t, "at", 0.6), _f(t, "step", 0.8)
    items = []
    for k, rv in enumerate(reveal):
        name = str(rv.get("part", "")).lower()
        key = next((p for p in pts if p == name), None) or next((p for p in pts if p.startswith(name) or name.startswith(p)), None) \
            or next((p for p in pts if name.split()[-1] in p.split()), None)
        if key:
            items.append({"point": pts[key], "text": rv.get("text", key), "at": float(rv.get("at", at0 + step * k))})
    out += _callouts(gid, items, 1.1, at0, step, size=_f(t, "label_size", 0.14))
    return out


def flow_path(t: Dict[str, Any]) -> List[Obj]:
    """Things flowing between places (blood heart->lungs->body, water roots->stem->leaves, food along a chain): labelled
    nodes and moving dots along each link, links starting one after another."""
    gid, nodes = t["id"], {n["key"]: n for n in (t.get("nodes") or [])}
    out: List[Obj] = []
    for k, n in enumerate(t.get("nodes") or []):
        x, y = [float(v) for v in n.get("pos", [0, 0])][:2]; at = n.get("at")
        if n.get("item"):
            it = dict(n["item"]); it.update({"id": f"{gid}_{n['key']}", "position": _p(x, y, 0)}); it.update(_appear(at)); out.append(it)
        else:
            out.append({"type": "box", "id": f"{gid}_{n['key']}", "size": [0.5, 0.32, 0.12], "bevel": 0.08, "position": _p(x, y, 0), "material": _mat(n.get("color", "#9ec1ea")), **_appear(at)})
        out.append(_label(f"{gid}_{n['key']}_l", n.get("label", n["key"]), [x, y - (0.3 if not n.get("item") else 0.35), 0.1], at, size=0.14, color="ink"))
    for k, ln in enumerate(t.get("links") or []):
        a, b = nodes.get(ln["from"]), nodes.get(ln["to"])
        if not a or not b:
            continue
        (ax, ay), (bx, by) = [float(v) for v in a["pos"]][:2], [float(v) for v in b["pos"]][:2]
        bend = float(ln.get("bend", 0.25)); mx, my = (ax + bx) / 2, (ay + by) / 2; dx, dy = bx - ax, by - ay; n_ = math.hypot(dx, dy) or 1
        mid = [mx - dy / n_ * bend, my + dx / n_ * bend]
        at = float(ln.get("at", _f(t, "at", 0.5) + 0.8 * k))
        out.append({"type": "flow", "id": f"{gid}_link{k}", "points": [_p(ax, ay, 0.05), _p(*mid, 0.05), _p(bx, by, 0.05)], "count": int(ln.get("count", 18)),
                    "speed": _f(ln, "speed", 0.35), "size": 0.035, "pipe": 0.05, "color": ln.get("color", "warn"), "visible": f"t-{_r(at)}"})
        if ln.get("label"):
            out.append(_label(f"{gid}_link{k}_l", ln["label"], [mid[0] - dy / n_ * 0.2, mid[1] + dx / n_ * 0.2, 0.1], at + 0.3, size=0.13, color=ln.get("color", "warn")))
    return out


def life_cycle(t: Dict[str, Any]) -> List[Obj]:
    """Stages of a life cycle round a circle (egg -> larva -> pupa -> adult; seed -> seedling -> plant -> flower), each popping
    in with its name, joined by curved arrows in order and closed back to the start."""
    gid, stages = t["id"], t.get("stages") or []
    R, at0, step = _f(t, "radius", 0.95), _f(t, "at", 0.4), _f(t, "step", 1.0)
    n = max(1, len(stages)); out: List[Obj] = []
    ang = lambda k: math.pi / 2 - 2 * math.pi * k / n
    for k, s in enumerate(stages):
        x, y = R * math.cos(ang(k)), R * math.sin(ang(k)); at = float(s.get("at", at0 + step * k))
        if s.get("item"):
            it = dict(s["item"]); it.update({"id": f"{gid}_s{k}", "position": _p(x, y - 0.1, 0)}); it.update(_appear(at, "pop", 0.3)); out.append(it)
        else:
            out.append({"type": "cylinder", "id": f"{gid}_s{k}", "radius": 0.2, "height": 0.06, "rotation": [90, 0, 0], "position": _p(x, y, 0), "material": _mat(s.get("color", "#cfe3c3")), **_appear(at, "pop", 0.3)})
        out.append(_label(f"{gid}_s{k}_l", s.get("label", f"stage {k + 1}"), [x * 1.42, y * 1.25 + (0.05 if y > 0 else -0.05), 0.05], at + 0.1, size=0.15, color="ink"))
        if n > 1 and (k + 1 < n or t.get("close", True)):
            a0, a1 = ang(k) - 0.35, ang(k + 1) + 0.35
            arr_at = float(stages[k + 1].get("at", at0 + step * (k + 1))) - 0.45 if k + 1 < n else float(t.get("close_at", at0 + step * n))
            out.append({"type": "curve", "id": f"{gid}_a{k}", "x": f"{_r(R * 0.98)}*cos({_r(a0)}+({_r(a1 - a0)})*u)", "y": f"{_r(R * 0.98)}*sin({_r(a0)}+({_r(a1 - a0)})*u)", "z": "0.02",
                        "color": t.get("color", "primary"), "width": 4, "draw": _draw(arr_at, 0.45)})
            out.append({"type": "cone", "id": f"{gid}_ah{k}", "radius": 0.045, "height": 0.11, "position": _p(R * 0.98 * math.cos(a1), R * 0.98 * math.sin(a1), 0.02),
                        "rotation": [0, 0, _r(math.degrees(a1) + 180)], "material": _mat("#2f7bff"), **_appear(arr_at + 0.4, "pop", 0.2)})
    return out


def cross_section(t: Dict[str, Any]) -> List[Obj]:
    """Layers seen in a cut (Earth's crust to core, a stem, a tooth, a fruit): concentric discs, outermost first, named
    one by one from the outside in with leader-line labels."""
    gid, layers = t["id"], t.get("layers") or []
    R = _f(t, "radius", 0.9); at0, step = _f(t, "at", 0.4), _f(t, "step", 0.7)
    out: List[Obj] = []; items = []
    n = max(1, len(layers))
    for k, ly in enumerate(layers):
        r = float(ly.get("r", R * (1 - k / (n + 0.3))))
        out.append({"type": "cylinder", "id": f"{gid}_l{k}", "radius": _r(r), "height": 0.04, "rotation": [90, 0, 0], "position": _p(0, 0, 0.015 * k), "material": _mat(ly.get("color", "#c9b38a"))})
        r_in = float(layers[k + 1].get("r", R * (1 - (k + 1) / (n + 0.3)))) if k + 1 < n else 0
        ang = math.radians(28)
        rm = (r + r_in) / 2
        items.append({"point": [rm * math.cos(ang), rm * math.sin(ang), 0.015 * k + 0.03], "text": ly.get("label", f"layer {k + 1}"), "at": float(ly.get("at", at0 + step * k)), "side": "r"})
    out += _callouts(gid, items, R, at0, step, size=_f(t, "label_size", 0.14))
    return out


def labelled(t: Dict[str, Any]) -> List[Obj]:
    """Any model, prop or image with callouts: labels outside it with leader lines to the named points, revealed in order."""
    gid = t["id"]; out: List[Obj] = []
    if t.get("item"):
        it = dict(t["item"]); it.setdefault("position", [0, 0, 0]); it["id"] = f"{gid}_item"; out.append(it)
    out += _callouts(gid, list(t.get("callouts") or []), _f(t, "half_width", 0.6), _f(t, "at", 0.6), _f(t, "step", 0.7), size=_f(t, "label_size", 0.14))
    return out


MOVES = {"fraction_shape": fraction_shape, "number_line": number_line, "area_grid": area_grid, "working": working, "angle": angle,
         "measure": measure, "coordinate_plane": coordinate_plane, "beakers": beakers, "particle_box": particle_box, "ph_scale": ph_scale,
         "forces": forces, "rays": rays, "circuit": circuit, "graph_live": graph_live, "cell": cell, "flow_path": flow_path,
         "life_cycle": life_cycle, "cross_section": cross_section, "labelled": labelled}
WORLD_ANCHORED = {"forces"}   # drawn in world coordinates (they ride on simulated bodies), not around the teach position

DOCS = {
    "fraction_shape": "shape circle|rect|bar, stages [{parts, shaded, at, label, note}] e.g. 1/2 -> 2/4 (note \"×2\") -> 3/6; color, base (unshaded colour, e.g. roti \"#e3b778\"), radius/width/height",
    "number_line": "from, to, step, label_every, fractions (denominator for k/n labels), marks [{value, label, at, color}], jumps [{from, to, at, label}] drawn as arcs",
    "area_grid": "cols, rows, fill [{count, color, at, label}] squares filled one by one, triangle {at, color, label} shades half (area of a triangle), width_label, height_label, label",
    "working": "lines [{text, at}] a worked sum written line by line on a small board (last line green); step, size",
    "angle": "degrees (or hours on a clock), start (opens from this size, to carry on from the last beat), arm, at, dur: the angle opens with filled wedge, arc and measure; name (\"acute angle\"); clock: true draws a clock dial, hands from 12 turning clockwise; reference: 90 shows a faint 90-degree wedge to compare; fill: false for arms only; angles: [{degrees, arm, name, color}, ...] draws several side by side (compare acute, obtuse, reflex together; stagger s between them); slide_at: the later angles slide onto the first to show they are equal (fit_label)",
    "measure": "from [x,y,z], to [x,y,z], label: a length marking between two points (relative to the teach position)",
    "coordinate_plane": "x [min,max], y [min,max], step, points [{x, y, label, at}], segments [{from:[x,y], to:[x,y], at}], plot {y: expression of X, at, dur, label}",
    "beakers": "beakers [{label, liquid colour, level 0..1, changes [{at, color, label}], bubbles {at, until}, precipitate {at, color, label}, strip {at, color, to, label}}]: glasses side by side; colour changes, fizzing, a solid settling, an indicator strip dipped and turning colour",
    "particle_box": "state solid|liquid|gas, heat_at (flame on, particles speed up), speed, hot_speed, label: particles in a closed box",
    "ph_scale": "marks [{value, label, at}]: the 0-14 pH scale in indicator colours with acid/neutral/base and pointers",
    "forces": "on: id of a sim body; arrows [{dir [x,y], size (number or expression such as \"sim(12,0,ts)/20\"), label, color, at}]: force arrows riding on the body",
    "rays": "kind convex_lens|concave_lens|concave_mirror|convex_mirror|plane_mirror, f, distance, height, at, step, object (\"candle\" for a real candle and flame), screen (true: a white screen where a real image forms): exact ray diagram with the image and its description",
    "circuit": "cells, close_at, resistor (true or a name), electrons (true: show electron flow instead of current), labels: series circuit; current flows and the bulb lights when the switch closes",
    "graph_live": "x [min,max], y [min,max], expr (in X; may use sim(k,body,X)), at, dur, xlabel, ylabel, label: a graph traced as time passes",
    "cell": "kind animal|plant, reveal [{part, at, text}] (parts: cell wall, cell membrane, nucleus, nucleolus, mitochondrion, ribosomes, endoplasmic reticulum, chloroplast, vacuole)",
    "flow_path": "nodes [{key, label, pos [x,y], item (optional model/prop), at}], links [{from, to, color, label, at}]: substances moving between places",
    "life_cycle": "stages [{label, item (optional model/prop), at}], close_at: stages round a circle joined by arrows",
    "cross_section": "layers [{label, color, r, at}] outermost first: concentric layers named from the outside in",
    "labelled": "item (model/prop/image spec), callouts [{point [x,y,z], text, at}]: a labelled diagram with leader lines",
}


# The writer's menu: what each piece shows, in a phrase, so a planned beat can name its hero visual and its numbers.
WRITER_MENU = {
    "fraction_shape": "a roti, pizza, chocolate bar or strip cut into equal parts with some shaded, re-cut in stages (1/2 -> 2/4 -> 3/6) with its fraction label",
    "number_line": "a number line with marked points and hops between them (adding, counting on, negatives, fractions)",
    "area_grid": "unit squares filled one by one (area by counting), optionally half shaded as a triangle",
    "working": "a sum worked line by line on a small board",
    "angle": "an angle opening to its size with its arc and measure, also on a clock face (hands at any time)",
    "measure": "a length marked between two points",
    "coordinate_plane": "axes with points plotted (with guide lines), segments and a curve y = f(x)",
    "beakers": "glasses side by side whose liquids change colour, fizz, form a settling solid, or take an indicator strip that turns colour",
    "particle_box": "particles in a box as a solid, liquid or gas, speeding up when heated",
    "ph_scale": "the 0-14 pH scale in indicator colours with substances marked",
    "forces": "force arrows riding on a moving object in the motion simulator",
    "rays": "an exact ray diagram for a lens or mirror, with the image and whether it is real/virtual, upright/inverted, bigger/smaller",
    "circuit": "a cell, switch and bulb: the switch closes, current flows, the bulb lights",
    "graph_live": "a graph traced as time passes (distance-time, speed-time, any y = f(x))",
    "cell": "an animal or plant cell with its parts named one by one",
    "flow_path": "something flowing between labelled places (blood heart-lungs-body, water roots-stem-leaves)",
    "life_cycle": "the stages of a life cycle round a circle joined by arrows",
    "cross_section": "layers seen in a cut, named from the outside in (Earth, a stem, a fruit)",
    "labelled": "any object with labels and pointer lines to its parts",
    "combine": "groups of real objects sliding together onto a tray in rows of five (adding)",
    "take_away": "real objects in rows of five, some slide away onto a plate, what is left is labelled (subtracting)",
    "groups": "equal rows of real objects appearing (multiplying)",
    "share": "a heap of objects dealt onto plates (dividing, fraction of a set)",
    "compare": "two sets lined up one above the other, matched one to one so the extra ones stand out (more, fewer, comparing)",
}


from src.services import teach_geometry as _geo  # noqa: E402  (geometry pieces)
MOVES.update(_geo.MOVES); DOCS.update(_geo.DOCS); WRITER_MENU.update(_geo.WRITER_MENU)
from src.services import teach_numbers as _num_kit  # noqa: E402  (numbers, algebra, data and chance pieces)
MOVES.update(_num_kit.MOVES); DOCS.update(_num_kit.DOCS); WRITER_MENU.update(_num_kit.WRITER_MENU)
from src.services import teach_science as _sci_kit  # noqa: E402  (science pieces)
MOVES.update(_sci_kit.MOVES); DOCS.update(_sci_kit.DOCS); WRITER_MENU.update(_sci_kit.WRITER_MENU)
from src.services import teach_nature as _nat_kit  # noqa: E402  (mixtures, star patterns, small animals, cloth)
MOVES.update(_nat_kit.MOVES); DOCS.update(_nat_kit.DOCS); WRITER_MENU.update(_nat_kit.WRITER_MENU)
from src.services import teach_lab as _lab_kit  # noqa: E402  (glassware with contents, thermometer, plant)
MOVES.update(_lab_kit.MOVES); DOCS.update(_lab_kit.DOCS); WRITER_MENU.update(_lab_kit.WRITER_MENU)
from src.services import teach_young as _young_kit  # noqa: E402  (youngest viewers: sizes, places, the day, paying, sorting)
MOVES.update(_young_kit.MOVES); DOCS.update(_young_kit.DOCS); WRITER_MENU.update(_young_kit.WRITER_MENU)

# Which pieces each subject pack is shown in full (the designer's manual lists the rest by name only).
_ALL = set(MOVES)
HERO_HINTS = {   # what the designer most often gets wrong when it draws these heroes by hand
    "angle": "for an angle on a clock use clock: true with hours (or degrees): the piece draws the dial and hands that turn; a clock model's hands are fixed at one time and cannot show an angle. To compare angles use angles: [{...}, {...}] (side by side, e.g. acute, obtuse, reflex together); to show two angles are equal whatever their arm lengths, add slide_at (the later ones slide onto the first)",
    "balance": "use stage (start | remove | share | solve) so each beat plays only its own step, and wrong: \"left_only\" for the mistake beat",
    "constellation": "star patterns belong on a night sky: use the deep_space look (a daylight or photo look shows them on a white sky); for finding north use name big_dipper with pole_star: true",
    "separation": "use one kind per beat (settle, then decant, then filter, then evaporate) so each beat plays only its own step; the glassware is real and see-through, never solid cylinders",
    "creature": "an animal named in the narration is a creature of that kind (or a library animal model), never a capsule, sphere or blob; give it a path or do to make it move",
    "cloth": "compare open and folded with items [{spread: open}, {spread: folded}] so the drying speeds differ on screen",
    "conduction": "heat moving through a pan, rod or spoon is a conduction piece (it times the glow along each material and keeps the handle cool), never a hand-drawn glow or an arrow",
    "light_through": "transparent, translucent and opaque are a light_through piece (torch, beam, panel, wall), never a plain rectangle with a tag",
    "vessel": "glasses, beakers, test tubes and flasks are vessel items (see-through, with the liquid inside), never a cylinder or a model plus a separate water cylinder; what is put in is an add (dissolve, settle, sink, float)",
    "thermometer": "a temperature reading is a thermometer with from and to, never a red stick",
    "plant": "a plant, seedling, leaf, root or stem named in the narration is a plant piece (stage sprout | seedling | plant | flowering) with its labelled parts, never green spheres; growth uses grow, phototropism uses toward_light",
    "orbit": "for the phases use kind phases with positions (the one or two Moon places this beat talks about), not a hand-built Earth and Moon",
}

PIECE_PACKS = {
    "maths": {"fraction_shape", "number_line", "area_grid", "working", "angle", "measure", "coordinate_plane", "graph_live", "shape_2d", "rearrange", "symmetry",
              "circle_parts", "unit_circle", "solid", "place_value", "decimal_grid", "pattern", "balance", "algebra_tiles", "bar_model", "double_number_line",
              "factor_tree", "chart", "chance", "labelled", "compare_size", "position", "day_cycle", "pay", "sort", "tens_ones", "picture_graph", "seasons", "shadow_match"},
    "physics": {"forces", "rays", "thermometer", "vessel", "conduction", "light_through", "circuit", "graph_live", "wave", "magnet_field", "orbit", "constellation", "cloth", "measure", "labelled", "flow_path", "particle_box", "chart", "working", "coordinate_plane"},
    "chemistry": {"beakers", "vessel", "thermometer", "conduction", "light_through", "separation", "cloth", "particle_box", "ph_scale", "atom_model", "reaction", "labelled", "flow_path", "chart", "working"},
    "biology": {"cell", "creature", "plant", "vessel", "flow_path", "life_cycle", "cross_section", "labelled", "chart", "beakers", "particle_box"},
}
