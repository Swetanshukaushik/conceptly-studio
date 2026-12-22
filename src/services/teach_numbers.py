"""Number, algebra, data and chance teaching pieces: place-value blocks, a decimal grid, growing patterns, a balance that
solves an equation step by step, algebra tiles, bar models, a double number line, a factor tree, charts that build up, and
chance experiments that settle towards the true probability. Every number on screen is computed here."""
from __future__ import annotations

import math
import random
from fractions import Fraction
from typing import Any, Dict, List

from src.services.teach_kit import Obj, _appear, _box, _draw, _f, _label, _mat, _num, _p, _r, _seg, _vanish

COLS = ["#2f7bff", "#ffb02e", "#17b978", "#ff6aa2", "#8e6fd8", "#ff4d4d", "#3d5a80"]


def place_value(t: Dict[str, Any]) -> List[Obj]:
    """A whole number as base-ten blocks in columns: thousands (cubes), hundreds (flats), tens (rods), ones (unit cubes),
    each column revealed in turn with its digit and value."""
    gid, n = t["id"], int(t.get("number", 345)); at0, step = _f(t, "at", 0.4), _f(t, "step", 0.8); s = _f(t, "cell", 0.045)
    places = [("thousands", 1000), ("hundreds", 100), ("tens", 10), ("ones", 1)]
    places = [p for p in places if p[1] <= max(1, n)] or [("ones", 1)]
    out: List[Obj] = []; colw = 1.05; x0 = -colw * (len(places) - 1) / 2
    rest = n
    for k, (name, val) in enumerate(places):
        d = rest // val; rest -= d * val; x = x0 + colw * k; at = at0 + step * k; col = COLS[k % len(COLS)]
        out.append(_label(f"{gid}_h{k}", name, [x, 0.95 + 0.18 * (k % 2), 0], at, size=0.11, color="muted"))   # staggered: the names never collide
        for i in range(d):
            if val == 1000:
                out.append(_box(f"{gid}_{name}{i}", [10 * s, 10 * s, 10 * s], [x, 5 * s + i * 10.5 * s, 0], col, **_appear(at + 0.05 * i, "pop", 0.2)))
            elif val == 100:
                out.append(_box(f"{gid}_{name}{i}", [10 * s, 10 * s, s], [x, 5 * s + i * 1.6 * s, -0.02 * i], col, **_appear(at + 0.05 * i, "pop", 0.2)))
            elif val == 10:
                out.append(_box(f"{gid}_{name}{i}", [s, 10 * s, s], [x - 4.5 * 1.4 * s + (i % 9) * 1.4 * s, 5 * s + (i // 9) * 10.5 * s, 0], col, **_appear(at + 0.05 * i, "pop", 0.2)))
            else:
                out.append(_box(f"{gid}_{name}{i}", [s, s, s], [x - 1.5 * s + (i % 3) * 1.4 * s, 0.5 * s + (i // 3) * 1.4 * s, 0], col, **_appear(at + 0.05 * i, "pop", 0.2)))
        out.append(_label(f"{gid}_d{k}", f"{d} × {val} = {d * val}" if val > 1 else f"{d}", [x, -0.18, 0], at + 0.3, size=0.12, color=col))
    out.append(_label(f"{gid}_total", t.get("label", " + ".join(str((n // v) % 10 * v) for _, v in places) + f" = {n}"), [0, -0.45, 0], at0 + step * len(places) + 0.2, size=0.16, color="good"))
    return out


def decimal_grid(t: Dict[str, Any]) -> List[Obj]:
    """A 10 x 10 grid standing for one whole: tenths fill whole columns, hundredths single squares (0.37 = 3 tenths + 7 hundredths)."""
    gid = t["id"]; v = round(_f(t, "value", 0.37), 2); at0 = _f(t, "at", 0.5); s = _f(t, "cell", 0.13)
    tenths, hund = int(v * 10 + 1e-9), int(round(v * 100)) % 10
    out: List[Obj] = []; W = 10 * s
    for i in range(10):
        for j in range(10):
            shaded = i < tenths or (i == tenths and j < hund)
            at = at0 + (0.12 * i if i < tenths else 0.12 * tenths + 0.08 * j) if shaded else None
            out.append(_box(f"{gid}_c{i}_{j}", [s * 0.92, s * 0.92, 0.02], [-W / 2 + s * (i + 0.5), -W / 2 + s * (j + 0.5), 0], "#f4efe6"))
            if shaded:
                out.append(_box(f"{gid}_f{i}_{j}", [s * 0.92, s * 0.92, 0.02], [-W / 2 + s * (i + 0.5), -W / 2 + s * (j + 0.5), 0.015], COLS[0] if i < tenths else COLS[1], **_appear(at, "pop", 0.15)))
    out.append(_label(f"{gid}_l", t.get("label", f"{tenths} tenths + {hund} hundredths = {v:.2f}"), [0, -W / 2 - 0.3, 0.03], at0 + 0.12 * tenths + 0.08 * hund + 0.3, size=0.16, color="good"))
    return out


def pattern(t: Dict[str, Any]) -> List[Obj]:
    """A growing pattern shown stage by stage with its term: kind square (n x n dots), triangular, odd_sum (1 + 3 + 5 + ...
    as nested L shapes), cube (n x n x n blocks), or ap (bars growing by a common difference: first, diff)."""
    gid, kind = t["id"], t.get("kind", "square"); n = max(1, int(t.get("stages", 4))); at0, step = _f(t, "at", 0.4), _f(t, "step", 0.9)
    s = _f(t, "cell", 0.09); out: List[Obj] = []; gap = 0.35
    if kind == "odd_sum":   # one square, its sides extended by 3, 5, 7... cells: 1 + 3 + 5 + ... = n^2
        for k in range(1, n + 1):
            at = at0 + step * (k - 1); col = COLS[(k - 1) % len(COLS)]
            cells = [(k - 1, j) for j in range(k)] + [(i, k - 1) for i in range(k - 1)]
            for q, (i, j) in enumerate(cells):
                out.append(_box(f"{gid}_k{k}_{q}", [s * 0.9, s * 0.9, 0.03], [s * i - n * s / 2, s * j - n * s / 2, 0], col, **_appear(at, "pop", 0.2)))
            out.append(_label(f"{gid}_t{k}", " + ".join(str(2 * j - 1) for j in range(1, k + 1)) + f" = {k * k}", [0, -n * s / 2 - 0.2 - 0.0, 0.03], at + 0.2, size=0.15, color="good",
                              until=at0 + step * k if k < n else None))
        return out
    widths = []
    for k in range(1, n + 1):
        widths.append((k if kind in ("square", "cube") else (k if kind == "triangular" else 1)) * s * (1.3 if kind == "cube" else 1))
    x = -(sum(widths) + gap * (n - 1)) / 2
    for k in range(1, n + 1):
        at = at0 + step * (k - 1); col = COLS[(k - 1) % len(COLS)]; w = widths[k - 1]; cx = x + w / 2; x += w + gap
        if kind == "square":
            term = k * k
            for i in range(k):
                for j in range(k):
                    out.append({"type": "sphere", "id": f"{gid}_k{k}_{i}_{j}", "radius": s * 0.38, "position": _p(cx - w / 2 + s * (i + 0.5), s * (j + 0.5), 0), "material": _mat(col), **_appear(at, "pop", 0.2)})
        elif kind == "triangular":
            term = k * (k + 1) // 2
            for j in range(k):
                for i in range(k - j):
                    out.append({"type": "sphere", "id": f"{gid}_k{k}_{i}_{j}", "radius": s * 0.38, "position": _p(cx - w / 2 + s * (i + 0.5 + j / 2), s * (j + 0.5), 0), "material": _mat(col), **_appear(at, "pop", 0.2)})
        elif kind == "cube":
            term = k ** 3; c = s * 1.3 / 1.3
            for i in range(k):
                for j in range(k):
                    for m in range(k):
                        out.append(_box(f"{gid}_k{k}_{i}_{j}_{m}", [c * 0.9] * 3, [cx - w / 2 + c * (i + 0.5), c * (j + 0.5), -c * m], col, **_appear(at + 0.05 * j, "pop", 0.2)))
        else:   # ap
            a, d = _f(t, "first", 2), _f(t, "diff", 3); term = a + (k - 1) * d
            out.append(_box(f"{gid}_k{k}", [w * 0.8, term * s, 0.05], [cx, term * s / 2, 0], col, **_appear(at, "pop", 0.3)))
        out.append(_label(f"{gid}_t{k}", _num(term), [cx, -0.15, 0.03], at + 0.2, size=0.14, color=col))
    if kind == "ap":
        out.append(_label(f"{gid}_rule", t.get("label", f"aₙ = {_num(_f(t, 'first', 2))} + (n − 1) × {_num(_f(t, 'diff', 3))}"), [0, -0.45, 0.03], at0 + step * n, size=0.15, color="good"))
    elif t.get("label"):
        out.append(_label(f"{gid}_rule", t["label"], [0, -0.45, 0.03], at0 + step * n, size=0.15, color="good"))
    return out


def _eq(a: Fraction, b: Fraction, c: Fraction, var: str = "x") -> str:
    """'a x + b = c' written the way a student would."""
    lhs = ("" if a == 1 else _num(float(a)) if a.denominator == 1 else str(a)) + var
    if b:
        lhs += f" + {_num(float(b))}" if b > 0 else f" − {_num(float(-b))}"
    return f"{lhs} = {_num(float(c)) if c.denominator == 1 else str(c)}"


def balance(t: Dict[str, Any]) -> List[Obj]:
    """A pan balance holding an equation a·x + b = c (x-boxes and unit weights). Each step does the same to both sides,
    so the beam stays level: remove b units, then share into a equal groups, ending at x = value. Checked in code.
    `stage` plays one part, so each beat shows its own step: start (the equation only), remove, share (starts at a·x = c − b), solve (all).
    `wrong: "left_only"`: the b units come off the left pan only and the beam tips toward the heavier pan (the classic mistake)."""
    gid = t["id"]; a, b, c = int(t.get("x", 2)), int(t.get("units", 3)), int(t.get("total", 11)); at0, step = _f(t, "at", 0.6), _f(t, "step", 1.6)
    if a <= 0 or b < 0 or c < b or (c - b) % a:
        raise ValueError(f"balance needs whole numbers with (total - units) divisible by x: {a}x + {b} = {c}")
    stage, wrong = str(t.get("stage", "solve")), t.get("wrong")
    if stage not in ("start", "remove", "share", "solve"):
        raise ValueError(f"balance stage must be start, remove, share or solve; got {stage!r}")
    if stage == "share" and b:   # the beat begins after the units are gone
        c, b = c - b, 0
    xv = (c - b) // a; s = 0.1; Y = 1.06   # Y: the pivot; everything that tips hangs from it
    never = 1e9
    remove_at = at0 + step if (b and stage in ("remove", "solve")) or wrong else never
    share_at = (at0 + (2 if b and stage == "solve" else 1) * step) if stage in ("share", "solve") and a > 1 and not wrong else never
    if remove_at == never and stage == "solve":
        share_at = at0 + step if a > 1 else never
    van = lambda when: _vanish(when) if when < never else {}
    beam: List[Obj] = [_box(f"{gid}_beam", [2.2, 0.05, 0.06], [0, 0, 0], "#3d5a80")]
    for side, sx in (("l", -0.85), ("r", 0.85)):
        beam.append(_seg(f"{gid}_{side}s1", [sx - 0.25, -0.01, 0], [sx - 0.3, 0.55 - Y, 0], color="#8a97ad", width=2))
        beam.append(_seg(f"{gid}_{side}s2", [sx + 0.25, -0.01, 0], [sx + 0.3, 0.55 - Y, 0], color="#8a97ad", width=2))
        beam.append({"type": "cylinder", "id": f"{gid}_{side}pan", "radius": 0.36, "height": 0.03, "position": _p(sx, 0.54 - Y, 0), "material": _mat("#c9ccd1", preset="metal")})
    for i in range(a):   # x boxes on the left; after sharing only the first stays
        px = -0.85 - 0.2 * (a - 1) / 2 + 0.2 * i
        o = _box(f"{gid}_x{i}", [0.17, 0.17, 0.17], [px, 0.63 - Y, 0.05], "#ff6aa2", **_appear(at0, "pop", 0.2))
        if i:
            o.update(van(share_at))
        beam.append(o)
        beam.append(_label(f"{gid}_xl{i}", "x", [px, 0.65 - Y, 0.15], at0, size=0.1, color="ink", **({} if not i else van(share_at))))
    for side, sx, count in (("l", -0.85, b), ("r", 0.85, c)):
        keep = (c - b) // a
        for i in range(count):
            row, colm = divmod(i, 6); x = sx - 0.25 + 0.1 * colm; y = 0.6 + 0.1 * row + (0.2 if side == "l" else 0) - Y
            o = _box(f"{gid}_{side}u{i}", [s * 0.85] * 3, [x, y, -0.05], "#ffb02e", **_appear(at0, "pop", 0.2))
            if side == "l" or (i >= c - b and not wrong):
                o.update(van(remove_at))          # the same b units come off both sides (only the left one if wrong)
            elif i >= keep and not wrong:
                o.update(van(share_at))           # one of a equal shares stays
            beam.append(o)
    tilt = {"type": "group", "id": f"{gid}_tilt", "position": [0, Y, 0], "children": beam}
    if wrong:   # the right pan is now heavier: the beam tips down on the right
        tilt["rotation"] = [0, 0, f"(-9*smooth({_r(remove_at)},{_r(remove_at + 0.7)},t))"]
    out: List[Obj] = [_box(f"{gid}_post", [0.06, 0.9, 0.06], [0, 0.45, 0], "#3d5a80"), {"type": "cone", "id": f"{gid}_pivot", "radius": 0.09, "height": 0.14, "position": [0, 0.97, 0], "material": _mat("#3d5a80")}, tilt]
    E = lambda aa, bb, cc: _eq(Fraction(aa), Fraction(bb), Fraction(cc))
    if wrong:
        steps = [(E(a, b, c), ""), (E(a, 0, c), f"took {b} from the left pan only"), ]
        out.append(_label(f"{gid}_bad", "not balanced!", [0, 1.85, 0], remove_at + 0.6, size=0.2, color="#e0303a"))
    else:
        steps = [(E(a, b, c), "")]
        if remove_at < never:
            steps.append((E(a, 0, c - b), f"take {b} from both sides"))
        if share_at < never:
            steps.append((E(1, 0, xv), f"divide both sides by {a}"))
    for k, (e, note) in enumerate(steps):
        at = at0 + step * k; last = k == len(steps) - 1
        out.append(_label(f"{gid}_eq{k}", e, [0, 1.55, 0], at + 0.2, size=0.2, color="#e0303a" if wrong and last else ("good" if last and k else "ink"), until=None if last else at0 + step * (k + 1)))
        if note:
            out.append(_label(f"{gid}_n{k}", note, [0, 1.3, 0], at, size=0.13, color="warn", until=None if last else at0 + step * (k + 1)))
    return out


def algebra_tiles(t: Dict[str, Any]) -> List[Obj]:
    """Algebra made of areas: kind square_sum ((a+b)^2 = a^2 + 2ab + b^2), square_diff ((a-b)^2 = a^2 - 2ab + b^2, shown by
    trimming strips), diff_squares (a^2 - b^2 = (a+b)(a-b) by moving a strip), distributive (a(b+c) = ab + ac). a, b sizes."""
    gid, kind = t["id"], t.get("kind", "square_sum"); A, B = _f(t, "a", 1.0), _f(t, "b", 0.5); at0, step = _f(t, "at", 0.4), _f(t, "step", 0.9)
    out: List[Obj] = []
    def tile(tid, w, h, x, y, col, at, lab):
        out.append(_box(f"{gid}_{tid}", [w - 0.02, h - 0.02, 0.04], [x, y, 0], col, **_appear(at, "pop", 0.25)))
        if lab:
            out.append(_label(f"{gid}_{tid}l", lab, [x, y, 0.05], at + 0.2, size=0.15, color="ink"))
    if kind == "distributive":
        C = _f(t, "c", 0.7)
        tile("ab", B, A, -C / 2, 0, COLS[0], at0, "ab"); tile("ac", C, A, B / 2, 0, COLS[1], at0 + step, "ac")
        out.append(_label(f"{gid}_eq", "a(b + c) = ab + ac", [0, A / 2 + 0.3, 0.05], at0 + 2 * step, size=0.17, color="good"))
        out.append(_label(f"{gid}_a", "a", [-(B + C) / 2 - 0.15, 0, 0.05], at0, size=0.13, color="muted"))
        return out
    x0, y0 = -(A + B) / 2, -(A + B) / 2
    if kind == "square_sum":
        tile("a2", A, A, x0 + A / 2, y0 + A / 2, COLS[0], at0, "a²")
        tile("ab1", B, A, x0 + A + B / 2, y0 + A / 2, COLS[1], at0 + step, "ab")
        tile("ab2", A, B, x0 + A / 2, y0 + A + B / 2, COLS[1], at0 + step * 1.4, "ab")
        tile("b2", B, B, x0 + A + B / 2, y0 + A + B / 2, COLS[2], at0 + step * 2, "b²")
        out.append(_label(f"{gid}_eq", "(a + b)² = a² + 2ab + b²", [0, (A + B) / 2 + 0.3, 0.05], at0 + step * 3, size=0.17, color="good"))
        out.append(_label(f"{gid}_sa", "a", [x0 + A / 2, y0 - 0.15, 0.05], None, size=0.12, color="muted"))
        out.append(_label(f"{gid}_sb", "b", [x0 + A + B / 2, y0 - 0.15, 0.05], None, size=0.12, color="muted"))
    elif kind == "diff_squares":   # a^2 with a b^2 corner removed; the remaining strip moves to make an (a+b) by (a-b) rectangle
        mv = at0 + step * 1.5
        tile("big", A, A - B, x0 + A / 2, y0 + (A - B) / 2, COLS[0], at0, "")
        out.append(_box(f"{gid}_corner", [B - 0.02, B - 0.02, 0.04], [x0 + A - B / 2, y0 + A - B / 2, 0], "#ff4d4d", **_appear(at0, "pop", 0.25), **_vanish(at0 + step)))
        out.append(_label(f"{gid}_cl", "b² taken away", [x0 + A + 0.3, y0 + A - B / 2, 0.05], at0 + 0.3, size=0.12, color="warn", until=at0 + step))
        out.append(_box(f"{gid}_strip", [A - B - 0.02, B - 0.02, 0.04], [x0 + (A - B) / 2, y0 + A - B / 2, 0], COLS[1], rotation=[0, 0, f"mix(0,-90,smooth({_r(mv)},{_r(mv + 1.0)},t))"],
                        do=[{"move": _p(x0 + A + B / 2, y0 + (A - B) / 2, 0), "at": _r(mv), "dur": 1.0}], **_appear(at0, "pop", 0.25)))   # turned on its side, it completes an (a + b) by (a − b) rectangle
        out.append(_label(f"{gid}_w", "a + b", [x0 + (A + B) / 2, y0 - 0.15, 0.05], mv + 1.1, size=0.12, color="muted"))
        out.append(_label(f"{gid}_h", "a − b", [x0 - 0.2, y0 + (A - B) / 2, 0.05], mv + 1.1, size=0.12, color="muted"))
        out.append(_label(f"{gid}_eq", "a² − b² = (a + b)(a − b)", [0, (A + B) / 2 + 0.3, 0.05], at0 + step * 3, size=0.17, color="good"))
    return out


def bar_model(t: Dict[str, Any]) -> List[Obj]:
    """Bar model for ratio, proportion and parts of a whole: bars made of equal units, the unit's value worked out from the
    total, and every bar's amount written on it. bars [{label, units}], total (of all units) or unit_value."""
    gid, bars = t["id"], t.get("bars") or [{"label": "A", "units": 2}, {"label": "B", "units": 3}]
    at0, step = _f(t, "at", 0.4), _f(t, "step", 0.8); u = _f(t, "cell", 0.32)
    units = sum(int(b["units"]) for b in bars); total = t.get("total")
    uv = Fraction(str(total)) / units if total is not None else Fraction(str(t.get("unit_value", 1)))
    out: List[Obj] = []; maxu = max(int(b["units"]) for b in bars); x0 = -maxu * u / 2
    for k, b in enumerate(bars):
        y = (len(bars) - 1) / 2 * 0.45 - 0.45 * k; at = at0 + step * k; col = b.get("color", COLS[k % len(COLS)])
        out.append(_label(f"{gid}_n{k}", b.get("label", ""), [x0 - 0.35, y, 0], at, size=0.13, color="ink"))
        for i in range(int(b["units"])):
            out.append(_box(f"{gid}_b{k}_{i}", [u - 0.02, 0.3, 0.04], [x0 + u * (i + 0.5), y, 0], col, **_appear(at + 0.06 * i, "pop", 0.2)))
            out.append(_label(f"{gid}_u{k}_{i}", _num(float(uv)) if uv.denominator == 1 else str(uv), [x0 + u * (i + 0.5), y, 0.05], at0 + step * len(bars) + 0.3, size=0.1, color="ink"))
        amt = uv * int(b["units"])
        out.append(_label(f"{gid}_a{k}", _num(float(amt)) if amt.denominator == 1 else str(amt), [x0 + u * int(b["units"]) + 0.3, y, 0], at0 + step * len(bars) + 0.8, size=0.15, color=col))
    if total is not None:
        out.append(_label(f"{gid}_tot", t.get("label", f"{units} units = {total} → 1 unit = {_num(float(uv)) if uv.denominator == 1 else uv}"), [0, -(len(bars) - 1) / 2 * 0.45 - 0.5, 0], at0 + step * len(bars), size=0.15, color="good"))
    return out


def double_number_line(t: Dict[str, Any]) -> List[Obj]:
    """Two number lines that stay in step (kg and ₹, km and hours): matching pairs appear one under the other."""
    gid, pairs = t["id"], t.get("pairs") or [[1, 40], [2, 80], [3, 120]]
    top, bot = t.get("top", ""), t.get("bottom", ""); L = _f(t, "length", 2.4); at0, step = _f(t, "at", 0.4), _f(t, "step", 0.7)
    mx = max(float(p[0]) for p in pairs) or 1; X = lambda v: -L / 2 + L * v / mx
    out: List[Obj] = [_box(f"{gid}_lt", [L + 0.1, 0.02, 0.02], [0, 0.3, 0], "#16213a"), _box(f"{gid}_lb", [L + 0.1, 0.02, 0.02], [0, -0.3, 0], "#16213a"),
                      _label(f"{gid}_tt", top, [-L / 2 - 0.35, 0.3, 0], None, size=0.13, color="primary"), _label(f"{gid}_bt", bot, [-L / 2 - 0.35, -0.3, 0], None, size=0.13, color="accent")]
    for k, (a, b) in enumerate([[0, 0]] + [list(p) for p in pairs]):
        x = X(float(a)); at = at0 + step * k
        out += [_box(f"{gid}_t{k}", [0.02, 0.1, 0.02], [x, 0.3, 0], "#16213a"), _box(f"{gid}_b{k}", [0.02, 0.1, 0.02], [x, -0.3, 0], "#16213a"),
                _label(f"{gid}_tv{k}", _num(float(a)), [x, 0.48, 0], at, size=0.13, color="primary"), _label(f"{gid}_bv{k}", _num(float(b)), [x, -0.48, 0], at + 0.2, size=0.13, color="accent")]
        if k:
            out.append(_seg(f"{gid}_m{k}", [x, 0.24, 0.01], [x, -0.24, 0.01], color="#8a97ad", width=2, dashed=True, draw=_draw(at, 0.3)))
    return out


def factor_tree(t: Dict[str, Any]) -> List[Obj]:
    """A number split into factor pairs until only primes remain (primes ringed), ending with its prime factorisation."""
    gid, n = t["id"], int(t.get("number", 60)); at0, step = _f(t, "at", 0.4), _f(t, "step", 0.6)
    if n < 2:
        raise ValueError("factor_tree needs a whole number above 1")
    out: List[Obj] = []; primes: List[int] = []; counter = [0]
    def smallest(m):
        return next(p for p in range(2, int(math.isqrt(m)) + 2) if m % p == 0) if any(m % p == 0 for p in range(2, int(math.isqrt(m)) + 1)) else m
    def node(m, x, y, depth, at):
        k = counter[0]; counter[0] += 1; prime = smallest(m) == m
        out.append(_label(f"{gid}_n{k}", str(m), [x, y, 0], at, size=0.17, color="good" if prime else "ink"))
        if prime:
            primes.append(m)
            out.append({"type": "torus", "id": f"{gid}_r{k}", "radius": 0.13, "tube": 0.012, "position": _p(x, y, -0.01), "material": _mat("#17b978"), **_appear(at, "pop", 0.2)})
            return
        p = smallest(m); q = m // p; dx = max(0.25, 0.7 / (depth + 1))
        out.append(_seg(f"{gid}_e{k}a", [x, y - 0.1, 0], [x - dx, y - 0.35, 0], color="#8a97ad", width=3, draw=_draw(at + 0.2, 0.3)))
        out.append(_seg(f"{gid}_e{k}b", [x, y - 0.1, 0], [x + dx, y - 0.35, 0], color="#8a97ad", width=3, draw=_draw(at + 0.2, 0.3)))
        node(p, x - dx, y - 0.45, depth + 1, at + step)
        node(q, x + dx, y - 0.45, depth + 1, at + step)
    node(n, 0, 0.9, 0, at0)
    ps = sorted(primes); prod = " × ".join(str(p) for p in ps)
    out.append(_label(f"{gid}_f", f"{n} = {prod}", [0, -1.4, 0], at0 + step * (len(ps) + 1), size=0.18, color="good"))
    return out


def chart(t: Dict[str, Any]) -> List[Obj]:
    """A chart that builds up item by item: kind bar | pictograph (icons, each worth `per`) | pie (sectors with their share) |
    line. data [{label, value}], title, ylabel. Values, shares and angles are computed."""
    from src.services.teach_kit import _arc
    gid, kind, data = t["id"], t.get("kind", "bar"), t.get("data") or [{"label": "A", "value": 3}, {"label": "B", "value": 5}]
    at0, step = _f(t, "at", 0.4), _f(t, "step", 0.6); out: List[Obj] = []
    vals = [float(d["value"]) for d in data]; vmax = max(vals) or 1; n = len(data)
    if t.get("title"):
        out.append(_label(f"{gid}_title", t["title"], [0, 1.25, 0], at0 - 0.2, size=0.16, color="ink"))
    if kind == "pie":
        tot = sum(vals); a = math.pi / 2; R = _f(t, "radius", 0.8)
        for k, (d, v) in enumerate(zip(data, vals)):
            span = 2 * math.pi * v / tot; at = at0 + step * k
            out.append({"type": "extrude", "id": f"{gid}_s{k}", "shape": _arc(0, R, a - span, a), "depth": 0.05, "material": _mat(COLS[k % len(COLS)]), **_appear(at, "pop", 0.3)})
            mid = a - span / 2
            out.append(_label(f"{gid}_l{k}", f"{d['label']} {_num(round(100 * v / tot, 1))}%", [(R + 0.35) * math.cos(mid), (R + 0.2) * math.sin(mid), 0.05], at + 0.2, size=0.12, color="ink"))
            a -= span
        return out
    W, H = _f(t, "width", 2.0), _f(t, "height", 1.3); bw = W / n
    out += [{"type": "arrow", "id": f"{gid}_xa", "from": _p(-W / 2 - 0.05, 0, 0), "to": _p(W / 2 + 0.15, 0, 0), "color": "ink", "thickness": 0.008},
            {"type": "arrow", "id": f"{gid}_ya", "from": _p(-W / 2, -0.03, 0), "to": _p(-W / 2, H + 0.15, 0), "color": "ink", "thickness": 0.008}]
    if t.get("ylabel"):
        out.append(_label(f"{gid}_yl", t["ylabel"], [-W / 2, H + 0.3, 0], None, size=0.12, color="muted"))
    pts = []
    for k, (d, v) in enumerate(zip(data, vals)):
        x = -W / 2 + bw * (k + 0.5); h = H * v / vmax; at = at0 + step * k; col = COLS[k % len(COLS)]
        out.append(_label(f"{gid}_x{k}", d["label"], [x, -0.14, 0], at, size=0.11, color="ink"))
        if kind == "pictograph":
            per = float(t.get("per", 1)); icons = v / per
            for i in range(int(math.ceil(icons - 1e-9))):
                frac = min(1, icons - i)
                out.append({"type": "sphere", "id": f"{gid}_i{k}_{i}", "radius": 0.06, "scale": _p(frac, 1, 1), "position": _p(x, 0.09 + 0.15 * i, 0), "material": _mat(col), **_appear(at + 0.05 * i, "pop", 0.2)})
        elif kind == "line":
            pts.append([x, h]); out.append({"type": "sphere", "id": f"{gid}_p{k}", "radius": 0.04, "position": _p(x, h, 0.02), "material": _mat(col), **_appear(at, "pop", 0.2)})
        else:
            grow = f"(smooth({_r(at)},{_r(at + 0.5)},t)+0.0001)"   # rises from the axis
            out.append({"type": "box", "id": f"{gid}_b{k}", "size": _p(bw * 0.6, h, 0.06), "position": [_r(x), f"{_r(h / 2)}*{grow}", 0], "material": _mat(col), "scale": [1, grow, 1]})
        out.append(_label(f"{gid}_v{k}", _num(v), [x, (0.09 + 0.15 * math.ceil(v / float(t.get('per', 1)))) if kind == "pictograph" else h + 0.12, 0.03], at + 0.4, size=0.12, color=col))
    if kind == "line" and len(pts) > 1:
        out.append({"type": "curve", "id": f"{gid}_line", "points": [_p(x, y, 0.01) for x, y in pts], "color": "primary", "width": 4, "draw": _draw(at0, step * n)})
    if kind == "pictograph":
        out.append(_label(f"{gid}_key", t.get("key", f"● = {_num(float(t.get('per', 1)))}"), [W / 2 - 0.2, H + 0.1, 0], at0, size=0.12, color="muted"))
    return out


def chance(t: Dict[str, Any]) -> List[Obj]:
    """A chance experiment run many times (kind coin | die): bars of how often each outcome came up after 10, 100 and 1000
    tries, settling towards the true probability (a dashed line). The tries are a fixed pseudo-random sequence (seed), so the
    counts shown are exact and repeatable."""
    gid, kind = t["id"], t.get("kind", "coin"); at0, step = _f(t, "at", 0.5), _f(t, "step", 1.4)
    outcomes = ["H", "T"] if kind == "coin" else ["1", "2", "3", "4", "5", "6"]
    rng = random.Random(int(t.get("seed", 7))); rolls = [rng.choice(outcomes) for _ in range(1000)]
    W, H = _f(t, "width", 2.0), _f(t, "height", 1.2); bw = W / len(outcomes); p = 1 / len(outcomes); top = 2 * p
    out: List[Obj] = [{"type": "arrow", "id": f"{gid}_xa", "from": _p(-W / 2 - 0.05, 0, 0), "to": _p(W / 2 + 0.15, 0, 0), "color": "ink", "thickness": 0.008},
                      _seg(f"{gid}_p", [-W / 2, H * p / top, 0.02], [W / 2, H * p / top, 0.02], color="#ff4d4d", width=3, dashed=True),
                      _label(f"{gid}_pl", f"probability = 1/{len(outcomes)} = {p:.2f}".rstrip("0").rstrip("."), [W / 2 + 0.1, H * p / top + 0.12, 0.02], None, size=0.12, color="warn")]
    trials = [int(x) for x in t.get("trials", [10, 100, 1000])]
    for k, o in enumerate(outcomes):
        out.append(_label(f"{gid}_o{k}", {"H": "heads", "T": "tails"}.get(o, o), [-W / 2 + bw * (k + 0.5), -0.14, 0], None, size=0.12, color="ink"))
    for j, n in enumerate(trials):
        at = at0 + step * j; nxt = at0 + step * (j + 1) if j + 1 < len(trials) else None
        for k, o in enumerate(outcomes):
            f = rolls[:n].count(o) / n; h = max(0.005, H * min(f, top) / top); x = -W / 2 + bw * (k + 0.5)
            out.append(_box(f"{gid}_b{j}_{k}", [bw * 0.55, h, 0.05], [x, h / 2, 0], COLS[k % len(COLS)], **_appear(at, "pop", 0.25), **_vanish(nxt)))
            out.append(_label(f"{gid}_v{j}_{k}", f"{rolls[:n].count(o)}/{n}", [x, h + 0.12, 0.03], at + 0.2, size=0.1, color="ink", until=nxt))
        out.append(_label(f"{gid}_n{j}", f"after {n} {'tosses' if kind == 'coin' else 'rolls'}", [0, H + 0.25, 0], at, size=0.15, color="good", until=nxt))
    return out


MOVES = {"place_value": place_value, "decimal_grid": decimal_grid, "pattern": pattern, "balance": balance, "algebra_tiles": algebra_tiles,
         "bar_model": bar_model, "double_number_line": double_number_line, "factor_tree": factor_tree, "chart": chart, "chance": chance}
DOCS = {
    "place_value": "number (whole), at, step: base-ten blocks by column (thousands cubes, hundreds flats, tens rods, ones) with each column's value",
    "decimal_grid": "value (0.01..1), at: a 10x10 grid with tenths as columns and hundredths as squares",
    "pattern": "kind square|triangular|odd_sum|cube|ap (first, diff), stages, at, step, label: a growing pattern stage by stage with each term",
    "balance": "x (how many x), units, total (a·x + units = total, whole numbers), at, step: the same is done to both pans until x = value; the equation is written at each step. stage: start (equation only) | remove | share | solve (default), so each beat shows just its own step; wrong: \"left_only\" takes the units off the left pan only and the beam tips (the mistake)",
    "algebra_tiles": "kind square_sum|diff_squares|distributive, a, b, c: identities as areas",
    "bar_model": "bars [{label, units}], total (or unit_value): ratio and parts-of-a-whole bars, the unit's value and each bar's amount",
    "double_number_line": "pairs [[top, bottom], ...], top, bottom (names): two lines in step (proportion, rates, unit price)",
    "factor_tree": "number: split into factors until primes (ringed), ending with the prime factorisation",
    "chart": "kind bar|pictograph (per, key)|pie|line, data [{label, value}], title, ylabel: builds up item by item; pie shows percentages",
    "chance": "kind coin|die, trials [10, 100, 1000], seed: bars of outcome counts settle towards the true probability (dashed line)",
}
WRITER_MENU = {
    "place_value": "a number built from base-ten blocks: thousands, hundreds, tens and ones with their values",
    "decimal_grid": "a decimal shaded on a 10 by 10 grid (tenths and hundredths)",
    "pattern": "a growing pattern (square, triangular, odd numbers adding to squares, cubes, an arithmetic progression) stage by stage",
    "balance": "an equation on a pan balance solved by doing the same to both sides, step by step, until x = its value",
    "algebra_tiles": "algebraic identities as areas: (a+b)², a²−b², a(b+c)",
    "bar_model": "a bar model for ratios and parts of a whole, finding the value of one unit",
    "double_number_line": "two number lines in step for proportion and rates (kg and rupees, km and hours)",
    "factor_tree": "a factor tree ending in the prime factorisation",
    "chart": "a bar chart, pictograph, pie chart or line graph building up from data",
    "chance": "a coin or die thrown 10, 100, 1000 times, the counts settling towards the true probability",
}
