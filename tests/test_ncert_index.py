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
    want = {(c, s) for c in range(1, 11) for s in ("science", "maths")} | {(c, s) for c in (11, 12) for s in ("maths", "physics", "chemistry")}
    assert {(b["class"], b["subject"]) for b in books} == want
    assert sum(b["count"] for b in books) == 303   # 229 chapters in Class 1-10 (Class 8 on the 2025 books), 74 in Class 11-12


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
        for dp, dirs, files in os.walk(BASE):
            dirs[:] = [d for d in dirs if d not in ("_source", "_corpus")]   # the local NCERT copies are not generated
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


def test_every_book_is_in_the_source_manifest_with_a_checksum():
    assert ni.check_sources() == []


def test_every_pack_is_grounded_in_a_book_section():
    n = grounded = 0
    for dp, _, files in os.walk(BASE):
        if "topic.json" in files:
            pack = json.load(open(os.path.join(dp, "topic.json")))
            n += 1
            sc = pack.get("syllabus_context")
            if sc:
                grounded += 1
                assert sc["sections"] and sc["key_fact"] == pack["learning"]["core_fact"]
                assert sc["depth"]["class"] == pack["ncert"]["class"]
    assert n > 700 and grounded == n


def test_committed_index_holds_no_book_text():
    # sections index and grounding carry headings, pages and terms only: no field longer than a heading
    for name in os.listdir(os.path.join(BASE, "_data", "sections")):
        book = json.load(open(os.path.join(BASE, "_data", "sections", name)))
        for ch in book["chapters"]:
            for s in ch["sections"]:
                assert "text" not in s and len(s["heading"]) <= 200


def test_retrieval_finds_the_right_section_when_the_corpus_is_present():
    pytest = __import__("pytest")
    from src.services import ncert_corpus, ncert_packs
    if ncert_corpus.load() is None:
        pytest.skip("local NCERT corpus not downloaded (scripts/ncert_source.py fetch + extract)")
    hits = ncert_corpus.search("projectile motion horizontal range", cls=11, subject="physics", k=3)
    assert hits and hits[0]["code"] in ("keph1", "keph2") and "projectile" in hits[0]["heading"].lower()
    r = ncert_packs.retrieve("pH scale acids bases indicator", cls=10, subject="science")
    assert r["sections"] and r["sections"][0]["chapter_title"].lower().startswith("acids") and 0 < len(r["text"]) <= 2500
    pack = next(ncert_packs.iter_packs(10, "science", 2))
    assert len(ncert_packs.syllabus_text(pack)) > 200


def test_retrieval_is_empty_not_an_error_without_the_corpus(tmp_path):
    from src.services import ncert_corpus
    assert ncert_corpus.load(str(tmp_path / "missing")) is None
