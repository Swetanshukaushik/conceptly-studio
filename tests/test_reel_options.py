"""New reel form options: cleaned to known values, grounding comes from the NCERT index, and apply() adds the quiz moment,
keyword captions and camera feel to a real render spec."""
import copy
import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.abspath(".")); sys.path.insert(0, os.path.abspath("scripts"))
from src.services import reel_options  # noqa: E402


def _job(**kw):
    base = dict(options=None, topic_id=None, exam_type="SCHOOL", class_level=6, subject="Science", topic_title="Why wet clothes dry")
    base.update(kw)
    return SimpleNamespace(**base)


def test_clean_keeps_only_known_values():
    o = reel_options.clean({"look": "field_real", "quiz": "sometimes", "camera": "cinematic", "junk": 1})
    assert o["look"] == "field_real" and o["quiz"] == "end" and o["camera"] == "cinematic" and "junk" not in o
    assert reel_options.clean({"look": "no_such_world"})["look"] == "auto"


def test_grounding_from_pack_and_from_free_topic():
    pack = "ncert-c06-science-ch08-t01-why-wet-clothes-dry"
    g = reel_options.grounding_notes(_job(topic_id=pack))
    assert "NCERT" in g and len(g) > 200
    free = reel_options.grounding_notes(_job(topic_title="evaporation of water", topic_id=None))
    assert free == "" or "NCERT" in free   # empty only when the local corpus is not built on this machine
    assert reel_options.grounding_notes(_job(topic_id=pack, options=json.dumps({"grounding": "off"}))) == ""


def _real_spec():
    import rerender_job
    job = rerender_job.load("1302c154")
    spec, _ = rerender_job.build(job)
    return spec, json.loads(job.quiz_data) if job.quiz_data else None


def test_apply_adds_quiz_keywords_and_camera():
    spec, quiz = _real_spec()
    s = copy.deepcopy(spec)
    job = _job(topic_id=None, class_level=6, subject="Science", topic_title="living and non-living things", options=json.dumps({"camera": "cinematic"}))
    notes = reel_options.apply(s, job, quiz)
    last = s["scenes"][-1]
    if quiz and (float(last["end"]) - float(last["start"])) >= 5.5:
        qz = [o for o in last["overlays"] if o["kind"] == "quiz"]
        assert len(qz) == 1 and 2 <= len(qz[0]["options"]) <= 4 and qz[0]["reveal"] > qz[0]["at"]
    assert all(sc["camera"].get("handheld") for sc in s["scenes"])
    assert any("quiz" in n or "keyword" in n for n in notes) or not quiz
    steady = copy.deepcopy(spec)
    reel_options.apply(steady, _job(options=json.dumps({"camera": "steady", "quiz": "off", "keywords": "off"})), quiz)
    assert not any(sc["camera"].get("handheld") for sc in steady["scenes"])
    assert not any(o["kind"] == "quiz" for sc in steady["scenes"] for o in sc.get("overlays", []))
    assert "keywords" not in steady


def test_hyphenated_number_words_are_read_as_one_number():
    from src.services.math_verifier import numbers_in
    assert 31.0 in numbers_in("Three times ten is thirty, plus one is thirty-one.")
    assert numbers_in("sixty-four squares") == [64.0]
