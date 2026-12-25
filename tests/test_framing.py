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


def test_counting_templates_stay_narrow_for_the_tall_frame():
    from src.services import teach
    apple = {"type": "model", "asset": "food_apple_01", "height": 0.22}
    d = {"objects": [{"type": "teach", "id": "add", "move": "combine", "groups": [{"count": 4, "item": apple}, {"count": 3, "item": apple}], "total": "7"},
                     {"type": "teach", "id": "cmp", "move": "compare", "left": {"count": 5, "item": apple}, "right": {"count": 3, "item": apple}},
                     {"type": "teach", "id": "tk", "move": "take_away", "count": 7, "take": 3, "item": apple, "left": "7 - 3 = 4", "took": "3"}]}
    assert teach.expand(d) == []
    for g in d["objects"]:
        xs = [c["position"][0] for c in g["children"] if c.get("type") == "model"]
        limit = 6 * 0.28 + 0.3 if g["id"] == "add" else 5 * 0.28   # two start clusters of at most 3 side by side; otherwise a row of five
        assert max(xs) - min(xs) <= limit + 1e-6, g["id"]
    add = d["objects"][0]["children"]
    offs = {tuple(c["do"][0]["offset"]) for c in add if c.get("type") == "model"}
    assert len(offs) == 7                                              # every item gets its own place on the tray
    cmp = [c for c in d["objects"][1]["children"] if c.get("type") == "model"]
    assert cmp[0]["position"][0] == next(c for c in cmp if c["id"] == "cmp_right_0")["position"][0]   # matched one to one from the left
    tk = d["objects"][2]["children"]
    gone = [c for c in tk if c.get("do")]
    assert len(gone) == 3 and all(c["do"][0]["onto"] == "tk_plate" for c in gone)


def test_young_pieces_count_along_and_young_world():
    from src.services import teach
    from src.agents.scene3d_director import Scene3DDirector
    apple = {"type": "model", "asset": "food_apple_01", "height": 0.2}
    d = {"objects": [{"type": "teach", "id": "cs", "move": "compare_size", "items": [{"label": "a", "length": 1.2}, {"label": "b", "length": 0.6}], "winner": 0, "verdict": "longer"},
                     {"type": "teach", "id": "ps", "move": "position", "things": [{"item": apple, "where": "under"}, {"item": apple, "where": "left"}]},
                     {"type": "teach", "id": "dc", "move": "day_cycle"},
                     {"type": "teach", "id": "py", "move": "pay", "price": 3, "item": apple, "count_along": True},
                     {"type": "teach", "id": "so", "move": "sort", "groups": [{"name": "x"}, {"name": "y"}], "items": [{"item": apple, "group": 1}]},
                     {"type": "teach", "id": "ta", "move": "take_away", "count": 5, "take": 2, "item": apple, "count_along": True}]}
    assert teach.expand(d) == []
    kids = {g["id"]: g["children"] for g in d["objects"]}
    assert any(c["id"] == "ps_table" for c in kids["ps"]) and any(c["id"].startswith("ps_ar") for c in kids["ps"])   # under: a table; left: an arrow
    sky = [c for c in kids["dc"] if c["type"] == "sky"]
    assert len(sky) == 1 and sky[0]["elevation"].count("smooth(") == 3 and any(c["type"] == "planet" for c in kids["dc"])   # one real sky, the sun moving through four stages; the Moon at night
    coins = [c for c in kids["py"] if c["id"].startswith("py_c") and c.get("type") == "prop"]
    hops = [a for a in coins[2]["do"] if "hop" in a]
    assert len(coins) == 3 and hops[0]["at"]["word"] == "three" and "fallback" in hops[0]["at"]                    # the third coin hops on "three"
    left = [c for c in kids["ta"] if any("hop" in a for a in c.get("do") or [])]
    assert len(left) == 3                                                                                          # what is left is counted, not what went
    assert d["narrator_cues"] and all(c["pose"] == "point" for c in d["narrator_cues"])                           # Albie points while pieces act

    class Plan:
        look = "outdoor_daylight"
    plan, designs = Plan(), {1: {"objects": [{"type": "box"}]}, 2: {"objects": [{"type": "prop", "prefab": "kitchen_room"}]}}
    Scene3DDirector._young_world(plan, designs, "Counting rotis on a plate")
    assert plan.look == "hall_real" and designs[1]["set"] == "kitchen_room" and "set" not in designs[2]           # the designer's own room, as the real look's set
    plan.look = "outdoor_daylight"; designs = {1: {"objects": []}}
    Scene3DDirector._young_world(plan, designs, "How much can we spend at the shop?")
    assert designs[1]["set"] == "market_room"
    plan.look = "farm_real"; designs = {1: {"objects": []}}
    Scene3DDirector._young_world(plan, designs, "Vegetables on the farm")
    assert plan.look == "farm_real" and designs[1]["objects"] == []                                                # a real outdoor place stays as it is
