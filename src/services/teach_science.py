"""Science teaching pieces: the Sun, Earth and Moon (day and night, phases, eclipses, seasons), atoms by shell, chemical
reactions whose atoms regroup and are counted on both sides (an unbalanced equation is refused), waves, and the magnetic
field of a bar magnet traced from the real dipole field. Values on screen are computed here."""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, List, Tuple

from src.services.teach_kit import Obj, _appear, _box, _draw, _f, _label, _mat, _num, _p, _r, _seg, _vanish

# Elements 1-20 (symbol, name, mass number of the commonest isotope) and CPK-like colours
ELEMENTS = [("H", "hydrogen", 1), ("He", "helium", 4), ("Li", "lithium", 7), ("Be", "beryllium", 9), ("B", "boron", 11), ("C", "carbon", 12),
            ("N", "nitrogen", 14), ("O", "oxygen", 16), ("F", "fluorine", 19), ("Ne", "neon", 20), ("Na", "sodium", 23), ("Mg", "magnesium", 24),
            ("Al", "aluminium", 27), ("Si", "silicon", 28), ("P", "phosphorus", 31), ("S", "sulfur", 32), ("Cl", "chlorine", 35), ("Ar", "argon", 40),
            ("K", "potassium", 39), ("Ca", "calcium", 40)]
CPK = {"H": "#f2f2f2", "C": "#3a3a3a", "N": "#3050f8", "O": "#ff2a1a", "Cl": "#1ff01f", "Na": "#ab5cf2", "S": "#ffd123", "Mg": "#8aff00", "Fe": "#e06633",
       "Ca": "#3dff00", "K": "#8f40d4", "Cu": "#c88033", "Zn": "#7d80b0", "Al": "#bfa6a6", "P": "#ff8000", "F": "#90e050", "Ag": "#c0c0c0"}


def _shells(z: int) -> List[int]:
    """Bohr-Bury filling for the first 20 elements: 2, 8, 8, then the rest (K: 2,8,8,1; Ca: 2,8,8,2)."""
    out = []
    for cap in (2, 8, 8, 2):
        if z <= 0:
            break
        out.append(min(cap, z)); z -= min(cap, z)
    return out


def atom_model(t: Dict[str, Any]) -> List[Obj]:
    """An atom (Z 1-20, by `element` symbol or name) as a nucleus with its protons and neutrons and electrons going round
    in shells, filled in turn, with the electronic configuration."""
    gid = t["id"]; key = str(t.get("element", "Na")).strip().lower()
    z = next((i + 1 for i, e in enumerate(ELEMENTS) if key in (e[0].lower(), e[1])), None)
    if not z:
        raise ValueError(f"atom_model knows elements 1-20 by symbol or name; got {t.get('element')!r}")
    sym, name, mass = ELEMENTS[z - 1]; shells = _shells(z); at0, step = _f(t, "at", 0.5), _f(t, "step", 0.7)
    out: List[Obj] = [{"type": "sphere", "id": f"{gid}_nucleus", "radius": 0.16, "position": [0, 0, 0], "material": _mat("#ff6a3d")},
                      _label(f"{gid}_nl", f"{z}p {mass - z}n", [0, 0, 0.2], None, size=0.1, color="ink"),
                      _label(f"{gid}_name", f"{name} ({sym})", [0, 1.5, 0], None, size=0.17, color="ink")]
    for k, n in enumerate(shells):
        R = 0.42 + 0.33 * k; at = at0 + step * k; spin = 40 / (k + 1)
        out.append({"type": "curve", "id": f"{gid}_o{k}", "x": f"{R}*cos(2*pi*u)", "y": f"{R}*sin(2*pi*u)", "z": "0", "color": "#8a97ad", "width": 2, "draw": _draw(at, 0.4)})
        out.append({"type": "group", "id": f"{gid}_g{k}", "rotation": [0, 0, f"{_r(spin)}*t"], "children": [
            {"type": "sphere", "id": f"{gid}_e{k}_{i}", "radius": 0.045, "position": _p(R * math.cos(2 * math.pi * i / n), R * math.sin(2 * math.pi * i / n), 0),
             "material": _mat("#2f7bff"), **_appear(at + 0.08 * i, "pop", 0.2)} for i in range(n)]})
    out.append(_label(f"{gid}_cfg", t.get("label", f"{sym}: {', '.join(str(n) for n in shells)}"), [0, -(0.42 + 0.33 * len(shells)) - 0.25, 0], at0 + step * len(shells), size=0.17, color="good"))
    return out


_TERM = re.compile(r"^\s*(\d*)\s*([A-Za-z0-9()]+)\s*$")


def _atoms(formula: str) -> Counter:
    """Atoms in one formula, brackets allowed (Ca(OH)2)."""
    tokens = re.findall(r"[A-Z][a-z]?|\d+|\(|\)", formula); stack = [Counter()]; i = 0
    while i < len(tokens):
        tk = tokens[i]
        if tk == "(":
            stack.append(Counter())
        elif tk == ")":
            grp = stack.pop(); mult = int(tokens[i + 1]) if i + 1 < len(tokens) and tokens[i + 1].isdigit() else 1
            if mult > 1 or (i + 1 < len(tokens) and tokens[i + 1].isdigit()):
                i += 1
            for el, c in grp.items():
                stack[-1][el] += c * mult
        elif tk.isdigit():
            pass
        else:
            mult = int(tokens[i + 1]) if i + 1 < len(tokens) and tokens[i + 1].isdigit() else 1
            stack[-1][tk] += mult
        i += 1
    return stack[0]


def _side(text: str) -> List[Tuple[int, str]]:
    out = []
    for term in text.split("+"):
        m = _TERM.match(term)
        if not m:
            raise ValueError(f"reaction: cannot read {term.strip()!r}")
        out.append((int(m.group(1) or 1), m.group(2)))
    return out


def reaction(t: Dict[str, Any]) -> List[Obj]:
    """A chemical equation acted out: reactant molecules (atoms as coloured balls) break apart and their atoms move into the
    product molecules; the atoms of each element are counted on both sides. An unbalanced equation is refused."""
    gid, eq = t["id"], str(t.get("equation", "2H2 + O2 -> 2H2O")); at, dur = _f(t, "at", 1.0), _f(t, "dur", 2.4)
    lhs, rhs = re.split(r"->|→|=", eq)
    L, R = _side(lhs), _side(rhs)
    cl, cr = Counter(), Counter()
    for n, f in L:
        for el, c in _atoms(f).items():
            cl[el] += n * c
    for n, f in R:
        for el, c in _atoms(f).items():
            cr[el] += n * c
    if cl != cr:
        raise ValueError("reaction is not balanced: " + ", ".join(f"{el} {cl[el]} vs {cr[el]}" for el in sorted(set(cl) | set(cr)) if cl[el] != cr[el]))
    s = _f(t, "atom", 0.17)

    def layout(side, x0, x1):
        """Atom slots per molecule: each molecule a small cluster, molecules spread over [x0, x1] in rows."""
        mols = [f for n, f in side for _ in range(n)]
        slots, centres = [], []; cols = max(1, min(2, len(mols))); w = (x1 - x0) / cols
        for m, f in enumerate(mols):
            cx = x0 + w * (m % cols + 0.5); cy = 0.3 - 1.3 * (m // cols)
            atoms = [el for el, c in sorted(_atoms(f).items(), key=lambda e: -len(e[0]) - (e[0] != "H") * 2) for _ in range(c)]
            heavy = [a for a in atoms if a != "H"] or atoms[:1]; centre = heavy[0]; rest = list(atoms); rest.remove(centre)
            slots.append((centre, cx, cy, f)); centres.append((f, cx, cy))
            for i, el in enumerate(rest):
                ang = math.pi / 2 + 2 * math.pi * i / max(1, len(rest)) + (math.pi / 6 if len(rest) == 2 else 0)
                slots.append((el, cx + 2.0 * s * math.cos(ang), cy + 2.0 * s * math.sin(ang), f))
        return slots, centres
    ls, lc = layout(L, -1.9, -0.35); rs, rc = layout(R, 0.35, 1.9)
    out: List[Obj] = [{"type": "arrow", "id": f"{gid}_arrow", "from": [-0.22, 0.1, 0], "to": [0.22, 0.1, 0], "color": "ink", "thickness": 0.03}]
    free = list(range(len(rs)))
    for k, (el, x, y, _) in enumerate(ls):   # every reactant atom moves to a product slot of the same element
        j = next(q for q in free if rs[q][0] == el); free.remove(j); _, tx, ty, _ = rs[j]
        out.append({"type": "sphere", "id": f"{gid}_a{k}", "radius": _r(s * (1.25 if el != "H" else 0.85)), "position": _p(x, y, 0), "material": _mat(CPK.get(el, "#c9b38a")),
                    "do": [{"move": _p(tx, ty, 0), "at": _r(at + 0.03 * k), "dur": _r(dur)}]})
    sub = lambda f: re.sub(r"(?<=[A-Za-z)])(\d+)", lambda m: "".join("₀₁₂₃₄₅₆₇₈₉"[int(c)] for c in m.group(1)), f)
    for k, (f, x, y) in enumerate(lc):   # each molecule named: the reactants until they break apart, the products once formed
        out.append(_label(f"{gid}_lm{k}", sub(f), [x, y - 2.9 * s, 0.25], None, size=0.16, color="primary", until=at + 0.2))
    for k, (f, x, y) in enumerate(rc):
        out.append(_label(f"{gid}_rm{k}", sub(f), [x, y - 2.9 * s, 0.25], at + dur + 0.1, size=0.16, color="good"))
    out.append(_label(f"{gid}_eq", sub(eq.replace("->", "→")), [0, 1.15, 0], None, size=_f(t, "size", 0.26), color="ink"))
    count = "   ".join(f"{el}: {cl[el]} = {cr[el]}" for el in sorted(cl))
    yb = min([y for _, _, y in lc + rc] + [0.3]) - 0.75   # the tallies and the key go below the lowest molecule
    out.append(_label(f"{gid}_count0", t.get("label", "atoms in = atoms out"), [0, yb, 0], at + dur + 0.4, size=0.19, color="good"))
    out.append(_label(f"{gid}_count", count, [0, yb - 0.32, 0], at + dur + 0.6, size=0.19, color="good"))
    out.append(_label(f"{gid}_lr", "reactants", [-1.1, 0.85, 0], None, size=0.16, color="muted"))
    out.append(_label(f"{gid}_lp", "products", [1.1, 0.85, 0], at + dur, size=0.16, color="muted"))
    for i, el in enumerate(sorted(cl)):   # colour key: which ball is which element
        x = (i - (len(cl) - 1) / 2) * 0.9
        out.append({"type": "sphere", "id": f"{gid}_key{el}", "radius": 0.1, "position": _p(x - 0.32, yb - 0.7, 0), "material": _mat(CPK.get(el, "#c9b38a"))})
        out.append(_label(f"{gid}_keyl{el}", el, [x + 0.12, yb - 0.7, 0], None, size=0.16, color="ink"))
    return out


def wave(t: Dict[str, Any]) -> List[Obj]:
    """A wave made of particles: kind transverse (a rope: particles move up and down while the wave moves along; crest,
    trough, wavelength and amplitude marked) or longitudinal (sound in air: particles move to and fro, making compressions
    and rarefactions). wavelength, amplitude, frequency (shown slowed down)."""
    gid, kind = t["id"], t.get("kind", "transverse"); lam, A, f = _f(t, "wavelength", 0.8), _f(t, "amplitude", 0.22), _f(t, "frequency", 0.6)
    L = _f(t, "length", 2.4); k = 2 * math.pi / lam; w = 2 * math.pi * f; at0 = _f(t, "at", 0.3)
    out: List[Obj] = []
    if kind == "longitudinal":
        n = 40; rows = 5
        out.append({"type": "particles", "id": f"{gid}_air", "count": n * rows, "radius": 0.025, "color": "#2f7bff",
                    "x": f"{_r(-L / 2)}+{_r(L / (n - 1))}*mod(i,{n})+{_r(A * 0.35)}*sin({_r(k)}*({_r(-L / 2)}+{_r(L / (n - 1))}*mod(i,{n}))-{_r(w)}*t)",
                    "y": f"0.12*floor(i/{n})-{0.12 * (rows - 1) / 2}", "z": "0"})
        out.append(_label(f"{gid}_c", "compression", [0, 0.55, 0], at0 + 0.5, size=0.13, color="warn"))
        out.append(_label(f"{gid}_r", "rarefaction", [lam / 2, -0.55, 0], at0 + 0.8, size=0.13, color="primary"))
    else:
        n = 48
        out.append({"type": "particles", "id": f"{gid}_rope", "count": n, "radius": 0.035, "color": "#2f7bff",
                    "x": f"{_r(-L / 2)}+{_r(L / (n - 1))}*i", "y": f"{_r(A)}*sin({_r(k)}*({_r(-L / 2)}+{_r(L / (n - 1))}*i)-{_r(w)}*t)", "z": "0"})
        out.append({"type": "curve", "id": f"{gid}_line", "x": f"{_r(-L / 2)}+{_r(L)}*u", "y": f"{_r(A)}*sin({_r(k)}*({_r(-L / 2)}+{_r(L)}*u)-{_r(w)}*t)", "z": "-0.01", "color": "#9ec1ea", "width": 2})
        out.append(_seg(f"{gid}_axis", [-L / 2, 0, -0.02], [L / 2, 0, -0.02], color="#8a97ad", width=1, dashed=True))
        y = A + 0.2
        out.append({"type": "arrow", "id": f"{gid}_lam1", "from": [0, y, 0], "to": _p(-lam / 2, y, 0), "color": "warn", "thickness": 0.008, **_appear(at0 + 0.6, "fade")})
        out.append({"type": "arrow", "id": f"{gid}_lam2", "from": [0, y, 0], "to": _p(lam / 2, y, 0), "color": "warn", "thickness": 0.008, **_appear(at0 + 0.6, "fade")})
        out.append(_label(f"{gid}_laml", f"wavelength λ", [0, y + 0.15, 0], at0 + 0.8, size=0.13, color="warn"))
        out.append({"type": "arrow", "id": f"{gid}_amp", "from": _p(L / 2 + 0.15, 0, 0), "to": _p(L / 2 + 0.15, A, 0), "color": "good", "thickness": 0.008, **_appear(at0 + 1.2, "fade")})
        out.append(_label(f"{gid}_ampl", "amplitude", [L / 2 + 0.15, -0.15, 0], at0 + 1.3, size=0.12, color="good"))
    if t.get("label"):
        out.append(_label(f"{gid}_label", t["label"], [0, -0.85, 0], _f(t, "label_at", at0 + 1.8), size=0.15, color="good"))
    return out


def magnet_field(t: Dict[str, Any]) -> List[Obj]:
    """A bar magnet (N red, S blue) with its field lines traced from the real dipole field (out of N, into S), arrows on the
    lines, and compass needles around it that point along the field. Field lines draw themselves in turn."""
    gid = t["id"]; at0 = _f(t, "at", 0.4); half = 0.45
    poles = [(half, 0.0, 1.0), (-half, 0.0, -1.0)]   # N at +x, S at -x (as point poles of a short magnet)
    def B(x, y):
        bx = by = 0.0
        for px, py, q in poles:
            dx, dy = x - px, y - py; r3 = max(1e-4, (dx * dx + dy * dy) ** 1.5); bx += q * dx / r3; by += q * dy / r3
        return bx, by
    out: List[Obj] = [_box(f"{gid}_n", [half, 0.22, 0.14], [half / 2, 0, 0], "#e0483d"), _box(f"{gid}_s", [half, 0.22, 0.14], [-half / 2, 0, 0], "#2f7bff"),
                      _label(f"{gid}_nl", "N", [half * 0.6, 0, 0.1], None, size=0.14, color="#ffffff"), _label(f"{gid}_sl", "S", [-half * 0.6, 0, 0.1], None, size=0.14, color="#ffffff")]
    n = max(2, int(t.get("lines", 8)) // 2 * 2)
    for k in range(n):   # start just outside N, above and below it, and follow B round to S (lines straight ahead would leave the frame)
        side = 1 if k % 2 == 0 else -1; a = side * (0.3 * math.pi + 0.55 * math.pi * (k // 2) / max(1, n // 2 - 1))
        x, y = half + 0.06 * math.cos(a), 0.06 * math.sin(a); pts = [[x, y]]
        for _ in range(800):
            bx, by = B(x, y); m = math.hypot(bx, by) or 1; x += 0.012 * bx / m; y += 0.012 * by / m; pts.append([x, y])
            if math.hypot(x + half, y) < 0.05 or abs(x) > 1.8 or abs(y) > 1.4:
                break
        pts = pts[::4]
        out.append({"type": "curve", "id": f"{gid}_l{k}", "points": [_p(px, py, 0) for px, py in pts], "color": "#8e6fd8", "width": 3, "draw": _draw(at0 + 0.25 * k, 0.8)})
        mid = pts[len(pts) // 2]; nxt = pts[min(len(pts) - 1, len(pts) // 2 + 1)]
        ang = math.degrees(math.atan2(nxt[1] - mid[1], nxt[0] - mid[0]))
        out.append({"type": "cone", "id": f"{gid}_h{k}", "radius": 0.035, "height": 0.08, "position": _p(mid[0], mid[1], 0.01), "rotation": [0, 0, _r(ang - 90)], "material": _mat("#8e6fd8"),
                    **_appear(at0 + 0.25 * k + 0.6, "pop", 0.2)})
    comp_at = _f(t, "compass_at", at0 + 0.25 * n + 0.5)
    for k, (cx, cy) in enumerate(t.get("compasses") or [[0, 0.6], [0.9, 0.35], [-0.9, 0.35], [1.15, 0], [-1.15, 0], [0, -0.6]]):
        bx, by = B(cx, cy); ang = math.degrees(math.atan2(by, bx))
        out.append({"type": "cylinder", "id": f"{gid}_cb{k}", "radius": 0.09, "height": 0.02, "rotation": [90, 0, 0], "position": _p(cx, cy, -0.01), "material": _mat("#ffffff"), **_appear(comp_at, "pop", 0.2)})
        out.append({"type": "group", "id": f"{gid}_cn{k}", "position": _p(cx, cy, 0.02), "rotation": [0, 0, _r(ang)], "children": [
            _box(f"{gid}_cr{k}", [0.08, 0.025, 0.01], [0.04, 0, 0], "#e0483d"), _box(f"{gid}_cw{k}", [0.08, 0.025, 0.01], [-0.04, 0, 0], "#3d5a80")], **_appear(comp_at, "pop", 0.2)})
    out.append(_label(f"{gid}_lab", t.get("label", "field lines leave N and enter S"), [0, -1.0, 0], comp_at + 0.4, size=0.14, color="good"))
    return out


def orbit(t: Dict[str, Any]) -> List[Obj]:
    """Sun, Earth and Moon (not to scale): kind day_night (Earth spins; the half facing the Sun is day; an observer in India
    goes from day to night), phases (the Moon at 8 places round the Earth, always lit on the Sun's side, with how it looks
    from Earth), eclipse (solar: Moon between Sun and Earth casting its shadow; lunar: Earth's shadow on the Moon), seasons
    (the tilted Earth at 4 places round the Sun, its axis always pointing the same way)."""
    from src.services.teach_kit import _arc
    gid, kind = t["id"], t.get("kind", "phases"); at0, step = _f(t, "at", 0.5), _f(t, "step", 0.6)
    out: List[Obj] = [_label(f"{gid}_nts", "not to scale", [0, -1.45, 0], None, size=0.1, color="muted")]
    if kind == "day_night":
        out += [{"type": "planet", "id": f"{gid}_earth", "body": "earth", "radius": 0.6, "spin": _f(t, "spin", 25), "longitude": 78, "position": [0, 0, 0]},
                {"type": "light", "id": f"{gid}_sunlight", "kind": "point", "color": "#fff2d0", "intensity": 3, "distance": 20, "position": [-6, 0.5, 2]},
                _label(f"{gid}_sun", "sunlight →", [-1.2, 0.9, 0], None, size=0.15, color="accent"),
                _label(f"{gid}_day", "day", [-0.85, 0, 0.3], at0, size=0.15, color="accent"), _label(f"{gid}_night", "night", [0.85, 0, 0.3], at0, size=0.15, color="primary")]
        return out
    if kind == "phases":   # sun far to the left; Moon at 8 places; each lit on its left (sunward) half
        names = ["new moon", "waxing crescent", "first quarter", "waxing gibbous", "full moon", "waning gibbous", "last quarter", "waning crescent"]
        R, mr, vr = 1.0, 0.12, 0.16
        out[0]["position"] = [1.5, -1.9, 0]   # "not to scale" out of the way of the bottom insets
        out += [{"type": "planet", "id": f"{gid}_earth", "body": "earth", "radius": 0.26, "spin": 8, "position": [0, 0, 0]},
                {"type": "curve", "id": f"{gid}_ring", "x": f"{R}*cos(2*pi*u)", "y": f"{R}*sin(2*pi*u)", "z": "-0.02", "color": "#8a97ad", "width": 2, "dashed": True},
                _label(f"{gid}_sun", "← sunlight", [-1.6, 1.55, 0], None, size=0.16, color="accent")]
        want = t.get("positions")   # which of the 8 places to show (numbers 0-7 or names), in the order given; default all
        order = list(range(8)) if not want else [names.index(str(w).strip().lower()) if not str(w).strip().isdigit() else int(w) % 8 for w in want]
        for n, i in enumerate(order):   # the moon goes anticlockwise starting between Earth and Sun (at the left)
            a = math.pi + 2 * math.pi * i / 8; x, y = R * math.cos(a), R * math.sin(a); at = at0 + step * n
            out.append({"type": "sphere", "id": f"{gid}_m{i}", "radius": mr, "position": _p(x, y, 0), "material": _mat("#30343c"), **_appear(at, "pop", 0.2)})
            out.append({"type": "extrude", "id": f"{gid}_lit{i}", "shape": _arc(0, mr + 0.002, math.pi / 2, 3 * math.pi / 2), "depth": 0.01, "bevel": 0, "position": _p(x, y, mr),
                        "material": _mat("#f4f1e6"), **_appear(at, "pop", 0.2)})   # the sunward (left) half is always lit
            # how it looks from Earth: the lit fraction (1 - cos(phase)) / 2 seen as a disc with a terminator
            ph = 2 * math.pi * i / 8; frac = (1 - math.cos(ph)) / 2; cx, cy = x * 1.6, y * 1.5
            out.append({"type": "cylinder", "id": f"{gid}_v{i}", "radius": vr, "height": 0.01, "rotation": [90, 0, 0], "position": _p(cx, cy, 0), "material": _mat("#30343c"), **_appear(at + 0.2, "pop", 0.2)})
            if frac > 0.01:
                side = 1 if i <= 4 else -1   # waxing: lit on the right as seen from India's northern hemisphere
                pts = []
                for q in range(21):
                    th = -math.pi / 2 + math.pi * q / 20; pts.append([side * vr * math.cos(th), vr * math.sin(th)])
                for q in range(21):
                    th = math.pi / 2 - math.pi * q / 20; pts.append([side * vr * (1 - 2 * frac) * math.cos(th), vr * math.sin(th)])
                out.append({"type": "extrude", "id": f"{gid}_vl{i}", "shape": [_p(*p) for p in pts], "depth": 0.01, "bevel": 0, "position": _p(cx, cy, 0.01), "material": _mat("#f4f1e6"), **_appear(at + 0.2, "pop", 0.2)})
            if want or i % 2 == 0:
                out.append(_label(f"{gid}_n{i}", names[i], [cx, cy + (vr + 0.24) * (1 if y > 0.01 else -1), 0.02], at + 0.3, size=0.13, color="ink"))
        return out
    if kind == "eclipse":
        lunar = t.get("which", "solar") == "lunar"
        sx, ex, mx = -1.3, (0.7 if not lunar else 0.0), (0.0 if not lunar else 0.75)
        out += [{"type": "sphere", "id": f"{gid}_sun", "radius": 0.35, "position": _p(sx, 0, 0), "material": {"color": "#ffcc33", "emissive": "#ffaa00", "emissiveIntensity": 1.2}},
                {"type": "planet", "id": f"{gid}_earth", "body": "earth", "radius": 0.22, "spin": 5, "position": _p(ex, 0, 0)},
                {"type": "planet", "id": f"{gid}_moon", "body": "moon", "radius": 0.07, "spin": 0, "position": _p(mx, 0, 0)}]
        bx = mx if not lunar else ex; br = 0.07 if not lunar else 0.22
        out.append({"type": "extrude", "id": f"{gid}_shadow", "shape": [_p(bx, br), _p(bx + 1.2, br * 0.2), _p(bx + 1.2, -br * 0.2), _p(bx, -br)], "depth": 0.01, "bevel": 0, "position": [0, 0, -0.05],
                    "material": _mat("#16213a", opacity=0.45), **_appear(at0 + 0.5, "fade", 0.6)})
        out.append(_label(f"{gid}_lab", t.get("label", "lunar eclipse: Earth's shadow falls on the Moon" if lunar else "solar eclipse: the Moon's shadow falls on Earth"), [0, -0.75, 0], at0 + 1.0, size=0.14, color="good"))
        for nm, x in (("Sun", sx), ("Earth", ex), ("Moon", mx)):
            out.append(_label(f"{gid}_{nm}", nm, [x, 0.48 if nm != "Moon" else 0.25, 0], None, size=0.12, color="ink"))
        return out
    # seasons: 4 Earth positions round the Sun, axis tilted 23.5 degrees towards +x always
    out.append({"type": "sphere", "id": f"{gid}_sun", "radius": 0.28, "position": [0, 0, 0], "material": {"color": "#ffcc33", "emissive": "#ffaa00", "emissiveIntensity": 1.2}})
    out.append({"type": "curve", "id": f"{gid}_orbit", "x": "1.15*cos(2*pi*u)", "y": "0.55*sin(2*pi*u)", "z": "0", "color": "#8a97ad", "width": 2})
    # the axis leans towards +x, so the Northern Hemisphere faces the Sun when Earth is on the -x side: June there, December opposite
    for i, (lab, a) in enumerate((("June: summer in India", math.pi), ("September", 3 * math.pi / 2), ("December: winter in India", 0.0), ("March", math.pi / 2))):
        x, y = 1.15 * math.cos(a), 0.55 * math.sin(a); at = at0 + step * i
        out.append({"type": "planet", "id": f"{gid}_e{i}", "body": "earth", "radius": 0.13, "spin": 10, "tilt": 23.5, "position": _p(x, y, 0), **_appear(at, "pop", 0.3)})
        out.append({"type": "group", "id": f"{gid}_ax{i}", "position": _p(x, y, 0), "rotation": [0, 0, -23.5],
                    "children": [_box(f"{gid}_axl{i}", [0.01, 0.42, 0.01], [0, 0, 0], "#16213a")], **_appear(at, "pop", 0.3)})
        out.append(_label(f"{gid}_l{i}", lab, [x, y - 0.25 if y <= 0 else y + 0.25, 0.05], at + 0.2, size=0.1, color="ink"))
    return out


MOVES = {"atom_model": atom_model, "reaction": reaction, "wave": wave, "magnet_field": magnet_field, "orbit": orbit}
DOCS = {
    "atom_model": "element (symbol or name, Z 1-20), at, step: nucleus with protons and neutrons, electrons filling shells (2, 8, 8, 2), configuration label",
    "reaction": "equation e.g. \"2H2 + O2 -> 2H2O\" (must balance: refused otherwise), at, dur: atoms leave the reactant molecules and regroup into the products; atoms counted both sides",
    "wave": "kind transverse|longitudinal, wavelength, amplitude, frequency, label: a moving particle wave with wavelength and amplitude marked (or compressions and rarefactions)",
    "magnet_field": "lines, compasses [[x,y]], at, label: a bar magnet's real dipole field lines (N to S) drawn in turn, with compass needles along them",
    "orbit": "kind day_night|phases|eclipse (which solar|lunar)|seasons, at, step: Sun, Earth and Moon geometry (not to scale, said on screen); phases: positions [\"new moon\", \"waxing crescent\", ...] or numbers 0-7 shows only those places, in that order (one per beat to follow the Moon), each with the inset of how it looks from Earth",
}
WRITER_MENU = {
    "atom_model": "an atom (elements 1-20) with its nucleus and electrons filling shells, and its electronic configuration",
    "reaction": "a balanced chemical equation acted out: atoms leave the reactant molecules and regroup into the products, counted on both sides",
    "wave": "a wave of particles: a transverse wave on a rope with wavelength and amplitude, or a sound wave with compressions and rarefactions",
    "magnet_field": "a bar magnet's field lines from N to S with compass needles following them",
    "orbit": "Sun, Earth and Moon: day and night, the phases of the Moon (with how each looks from Earth), solar and lunar eclipses, the seasons from Earth's tilt",
}
