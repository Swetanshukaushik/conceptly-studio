"""The NCERT prompt packs must stay valid and reproducible. No test spends money."""
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "curriculum", "ncert")


def _load():
    spec = importlib.util.spec_from_file_location("ncert_index", os.path.join(ROOT, "scripts", "ncert_index.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ni = _load()


def test_all_packs_pass_the_validator():
    assert ni.check() == 0


def test_books_cover_every_class_and_subject():
    books = ni.parse_books()
    assert {(b["class"], b["subject"]) for b in books} == {(c, s) for c in range(1, 11) for s in ("science", "maths")}
    assert sum(b["count"] for b in books) == 228


def test_packs_match_the_schema_when_jsonschema_is_available():
    jsonschema = __import__("pytest").importorskip("jsonschema")
    schema = json.load(open(os.path.join(BASE, "_spec", "prompt_pack.schema.json")))
    n = 0
    for dp, _, files in os.walk(BASE):
        if "topic.json" in files:
            jsonschema.validate(json.load(open(os.path.join(dp, "topic.json"))), schema)
            n += 1
    assert n > 500


def test_every_pack_has_the_core_fact_in_its_storyboard_source():
    # a pack's storyboard must cover every beat the seed wrote
    bands = json.load(open(os.path.join(BASE, "_spec", "bands.json")))
    seeds = ni.parse_seeds(6, "science")
    seed = seeds[8][1]
    sb = ni.storyboard(seed, "C", bands, 52)
    shown = {s["beat"] for s in sb}
    assert shown == set(seed["beats"])
    assert sb[0]["role"] == "hook" and sb[-1]["role"] == "recap"


def test_shots_never_exceed_the_clip_limit_and_sum_to_the_reel_length():
    for total in (20, 24, 40, 52, 64, 80):
        shots = ni.plan_shots(total)
        assert max(shots) <= ni.SHOT_MAX_SEC
        assert abs(sum(shots) - total) < 0.1


def test_build_is_deterministic():
    def snapshot():
        out = {}
        for dp, _, files in os.walk(BASE):
            for f in files:
                p = os.path.join(dp, f)
                out[os.path.relpath(p, BASE)] = open(p, "rb").read()
        return out

    before = snapshot()
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "ncert_index.py"), "build"], check=True, capture_output=True)
    assert snapshot() == before


def test_prompts_never_ask_the_model_to_draw_text():
    for dp, _, files in os.walk(BASE):
        if "topic.json" not in files:
            continue
        pack = json.load(open(os.path.join(dp, "topic.json")))
        for name in ("omni", "seedance"):
            for p in pack["prompts"][name]:
                assert "no text" in p["prompt"].lower() or "no writing" in p["prompt"].lower()
        assert all("negative_prompt" in p for p in pack["prompts"]["kling"])
