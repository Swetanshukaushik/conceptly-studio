"""Teaching templates: the everyday moves most maths and science beats are made of, staged by code with real objects.

The designer writes one object `{"type": "teach", "move": "<name>", "id": ..., "position": [x, y, z], ...}` and `expand` turns it into a
group of real objects with spacing, ids, pinned labels and `do` motions timed from `at` and `step`. Ids inside are `<id>_<part>`, so
the designer can still point the camera (`focus`, `camera.fit`) at `<id>` or a part. An `item` is any object spec (a `model` such as
{"type": "model", "asset": "lemon", "height": 0.2} or a `prop` such as {"type": "prop", "prefab": "rupee_coin"}) plus optional
`width` (its spacing, default 0.28).

Moves:
- combine: `groups` [{count, item, label}] start as compact clusters and slide one group at a time onto a tray, filling it in rows of 5
  (a ten frame); `total` labels the tray.  (adding)
- any counting move takes `count_along: true`: each thing hops as the narrator says its number ("one, two, three").
- groups:  `rows` groups of `per` items appear one group at a time, each with a pulse; `label` (e.g. "3 × 4 = 12") at the end.  (multiplying)
- share:   `count` items in a heap are dealt one by one onto `plates` plates; `each` labels every plate; `amounts` [5, 1, 4, 2] deals an unfair share (each plate its own number, shown on it).  (dividing, a fraction of a set)
- take_away: `count` things in rows of five; the last `take` slide one by one onto a plate at the side (`away: true`: they fly off);
  `left` labels what stays (e.g. "5 − 2 = 3"), `took` labels the plate.  (subtracting)
- compare: `left` (front row) and `right` (back row, raised) {count, item, label}, matched one to one from the left so the extra ones
  stand out; at `verdict_at` the `winner` ("left"/"right") pulses and the other shakes.
"""
from __future__ import annotations

import copy
from typing import Optional, Any, Dict, List

def thali(r: float = 0.42) -> Dict[str, Any]:
    """A steel thali (plate) with its raised rim, turned from a profile; brushed steel, as in an Indian kitchen."""
    prof = [[0, 0], [r * 0.93, 0], [r * 0.97, r * 0.02], [r, r * 0.085], [r * 0.975, r * 0.09], [r * 0.94, r * 0.03], [0, r * 0.03]]
    return {"type": "lathe", "profile": [[round(x, 4), round(y, 4)] for x, y in prof], "material": {"preset": "metal", "color": "#e2e5e9", "roughness": 0.48, "metalness": 0.85}}   # satin steel: a mirror finish only reflects the dark room


PLATE = thali()
TRAY = {"type": "box", "size": [1.4, 0.05, 0.7], "material": {"preset": "matte", "color": "#9a6a40", "surface": "wood"}, "bevel": 0.02}


SIMPLE_SHAPES = {   # everyday things a child knows by shape, drawn from plain solids when no model exists
    "ball": {"type": "sphere", "radius": 0.1, "material": {"preset": "plastic", "color": "#c8312b"}},
    "orange": {"type": "sphere", "radius": 0.08, "material": {"preset": "matte", "color": "#f08a24"}},
    "pencil": {"type": "cylinder", "radius": 0.018, "height": 0.36, "rotation": [0, 0, 90], "material": {"preset": "matte", "color": "#f2c230"}},
    "stick": {"type": "cylinder", "radius": 0.015, "height": 0.4, "rotation": [0, 0, 90], "material": {"preset": "matte", "color": "#b07a45"}},
    "bowl": {"type": "sphere", "radius": 0.12, "scale": [1, 0.5, 1], "material": {"preset": "plastic", "color": "#2f5fbf"}},
    "cup": {"type": "cylinder", "radius": 0.06, "height": 0.12, "material": {"preset": "plastic", "color": "#e0e0e0"}},
    "glass": {"type": "cylinder", "radius": 0.05, "height": 0.14, "material": {"preset": "plastic", "color": "#cfe3f0"}},
    "bottle": {"type": "cylinder", "radius": 0.05, "height": 0.28, "material": {"preset": "plastic", "color": "#3b8f5a"}},
    "cone": {"type": "cone", "radius": 0.1, "height": 0.22, "material": {"preset": "plastic", "color": "#e8a33d"}},
    "dice": {"type": "box", "size": [0.12, 0.12, 0.12], "material": {"preset": "plastic", "color": "#f4f1ea"}},
    "ring": {"type": "torus", "radius": 0.09, "tube": 0.02, "material": {"preset": "plastic", "color": "#e0b030"}},
}


def _items_field(o: Dict[str, Any]) -> Dict[str, Any]:
    """The things of a piece under another name (`objects`, `things`) or as bare names ({"name": "ball"}) mean `items`:
    read that way they are drawn, not left out (an empty board)."""
    if o.get("items") is None and o.get("move") != "position":   # `position` has its own `things` [{item, where}]
        for k in ("objects", "things"):
            if isinstance(o.get(k), list):
                o = {**{kk: vv for kk, vv in o.items() if kk != k}, "items": o[k]}; break
    if isinstance(o.get("items"), list):
        fixed = []
        for x in o["items"]:
            if isinstance(x, dict) and "item" not in x and isinstance(x.get("name"), str):
                x = {**{kk: vv for kk, vv in x.items() if kk != "name"}, "item": x["name"], "label": x.get("label", x["name"])}
            fixed.append(x)
        o = {**o, "items": fixed}
    return o


def _items_as_objects(v: Any) -> Any:
    """The designer sometimes names a thing ("item": "mango") instead of describing it: a known prop becomes that prop, anything else a labelled box."""
    if isinstance(v, list):
        return [_items_as_objects(x) for x in v]
    if not isinstance(v, dict):
        return v
    out = {}
    for k, x in v.items():
        if k == "item" and isinstance(x, str):
            from pathlib import Path
            name = x.strip().lower().replace(" ", "_")
            known = (Path(__file__).resolve().parents[2] / "config" / "props" / f"{name}.json").exists()
            if not known:   # a few everyday names have a plain shape that reads right (a ball round, a pencil long and thin)
                alias = {"tiffin": "steel_tiffin", "tiffin_box": "steel_tiffin", "lunch_box": "steel_tiffin", "books": "book", "notebook": "book"}.get(name)
                if alias:
                    name, known = alias, True
            shape = SIMPLE_SHAPES.get(name.rstrip("s")) if not known else None
            col = v.get("color") if isinstance(v.get("color"), str) else None
            if known:
                out[k] = {"type": "prop", "prefab": name}
            elif shape:
                out[k] = {**shape, "label": x, **({"material": {"preset": "plastic", "color": col}} if col else {})}
            else:
                out[k] = {"type": "box", "size": [0.22, 0.22, 0.22], "label": x, **({"material": {"preset": "matte", "color": col}} if col else {})}
        else:
            out[k] = _items_as_objects(x)
    return out


_REAL: Dict[str, float] = {}


def _real_width(item: Dict[str, Any]) -> Optional[float]:
    """A library model's or prop's real width in metres (an orange 8 cm, a laddu 5 cm), so pieces lay real things out at their
    own size instead of on a 28 cm grid that leaves them lost on huge plates."""
    key = f"{item.get('type')}:{item.get('asset') or item.get('prefab')}"
    if key not in _REAL:
        w = None
        try:
            from src.services.config_loader import load_json
            if item.get("type") == "model" and item.get("asset"):
                m = next((x for x in load_json("assets", "library.json").get("models", []) if x.get("id") == item["asset"]), None) or {}
                if m.get("real_size_m"):
                    w = max(float(v) for v in m["real_size_m"][::2])   # across and deep, not tall
                elif m.get("real_height_m"):
                    w = float(m["real_height_m"])
            elif item.get("type") == "prop" and item.get("prefab"):
                b = (load_json(f"props/{item['prefab']}.json") or {}).get("bounds") or {}
                if isinstance(b.get("size"), list) and b["size"]:
                    w = max(float(b["size"][0]), float(b["size"][-1]))
        except Exception:
            w = None
        _REAL[key] = w
    w = _REAL[key]
    if w is None:
        return None
    sc = item.get("scale", 1)
    sc = max(sc) if isinstance(sc, list) and sc else sc
    return w * float(sc if isinstance(sc, (int, float)) else 1) * 1.15   # a little room between neighbours


def _w(item: Dict[str, Any]) -> float:
    if item.get("width") is not None:
        return float(item["width"])
    if isinstance(item.get("size"), (int, float)):
        return float(item["size"]) * 1.15
    return _real_width(item) or 0.28


def _h(item: Dict[str, Any]) -> float:
    """How tall one thing stands: its own height or size, a prop's real bounds (a carrot lies low, a mango is 7 cm), else its width."""
    if item.get("height") is not None:
        return float(item["height"])
    if isinstance(item.get("size"), list) and len(item["size"]) > 1:
        return float(item["size"][1])
    if item.get("type") == "prop" and item.get("prefab"):
        try:
            from src.services.config_loader import load_json
            b = (load_json(f"props/{item['prefab']}.json") or {}).get("bounds") or {}
            if isinstance(b.get("size"), list) and len(b["size"]) > 1:
                return float(b["size"][1])
        except Exception:
            pass
    return _w(item)


def _thing(item: Dict[str, Any], oid: str, pos: List[float], **extra: Any) -> Dict[str, Any]:
    o = copy.deepcopy(item); o.pop("width", None)
    o.update({"id": oid, "position": [round(v, 3) for v in pos]}); o.update(extra)
    return o


def _label(oid: str, text: str, pin: str, at: float, color: str = "accent", size: float = 0.26) -> Dict[str, Any]:
    return {"type": "label", "id": oid, "text": text, "pin": pin, "size": size, "color": color, "appear": {"at": round(at, 2)}}


def _row(n: int, w: float, x0: float = 0.0) -> List[float]:
    return [x0 + (j - (n - 1) / 2) * w for j in range(n)]


# The reel is a tall phone frame: a long row of counted things comes out tiny or runs off the edges. Counted things are laid
# in rows of at most COLS (a ten frame: 5 and 5), each further row set back and raised on a step so no row hides another.
COLS = 5
STEP = {"type": "box", "material": {"preset": "matte", "color": "#a87a50", "surface": "wood"}, "bevel": 0.01}


def _cols(n: int, cols: int = COLS) -> int:
    return max(1, min(n, cols))


def _slots(n: int, w: float, h: float, cols: int = COLS) -> List[List[float]]:
    """[x, y, z] for n things: rows of `cols`, left-aligned so a part row reads as 'and some more'; row r sits r steps back and up."""
    c = _cols(n, cols); dz, dy = 1.15 * w, 0.6 * h
    return [[(j % c - (c - 1) / 2) * w, (j // c) * dy, -(j // c) * dz] for j in range(n)]


def _steps(oid: str, n: int, w: float, h: float, x0: float = 0.0, y0: float = 0.0, z0: float = 0.0, cols: int = COLS) -> List[Dict[str, Any]]:
    """The stand under the back rows (row 0 stands on the table)."""
    c, rows = _cols(n, cols), -(-n // max(1, _cols(n, cols)))
    dz, dy, out = 1.15 * w, 0.6 * h, []
    for r in range(1, rows):
        out.append(_thing(STEP, f"{oid}_step{r}", [x0, y0 + r * dy / 2, z0 - r * dz], size=[round(c * w + 0.08, 3), round(r * dy, 3), round(dz, 3)]))
    return out


def combine(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Groups start as compact clusters side by side, then slide one group at a time onto a tray, filling it like a ten frame."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 1.2))
    groups = t.get("groups") or []
    counts = [max(1, int(g.get("count", 1))) for g in groups]; total = sum(counts)
    widths = [_w(g["item"]) for g in groups]; w_all = max(widths or [0.28]) * 0.95
    h_all = max([_h(g["item"]) for g in groups] or [0.28])
    c = _cols(total); rows = -(-total // c)
    tray_w, tray_d = c * w_all + 0.2, max(0.5, rows * 1.15 * w_all + 0.15)
    out = [_thing(TRAY, f"{gid}_tray", [0, 0, 0.55], size=[round(tray_w, 3), 0.05, round(tray_d, 3)])]
    slots = _slots(total, w_all, h_all)   # final places on the tray, relative to its centre; rows go back, flat on the tray
    z_front = (rows - 1) * 1.15 * w_all / 2
    gc = [min(3, n) for n in counts]   # start clusters at most 3 wide, so two groups fit side by side
    spans = [k * w for k, w in zip(gc, widths)]; gap = 0.3
    xs, x = [], -(sum(spans) + gap * (len(groups) - 1)) / 2
    for s_ in spans:
        xs.append(x + s_ / 2); x += s_ + gap
    slot = 0; mid = None
    for k, (g, cx) in enumerate(zip(groups, xs)):
        n = counts[k]; w = widths[k]; move_at = at + k * step
        for j, (sx, sy, sz) in enumerate(_slots(n, w, _h(g["item"]), gc[k])):
            fx, _, fz = slots[slot]
            if slot == total // 2:
                mid = f"{gid}_g{k}_{j}"   # the label for the total rides on the middle item, so it never covers the pile
            slot += 1
            out.append(_thing(g["item"], f"{gid}_g{k}_{j}", [cx + sx, sy, -0.35 + sz],
                              do=[{"onto": f"{gid}_tray", "offset": [round(fx, 3), 0, round(fz + z_front, 3)], "at": round(move_at + 0.08 * j, 2), "dur": 0.7}]))
        for st in _steps(f"{gid}_g{k}", n, w, _h(g["item"]), cx, 0, -0.35, gc[k]):
            st["vanish"] = {"at": round(move_at + 0.08 * n + 0.6, 2), "duration": 0.3}   # the empty stand goes once its group has left
            out.append(st)
        if g.get("label"):
            lab = _label(f"{gid}_l{k}", str(g["label"]), f"{gid}_g{k}_{min(n - 1, gc[k] // 2)}", at - 0.3 + 0.2 * k, size=0.22)
            lab["vanish"] = {"at": round(move_at, 2)}   # the group's own label goes as it joins the pile
            out.append(lab)
    if t.get("total"):
        out.append(_label(f"{gid}_total", str(t["total"]), mid or f"{gid}_tray", at + len(groups) * step + 0.4, color="good", size=0.3))
    return out


def groups(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Equal groups as rows, one row per group, each row set back and raised on a step so every row stays in sight."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.8))
    rows, per, item = max(1, int(t.get("rows", 2))), max(1, int(t.get("per", 3))), t.get("item") or (t.get("groups") or [{}])[0].get("item") if isinstance((t.get("groups") or [{}])[0], dict) else None
    item = item or {"type": "model", "asset": "food_apple_01", "size": 0.09}   # no item given: real apples, never a crash
    w, h = _w(item), _h(item); out: List[Dict[str, Any]] = []
    dz, dy = 1.4 * w, 0.6 * h
    z0 = (rows - 1) * dz / 2
    for r in range(rows):
        a = at + r * step
        for j, x in enumerate(_row(per, w)):
            out.append(_thing(item, f"{gid}_r{r}_{j}", [x, r * dy, z0 - r * dz], appear={"at": round(a, 2), "style": "pop"},
                              do=[{"pulse": 0.2, "at": round(a + 0.35, 2)}]))
        if r:
            out.append(_thing(STEP, f"{gid}_step{r}", [0, r * dy / 2, z0 - r * dz], size=[round(per * w + 0.08, 3), round(r * dy, 3), round(dz, 3)]))
    if t.get("label"):
        out.append(_label(f"{gid}_label", str(t["label"]), f"{gid}_r{rows - 1}_{per // 2}", at + rows * step + 0.3, color="good", size=0.3))   # above the back row: it covers none of the rows
    return out


def share(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    """A compact heap in front is dealt one by one onto the plates behind it."""
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.35))
    n, k, item = max(1, int(t.get("count", 6))), max(1, int(t.get("plates", 2))), t["item"]
    amounts = t.get("amounts")
    if isinstance(amounts, list) and amounts and all(isinstance(x, (int, float)) and x >= 0 for x in amounts):
        amounts = [int(x) for x in amounts]; k = len(amounts); n = max(1, sum(amounts))   # an unfair share: each plate gets its own number
        left, plate_of = list(amounts), []
        while len(plate_of) < n:   # dealt round the plates, skipping a plate once it has its number
            for p in range(k):
                if left[p] > 0:
                    plate_of.append(p); left[p] -= 1
    else:
        amounts, plate_of = None, [j % k for j in range(n)]
    w = _w(item); per = max(1, max(amounts) if amounts else (n + k - 1) // k)
    pc = min(per, 3)   # items on one plate: at most 3 across, further ones behind
    pw = max(0.24, pc * w * 0.85 + 0.6 * w + 0.06)   # a plate sized to what it holds (three oranges: a 30 cm thali)
    px = _row(k, pw + 0.12)
    out = [_thing(thali(pw / 2), f"{gid}_p{p}", [x, 0, -0.1]) for p, x in enumerate(px)]
    hc = _cols(n, 4)
    for j, (x, _, z) in enumerate(_slots(n, w * 0.9, 0.0, hc)):
        p = plate_of[j]; slot = plate_of[:j].count(p)
        ox, oz = (slot % pc - (pc - 1) / 2) * w * 0.85, -(slot // pc) * w * 0.85 + ((per - 1) // pc) * w * 0.85 / 2
        out.append(_thing(item, f"{gid}_i{j}", [x, 0, 0.55 - z],
                          do=[{"onto": f"{gid}_p{p}", "offset": [round(ox, 3), 0, round(oz, 3)], "at": round(at + j * step, 2), "dur": 0.5}]))
    if amounts:   # each plate shows how many it got
        for p in range(k):
            on = [j for j in range(n) if plate_of[j] == p]
            pin = f"{gid}_i{on[-1]}" if on else f"{gid}_p{p}"
            out.append(_label(f"{gid}_e{p}", str(amounts[p]), pin, at + n * step + 0.3, color="warn", size=0.24))
    elif t.get("each"):
        for p in range(min(k, n)):
            last = max(j for j in range(n) if plate_of[j] == p)   # above the last item dealt onto that plate, not hiding the plate's items
            out.append(_label(f"{gid}_e{p}", str(t["each"]), f"{gid}_i{last}", at + n * step + 0.3, color="good", size=0.24))
    return out


def compare(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Two sets lined up one above the other, matched one to one from the left, so the extra ones stand out (the back row is
    raised on a step). `left` is the front row, `right` the back row."""
    gid, at = t["id"], float(t.get("at", 0.5)); verdict = float(t.get("verdict_at", at + 2.5)); win = t.get("winner")
    out: List[Dict[str, Any]] = []
    sides = [(side, t.get(side) or {}) for side in ("left", "right")]
    sides = [(sd, s) for sd, s in sides if s.get("item")]
    w = max([_w(s["item"]) * 0.9 for _, s in sides] or [0.25]); h = max([_h(s["item"]) for _, s in sides] or [0.25])
    nmax = max([max(1, int(s.get("count", 1))) for _, s in sides] or [1])
    if nmax > 6:   # a long row would be tiny in the tall frame: squeeze the spacing instead of widening the picture
        w = max(0.16, w * 6 / nmax)
    x0 = -(nmax - 1) * w / 2   # both rows start at the same left edge: one-to-one matching
    for r, (side, s) in enumerate(sides):
        n = max(1, int(s.get("count", 1))); y, z = r * 0.7 * h, 0.25 - r * 1.4 * w
        out.append(_thing({"type": "box", "material": {"preset": "matte", "color": "#9a6a40" if r == 0 else "#a87a50", "surface": "wood"}, "bevel": 0.01},
                          f"{gid}_{side}", [0, y / 2 if r else 0.01, z], size=[round(nmax * w + 0.16, 3), round(max(0.02, y), 3), round(1.2 * w, 3)]))
        motion = [{"pulse": 0.25, "at": verdict}] if win == side else ([{"shake": 0.06, "at": verdict}] if win else [])
        for j in range(n):
            out.append(_thing(s["item"], f"{gid}_{side}_{j}", [x0 + j * w, y + 0.02, z], appear={"at": round(at + 0.6 * r + 0.1 * j, 2), "style": "pop"},
                              **({"do": copy.deepcopy(motion)} if motion else {})))
        if s.get("label"):
            out.append(_label(f"{gid}_{side}_l", str(s["label"]), f"{gid}_{side}_{n - 1}", at + 0.4 + 0.6 * r,
                              color="good" if win == side else ("warn" if win else "accent"), size=0.26))
    return out


def take_away(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    """`count` things in rows of five; from `at`, the last `take` slide one by one onto a plate at the side (or fly off with
    `away: true`); `left` labels what stays, `took` labels the plate."""
    gid, at, step = t["id"], float(t.get("at", 0.8)), float(t.get("step", 0.45))
    n, k, item = max(1, int(t.get("count", 5))), max(0, int(t.get("take", 1))), t["item"]
    k = min(k, n); w, h = _w(item), _h(item); c = _cols(n)
    slots = _slots(n, w, h); out: List[Dict[str, Any]] = []
    for st in _steps(gid, n, w, h):   # a step whose whole row is taken goes with its last thing
        r = int(st["id"].rsplit("step", 1)[1]); row = [j for j in range(n) if j // c == r]
        if row and min(row) >= n - k:
            st["vanish"] = {"at": round(at + (max(row) - (n - k)) * step + 0.6, 2), "duration": 0.3}
        out.append(st)
    away = bool(t.get("away"))
    pr = max(0.3, min(k, 3) * w * 0.45 + 0.1)
    if not away:   # in front of the rows, not beside them: the picture stays narrow for the tall frame
        out.append(_thing(thali(pr), f"{gid}_plate", [0, 0, round(0.25 + w * 0.6 + pr, 3)]))
    for j, (x, y, z) in enumerate(slots):
        o = _thing(item, f"{gid}_i{j}", [x, y, z])
        q = j - (n - k)   # the last k go
        if q >= 0:
            a_ = round(at + q * step, 2)
            if away:
                o["do"] = [{"move": [round(1.6 + 0.2 * q, 3), 0.25, 0.3], "at": a_, "dur": 0.6}]; o["vanish"] = {"at": round(a_ + 0.5, 2), "duration": 0.3}
            else:
                o["do"] = [{"onto": f"{gid}_plate", "offset": [round(((q % 3) - (min(k, 3) - 1) / 2) * w * 0.85, 3), 0, round(-(q // 3) * w * 0.85, 3)], "at": a_, "dur": 0.55}]
        out.append(o)
    stay = max(0, n - k - 1)
    if t.get("left") and n - k > 0:
        out.append(_label(f"{gid}_left", str(t["left"]), f"{gid}_i{min(stay, c - 1) if n - k > c else stay // 2}", at + k * step + 0.4, color="good", size=0.3))
    if t.get("took") and k and not away:
        out.append(_label(f"{gid}_took", str(t["took"]), f"{gid}_i{n - k + min(k, 3) - 1}", at + k * step + 0.2, color="warn", size=0.24))   # above the plate's things, not on them
    return out


MOVES = {"combine": combine, "groups": groups, "share": share, "compare": compare, "take_away": take_away}
from src.services import teach_kit  # noqa: E402  (maths, chemistry, physics and biology pieces)
MOVES.update(teach_kit.MOVES)


NUM_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
             "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]


def _counted(o: Dict[str, Any], children: List[Dict[str, Any]]) -> tuple:
    """The things a viewer counts in this piece, in counting order, and when the count may start (after the piece's own motion)."""
    gid, mv, at = o["id"], o.get("move"), float(o.get("at", 0.5))
    pick = lambda pre: [c for c in children if str(c.get("id", "")).startswith(pre) and "_step" not in c["id"] and c.get("type") != "label"]
    if mv == "combine":
        return pick(f"{gid}_g"), at + len(o.get("groups") or []) * float(o.get("step", 1.2)) + 0.4
    if mv == "groups":
        return pick(f"{gid}_r"), at + max(1, int(o.get("rows", 2))) * float(o.get("step", 0.8)) + 0.3
    if mv == "take_away":
        n, k = max(1, int(o.get("count", 5))), max(0, int(o.get("take", 1)))
        stays = lambda c: not any(isinstance(a, dict) and ("onto" in a or "move" in a) for a in c.get("do") or [])
        return [c for c in pick(f"{gid}_i") if stays(c)][: max(0, n - k)], at + k * float(o.get("step", 0.45)) + 0.4
    if mv == "compare":
        return pick(f"{gid}_left_") + pick(f"{gid}_right_"), at + 1.2
    if mv == "pay":   # the coins as they land on the tray, one by one
        return pick(f"{gid}_c"), at
    if mv == "sort":
        return [], at + len(o.get("items") or []) * float(o.get("step", 0.5))
    return [], at


def count_along(o: Dict[str, Any], children: List[Dict[str, Any]]) -> None:
    """`count_along: true`: each counted thing hops and glows when the narrator says its number ("one, two, three..."); a number not
    said aloud in the beat falls back to a steady count after the piece's own motion."""
    items, t0 = _counted(o, children)
    gap = float(o.get("count_step", 0.45))
    if o.get("move") == "compare":   # each row is counted from one again
        rows = [[c for c in items if "_left_" in c["id"]], [c for c in items if "_right_" in c["id"]]]
    else:
        rows = [items]
    k = 0
    for r, row in enumerate(rows):
        for j, c in enumerate(row[:20]):
            when = {"word": NUM_WORDS[j + 1], "chain": f"{o['id']}_{r}", "fallback": round(t0 + gap * k, 2)}
            c.setdefault("do", []).extend([{"hop": 0.12, "at": dict(when), "dur": 0.35}, {"pulse": 0.18, "at": dict(when), "dur": 0.35}])
            if o.get("numbers", True):   # its number appears on it as it is said, and stays: the count is seen, not only heard
                children.append({"type": "label", "id": f"{c['id']}_n", "text": str(j + 1), "pin": c["id"], "size": 0.13, "color": "accent",
                                 "autosize": False, "appear": {"at": dict(when), "style": "pop"}})
            k += 1


EFFECT_MOVES = {"conduction", "light_through", "reaction", "separation", "particle_box"}
SCALE_MOVES = {"number_line", "ph_scale", "measure", "coordinate_plane", "double_number_line", "chart", "graph_live", "thermometer", "place_value", "unit_circle"}


def expand(design: Dict[str, Any]) -> List[str]:
    """Replaces every `teach` object in the design by its staged group (in place). Returns problems for the designer to fix."""
    problems: List[str] = []
    objs = design.get("objects") or []
    for i, o in enumerate(list(objs)):
        if not isinstance(o, dict) or o.get("type") != "teach":
            continue
        flat = dict(o)   # fields may come flat, under "params", or under the move's own name: all mean the same
        for k in ("params", o.get("move")):
            if isinstance(o.get(k), dict):
                flat = {**o[k], **{kk: vv for kk, vv in flat.items() if kk != k}}
        if flat is not o:
            objs[objs.index(o)] = flat; o = flat
        if o.get("move") in MOVES and o.get("move") not in ("circle_parts", "symmetry", "circuit", "cell", "ph_scale", "unit_circle", "day_cycle") and not set(o) - {"type", "move", "id", "position", "rotation", "scale", "appear", "vanish", "at", "step"}:
            problems.append(f"teach '{o.get('id')}' ({o.get('move')}) has none of its own fields, so it draws only defaults: put them on the object, e.g. stages, parts, lines, beakers")
        fn = MOVES.get(o.get("move"))
        if not fn or not o.get("id"):
            problems.append(f"teach object needs an id and a move from {sorted(MOVES)}; got {o.get('move')!r}")
            objs[objs.index(o)] = {"type": "group", "id": o.get("id") or f"teach{i}", "children": []}
            continue
        if o["move"] in teach_kit.WORLD_ANCHORED and o.get("on"):
            bodies = [b.get("id") for b in ((design.get("sim") or {}).get("bodies") or [])]
            if o["on"] not in bodies:
                problems.append(f"teach '{o['id']}' (forces): on must be the id of a sim body {bodies}; got {o['on']!r}")
            o_in = {**o, "_body_index": bodies.index(o["on"]) if o["on"] in bodies else 0}
        else:
            o_in = o
        if o["move"] in EFFECT_MOVES and not o.get("hot") and float(o.get("at", 1) or 0) < 0.4:   # the beat opens on "before": the effect happens on screen, not before the first frame
            o_in = {**o_in, "at": 0.5}
        if o["move"] in EFFECT_MOVES and design.get("_seconds"):   # and it ends on "after" inside the beat, whatever the beat's length
            sec = float(design["_seconds"]); lim = max(1.0, 0.65 * (sec - float(o_in.get("at", 0.5) or 0.5)))
            if "step" in o_in or o["move"] == "light_through":
                n = max(1, len(o_in.get("items") or [1, 1, 1]))
                o_in = {**o_in, "step": min(float(o_in.get("step", 1.1)), lim / n)}
            if float(o_in.get("dur", 99)) > lim:
                o_in = {**o_in, "dur": round(lim, 2)}
        o_in = _items_as_objects(_items_field(o_in))
        try:
            children = fn(o_in)
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            problems.append(f"teach '{o['id']}' ({o['move']}): missing or bad field {e}")
            children = []
        if o.get("count_along") and o["move"] in ("combine", "groups", "take_away", "compare", "pay"):
            count_along(o_in, children)
        if o["move"] in ("combine", "groups", "take_away", "compare", "share", "pay", "sort", "position", "compare_size"):   # the narrator points at the piece while it acts and counts
            items, t_count = _counted(o_in, children)
            a0 = float(o_in.get("at", 0.5))
            end = t_count + (0.45 * len(items) if o.get("count_along") else 1.0)
            design.setdefault("narrator_cues", []).append({"pose": "point", "at": round(max(0.0, a0 - 0.2), 2), "until": round(end, 2)})
            pres = design.get("presenter")
            if isinstance(pres, dict) and not any(isinstance(m, dict) and m.get("point_at") for m in pres.get("moves") or []):
                pres.setdefault("moves", []).append({"at": round(max(0.0, a0 - 0.2), 2), "point_at": o["id"], "until": round(end, 2)})   # Albie in the scene points at it
        if o["move"] in SCALE_MOVES:   # numbers on a scale are laid out exactly: they never wander off to dodge other labels
            def _fix(xs):
                for c in xs:
                    if c.get("type") == "label":
                        c.setdefault("autosize", False)
                    if c.get("children"):
                        _fix(c["children"])
            _fix(children)
        group = {"type": "group", "id": o["id"], "kit": " ".join(str(x) for x in (o["move"], o.get("kind"), o.get("name")) if x), "position": [0, 0, 0] if o["move"] in teach_kit.WORLD_ANCHORED else o.get("position", [0, 0.9, 0.6]), "children": children}
        for k in ("rotation", "scale", "appear", "vanish", "visible", "do", "path"):   # the whole piece can move, walk or fly
            if k in o:
                group[k] = o[k]
        group["_teach"] = {k: v for k, v in o.items() if not str(k).startswith("_")}   # what the designer wrote: a repair edits this, not the staged parts
        objs[objs.index(o)] = group
    return problems
