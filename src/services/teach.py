"""Teaching templates: the everyday moves most maths and science beats are made of, staged by code with real objects.

The designer writes one object `{"type": "teach", "move": "<name>", "id": ..., "position": [x, y, z], ...}` and `expand` turns it into a
group of real objects with spacing, ids, pinned labels and `do` motions timed from `at` and `step`. Ids inside are `<id>_<part>`, so
the designer can still point the camera (`focus`, `camera.fit`) at `<id>` or a part. An `item` is any object spec (a `model` such as
{"type": "model", "asset": "lemon", "height": 0.2} or a `prop` such as {"type": "prop", "prefab": "rupee_coin"}) plus optional
`width` (its spacing, default 0.28).

Moves:
- combine: `groups` [{count, item, label}] start apart and slide one group at a time onto a tray; `total` labels the tray.  (adding)
- groups:  `rows` groups of `per` items appear one group at a time, each with a pulse; `label` (e.g. "3 × 4 = 12") at the end.  (multiplying)
- share:   `count` items in a heap are dealt one by one onto `plates` plates; `each` labels every plate.  (dividing, a fraction of a set)
- compare: `left` and `right` {count, item, label}; at `verdict_at` the `winner` ("left"/"right") pulses and the other shakes.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List

PLATE = {"type": "cylinder", "radius": 0.42, "height": 0.04, "material": {"preset": "metal", "color": "#c9ccd1"}}
TRAY = {"type": "box", "size": [1.4, 0.05, 0.7], "material": {"preset": "matte", "color": "#8a5a33"}, "bevel": 0.02}


def _w(item: Dict[str, Any]) -> float:
    return float(item.get("width", 0.28))


def _thing(item: Dict[str, Any], oid: str, pos: List[float], **extra: Any) -> Dict[str, Any]:
    o = copy.deepcopy(item); o.pop("width", None)
    o.update({"id": oid, "position": [round(v, 3) for v in pos]}); o.update(extra)
    return o


def _label(oid: str, text: str, pin: str, at: float, color: str = "accent", size: float = 0.26) -> Dict[str, Any]:
    return {"type": "label", "id": oid, "text": text, "pin": pin, "size": size, "color": color, "appear": {"at": round(at, 2)}}


def _row(n: int, w: float, x0: float = 0.0) -> List[float]:
    return [x0 + (j - (n - 1) / 2) * w for j in range(n)]


def combine(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 1.2))
    groups = t.get("groups") or []
    out = [_thing(TRAY, f"{gid}_tray", [0, 0, 0.55])]
    widths = [_w(g["item"]) for g in groups]; spans = [max(1, int(g.get("count", 1))) * w for g, w in zip(groups, widths)]
    gap = 0.35; xs, x = [], -(sum(spans) + gap * (len(groups) - 1)) / 2
    for s in spans:
        xs.append(x + s / 2); x += s + gap
    total = sum(max(1, int(g.get("count", 1))) for g in groups); w_all = max(widths or [0.28]) * 0.9; slot = 0; mid = None
    for k, (g, cx) in enumerate(zip(groups, xs)):
        n = max(1, int(g.get("count", 1))); w = _w(g["item"]); move_at = at + k * step
        for j, x in enumerate(_row(n, w, cx)):
            off = (slot - (total - 1) / 2) * w_all
            if slot == total // 2:
                mid = f"{gid}_g{k}_{j}"   # the label for the total rides on the middle item, so it never covers the pile
            slot += 1
            out.append(_thing(g["item"], f"{gid}_g{k}_{j}", [x, 0, -0.35],
                              do=[{"onto": f"{gid}_tray", "offset": [round(off, 3), 0, 0], "at": round(move_at + 0.08 * j, 2), "dur": 0.7}]))
        if g.get("label"):
            lab = _label(f"{gid}_l{k}", str(g["label"]), f"{gid}_g{k}_{n // 2}", at - 0.3 + 0.2 * k, size=0.22)
            lab["vanish"] = {"at": round(move_at, 2)}   # the group's own label goes as it joins the pile
            out.append(lab)
    if t.get("total"):
        out.append(_label(f"{gid}_total", str(t["total"]), mid or f"{gid}_tray", at + len(groups) * step + 0.4, color="good", size=0.3))
    return out


def groups(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.8))
    rows, per, item = max(1, int(t.get("rows", 2))), max(1, int(t.get("per", 3))), t["item"]
    w = _w(item); out: List[Dict[str, Any]] = []
    for r in range(rows):
        z = (r - (rows - 1) / 2) * w * 1.6; a = at + r * step
        for j, x in enumerate(_row(per, w)):
            out.append(_thing(item, f"{gid}_r{r}_{j}", [x, 0, z], appear={"at": round(a, 2), "style": "pop"},
                              do=[{"pulse": 0.2, "at": round(a + 0.35, 2)}]))
    if t.get("label"):
        out.append(_label(f"{gid}_label", str(t["label"]), f"{gid}_r0_{per // 2}", at + rows * step + 0.3, color="good", size=0.3))
    return out


def share(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    gid, at, step = t["id"], float(t.get("at", 0.5)), float(t.get("step", 0.35))
    n, k, item = max(1, int(t.get("count", 6))), max(1, int(t.get("plates", 2))), t["item"]
    w = _w(item); px = _row(k, max(1.0, 0.9 + w * 2)); out = [_thing(PLATE, f"{gid}_p{p}", [x, 0, 0.5]) for p, x in enumerate(px)]
    per = (n + k - 1) // k
    for j, x in enumerate(_row(n, w * 0.9)):
        p, slot = j % k, j // k
        out.append(_thing(item, f"{gid}_i{j}", [x, 0, -0.45],
                          do=[{"onto": f"{gid}_p{p}", "offset": [round((slot - (per - 1) / 2) * w * 0.8, 3), 0, 0], "at": round(at + j * step, 2), "dur": 0.5}]))
    if t.get("each"):
        for p in range(min(k, n)):
            last = max(j for j in range(n) if j % k == p)   # above the last item dealt onto that plate, not hiding the plate's items
            out.append(_label(f"{gid}_e{p}", str(t["each"]), f"{gid}_i{last}", at + n * step + 0.3, color="good", size=0.24))
    return out


def compare(t: Dict[str, Any]) -> List[Dict[str, Any]]:
    gid, at = t["id"], float(t.get("at", 0.5)); verdict = float(t.get("verdict_at", at + 2.5)); win = t.get("winner")
    out: List[Dict[str, Any]] = []
    for side, sx in (("left", -0.75), ("right", 0.75)):
        s = t.get(side) or {}
        if not s.get("item"):
            continue
        out.append(_thing(PLATE, f"{gid}_{side}", [sx, 0, 0.2]))
        n, w = max(1, int(s.get("count", 1))), _w(s["item"])
        motion = [{"pulse": 0.25, "at": verdict}] if win == side else ([{"shake": 0.06, "at": verdict}] if win else [])
        for j, x in enumerate(_row(n, w * 0.85, sx)):
            out.append(_thing(s["item"], f"{gid}_{side}_{j}", [x, 0.04, 0.2], appear={"at": round(at + (0 if side == "left" else 0.6) + 0.1 * j, 2), "style": "pop"},
                              **({"do": copy.deepcopy(motion)} if motion else {})))
        if s.get("label"):
            out.append(_label(f"{gid}_{side}_l", str(s["label"]), f"{gid}_{side}_{n // 2}", at + 0.4 + (0 if side == "left" else 0.6),
                              color="good" if win == side else ("warn" if win else "accent"), size=0.26))
    return out


MOVES = {"combine": combine, "groups": groups, "share": share, "compare": compare}
from src.services import teach_kit  # noqa: E402  (maths, chemistry, physics and biology pieces)
MOVES.update(teach_kit.MOVES)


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
        if o.get("move") in MOVES and o.get("move") not in ("circle_parts", "symmetry", "circuit", "cell", "ph_scale", "unit_circle") and not set(o) - {"type", "move", "id", "position", "rotation", "scale", "appear", "vanish", "at", "step"}:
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
        try:
            children = fn(o_in)
        except (KeyError, TypeError, ValueError) as e:
            problems.append(f"teach '{o['id']}' ({o['move']}): missing or bad field {e}")
            children = []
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
        objs[objs.index(o)] = group
    return problems
