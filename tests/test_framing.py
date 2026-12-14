"""Framing by code: labels pinned to their objects, cameras fitted to the beat's subjects (src/services/framing.py and the renderer)."""
import copy

from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
from src.services import framing, layout_fix


def _design():
    return {
        "beat": 1, "intent": "", "staging": "",
        "camera": {"position": ["mix(0.4,0,smooth(0,1,p))", 1.7, 6.0], "target": [0, 0.95, 0.2], "fov": 40},
        "objects": [
            {"type": "prop", "prefab": "sabzi_stall", "position": [0, 0, 0]},
            {"type": "box", "id": "crate", "position": [0.9, "1+0.1*smooth(1,2,t)", 0.1], "size": [0.6, 0.3, 0.4]},
            {"type": "model", "id": "lemon", "asset": "lemon", "position": ["-0.6+${i}*0.3", 1.0, 0.1], "repeat": 3},
            {"type": "label", "id": "t1", "text": "Term 1", "position": [0.9, 1.7, 0.4], "size": 0.25},
            {"type": "label", "id": "plus", "text": "+", "position": [0.3, 1.6, 0.4], "size": 0.4},
            {"type": "label", "id": "each", "text": "+3", "position": ["-0.6+${i}*0.3", 1.5, 0.2], "repeat": 3},
            {"type": "light", "id": "lamp", "position": [0, 3, 2], "kind": "point"},
        ],
        "overlays": [],
    }


def test_a_label_above_an_object_is_pinned_to_it():
    d = _design()
    assert framing.pin_labels(d) == 1
    labels = {o["id"]: o for o in d["objects"] if o["type"] == "label"}
    assert labels["t1"]["pin"] == "crate" and "position" not in labels["t1"]
    assert "pin" not in labels["plus"]      # a lone operator stays where it was put
    assert "pin" not in labels["each"]      # repeat copies each have their own place


def test_a_typed_camera_becomes_a_fit_on_the_subjects_keeping_its_direction():
    d = _design(); framing.normalize(d)
    cam = d["camera"]
    assert "position" not in cam and cam["fit"] == ["crate"]   # what moves or is labelled; not the stall, the still lemons or the light
    assert abs(cam["azimuth"] - 1.8) < 0.5 and 5 < cam["elevation"] < 12


def test_focus_wins_and_explicit_cameras_are_left_alone():
    d = _design(); d["focus"] = ["lemon"]; framing.fit_camera(d)
    assert d["camera"]["fit"] == ["lemon"]
    for cam in ({"fit": False, "position": [0, 1, 5], "target": [0, 1, 0]}, {"tour": [{"at": 0, "position": [0, 1, 5], "target": [0, 0, 0]}]}):
        d = _design(); d["camera"] = copy.deepcopy(cam)
        assert not framing.fit_camera(d) and d["camera"] == cam


def test_presenter_alone_is_not_the_subject():
    d = {"camera": {"position": [0, 1, 8], "target": [0, 1, 0]}, "objects": [
        {"type": "prop", "prefab": "cartesian", "position": [0, 0, 0]}, {"type": "prop", "prefab": "mascot_m", "position": [2, 0, 0]}]}
    assert framing.subjects(d) == ["cartesian", "mascot_m"]


def test_layout_fix_widens_a_fitted_frame_only_for_subjects_words_or_people():
    d = _design(); framing.normalize(d)
    _, done = layout_fix.apply_fixes(d, ['scene 1 (beat 1): "sabzi_stall" is cropped by the edge of the 3D window (60% visible): move the camera back'])
    assert done == []   # a set piece may run off the frame
    new, done = layout_fix.apply_fixes(d, ['scene 1 (beat 1): "t1" is cropped by the edge of the 3D window (60% visible): pin the label'])
    assert done and new["camera"]["margin"] > 1.12


def test_renderer_keeps_a_pinned_label_and_its_object_in_a_fitted_frame():
    scene = {"id": "s1", "start": 0, "end": 3, "camera": {"position": [9, 1, 3], "target": [6, 1, 0]},   # badly aimed on purpose
             "objects": [{"type": "box", "id": "crate", "position": [0, 1, 0], "size": [1, 0.6, 0.6], "material": {"color": "primary"}},
                         {"type": "label", "id": "t1", "text": "Term 1", "position": [0.1, 2.4, 0.3], "size": 0.3}], "overlays": []}
    spec = {"version": 1, "look": "daylight_studio", "layout": "explainer_window", "header": ["A", "B"], "duration": 3, "scenes": [scene], "captions": []}
    bad = Studio3DEngine.lint(copy.deepcopy(spec))
    framing.normalize(scene)
    assert scene["objects"][1]["pin"] == "crate" and scene["camera"]["fit"] == ["crate"]
    good = Studio3DEngine.lint(spec)
    assert any("crate" in p or "t1" in p for p in bad)
    assert not any("cropped" in p or "too small" in p or "pin target" in p for p in good), good


def test_teaching_templates_expand_into_staged_real_objects():
    from src.services import teach
    lemon = {"type": "model", "asset": "lemon", "height": 0.2}
    d = {"objects": [{"type": "teach", "id": "div", "move": "share", "count": 6, "plates": 3, "item": lemon, "each": "2 each"},
                     {"type": "teach", "id": "add", "move": "combine", "groups": [{"count": 2, "item": lemon, "label": "2"}, {"count": 3, "item": lemon}], "total": "5"},
                     {"type": "teach", "id": "x", "move": "juggle"}]}
    problems = teach.expand(d)
    assert len(problems) == 1 and "juggle" in problems[0]
    div, add = d["objects"][0], d["objects"][1]
    assert div["type"] == "group" and div["id"] == "div"
    dealt = [c for c in div["children"] if c["id"].startswith("div_i")]
    assert len(dealt) == 6 and dealt[4]["do"][0]["onto"] == "div_p1"              # item 4 goes to plate 1 (4 % 3)
    each = [c for c in div["children"] if c["type"] == "label"]
    assert len(each) == 3 and all(lb["pin"].startswith("div_i") for lb in each)   # above the items, not hiding them
    total = next(c for c in add["children"] if c["id"] == "add_total")
    assert total["pin"].startswith("add_g") and any(c.get("vanish") for c in add["children"] if c["type"] == "label")
    assert framing.subjects({"objects": d["objects"][:2]}) == ["div", "add"]   # a template counts as the beat's subject


def test_object_motions_make_matching_sounds():
    from src.services import sfx
    spec = {"scenes": [{"start": 0, "end": 5, "overlays": [], "objects": [
        {"type": "prop", "prefab": "rupee_note", "id": "n", "appear": {"at": 1}, "do": [{"onto": "pile", "at": 2, "dur": 0.6}]}]}]}
    assert sfx.events(spec) == [(1.0, "clink"), (2.0, "swish"), (2.6, "clink")]
