"""Teaching pieces for the youngest viewers (Classes 1 to 3): comparing sizes, where things are, the parts of the day, paying for
something and sorting into groups. Like the other kit pieces, each takes the designer's `teach` object and returns real scene
objects with ids `<id>_<part>`, timed by `at`/`step`. Real things stand on y = 0 of the piece (put the piece on a table top or
the floor); everything stays narrow enough for the tall phone frame.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List

Obj = Dict[str, Any]
CARD = "#16213a"


def _r(x: float) -> float:
    return round(float(x), 3)


def _mat(color: str, **kw: Any) -> Dict[str, Any]:
    m = {"preset": "matte", "color": color}
    m.update(kw)
    return m


def _label(oid: str, text: Any, at: float, pin: str = None, pos: List[float] = None, color: str = "accent", size: float = 0.22,
           until: float = None) -> Obj:
    o: Obj = {"type": "label", "id": oid, "text": str(text), "size": size, "color": color, "appear": {"at": _r(at)}}
    if pin:
        o["pin"] = pin
    else:
        o["position"] = [_r(v) for v in pos or [0, 0, 0]]
    if until is not None:
        o["vanish"] = {"at": _r(until), "duration": 0.3}
    return o


def _thing(item: Dict[str, Any], oid: str, pos: List[float], **extra: Any) -> Obj:
    o = copy.deepcopy(item); o.pop("width", None)
    o.update({"id": oid, "position": [_r(v) for v in pos]}); o.update(extra)
    return o


def _open_box(oid: str, w: float, h: float, d: float, pos: List[float], color: str = "#c08a55") -> Obj:
    """An open-topped box (a basket, a crate) built from five thin sides, so what is inside shows from above."""
    t = 0.025
    kids = [{"type": "box", "size": [w, t, d], "position": [0, t / 2, 0]},
            {"type": "box", "size": [w, h, t], "position": [0, h / 2, -d / 2]},
            {"type": "box", "size": [w, h * 0.45, t], "position": [0, h * 0.225, d / 2]},   # a low front: what is inside shows
            {"type": "box", "size": [t, h, d], "position": [-w / 2, h / 2, 0]},
            {"type": "box", "size": [t, h, d], "position": [w / 2, h / 2, 0]}]
    for k in kids:
        k["material"] = _mat(color, surface="cardboard")
        k["size"] = [_r(v) for v in k["size"]]; k["position"] = [_r(v) for v in k["position"]]
    return {"type": "group", "id": oid, "position": [_r(v) for v in pos], "children": kids}


def _pencil(n: float, col: str) -> List[Obj]:
    """A real pencil lying along +x from 0 to n: painted six-sided body, metal ferrule and eraser at the back, sharpened bare-wood
    cone with a graphite tip at the front."""
    r, tip, back = 0.045, min(0.14, 0.25 * n), 0.07
    body = max(0.05, n - tip - back)
    lay = [0, 0, -90]
    return [{"type": "cylinder", "radius": 0.042, "height": 0.045, "sides": 24, "rotation": lay, "position": [_r(0.0225), 0, 0], "material": _mat("#e88a9a", roughness=0.9)},
            {"type": "cylinder", "radius": r, "height": _r(back - 0.045), "sides": 24, "rotation": lay, "position": [_r(0.045 + (back - 0.045) / 2), 0, 0], "material": {"preset": "metal", "color": "#c8c2b0", "roughness": 0.35}},
            {"type": "cylinder", "radius": r, "height": _r(body), "sides": 6, "rotation": lay, "position": [_r(back + body / 2), 0, 0], "material": {"preset": "plastic", "color": col, "roughness": 0.45}},
            {"type": "cone", "radius": r, "height": _r(tip), "sides": 6, "rotation": lay, "position": [_r(back + body + tip / 2), 0, 0], "material": _mat("#e2c08d", surface="wood")},
            {"type": "cone", "radius": _r(r * 0.32), "height": _r(tip * 0.32), "sides": 12, "rotation": lay, "position": [_r(n - tip * 0.16), 0, 0], "material": {"preset": "matte", "color": "#2b2b2e", "roughness": 0.5}}]


# ------------------------------------------------------------------ comparing sizes
def compare_size(t: Dict[str, Any]) -> List[Obj]:
    """`kind` length: sticks, ribbons or pencils of the given `length`s, one above the other from one start line, so the longer one
    sticks out; `kind` height: things standing side by side on one base line, a dashed line from the shorter one's top.
    `items` [{label, length | height, color, item}], `winner` (index), `verdict` ("longer", "taller"), `at`, `step`."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.6))
    items = list(t.get("items") or [])[:4]; kind = t.get("kind", "length"); win = t.get("winner")
    out: List[Obj] = []
    colours = ["#e8b100", "#c8102e", "#1f5fa8", "#2e7d32"]   # yellow, red, blue, green pencils
    if kind == "height":
        hs = [float(it.get("height", (it.get("item") or {}).get("height", 0.4))) for it in items]
        w = max(0.35, max(hs or [0.4]) * 0.45); xs = [(j - (len(items) - 1) / 2) * w for j in range(len(items))]
        out.append({"type": "box", "id": f"{gid}_base", "size": [_r(w * len(items) + 0.2), 0.02, 0.4], "position": [0, 0.01, 0], "material": _mat("#7a5a3a", surface="wood")})
        for j, (it, h, x) in enumerate(zip(items, hs, xs)):
            a = at + j * step
            if it.get("item"):
                o = _thing({**it["item"], "height": h}, f"{gid}_i{j}", [x, 0.02, 0], appear={"at": _r(a), "style": "pop"})
            else:
                o = {"type": "box", "id": f"{gid}_i{j}", "size": [_r(w * 0.6), _r(h), _r(w * 0.6)], "position": [_r(x), _r(0.02 + h / 2), 0],
                     "material": _mat(it.get("color", colours[j % 4])), "bevel": 0.02, "appear": {"at": _r(a), "style": "grow"}}
            if win == j:
                o["do"] = [{"pulse": 0.15, "at": _r(at + len(items) * step + 0.6)}]
            out.append(o)
            if it.get("label"):
                out.append(_label(f"{gid}_l{j}", it["label"], a + 0.2, pin=f"{gid}_i{j}", size=0.2))
        if len(hs) >= 2:
            lo = min(hs); y = 0.02 + lo
            out.append({"type": "curve", "id": f"{gid}_line", "points": [[_r(xs[0] - w / 2), _r(y), 0.05], [_r(xs[-1] + w / 2), _r(y), 0.05]],
                        "color": "warn", "width": 3, "dashed": True, "draw": f"clamp((t-{_r(at + len(items) * step)})/0.5,0,1)"})
    else:
        ls = [float(it.get("length", 1.0)) for it in items]; L = max(ls or [1.0]); k = min(1.0, 1.4 / L)   # the longest fits ~1.4 wide
        x0 = -L * k / 2; gap = 0.26
        out.append({"type": "box", "id": f"{gid}_start", "size": [0.03, _r(gap * len(items) + 0.1), 0.03], "position": [_r(x0 - 0.03), _r(gap * (len(items) - 1) / 2 + 0.05), 0], "material": _mat("#7a5230", surface="wood")})
        for j, (it, l) in enumerate(zip(items, ls)):
            a, y, n = at + j * step, gap * (len(items) - 1 - j) + 0.05, l * k
            col = it.get("color", colours[j % 4])
            o = {"type": "group", "id": f"{gid}_i{j}", "position": [_r(x0), _r(y), 0], "appear": {"at": _r(a), "style": "fade"}, "children": _pencil(n, col)}
            if win == j:
                o["do"] = [{"pulse": 0.12, "at": _r(at + len(items) * step + 0.6)}]
            out.append(o)
            if it.get("label"):
                out.append(_label(f"{gid}_l{j}", it["label"], a + 0.2, pos=[x0 + n + 0.28, y, 0], size=0.16, color="ink"))
    if t.get("verdict") and win is not None and 0 <= int(win) < len(items):
        out.append(_label(f"{gid}_verdict", t["verdict"], at + len(items) * step + 0.7, pin=f"{gid}_i{int(win)}", color="good", size=0.26))
    return out


# ------------------------------------------------------------------ where things are
def position(t: Dict[str, Any]) -> List[Obj]:
    """A `container` (any item, default an open box of `size` [w, h, d]) and `things` [{item, where, label, at}] placed
    inside | outside | on | under | left | right | in_front | behind it. Each thing pops in at its place with its word."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.9))
    w, h, d = [float(v) for v in (list(t.get("size") or [0.6, 0.24, 0.45]) + [0.6, 0.24, 0.45])[:3]]
    lifted = any(th.get("where") == "under" for th in t.get("things") or [])
    y0 = 0.32 if lifted else 0.0   # something goes under: the box stands on a little table
    out: List[Obj] = []
    if lifted:
        out.append({"type": "box", "id": f"{gid}_table", "size": [_r(w + 0.2), 0.04, _r(d + 0.1)], "position": [0, _r(y0 - 0.02), 0], "material": _mat("#a0703f", surface="wood")})
        for sx in (-1, 1):
            out.append({"type": "box", "id": f"{gid}_leg{'l' if sx < 0 else 'r'}", "size": [0.04, _r(y0 - 0.04), 0.04], "position": [_r(sx * (w / 2 + 0.05)), _r((y0 - 0.04) / 2), 0], "material": _mat("#7a5230", surface="wood")})
    if t.get("container"):
        out.append(_thing(t["container"], f"{gid}_box", [0, y0, 0]))
    else:
        out.append(_open_box(f"{gid}_box", w, h, d, [0, y0, 0], t.get("color", "#c08a55")))
    place = {"inside": [0, y0 + 0.03, 0], "on": [0, y0 + h + 0.01, 0], "under": [0, 0, 0], "outside": [w / 2 + 0.3, 0, 0.15],
             "left": [-(w / 2 + 0.3), y0 if lifted else 0, 0], "right": [w / 2 + 0.3, y0 if lifted else 0, 0],
             "in_front": [0, 0, d / 2 + 0.3], "behind": [0, y0 if lifted else 0, -(d / 2 + 0.35)], "beside": [w / 2 + 0.3, 0, 0]}
    for k, th in enumerate(t.get("things") or []):
        where = str(th.get("where", "inside")).replace(" ", "_")
        p = place.get(where, place["inside"]); a = float(th.get("at", at + k * step))
        out.append(_thing(th["item"], f"{gid}_t{k}", p, appear={"at": _r(a), "style": "pop"}))
        if th.get("label", where.replace("_", " ")):
            out.append(_label(f"{gid}_tl{k}", th.get("label", where.replace("_", " ")), a + 0.2, pin=f"{gid}_t{k}", color="primary", size=0.22))
        if where in ("left", "right"):   # an arrow from the box to the side, so left and right are seen, not only said
            sx = -1 if where == "left" else 1
            out.append({"type": "arrow", "id": f"{gid}_ar{k}", "from": [_r(sx * (w / 2 + 0.03)), _r(y0 + h + 0.15), 0.2], "to": [_r(sx * (w / 2 + 0.3)), _r(y0 + h + 0.15), 0.2],
                        "color": "primary", "thickness": 0.03, "appear": {"at": _r(a)}})
    return out


# ------------------------------------------------------------------ parts of the day
DAY = {"morning": {"el": 7, "az": 212, "label": "Morning"}, "noon": {"el": 62, "az": 180, "label": "Noon"},
       "afternoon": {"el": 32, "az": 165, "label": "Afternoon"}, "evening": {"el": 1.5, "az": 150, "label": "Evening"},
       "night": {"el": -14, "az": 150, "label": "Night"}}


def day_cycle(t: Dict[str, Any]) -> List[Obj]:
    """A real window onto a real sky going through the day: `stages` [{name: morning | noon | afternoon | evening | night, at, label}]
    (default morning, noon, evening, night, `step` apart). The sky is physically based (sunrise glow, blue noon, orange sunset,
    clouds); the sun climbs and sets; at night the sky darkens and the Moon and stars come out."""
    gid, at, step = t["id"], float(t.get("at", 0.3)), float(t.get("step", 1.4))
    stages = list(t.get("stages") or [{"name": n} for n in ("morning", "noon", "evening", "night")])
    W, H = 1.3, 1.5; out: List[Obj] = []
    wood = {"preset": "matte", "color": "#efe9df", "surface": "wood", "roughness": 0.55}
    for nm, size, pos in (("top", [W + 0.16, 0.08, 0.1], [0, H / 2 + 0.04, 0.03]), ("bottom", [W + 0.26, 0.07, 0.2], [0, -H / 2 - 0.035, 0.08]),
                          ("left", [0.08, H + 0.16, 0.1], [-W / 2 - 0.04, 0, 0.03]), ("right", [0.08, H + 0.16, 0.1], [W / 2 + 0.04, 0, 0.03]),
                          ("bar", [0.04, H, 0.06], [0, 0, 0.04]), ("rail", [W, 0.04, 0.06], [0, 0.12, 0.04])):
        out.append({"type": "box", "id": f"{gid}_frame_{nm}", "size": [_r(v) for v in size], "position": [_r(v) for v in pos], "material": dict(wood), "bevel": 0.008})
    times = [float(s_.get("at", at + k * step)) for k, s_ in enumerate(stages)]
    Ds = [DAY.get(str(s_.get("name", "noon")).lower(), DAY["noon"]) for s_ in stages]

    def track(key: str) -> str:   # the sun glides from one stage's place to the next over 1.2 s
        e = f"{Ds[0][key]}"
        for k in range(1, len(Ds)):
            e += f"+({Ds[k][key] - Ds[k - 1][key]})*smooth({_r(times[k] - 0.2)},{_r(times[k] + 1.0)},t)"
        return e
    out.append({"type": "sky", "id": f"{gid}_sky", "size": [W, H], "position": [0, 0, -0.02], "elevation": track("el"), "azimuth": track("az"),
                "clouds": t.get("clouds", 0.3), "lift": 0.3})
    out.append({"type": "plane", "id": f"{gid}_glass", "size": [W, H], "position": [0, 0, 0.0],
                "material": {"preset": "glass", "color": "#ffffff", "opacity": 0.08, "roughness": 0.02, "clean": True}})
    for k, (s_, D) in enumerate(zip(stages, Ds)):
        a0 = times[k]; a1 = times[k + 1] if k + 1 < len(stages) else None
        if D["el"] < 0:   # night: the real Moon and a few stars
            out.append({"type": "planet", "body": "moon", "id": f"{gid}_moon", "radius": 0.09, "position": [0.3, 0.45, -0.01], "appear": {"at": _r(a0 + 0.6), "duration": 0.8, "style": "fade"},
                        **({"vanish": {"at": _r(a1)}} if a1 is not None else {})})
            for j, (sx, sy) in enumerate([(-0.45, 0.55), (-0.22, 0.32), (-0.42, 0.1), (0.08, 0.6), (0.5, 0.15), (-0.12, -0.1), (0.25, -0.2)]):
                out.append({"type": "sphere", "id": f"{gid}_star{j}", "radius": 0.008 + 0.004 * (j % 3), "position": [sx, sy, -0.01],
                            "material": {"color": "#ffffff", "emissive": "#ffffff", "emissiveIntensity": 3},
                            "appear": {"at": _r(a0 + 0.9 + 0.12 * j), "duration": 0.5, "style": "fade"}, **({"vanish": {"at": _r(a1)}} if a1 is not None else {})})
        out.append(_label(f"{gid}_name{k}", s_.get("label", D["label"]), a0 + 0.3, pos=[0, -H / 2 - 0.25, 0.12], color="ink", size=0.22, until=a1))
    return out


# ------------------------------------------------------------------ paying
def pay(t: Dict[str, Any]) -> List[Obj]:
    """Paying for a thing: `price` (rupees), `coins` (denominations to hand over, default `price` one-rupee coins), `item` (what
    is bought, with its price tag). The coins wait in rows of five at the front and slide one by one onto the shop's tray (count
    them with count_along), then the thing slides to the front: paid. `label` names the total on the tray."""
    gid, at, step = t["id"], float(t.get("at", 0.6)), float(t.get("step", 0.4))
    price = int(float(t.get("price", 5) or 5)); raw = t.get("coins")   # coins as written: [5, 2, 1], [{value: 5}], a count (5) or nothing
    if isinstance(raw, (int, float)) and raw > 0:
        n = int(raw); raw = [price // n] * n if price % n == 0 else [1] * n
    coins = [int(float((c.get("value") or c.get("denomination") or c.get("rupees") or 1) if isinstance(c, dict) else c)) for c in (raw or [1] * price)][:12]
    out: List[Obj] = [{"type": "box", "id": f"{gid}_tray", "size": [0.9, 0.04, 0.5], "position": [0, 0.02, -0.45], "material": _mat("#8a5a33", surface="wood"), "bevel": 0.01}]
    cw = 0.26; c = min(5, len(coins)) or 1
    for j, v in enumerate(coins):
        x, z = (j % c - (c - 1) / 2) * cw, 0.45 - (j // c) * cw
        slot_x, slot_z = (j % 4 - 1.5) * 0.2, -0.08 * (j // 4)
        out.append({"type": "prop", "prefab": "rupee_coin", "id": f"{gid}_c{j}", "params": {"radius": 0.1 if v < 5 else 0.115, "metal": "#c9ccd1" if v in (1, 2) else "#d8b64a"},
                    "position": [_r(x), 0, _r(z)], "do": [{"onto": f"{gid}_tray", "offset": [_r(slot_x), 0, _r(slot_z)], "at": _r(at + j * step), "dur": 0.5}]})
        if v != 1:
            out.append(_label(f"{gid}_cv{j}", f"₹{v}", at - 0.2, pin=f"{gid}_c{j}", color="ink", size=0.14))
    done = at + len(coins) * step + 0.3
    if t.get("item"):
        out.append(_thing(t["item"], f"{gid}_item", [0, 0.04, -0.45], do=[{"move": [0.0, 0.0, 0.75], "at": _r(done + 0.4), "dur": 0.8}]))
        out.append(_label(f"{gid}_tag", t.get("tag", f"₹{price}"), at - 0.3, pin=f"{gid}_item", color="warn", size=0.24))
    if t.get("label"):
        out.append(_label(f"{gid}_total", t["label"], done, pin=f"{gid}_tray", color="good", size=0.26))
    return out


# ------------------------------------------------------------------ sorting
def sort(t: Dict[str, Any]) -> List[Obj]:
    """Sorting into groups: `groups` [{name, color}] (2 or 3 open baskets side by side), `items` [{item, group (index)}] start mixed
    in front and slide one by one into their basket; each basket's name shows under it, its count above when it is full."""
    gid, at, step = t["id"], float(t.get("at", 0.6)), float(t.get("step", 0.5))
    groups = list(t.get("groups") or [{"name": "A"}, {"name": "B"}])[:3]; items = list(t.get("items") or [])[:12]
    bw = 0.55 if len(groups) == 3 else 0.62; xs = [(k - (len(groups) - 1) / 2) * (bw + 0.12) for k in range(len(groups))]
    out: List[Obj] = []
    for k, (g, x) in enumerate(zip(groups, xs)):
        out.append({"type": "model", "asset": t.get("basket", "wicker_basket_01"), "id": f"{gid}_b{k}", "size": bw, "position": [_r(x), 0, -0.35]})
        out.append(_label(f"{gid}_bn{k}", g.get("name", ""), at - 0.3, pos=[x, -0.08, -0.1], color="ink", size=0.17))
    filled = [0] * len(groups); c = min(4, len(items)) or 1
    for j, it in enumerate(items):
        g = max(0, min(len(groups) - 1, int(it.get("group", 0)))); slot = filled[g]; filled[g] += 1
        x, z = (j % c - (c - 1) / 2) * 0.26, 0.4 - (j // c) * 0.26
        out.append(_thing(it["item"], f"{gid}_i{j}", [x, 0, z],
                          do=[{"onto": f"{gid}_b{g}", "offset": [_r(((slot % 3) - 1) * bw * 0.26), -0.05, _r((slot // 3 - 0.5) * 0.12)], "at": _r(at + j * step), "dur": 0.55}]))   # just below the rim: seen in the basket
    end = at + len(items) * step + 0.3
    if t.get("counts", True):
        for k in range(len(groups)):
            if filled[k]:
                out.append(_label(f"{gid}_bc{k}", str(filled[k]), end, pin=f"{gid}_b{k}", color="good", size=0.24))
    return out



# ------------------------------------------------------------------ place value with real bundles
NUM_NAMES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
TENS_NAMES = ["", "ten", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _stick(oid: str, pos: List[float], color: str = "#e2c08d", length: float = 0.3) -> Obj:
    return {"type": "box", "id": oid, "size": [0.036, 0.02, _r(length)], "position": [_r(v) for v in pos], "bevel": 0.007,
            "material": _mat(color, surface="wood"), "settle": False, "separate": False}


def _bundle(oid: str, pos: List[float], length: float = 0.3) -> Obj:
    """Ten ice-cream sticks tied with a red band: two layers of five, seen clearly as ten."""
    kids = []
    for k in range(10):
        layer, i = divmod(k, 5)
        kids.append({"type": "box", "size": [0.03, 0.016, _r(length)], "position": [_r((i - 2) * 0.032 + layer * 0.016), _r(0.008 + layer * 0.017), 0],
                     "bevel": 0.006, "material": _mat("#e2c08d", surface="wood")})
    for z in (-0.08, 0.08):
        kids.append({"type": "box", "size": [0.185, 0.04, 0.022], "position": [0.008, 0.017, _r(z * length / 0.3)], "material": _mat("#c8312f", roughness=0.6)})
    return {"type": "group", "id": oid, "position": [_r(v) for v in pos], "children": kids, "settle": False, "separate": False}


def tens_ones(t: Dict[str, Any]) -> List[Obj]:
    """A tens-and-ones board: `number` (10 to 99). Bundles of ten tied sticks appear one by one in the Tens column ("ten, twenty,
    thirty"), loose sticks in the Ones column, then the number and how it is made (43 = 40 + 3)."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.55))
    n = max(1, min(99, int(t.get("number", 23)))); tens, ones = divmod(n, 10)
    W, D, pw = 1.36, 0.82, 0.62
    out: List[Obj] = [{"type": "box", "id": f"{gid}_board", "size": [W, 0.04, D], "position": [0, 0.02, 0], "bevel": 0.02, "material": _mat("#9a6a40", surface="wood")},
                      {"type": "box", "id": f"{gid}_tpan", "size": [pw, 0.012, D - 0.1], "position": [-0.33, 0.046, 0], "material": _mat("#8fb8de", roughness=0.8)},
                      {"type": "box", "id": f"{gid}_opan", "size": [pw, 0.012, D - 0.1], "position": [0.33, 0.046, 0], "material": _mat("#f2dc8c", roughness=0.8)}]
    lab = lambda oid, text, a, pos, color="ink", size=0.2: {**_label(oid, text, a, pos=pos, color=color, size=size), "autosize": False}
    out += [lab(f"{gid}_th", t.get("tens_word", "Tens"), at - 0.3, [-0.33, 0.2, -0.36], "ink", 0.17), lab(f"{gid}_oh", t.get("ones_word", "Ones"), at - 0.3, [0.33, 0.2, -0.36], "ink", 0.17)]
    a = at
    for k in range(tens):
        r, c = divmod(k, 3); L = 0.3 if tens <= 6 else 0.21   # rows of three bundles side by side: every bundle seen whole
        x, z = -0.33 + (c - 1) * 0.2, -0.18 + r * (L + 0.04)
        out.append({**_bundle(f"{gid}_t{k}", [_r(x), 0.052, _r(z)], L), "appear": {"at": _r(a), "style": "pop"}})
        a += step
    if tens:
        out.append(lab(f"{gid}_tn", f"{tens} {'ten' if tens == 1 else 'tens'}", a - 0.1, [-0.33, 0.06, 0.55], "accent", 0.18))
    for k in range(ones):
        x = 0.33 + (k - (ones - 1) / 2) * 0.062
        out.append({**_stick(f"{gid}_o{k}", [_r(x), 0.062, -0.05]), "appear": {"at": _r(a), "style": "pop"}})
        a += step * 0.7
    if ones:
        out.append(lab(f"{gid}_on", f"{ones} {'one' if ones == 1 else 'ones'}", a - 0.1, [0.33, 0.06, 0.55], "good", 0.18))
    out.append(lab(f"{gid}_num", f"{n} = {tens * 10} + {ones}" if tens and ones else str(n), a + 0.3, [0, 0.5, -0.5], "accent", 0.26))
    return out


# ------------------------------------------------------------------ picture graph with real things
def picture_graph(t: Dict[str, Any]) -> List[Obj]:
    """A picture graph on a mat: `data` [{label, item, value}] (2 to 4 rows, each value up to 8). The things of each row appear one
    by one from the left, the row's name on its left and its count at its end; `ask` most|least marks that row."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.32))
    data = [d for d in (t.get("data") or []) if isinstance(d, dict)][:4] or [{"label": "A", "value": 3}, {"label": "B", "value": 5}]
    rows = len(data); gap = 0.25; W = 1.4
    out: List[Obj] = [{"type": "box", "id": f"{gid}_mat", "size": [W, 0.012, _r(rows * gap + 0.12)], "position": [0.08, 0.006, 0], "material": _mat("#f1ead8", roughness=0.9)}]
    lab = lambda oid, text, a, pos, color="ink", size=0.15: {**_label(oid, text, a, pos=pos, color=color, size=size), "autosize": False}
    a = at; vals = [max(0, min(8, int(d.get("value", 0)))) for d in data]
    for r, (d, v) in enumerate(zip(data, vals)):
        z = _r((r - (rows - 1) / 2) * gap)
        out.append(lab(f"{gid}_n{r}", d.get("label", ""), at - 0.3, [-0.5, 0.05, z], "ink", 0.13))
        item = d.get("item") or {"type": "sphere", "radius": 0.05, "material": _mat(d.get("color", "#e0703a"))}
        for k in range(v):
            out.append(_thing(item, f"{gid}_r{r}_{k}", [_r(-0.27 + k * 0.12), 0.012, z], appear={"at": _r(a), "style": "pop"}, size=0.1) if item.get("type") == "model" else
                       _thing(item, f"{gid}_r{r}_{k}", [_r(-0.27 + k * 0.12), 0.012, z], appear={"at": _r(a), "style": "pop"}))
            a += step
        out.append(lab(f"{gid}_c{r}", v, a, [_r(-0.27 + v * 0.12 + 0.02), 0.06, z], "accent", 0.14))
        a += 0.2
    ask = t.get("ask")
    if ask in ("most", "least") and vals:
        r = vals.index(max(vals) if ask == "most" else min(vals)); z = _r((r - (rows - 1) / 2) * gap)
        out.append(lab(f"{gid}_ask", t.get("ask_word", ask), a + 0.3, [_r(-0.27 + vals[r] * 0.12 + 0.24), 0.06, z], "good", 0.15))
    return out


# ------------------------------------------------------------------ months and seasons
SEASONS_IN = [{"name": "Spring", "months": ["Feb", "Mar"], "color": "#9fd36a"},   # the five seasons of the Class 2 NCERT book (Which Season is it?)
              {"name": "Summer", "months": ["Apr", "May", "Jun"], "color": "#f2b234"},
              {"name": "Monsoon", "months": ["Jul", "Aug", "Sep"], "color": "#5a9bd8"},
              {"name": "Autumn", "months": ["Oct"], "color": "#d9803a"},
              {"name": "Winter", "months": ["Nov", "Dec", "Jan"], "color": "#a9c8e8"}]


def seasons(t: Dict[str, Any]) -> List[Obj]:
    """The months of the year as twelve tiles on a board, coloured by season: `seasons` [{name, months, color}] (default summer,
    monsoon, autumn, winter as in the Class 2 NCERT book). Each season's tiles appear together with its name; `now` (a season name) is lifted out at the end."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 1.0))
    ss = [x for x in (t.get("seasons") or SEASONS_IN) if isinstance(x, dict)][:6]
    tiles = [(m, k) for k, x in enumerate(ss) for m in (x.get("months") or [])][:12]
    out: List[Obj] = [{"type": "box", "id": f"{gid}_board", "size": [1.24, 0.03, 0.98], "position": [0, 0.015, 0], "bevel": 0.02, "material": _mat("#9a6a40", surface="wood")}]
    lab = lambda oid, text, a, pos, color="ink", size=0.12: {**_label(oid, text, a, pos=pos, color=color, size=size), "autosize": False}
    for i, (m, k) in enumerate(tiles):
        r, c = divmod(i, 4); x, z = _r((c - 1.5) * 0.28), _r((r - 1) * 0.28 - 0.06)
        a = at + k * step
        lift = [{"move": [x, 0.075, z], "at": _r(at + len(ss) * step + 0.3), "dur": 0.5}] if t.get("now") and ss[k].get("name", "").lower() == str(t["now"]).lower() else None
        tile = {"type": "box", "id": f"{gid}_m{i}", "size": [0.24, 0.03, 0.24], "position": [x, 0.045, z], "bevel": 0.015,
                "material": _mat(ss[k].get("color", "#cccccc"), roughness=0.7), "appear": {"at": _r(a + 0.08 * (i % 4)), "style": "pop"}, "settle": False, "separate": False}
        if lift:
            tile["do"] = lift
        out.append(tile)
        # the month is printed flat on its own tile (like a calendar), not a floating tag: twelve tags over twelve tiles crowd into one another
        name = {**lab(f"{gid}_ml{i}", str(m)[:3], a + 0.08 * (i % 4), [x, 0.0615, z], "ink", 0.11), "plate": False, "billboard": False,
                "onTop": False, "rotation": [-90, 0, 0], "settle": False, "separate": False}
        if lift:
            name["do"] = [{"move": [x, 0.0915, z], "at": lift[0]["at"], "dur": 0.5}]
        out.append(name)
    for k, x in enumerate(ss):
        now = bool(t.get("now")) and x.get("name", "").lower() == str(t["now"]).lower()
        row, per = divmod(k, 2); n_row = min(2, len(ss) - 2 * row)   # names in rows of two under the board: "monsoon" and "summer" tags are wide, three to a row touch
        out.append(lab(f"{gid}_s{k}", x.get("name", ""), at + k * step, [_r((per - (n_row - 1) / 2) * 0.64), 0.06, _r(0.62 + row * 0.24)], "good" if now else "ink", 0.13 if now else 0.12))
    return out


# ------------------------------------------------------------------ matching things to their shadows
def shadow_match(t: Dict[str, Any]) -> List[Obj]:
    """Things and their shadows: `items` [{item, label}] (2 or 3). A white board stands behind with each thing's dark shadow shape in
    a shuffled order; one by one each thing slides to stand in front of its own shadow."""
    gid, at, step = t["id"], float(t.get("at", 0.8)), float(t.get("step", 1.1))
    items = [x for x in (t.get("items") or []) if isinstance(x, dict) and isinstance(x.get("item"), dict)][:3]
    n = len(items) or 1; xs = [_r((k - (n - 1) / 2) * 0.42) for k in range(n)]
    order = list(range(n))[::-1] if n > 1 else [0]
    if n == 3:
        order = [1, 2, 0]
    out: List[Obj] = [{"type": "box", "id": f"{gid}_wall", "size": [1.4, 0.7, 0.02], "position": [0, 0.35, -0.42], "material": _mat("#f4f1ea", roughness=0.95)}]
    for k, it in enumerate(items):
        sx = xs[order[k]]
        item = dict(it["item"]); item.setdefault("size", 0.16) if item.get("type") == "model" else None
        it = {**it, "item": item}
        sh = _thing(item, f"{gid}_sh{k}", [sx, 0.32, -0.4])
        sh["silhouette"] = "#26282e"
        sh["scale"] = [1.6, 1.6, 0.04]; sh["settle"] = False; sh["separate"] = False
        out.append(sh)
        out.append(_thing(item, f"{gid}_i{k}", [xs[k], 0, 0.35],
                          do=[{"move": [sx, 0, -0.08], "at": _r(at + k * step), "dur": 0.8}]))   # it stops on the floor just below its shadow
        if it.get("label"):
            out.append({**_label(f"{gid}_l{k}", it["label"], at + k * step + 0.8, pos=[sx, 0.64, -0.38], color="accent", size=0.13), "autosize": False})
    return out

MOVES = {"compare_size": compare_size, "position": position, "day_cycle": day_cycle, "pay": pay, "sort": sort,
         "tens_ones": tens_ones, "picture_graph": picture_graph, "seasons": seasons, "shadow_match": shadow_match}
DOCS = {
    "compare_size": "kind length|height, items [{label, length | height, color, item}], winner (index), verdict (\"longer\", \"taller\"): sticks from one start line, or things side by side on one base line with a dashed line at the shorter top",
    "position": "container (item; default an open box of size [w,h,d]), things [{item, where inside|outside|on|under|left|right|in_front|behind, label, at}]: each thing pops in at its place with its word; left/right get an arrow",
    "day_cycle": "stages [{name morning|noon|afternoon|evening|night, at, label}] (default morning, noon, evening, night), step: a window whose sky changes colour as the sun climbs and sets; Moon and stars at night",
    "pay": "price (rupees), coins (denominations handed over, default price one-rupee coins), item (what is bought; its price tag shows), label (total on the tray), count_along: coins slide one by one onto the shop's tray, then the thing comes to the buyer",
    "sort": "groups [{name, color}] (2 or 3 baskets), items [{item, group (index)}]: mixed things slide one by one into their basket; each basket shows its count at the end",
    "tens_ones": "number (10 to 99), tens_word, ones_word: a wooden board with a Tens and a Ones column; bundles of ten tied sticks appear one by one, then loose sticks, then '43 = 40 + 3'",
    "picture_graph": "data [{label, item, value up to 8}] (2 to 4 rows), ask most|least, ask_word: a picture graph on a mat; each row's real things appear one by one, its name on the left, its count at the end",
    "seasons": "seasons [{name, months [Mar, Apr, ...], color}] (default the book's five: Spring Feb-Mar, Summer Apr-Jun, Monsoon Jul-Sep, Autumn Oct, Winter Nov-Jan), now (season name), step: twelve month tiles on a board coloured by season, appearing season by season",
    "shadow_match": "items [{item, label}] (2 or 3): a white board with each thing's dark shadow shape in a shuffled order; each thing slides to stand in front of its own shadow",
}
WRITER_MENU = {
    "compare_size": "two or three things lined up from one start (longer/shorter) or on one base (taller/shorter), the winner named",
    "position": "things put inside, outside, on, under, left or right of a box, each with its word",
    "day_cycle": "a window whose sky goes from morning to noon to evening to night",
    "pay": "coins counted onto a shop tray for a price tag, then the thing is handed over",
    "sort": "mixed things sorted one by one into labelled baskets, each basket counted",
    "tens_ones": "tens and ones: tied bundles of ten sticks and loose sticks on a Tens/Ones board, then 43 = 40 + 3",
    "picture_graph": "a picture graph of real things in rows, each row counted, the most or least marked",
    "seasons": "the twelve months as tiles coloured by season (spring, summer, monsoon, autumn, winter)",
    "shadow_match": "things slid one by one in front of their matching shadow shapes",
}
