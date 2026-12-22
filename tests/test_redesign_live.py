import os
import sys
import types

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))


def test_live_beats_follow_the_reels_own_storyboard():
    import redesign_live
    act = types.SimpleNamespace(act_number=2, title="Steam pushes", visual_direction="lid jumps")
    sc = types.SimpleNamespace(scene_number=3, act_number=2, spoken_line="The lid jumps.", start_sec=4.0, end_sec=7.5)
    script = types.SimpleNamespace(acts=[act], storyboard=types.SimpleNamespace(scenes=[sc]))
    (b,) = redesign_live.live_beats(script)
    assert b == {"beat": 3, "act": 2, "act_title": "Steam pushes", "acts": [2], "text": "The lid jumps.", "visual": "lid jumps", "seconds": 3.5}


def test_design_can_bring_the_presenter():
    import revisualize_job
    spec = {"scenes": [{"beat": 1, "start": 0, "end": 2}], "narrator": {"name": "old"}}
    out = revisualize_job.apply(spec, {"scenes": {"1": {"objects": []}}, "narrator": {"name": "presenter_albie"}, "autosync": False})
    assert out["narrator"]["name"] == "presenter_albie" and out["scenes"][0]["start"] == 0


def test_design_check_uses_the_reels_narrator(monkeypatch):
    from src.agents import scene3d_director as sd
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    seen = {}
    monkeypatch.setattr(Studio3DEngine, "lint", classmethod(lambda cls, spec, **k: seen.setdefault("spec", spec) and []))
    monkeypatch.setattr(Studio3DEngine, "narrator_spec", staticmethod(lambda route: {"name": "presenter_albie"} if route else None))
    sd._ROUTE.set({"pack": "biology"})
    sd.Scene3DDirector._lint_beats({1: {"objects": []}}, [{"beat": 1, "seconds": 2.0, "text": "x"}], "daylight_studio", "explainer_window", None)
    assert seen["spec"]["narrator"]["name"] == "presenter_albie"
