"""A cheap repair that leaves a hard renderer problem is retried once with the full designer, only for the beats that still fail."""
from src.agents.scene3d_director import Scene3DDirector as D
from src.models.scene3d import ReelVisualPlan
from src.services import recipes as R
from tests.test_studio3d import _script


def good(beat):
    s = R.compile_scene(R.CompactScene(beat=beat, recipe="mapping", params={"n_in": 2, "n_out": 1, "links": [0, 0]}))
    s["must_show"] = [{"what": f"the mapping of beat {beat}", "ids": [next(o["id"] for o in s["objects"] if o.get("id"))]}]
    return s


def bad(beat):
    s = good(beat); s["objects"] = [{"id": "x", "type": "sphere", "radius": "badfn(t)", "position": [0, 0, 0]}]   # an unknown function crashes the renderer
    return s


def plan(*scenes):
    return ReelVisualPlan.model_validate({"look": "maths_navy", "layout": "maths", "header": ["01 / A", "Headline", "Subtitle"], "scenes": list(scenes)})


def test_the_full_designer_is_asked_once_when_the_cheap_repair_did_not_fix_a_hard_problem(monkeypatch, tmp_path):
    calls = []

    def fake(system_prompt=None, user_prompt=None, response_model=None, profile=None, **kw):
        calls.append(profile)
        if profile == "director":
            return plan(good(1), good(2)) if len(calls) == 1 and False else (plan(good(2)) if len(calls) > 1 else plan(good(1), bad(2)))
        return plan(bad(2))   # the cheap repair model answers, but the scene is still broken
    monkeypatch.setattr("src.agents.scene3d_director.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: fake(*a, **k)))
    sb = D.direct_storyboard(_script(), "Mathematics", 12, "SCHOOL", str(tmp_path / "assets"), route={"pack": "maths", "label": "Maths", "persona": None, "kits": [], "verification": [], "status": "ready", "method": "rule"})
    assert calls == ["director", "director_repair", "director"] and len(sb.scenes) == 2


def test_with_escalation_off_the_reel_fails_as_before(monkeypatch, tmp_path):
    from src.services.config_loader import load_json
    import pytest
    monkeypatch.setitem(load_json("qa.json"), "escalate_hard_repairs", False)
    calls = []

    def fake(system_prompt=None, user_prompt=None, response_model=None, profile=None, **kw):
        calls.append(profile)
        return plan(good(1), bad(2)) if profile == "director" else plan(bad(2))
    monkeypatch.setattr("src.agents.scene3d_director.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: fake(*a, **k)))
    with pytest.raises(Exception):
        D.direct_storyboard(_script(), "Mathematics", 12, "SCHOOL", str(tmp_path / "assets"), route={"pack": "maths", "label": "Maths", "persona": None, "kits": [], "verification": [], "status": "ready", "method": "rule"})
    assert calls == ["director", "director_repair"]
