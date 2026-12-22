import copy

import pytest

from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
from src.services import teach, teach_kit

CASES = {
 "atom_model": {"element": "Na"},
 "reaction": {"equation": "CH4 + 2O2 -> CO2 + 2H2O"},
 "wave": {"kind": "transverse"},
 "magnet_field": {"lines": 6},
 "orbit": {"kind": "phases"},
 "place_value": {"number": 1345},
 "decimal_grid": {"value": 0.37},
 "pattern": {"kind": "odd_sum", "stages": 4},
 "balance": {"x": 2, "units": 3, "total": 11},
 "algebra_tiles": {"kind": "diff_squares"},
 "bar_model": {"bars": [{"label": "Rohan", "units": 2}, {"label": "Meera", "units": 3}], "total": 25},
 "double_number_line": {"pairs": [[1, 40], [2, 80]], "top": "kg", "bottom": "₹"},
 "factor_tree": {"number": 60},
 "chart": {"kind": "pie", "data": [{"label": "rice", "value": 50}, {"label": "dal", "value": 50}]},
 "chance": {"kind": "die"},
 "shape_2d": {"kind": "triangle", "angles": True, "unit": 5, "altitude": 2},
 "rearrange": {"kind": "circle_to_rectangle", "at": 0.4, "dur": 1.2},
 "symmetry": {"kind": "regular", "sides_count": 6},
 "circle_parts": {"at": 0.2, "step": 0.45},
 "unit_circle": {"degrees": 30},
 "solid": {"kind": "cuboid", "length": 3, "breadth": 2, "height": 2, "unfold_at": 0.5},
 "fraction_shape": {"shape": "circle", "base": "#e3b778", "color": "#b5651d", "stages": [{"parts": 2, "shaded": 1, "at": 0.3}, {"parts": 4, "shaded": 2, "at": 1.5, "note": "×2"}, {"parts": 6, "shaded": 3, "at": 2.7, "note": "×3"}]},
 "number_line": {"from": 0, "to": 10, "step": 1, "marks": [{"value": 3, "label": "start", "at": 0.5}], "jumps": [{"from": 3, "to": 7, "label": "+4", "at": 1.0}]},
 "area_grid": {"cols": 6, "rows": 4, "fill": [{"count": 24, "color": "primary", "at": 0.3, "label": "24 squares"}], "triangle": {"at": 2.5, "label": "half = 12"}},
 "working": {"lines": [{"text": "3/4 + 1/8", "at": 0.2}, {"text": "= 6/8 + 1/8", "at": 0.8}, {"text": "= 7/8", "at": 1.4}]},
 "angle": {"degrees": 60, "at": 0.3, "name": "acute angle"},
 "coordinate_plane": {"x": [-3, 3], "y": [-1, 5], "points": [{"x": 2, "y": 4, "at": 0.5}], "plot": {"y": "X^2", "at": 0.5, "dur": 1.5, "label": "y = x²"}},
 "beakers": {"beakers": [{"label": "lemon water", "liquid": "#fff7c2", "strip": {"at": 0.4, "color": "#f2d34a", "to": "#f2d34a"}},
                         {"label": "soap water", "liquid": "#e8f1ff", "strip": {"at": 0.4, "color": "#f2d34a", "to": "#c0392b", "label": "turns red"}},
                         {"label": "soda", "liquid": "#f0e6d8", "bubbles": {"at": 0.2}, "changes": [{"at": 1.2, "color": "#cfa36b"}]}]},
 "particle_box": {"state": "gas", "heat_at": 1.0, "label": "gas"},
 "ph_scale": {"marks": [{"value": 2, "label": "lemon"}, {"value": 7, "label": "water"}, {"value": 12, "label": "soap"}]},
 "rays": {"kind": "convex_lens", "f": 0.8, "distance": 2.0, "height": 0.45, "at": 0.2, "step": 0.4},
 "circuit": {"close_at": 0.8, "resistor": True},
 "graph_live": {"x": [0, 4], "y": [0, 16], "expr": "X^2", "at": 0.2, "dur": 2.0, "ylabel": "distance (m)", "label": "s = t²"},
 "cell": {"kind": "plant", "at": 0.2, "step": 0.3},
 "flow_path": {"nodes": [{"key": "heart", "label": "heart", "pos": [0, 0]}, {"key": "lungs", "label": "lungs", "pos": [0, 1.0]}, {"key": "body", "label": "body", "pos": [0, -1.0]}],
               "links": [{"from": "heart", "to": "lungs", "color": "#2f7bff", "at": 0.2}, {"from": "lungs", "to": "heart", "color": "#ff4d4d", "at": 0.5}, {"from": "heart", "to": "body", "color": "#ff4d4d", "at": 0.8}]},
 "life_cycle": {"stages": [{"label": "egg"}, {"label": "caterpillar"}, {"label": "pupa"}, {"label": "butterfly"}], "at": 0.2, "step": 0.5},
 "cross_section": {"layers": [{"label": "crust", "color": "#8d6e4f"}, {"label": "mantle", "color": "#d9752b"}, {"label": "outer core", "color": "#f2b134"}, {"label": "inner core", "color": "#ffe08a"}], "at": 0.2, "step": 0.4},
}


def _expand(move, extra):
    d = {"objects": [{"type": "teach", "move": move, "id": "kit", "position": [0, 1, 0], **copy.deepcopy(extra)}]}
    return teach.expand(d), d["objects"][0]


@pytest.mark.parametrize("move", sorted(CASES))
def test_every_piece_expands_with_unique_ids(move):
    problems, group = _expand(move, CASES[move])
    assert not problems and group["type"] == "group" and group["children"]
    ids = []
    def walk(objs):
        for o in objs:
            ids.append(o["id"]); walk(o.get("children", []))
    walk(group["children"])
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    assert all(i.startswith("kit_") for i in ids)


def test_ray_diagram_puts_the_image_where_optics_says():
    for kind, f, do, want_x, want_h in (("convex_lens", 0.6, 1.5, 1.0, -0.3), ("convex_lens", 0.6, 0.4, -1.2, 1.35),
                                        ("concave_mirror", 0.6, 1.5, -1.0, -0.3), ("plane_mirror", 0.6, 1.0, 1.0, 0.45)):
        _, g = _expand("rays", {"kind": kind, "f": f, "distance": do, "height": 0.45})
        img = next(o for o in g["children"] if o["id"] == "kit_image")
        assert img["from"][0] == pytest.approx(want_x, abs=1e-3) and img["to"][1] == pytest.approx(want_h, abs=1e-3), (kind, img)
        desc = next(o for o in g["children"] if o["id"] == "kit_imgl")["text"]
        assert ("virtual" in desc) == (kind == "plane_mirror" or do < f)


def test_fraction_stages_label_and_shade_the_right_parts():
    _, g = _expand("fraction_shape", {"stages": [{"parts": 6, "shaded": 3, "at": 0.5}]})
    kids = {o["id"]: o for o in g["children"]}
    assert sum(1 for i in kids if i.startswith("kit_s0_p")) == 6 and sum(1 for i in kids if i.startswith("kit_s0_sh")) == 3
    assert kids["kit_s0_label"]["text"] == "3/6"


def test_forces_ride_on_the_named_sim_body():
    d = {"sim": {"bodies": [{"id": "cart"}, {"id": "box"}]},
         "objects": [{"type": "teach", "move": "forces", "id": "f", "on": "box", "arrows": [{"dir": [0, -1], "size": 0.5, "label": "weight"}]}]}
    assert teach.expand(d) == []
    arrow = d["objects"][0]["children"][0]
    assert arrow["from"][0] == "sim(0,1,ts)" and d["objects"][0]["position"] == [0, 0, 0]


def test_the_renderer_builds_every_piece_without_problems():
    scenes = []
    for k, move in enumerate(sorted(CASES)):
        d = {"objects": [{"type": "teach", "move": move, "id": "kit", "position": [0, 1, 0], **copy.deepcopy(CASES[move])}],
             "camera": {"fit": ["kit"], "elevation": 4}, "floor": False}
        teach.expand(d); d.update({"id": move, "beat": k + 1, "start": 4.0 * k, "end": 4.0 * k + 4}); scenes.append(d)
    spec = {"version": 1, "look": "daylight_studio", "layout": "full", "duration": 4.0 * len(scenes), "captions": [], "scenes": scenes}
    hard = [m for m in Studio3DEngine.lint(spec) if not any(s in m for s in ("too small to read", "overlap each other", "cropped by the edge"))]
    assert not hard, hard


def test_fields_nested_under_params_or_the_move_name_are_used():
    for obj in ({"params": {"stages": [{"parts": 6, "shaded": 3}]}}, {"fraction_shape": {"stages": [{"parts": 6, "shaded": 3}]}}):
        problems, g = _expand("fraction_shape", obj)
        assert not problems and next(o for o in g["children"] if o["id"] == "kit_s0_label")["text"] == "3/6"
    problems, _ = _expand("fraction_shape", {})
    assert problems and "defaults" in problems[0]


def test_geometry_shows_true_measures():
    _, g = _expand("shape_2d", {"kind": "right_triangle", "width": 0.8, "height": 0.6, "angles": True, "unit": 10})
    kids = {o["id"]: o for o in g["children"]}
    assert sorted(kids[f"kit_s{i}"]["text"] for i in range(3)) == ["10 cm", "6 cm", "8 cm"]   # 6-8-10
    assert kids["kit_sum"]["text"].endswith("= 180°") and "90°" in kids["kit_sum"]["text"]
    _, g = _expand("solid", {"kind": "cuboid", "length": 3, "breadth": 2, "height": 2, "unfold_at": 0.5})
    assert "= 32 cm²" in next(o for o in g["children"] if o["id"] == "kit_tsa")["text"]
    _, g = _expand("solid", {"kind": "cuboid", "length": 3, "breadth": 2, "height": 2, "fill_at": 0.5})
    assert sum(1 for o in g["children"] if o["id"].startswith("kit_u")) == 12
    _, g = _expand("unit_circle", {"degrees": 30})
    assert next(o for o in g["children"] if o["id"] == "kit_sinl")["text"] == "sin 30° = 0.5"


def test_number_pieces_compute_their_numbers():
    _, g = _expand("balance", {"x": 2, "units": 3, "total": 11})
    eq = [o["text"] for o in g["children"] if o["id"].startswith("kit_eq")]
    assert eq == ["2x + 3 = 11", "2x = 8", "x = 4"]
    problems, _ = _expand("balance", {"x": 2, "units": 3, "total": 10})   # no whole-number answer: reported, not drawn wrong
    assert problems and "divisible" in problems[0]
    _, g = _expand("factor_tree", {"number": 60})
    assert next(o for o in g["children"] if o["id"] == "kit_f")["text"] == "60 = 2 × 2 × 3 × 5"
    _, g = _expand("bar_model", {"bars": [{"label": "A", "units": 2}, {"label": "B", "units": 3}], "total": 25})
    assert [o["text"] for o in g["children"] if o["id"] in ("kit_a0", "kit_a1")] == ["10", "15"]
    _, g = _expand("place_value", {"number": 1345})
    assert next(o for o in g["children"] if o["id"] == "kit_total")["text"] == "1000 + 300 + 40 + 5 = 1345"


def test_science_pieces_are_correct():
    problems, _ = _expand("reaction", {"equation": "H2 + O2 -> H2O"})   # unbalanced: refused with the counts
    assert problems and "not balanced" in problems[0] and "O 2 vs 1" in problems[0]
    _, g = _expand("reaction", {"equation": "Ca(OH)2 + 2HCl -> CaCl2 + 2H2O"})
    assert next(o for o in g["children"] if o["id"] == "kit_count")["text"] == "Ca: 1 = 1   Cl: 2 = 2   H: 4 = 4   O: 2 = 2"
    for el, cfg in (("Na", "2, 8, 1"), ("chlorine", "2, 8, 7"), ("Ca", "2, 8, 8, 2"), ("H", "1")):
        _, g = _expand("atom_model", {"element": el})
        assert next(o for o in g["children"] if o["id"] == "kit_cfg")["text"].endswith(cfg)
    _, g = _expand("orbit", {"kind": "seasons"})   # June is where the north pole leans towards the Sun (Earth on the -x side)
    june = next(o for o in g["children"] if o.get("text", "").startswith("June"))
    assert june["position"][0] < 0
