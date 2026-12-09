"""Recipe-first design: every recipe builds a scene the real renderer accepts, a sloppy answer still works, and the plan falls back to the full designer when it should."""
import pytest

from src.agents.scene3d_director import Scene3DDirector as D
from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
from src.models.scene3d import ReelVisualPlan
from src.models.schemas import ReelScript
from src.services import recipes as R
from src.services.config_loader import load_json

SAMPLES = {
    "field_charges": ({"charges": [{"x": -2.5, "sign": 1}, {"x": 2.5, "sign": -1}]}, "obsidian_lab", "explainer_window", ["Electric", "Fields"]),
    "sim": ({"recipe": "projectile", "vectors": ["v"]}, "obsidian_lab", "explainer_window", ["Projectile", "Motion"]),
    "graph": ({"y1": "X^2", "cursor": 1, "point": {"x": 1, "y": 1, "label": "P"}}, "maths_navy", "maths", ["01 / Graphs", "A Parabola", "y equals x squared"]),
    "table_graph": ({"xs": [-2, -1, 0, 1, 2], "ys": [4, 1, 0, 1, 4], "y1": "X^2"}, "maths_navy", "maths", ["01 / Tables", "Values Of x Squared", "Fill the table then plot"]),
    "mapping": ({"n_in": 3, "n_out": 2, "links": [0, 0, 1]}, "maths_navy", "maths", ["01 / Functions", "One Input, One Output", "Each input has one output"]),
    "matrix": ({"rows": [[2, 4], [1, 3]], "highlight_row": 0}, "maths_navy", "maths", ["03 / Matrices", "A Grid Of Numbers", "Rows and columns"]),
    "lab": ({"recipe": next(iter(load_json("chem_recipes.json")))}, "daylight_studio", "explainer_window", ["Gas", "Lab"]),
    "molecule": ({"name": "h2o", "tags": ["oxygen", "hydrogen"]}, "daylight_studio", "explainer_window", ["Water", "Molecule"]),
}


def lint(scenes, look, layout, header):
    t, out = 0.0, []
    for s in scenes:
        d = dict(s); d.update({"id": f"beat_{s['beat']}", "start": t, "end": t + 6.0}); out.append(d); t += 6.0
    spec = {"version": 1, "look": look, "layout": layout, "header": header, "duration": t, "scenes": out, "captions": []}
    return [m for m in Studio3DEngine.lint(spec) if not D._is_soft(m)]


@pytest.mark.parametrize("name", sorted(SAMPLES))
def test_each_recipe_builds_a_scene_the_renderer_accepts(name):
    params, look, layout, header = SAMPLES[name]
    scene = R.compile_scene(R.CompactScene(beat=1, recipe=name, intent="x", params=params, overlays=[{"kind": "pop", "word": "word"}]))
    assert scene and scene["beat"] == 1 and scene["objects"] and scene["camera"]
    ReelVisualPlan.model_validate({"look": look, "layout": layout, "header": header, "scenes": [scene]})   # the same schema the model's plans use
    assert lint([scene], look, layout, header) == []


def test_sloppy_parameters_fall_back_to_defaults_and_unknown_recipes_go_to_the_full_designer():
    for name in R.RECIPES:
        scene = R.compile_scene(R.CompactScene(beat=2, recipe=name, params={"n_in": "many", "rows": "x", "xs": 5, "charges": [3], "recipe": 7, "xmin": "a"}))
        assert scene is None or scene["objects"]
    assert R.compile_scene(R.CompactScene(beat=1, recipe="freeform")) is None and R.compile_scene(R.CompactScene(beat=1, recipe="nope")) is None


def test_overlays_are_filtered_to_known_kinds_and_zones():
    s = R.compile_scene(R.CompactScene(beat=1, recipe="mapping", overlays=[{"kind": "sticker", "text": "a", "anchor": "nowhere"}, {"kind": "evil", "x": 1}, {"kind": "tag", "text": "no target"}, {"kind": "pop", "word": "w", "junk": 1}]))
    assert [o["kind"] for o in s["overlays"]] == ["sticker", "pop"] and "anchor" not in s["overlays"][0] and "junk" not in s["overlays"][1]


def _script():
    from src.models.schemas import ActScript
    acts = [ActScript(act_number=i + 1, title="t", start_sec=0, end_sec=5, spoken_text=t, visual_direction="x") for i, t in enumerate(
        ["Why does a function give one output? Every input has exactly one output.", "Take f of x equals x squared. Two squared is four, and minus two squared is also four.",
         "Two inputs may share one output. But one input can never give two outputs.", "The inputs form the domain, and the outputs that appear form the range. Try the quiz!"])]
    return ReelScript(title="t", topic_title="Relations and Functions", hook="h", key_takeaway="k", summary_notes=[], acts=acts, total_word_count=60)


def test_the_hybrid_plan_uses_recipes_asks_the_full_designer_only_for_the_rest_and_can_fall_back(monkeypatch):
    script = _script(); beats = D.split_beats(script)
    mode = load_json("pipeline.json"); monkeypatch.setitem(mode, "director_mode", "hybrid")
    calls = []
    compact = R.CompactPlan(look="maths_navy", layout="maths", header=["01 / Functions", "One Input, One Output", "Each input has one output"],
                            scenes=[R.CompactScene(beat=b["beat"], recipe="mapping" if b["beat"] != 2 else "freeform", params={"n_in": 2, "n_out": 1, "links": [0, 0]}) for b in beats])

    def fake(system_prompt=None, user_prompt=None, response_model=None, profile=None, **kw):
        calls.append((response_model.__name__, profile))
        if response_model is R.CompactPlan:
            return compact
        free = R.compile_scene(R.CompactScene(beat=2, recipe="matrix", params={"rows": [[1, 2]]}))   # what the full designer would hand back for the freeform beat
        return ReelVisualPlan.model_validate({"look": "maths_navy", "layout": "maths", "header": compact.header, "scenes": [free]})
    monkeypatch.setattr("src.agents.scene3d_director.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: fake(*a, **k)))
    route = {"pack": "maths"}
    plan = D._recipe_plan(script, "Mathematics", 12, "SCHOOL", beats, route, "FREE", "AUTO")
    assert plan is not None and [s.beat for s in plan.scenes] == [b["beat"] for b in beats]
    assert calls[0] == ("CompactPlan", "director_compact") and calls[1][0] == "ReelVisualPlan" and len(calls) == 2   # one compact call, one call for the single freeform beat
    # an unusable compact answer means the full designer runs for the whole reel
    monkeypatch.setattr("src.agents.scene3d_director.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: 1 / 0))
    assert D._recipe_plan(script, "Mathematics", 12, "SCHOOL", beats, route, "FREE", "AUTO") is None
    # recipes covering under half the beats also fall back
    compact.scenes = [R.CompactScene(beat=b["beat"], recipe="freeform") for b in beats]
    monkeypatch.setattr("src.agents.scene3d_director.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: fake(*a, **k)))
    assert D._recipe_plan(script, "Mathematics", 12, "SCHOOL", beats, route, "FREE", "AUTO") is None
