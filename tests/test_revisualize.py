"""revisualize_job.apply: new visuals, the reel's own timing. No rendering."""
import importlib.util
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _mod():
    import sys
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    spec = importlib.util.spec_from_file_location("revisualize_job", os.path.join(ROOT, "scripts", "revisualize_job.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


SPEC = {"look": "daylight_studio", "layout": "explainer_window", "header": ["A", "B"], "captions": [{"t0": 0, "t1": 1, "w": "hi"}],
        "scenes": [{"beat": 1, "start": 0.1, "end": 5.8, "objects": [], "camera": {}}, {"beat": 2, "start": 5.8, "end": 10.6, "objects": [], "camera": {}}]}


def test_new_scenes_keep_the_reels_own_timing_and_captions():
    design = {"look": "outdoor_daylight", "layout": "full", "scenes": {"1": {"start": 99, "end": 100, "objects": [{"type": "box"}], "camera": {"position": [0, 1, 5], "target": [0, 0, 0]}},
                                                                       "2": {"objects": [], "camera": {"position": [0, 1, 5], "target": [0, 0, 0]}}}}
    out = _mod().apply(SPEC, design)
    assert [(s["start"], s["end"]) for s in out["scenes"]] == [(0.1, 5.8), (5.8, 10.6)]   # a design can never move a beat
    assert out["look"] == "outdoor_daylight" and out["layout"] == "full" and "header" not in out
    assert out["captions"] == SPEC["captions"] and out["scenes"][0]["objects"] == [{"type": "box"}]


def test_a_missing_beat_is_refused():
    with pytest.raises(SystemExit):
        _mod().apply(SPEC, {"scenes": {"1": {"objects": [], "camera": {}}}})


def test_the_alive_or_not_design_covers_seven_beats_with_known_assets():
    d = json.load(open(os.path.join(ROOT, "content", "revisuals", "alive_or_not.json")))
    assert sorted(d["scenes"], key=int) == [str(i) for i in range(1, 8)]
    known = {m["id"] for m in json.load(open(os.path.join(ROOT, "config", "assets", "library.json")))["models"]}
    used = {o["asset"] for s in d["scenes"].values() for o in s["objects"] if o["type"] == "model"}
    assert used <= known
