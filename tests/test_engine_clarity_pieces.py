"""Labels get ids (so they are plated, sized and kept clear of objects); new teaching pieces build; a named thing must be shown."""
import json

from src.agents.scene3d_director import Scene3DDirector as D
from src.services import framing, teach
from src.services.teach_kit import MOVES, PIECE_PACKS


def test_scene_labels_with_words_get_ids_and_operators_do_not():
    d = {"objects": [{"type": "label", "text": "Stone", "pin": "stone"}, {"type": "label", "text": "+"}, {"type": "label", "id": "label1", "text": "x"},
                     {"type": "sphere", "id": "stone"}]}
    assert framing.name_labels(d) == 1
    assert d["objects"][0]["id"] == "label2" and "id" not in d["objects"][1]


def test_new_pieces_are_registered_and_build_without_problems():
    for move in ("separation", "constellation", "creature", "cloth"):
        assert move in MOVES
    assert "separation" in PIECE_PACKS["chemistry"] and "creature" in PIECE_PACKS["biology"] and "constellation" in PIECE_PACKS["physics"]
    objs = [{"type": "teach", "move": "separation", "id": f"s{k}", "kind": k} for k in ("settle", "decant", "filter", "evaporate")]
    objs += [{"type": "teach", "move": "creature", "id": f"c{k}", "kind": k} for k in ("ant", "bee", "butterfly", "grasshopper", "spider", "frog", "tadpole", "fish", "bird", "snail", "earthworm")]
    objs += [{"type": "teach", "move": "constellation", "id": "sky", "name": "big_dipper", "pole_star": True, "turn": 30},
             {"type": "teach", "move": "cloth", "id": "cl", "items": [{"spread": "open"}, {"spread": "folded"}], "sun": True}]
    d = {"objects": objs}
    assert teach.expand(d) == []
    assert all(o["type"] == "group" and o["children"] for o in d["objects"])
    assert d["objects"][4]["kit"] == "creature ant"
    json.dumps(d)


def test_the_pole_star_is_five_pointer_gaps_beyond_dubhe():
    out = MOVES["constellation"]({"id": "sky", "name": "big_dipper", "pole_star": True})
    pole = next(o for o in out if o["id"] == "sky_pole")["position"]
    stars = {o["id"]: o["position"] for o in next(o for o in out if o["id"] == "sky_pattern")["children"] if o["id"] in ("sky_s0", "sky_s1")}
    piv = next(o for o in out if o["id"] == "sky_pattern")["position"]
    dubhe = [stars["sky_s0"][0] + piv[0], stars["sky_s0"][1] + piv[1]]; merak = [stars["sky_s1"][0] + piv[0], stars["sky_s1"][1] + piv[1]]
    assert abs(pole[1] - (dubhe[1] + 5 * (dubhe[1] - merak[1]))) < 1e-6 and abs(pole[0] - dubhe[0]) < 1e-6


def test_a_named_creature_must_be_in_the_scene():
    bad = D._named_not_shown("The insect and the bird need each other.", {"objects": [{"type": "capsule", "id": "bug"}]})
    assert len(bad) == 2 and all(m.startswith("MISSING KEY VISUAL") for m in bad)
    ok = {"objects": [{"type": "group", "id": "b", "kit": "creature bird"}, {"type": "group", "id": "x", "kit": "creature ant"}]}
    assert D._named_not_shown("The bird eats the ants.", ok) == []
    assert D._named_not_shown("Bees and birds.", {"objects": []}) and D._named_not_shown("The sun warms the water.", {"objects": []}) == []


def test_lab_and_plant_pieces_are_registered_and_build():
    from src.services import teach_lab
    for move in ("vessel", "thermometer", "plant"):
        assert move in MOVES and move in PIECE_PACKS["chemistry"] | PIECE_PACKS["biology"] | PIECE_PACKS["physics"]
    objs = MOVES["vessel"]({"id": "v", "items": [{"add": [{"kind": "dissolve"}, {"kind": "settle", "what": "sand"}, {"kind": "sink"}, {"kind": "float"}], "stir": {}, "heat": {}, "fill": {"to": 0.8}},
                                                 *[{"shape": s} for s in teach_lab.SHAPES]]})
    ids = [o["id"] for o in objs]
    assert len(ids) == len(set(ids)) and "v_v0_add1_layer" in ids   # the sand shows as a layer at the bottom
    assert any(o["id"] == "th_column" for o in MOVES["thermometer"]({"id": "th", "from": 20, "to": 80}))
    for stage in ("seed", "sprout", "seedling", "plant", "flowering"):
        assert MOVES["plant"]({"id": "p", "stage": stage, "grow": 2})
    # the liquid follows the vessel's inner wall up to its level and closes at the axis
    prof = teach_lab._liquid_profile(teach_lab.SHAPES["flask"], 0.4)
    assert prof[0][0] == 0 and prof[-1] == [0.0, 0.4] and all(r <= 0.31 for r, _ in prof)


def test_named_things_include_optics_and_are_found_in_narration():
    from src.agents.scene3d_director import Scene3DDirector as D
    said = dict(D._named_tokens("Hold a candle in front of the convex lens and move the mirror"))
    assert {"candle", "lens", "mirror"} <= set(said)
    assert D._named_not_shown("the lens bends light", {"objects": [{"type": "group", "id": "rays_lens"}]}) == []


def test_working_board_accepts_plain_lines_and_keeps_them_fixed():
    import src.services.teach_kit as k
    out = k.MOVES["working"]({"id": "b", "lines": ["1/2 + 1/3", "= (1+1)/(2+3)", "= 2/5"]})
    labels = [o for o in out if o["type"] == "label"]
    assert [o["text"] for o in labels] == ["1/2 + 1/3", "= (1+1)/(2+3)", "= 2/5"]
    assert all(o.get("autosize") is False for o in labels)
    assert labels[0]["position"][1] > labels[1]["position"][1] > labels[2]["position"][1]


def test_conduction_and_light_through_pieces_teach_the_right_order():
    import src.services.teach_kit as k
    rods = k.MOVES["conduction"]({"id": "c", "items": ["copper", "wood"], "at": 0, "dur": 4})
    # a copper segment halfway along heats long before a wood one at the same place
    cu = next(o for o in rods if o["id"] == "c_r0_5")["material"]["emissiveIntensity"]
    wd = next(o for o in rods if o["id"] == "c_r1_5")["material"]["emissiveIntensity"]
    rate = lambda e: float(e.split("*")[2].split("-")[0])
    assert rate(cu) > 4 * rate(wd)
    pan = k.MOVES["conduction"]({"id": "p", "kind": "pan"})
    assert any(o["type"] == "lathe" and "profile" in o for o in pan) and any(o["type"] == "flame" for o in pan)
    light = k.MOVES["light_through"]({"id": "l"})
    ids = {o["id"] for o in light}
    assert {"l_out0", "l_out1", "l_shadow2"} <= ids and "l_out2" not in ids   # opaque wood lets no beam through
    assert "conduction" in k.PIECE_PACKS["physics"] and "light_through" in k.PIECE_PACKS["chemistry"]


def test_narration_words_require_the_matching_teaching_piece():
    from src.agents.scene3d_director import Scene3DDirector as D
    assert '"conduction"' in D._hero_line({"text": "Metal lets heat travel through it quickly, so the handle stays cool"})
    assert '"light_through"' in D._hero_line({"text": "Frosted glass is translucent"})
    assert '"vessel"' in D._hero_line({"text": "x", "visual": "Hero piece: vessel with sugar"})
    assert D._hero_line({"text": "Plants need sunlight."}) == ""
