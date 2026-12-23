"""Framing by code, not by typed coordinates.

The designer cannot see its scenes, so a camera given as raw positions often leaves the subject tiny or cut off, and a label placed
at a coordinate drifts away from the thing it names. `normalize` runs on every design before the renderer checks it:

- a label that sits just above an object, with no `pin`, is pinned to that object (the renderer keeps it on top of it every frame);
- a hand-placed camera becomes `camera.fit` on the beat's subjects (the renderer measures their real bounds and solves the distance),
  keeping the designer's viewing direction. Subjects are the ids the designer listed in `focus`, else the objects that move, appear,
  carry a pinned label or are people. `camera.fit: false`, a `tour`, a `follow` or a `sim` leaves the camera as designed.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional

NOT_SUBJECTS = {"atmosphere", "light", "particles", "glow", "label", "flow", "plane", "curve", "vectorfield", "water", "surface", "image"}
PEOPLE = {"humanoid", "narrator", "mascot_m"}


def _num(v: Any) -> Optional[float]:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    if isinstance(v, str) and "${" in v:   # a `repeat` copy: each copy has its own place
        return None
    if isinstance(v, str):   # an expression: "mix(a,b,...)" -> midway; else its leading number ("0.9+0.1*smooth(...)" -> 0.9); else unknown
        m = re.match(r"\s*mix\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*,", v)
        if m:
            return (float(m.group(1)) + float(m.group(2))) / 2
        head = v.strip().split("+")[0].split("*")[0]
        try:
            return float(head)
        except ValueError:
            return None
    return None


def _pos(o: Dict[str, Any]) -> Optional[List[float]]:
    p = o.get("position") or [0, 0, 0]
    if not isinstance(p, list) or len(p) != 3:
        return None
    v = [_num(x) for x in p]
    return None if any(x is None for x in v) else v  # type: ignore[return-value]


def oid(o: Dict[str, Any]) -> Optional[str]:
    """The id the renderer knows the object by (a prop without an id is named after its prefab)."""
    return o.get("id") or (o.get("prefab") if o.get("type") == "prop" else None)


def _moves(o: Dict[str, Any]) -> bool:
    if any(_moves(c) for c in o.get("children") or [] if isinstance(c, dict)):   # a group whose parts move (a teaching template)
        return True
    return bool(o.get("appear") or o.get("path") or o.get("do")) or any(isinstance(x, str) and ("t" in x or "p" in x)
                                                          for k in ("position", "rotation", "scale") for x in (o.get(k) if isinstance(o.get(k), list) else [o.get(k)]))


def pin_labels(design: Dict[str, Any], reach: float = 0.6) -> int:
    """Pins each free label to the nearest object directly below it (horizontal distance < `reach`). Returns how many were pinned."""
    objs = [o for o in design.get("objects") or [] if isinstance(o, dict)]
    targets = [(o, _pos(o)) for o in objs if oid(o) and o.get("type") not in NOT_SUBJECTS]
    n = 0
    for lab in objs:
        if lab.get("type") != "label" or lab.get("pin") or lab.get("pin") is False:
            continue
        lp = _pos(lab)
        if lp is None or len(str(lab.get("text", "")).strip()) < 2:   # lone operators ("+", "=") sit between objects on purpose
            continue
        best, bd = None, float("inf")
        for o, p in targets:
            if p is None or p[1] >= lp[1]:
                continue
            if math.hypot(p[0] - lp[0], p[2] - lp[2]) >= reach:
                continue
            d = math.hypot(p[0] - lp[0], p[2] - lp[2]) + 0.25 * (lp[1] - p[1])   # the object right under it wins
            if d < bd:
                best, bd = o, d
        if best is not None:
            lab["pin"] = oid(best); lab.pop("position", None); n += 1
    return n


def subjects(design: Dict[str, Any]) -> List[str]:
    """The ids the beat is about: `focus` if given, else what moves, appears, is labelled or is a person; else every visible object."""
    objs = [o for o in design.get("objects") or [] if isinstance(o, dict) and oid(o)]
    ids = {oid(o) for o in objs}
    focus = [i for i in (design.get("focus") or []) if i in ids]
    if focus:
        return focus
    pinned = {o.get("pin") for o in objs if o.get("type") == "label"}
    cand = [o for o in objs if o.get("type") not in NOT_SUBJECTS and not o.get("background")]
    pick = [o for o in cand if oid(o) in pinned or _moves(o) or o.get("prefab") in PEOPLE]
    if all(o.get("prefab") in PEOPLE for o in pick):   # nothing but the presenter: the beat is about everything in view
        pick = cand
    return list(dict.fromkeys(oid(o) for o in pick))


def fit_camera(design: Dict[str, Any]) -> bool:
    """Turns a hand-placed camera into `camera.fit` on the subjects, keeping its viewing direction. True when changed."""
    cam = design.get("camera") or {}
    if "sim" in design or cam.get("fit") is not None or cam.get("tour") or cam.get("follow"):
        return False
    ids = subjects(design)
    if not ids:
        return False
    new: Dict[str, Any] = {"fit": ids}
    pos, tgt = cam.get("position"), cam.get("target")
    if isinstance(pos, list) and isinstance(tgt, list) and len(pos) == 3 and len(tgt) == 3:
        p, t = [_num(x) for x in pos], [_num(x) for x in tgt]
        if None not in p and None not in t:
            dx, dy, dz = p[0] - t[0], p[1] - t[1], p[2] - t[2]   # type: ignore[operator]
            flat = math.hypot(dx, dz)
            if flat > 1e-6:
                new["azimuth"] = round(math.degrees(math.atan2(dx, dz)), 1)
                new["elevation"] = round(max(-10.0, min(60.0, math.degrees(math.atan2(dy, flat)))), 1)
    for k in ("exposure", "handheld", "continue", "roll", "margin", "orbit", "push", "azimuth", "elevation"):
        if k in cam and k not in new:
            new[k] = cam[k]
    design["camera"] = new
    return True


def fit_to_focus(design: Dict[str, Any]) -> bool:
    """With a `focus`, a fitted camera frames the focus and the people the designer framed: set pieces added to `fit` (the
    counter, the stall, a wall) only push the camera back and shrink what the beat is about. True when changed."""
    cam = design.get("camera") or {}
    objs = {oid(o): o for o in design.get("objects") or [] if isinstance(o, dict) and oid(o)}
    fit, focus = cam.get("fit"), [i for i in (design.get("focus") or []) if i in objs]
    if not isinstance(fit, list) or not focus:
        return False
    keep = list(dict.fromkeys(focus + [i for i in fit if i in objs and objs[i].get("prefab") in PEOPLE]))
    if keep == fit:
        return False
    cam["fit"] = keep
    return True


def _all_ids(objs: List[Any], out: Optional[set] = None) -> set:
    out = set() if out is None else out
    for o in objs or []:
        if isinstance(o, dict):
            if oid(o):
                out.add(oid(o))
            _all_ids(o.get("children") or [], out)
    return out


def fit_to_must_show(design: Dict[str, Any]) -> bool:
    """A fitted camera always includes what the narration promises (`must_show`): any promised object missing from `fit` is added,
    so it is never left out of shot. (Fitting on the promised objects alone cut the rest of a diagram out of the picture.) True when changed."""
    cam = design.get("camera") or {}
    fit = cam.get("fit")
    if not isinstance(fit, list) or "sim" in design or cam.get("tour") or cam.get("follow"):
        return False
    have = _all_ids(design.get("objects") or [])
    want = [i for m in design.get("must_show") or [] if isinstance(m, dict) for i in (m.get("ids") or []) if i in have]
    if not want:
        return False
    keep = list(dict.fromkeys(fit + want))
    if keep == fit:
        return False
    cam["fit"] = keep
    return True


THIN_LINE, MIN_OPACITY, MIN_PARTICLE = 3.5, 0.35, 0.025


def visible_enough(objs: List[Any]) -> int:
    """Raises what viewers called faint to a floor: hairline curves, nearly clear materials (glow excepted), dust-sized particles,
    grey 'muted' labels. Returns how many things were changed."""
    n = 0
    for o in objs or []:
        if not isinstance(o, dict):
            continue
        t = o.get("type")
        if t in ("curve", "line", "path") and isinstance(o.get("width"), (int, float)) and o["width"] < THIN_LINE:
            o["width"] = THIN_LINE; n += 1
        if t == "particles" and isinstance(o.get("radius"), (int, float)) and o["radius"] < MIN_PARTICLE:
            o["radius"] = MIN_PARTICLE; n += 1
        if t == "label" and o.get("color") == "muted":
            o["color"] = "ink"; n += 1
        m = o.get("material")
        if isinstance(m, dict) and m.get("preset") != "glow" and isinstance(m.get("opacity"), (int, float)) and m["opacity"] < MIN_OPACITY:
            m["opacity"] = MIN_OPACITY; n += 1
        n += visible_enough(o.get("children") or [])
    return n


def name_labels(design: Dict[str, Any]) -> int:
    """Gives every scene-level label with words an id, so the renderer treats it as a named tag: a plate behind the words, a
    minimum size on a phone and a place clear of objects. (Unnamed labels rendered as bare small text, often unreadable.)"""
    objs = [o for o in design.get("objects") or [] if isinstance(o, dict)]
    used, n = _all_ids(objs), 0
    for o in objs:
        if o.get("type") == "label" and not oid(o) and len(str(o.get("text", "")).strip()) >= 2:
            k = 1
            while f"label{k}" in used:
                k += 1
            o["id"] = f"label{k}"; used.add(o["id"]); n += 1
    return n


def normalize(design: Dict[str, Any]) -> Dict[str, Any]:
    """Pins free labels, lifts faint things to a visible floor, then fits the camera (on what the beat must show, else its focus).
    Changes the design in place and returns it."""
    pin_labels(design)
    name_labels(design)
    visible_enough(design.get("objects") or [])
    fit_camera(design) or fit_to_focus(design)
    fit_to_must_show(design)
    return design
