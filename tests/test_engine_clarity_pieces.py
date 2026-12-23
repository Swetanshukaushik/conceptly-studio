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
