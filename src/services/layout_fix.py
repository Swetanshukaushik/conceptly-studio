"""Deterministic fixes for the layout problems the renderer reports (cropped, too small, card on top of the subject, text on a bright area).

These are the corrections a person makes by hand: move the camera back or in, move a card to another part of the screen. Doing them in code means the
model is asked to repair only what code cannot, which is cheaper and does not risk breaking a scene that was almost right.
"""
import copy
import re
from typing import Any, Dict, List, Tuple

ANCHORS = ["lower", "top", "upper", "center"]
CARD_KINDS = {"title", "formula", "callout", "stat", "derivation", "pop", "sticker"}
IGNORABLE = ("overlap each other",)   # objects that touch on screen by design (an electrode inside a beaker); never worth a repair call


def ignorable(msg: str) -> bool:
    return any(k in msg for k in IGNORABLE)


def _is_num(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _scale_camera(design: Dict[str, Any], factor: float) -> bool:
    """Moves the camera along its line to the target: factor > 1 backs away, < 1 comes closer. Works for numbers and for expressions (the move is wrapped around them).
    Scenes with a simulator frame themselves, and a camera tour has its own waypoints, so both are left alone."""
    cam = design.get("camera") or {}
    if cam.get("fit"):   # a fitted camera: widen or tighten the margin around the subjects instead of moving it
        m = float(cam.get("margin", 1.12)); new = round(min(1.8, max(1.0, m * factor)), 3)
        if new == m:
            return False
        cam["margin"] = new
        return True
    if "sim" in design or cam.get("tour") or not cam.get("position") or not cam.get("target") or len(cam["position"]) != 3 or len(cam["target"]) != 3:
        return False
    if not all(_is_num(t) for t in cam["target"]):
        return False
    new = []
    for p, t in zip(cam["position"], cam["target"]):
        if _is_num(p):
            new.append(round(t + (p - t) * factor, 3))
        else:
            new.append(f"({t})+(({p})-({t}))*{factor}")
    # never closer than the renderer allows
    dist = None
    if all(_is_num(p) for p in new):
        dist = sum((p - t) ** 2 for p, t in zip(new, cam["target"])) ** 0.5
    if dist is not None and (dist < 2.0 or dist > 36.0):
        return False
    cam["position"] = new
    return True


def _next_anchor(current: str, used: List[str]) -> str:
    for a in ANCHORS:
        if a != current and a not in used:
            return a
    return current


def _move_card(design: Dict[str, Any], kind_word: str) -> bool:
    """Moves the first card of that kind to a screen zone no other card uses."""
    for ov in design.get("overlays", []):
        kind = ov.get("kind")
        if kind in CARD_KINDS and (kind == kind_word or kind_word == "card"):
            used = [o.get("anchor") for o in design.get("overlays", []) if o is not ov and o.get("kind") in CARD_KINDS]
            new = _next_anchor(ov.get("anchor") or "center", used)
            if new != (ov.get("anchor") or "center"):
                ov["anchor"] = new
                return True
    return False


def apply_fixes(design: Dict[str, Any], messages: List[str]) -> Tuple[Dict[str, Any], List[str]]:
    """Returns (a changed copy of the design, what was done). At most one change per kind of problem, so a re-check can say whether it helped."""
    d = copy.deepcopy(design); done: List[str] = []
    text = " ".join(messages)
    cropped = re.findall(r"is cropped by the edge of the 3D window \((\d+)% visible\)", text)
    if cropped:
        worst = min(int(x) for x in cropped)
        factor = min(1.6, max(1.12, (100.0 / max(worst, 35)) ** 0.5))
        cam = d.get("camera") or {}
        if isinstance(cam.get("fit"), list):   # fitted camera: set pieces may run off the frame; a cut subject, word or person widens the frame
            objs = {o.get("id"): o for o in d.get("objects") or [] if isinstance(o, dict) and o.get("id")}
            pins = {o.get("pin") for o in objs.values() if o.get("type") == "label"}
            focus = set(d.get("focus") or [])   # with a focus, people outside it are bystanders: a cut bystander must not shrink the subjects
            matters = lambda i: i in cam["fit"] or (i in objs and (objs[i].get("type") == "label" or objs[i].get("text") or (objs[i].get("prefab") in ("humanoid", "narrator", "mascot_m") and (not focus or i in focus))))
            hit = [i for i in re.findall(r'"([^"]+)" is cropped by the edge', text) if matters(i)]
            add = [i for i in hit if i in objs and i not in cam["fit"] and objs[i].get("type") != "label" and i not in pins]
            if add:
                cam["fit"] = cam["fit"] + add; done.append(f"camera now also frames {', '.join(add)}")
            elif hit and _scale_camera(d, factor):
                done.append(f"fitted frame widened x{factor:.2f} ({hit[0]} was cut)")
        elif _scale_camera(d, factor):
            done.append(f"camera moved back x{factor:.2f} (something was {worst}% visible)")
    elif "the subject fills only" in text or "tiny on screen" in text:
        if _scale_camera(d, 0.82):
            done.append("camera moved closer x0.82 (subject too small)")
    m = re.search(r"the (title|formula|callout|stat|derivation|pop|sticker) (?:card )?\"[^\"]*\" (?:covers|sits on)", text) or re.search(r"the (pop|stat|formula|derivation|callout) card", text)
    if m and _move_card(d, m.group(1)):
        done.append(f"{m.group(1)} card moved to another part of the screen")
    elif "sits on a bright area" in text and _move_card(d, "title"):
        done.append("title moved off the bright area")
    return d, done
