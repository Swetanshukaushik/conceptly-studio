import json
import os
import subprocess

import pytest

from src.agents.scene3d_director import Scene3DDirector
from src.engines.render.tier_free.studio3d_engine import Studio3DEngine, STUDIO_DIR
from src.models.schemas import ActScript, ReelScript
from src.models.scene3d import ReelVisualPlan
from src.services import tiers
from src.services.config_loader import CONFIG_DIR, load_json

FIXTURE = os.path.join(STUDIO_DIR, "fixtures", "projectile.json")

pytestmark = pytest.mark.skipif(
    not os.path.isdir(os.path.join(STUDIO_DIR, "node_modules")), reason="studio3d dependencies not installed"
)


def _script():
    acts = [
        ActScript(act_number=1, title="Hook", start_sec=0, end_sec=6, visual_direction="",
                  spoken_text="Why does a thrown ball curve through the air instead of flying straight?"),
        ActScript(act_number=2, title="Intuition", start_sec=6, end_sec=12, visual_direction="",
                  spoken_text="Gravity keeps pulling it down while its sideways speed stays exactly the same."),
    ]
    return ReelScript(title="t", topic_title="Projectile motion", hook="h", key_takeaway="k", summary_notes=[],
                      total_word_count=26, acts=acts)


def test_tier_aliases_resolve_to_the_four_tiers():
    assert tiers.resolve_tier("DEFAULT") == "free"
    assert tiers.resolve_tier("TIER_5_KURZGESAGT") == "ultra"
    assert tiers.resolve_tier("premium") == "premium"
    assert tiers.require_available("ULTRA")["key"] == "ultra"   # Ultra is available (clips on nearly every beat)
    assert tiers.get_tier("ULTRA")["scene_mode"] == "generated_clips"


def test_split_beats_keeps_narration_verbatim():
    beats = Scene3DDirector.split_beats(_script())
    assert [b["beat"] for b in beats] == [1, 2]
    joined = " ".join(b["text"] for b in beats)
    assert joined == " ".join(a.spoken_text for a in _script().acts)


def test_lint_reports_bad_expressions_and_latex():
    spec = json.load(open(FIXTURE))
    spec["scenes"][0]["objects"][3]["position"][0] = "nope(t)*speed"
    spec["scenes"][1]["overlays"][0]["latex"] = "\\frac{a"
    problems = Studio3DEngine.lint(spec)
    assert any("Unknown function" in p for p in problems)
    assert any("LaTeX" in p for p in problems)


def _hard(problems):
    """Layout findings (cropping, card overlap, bright title) are advisory; everything else must be clean."""
    return [p for p in problems if not Scene3DDirector._is_soft(p)]


def test_fixture_lints_clean():
    assert _hard(Studio3DEngine.lint(json.load(open(FIXTURE)))) == []


def test_director_pipeline_with_canned_plan(monkeypatch, tmp_path):
    canned = json.load(open(os.path.join(CONFIG_DIR, "prompts", "scene3d_example.json")))
    monkeypatch.setattr(
        "src.agents.scene3d_director.LLMFactory.generate_json",
        lambda **kw: ReelVisualPlan.model_validate(canned),
    )
    sb = Scene3DDirector.direct_storyboard(_script(), "Physics", 9, "SCHOOL", assets_dir=str(tmp_path / "assets"))
    assert len(sb.scenes) == 2 and all(s.scene3d for s in sb.scenes)

    spec = Studio3DEngine.build_spec(sb, look=sb.style_bible)
    files = Studio3DEngine.render_stills(spec, [s.start_sec + 1.5 for s in sb.scenes], str(tmp_path / "frames"))
    assert len(files) == 2 and all(os.path.getsize(f) > 20_000 for f in files)

    out = str(tmp_path / "reel.mp4")
    spec["duration"] = 2.0
    spec["scenes"] = spec["scenes"][:1]
    spec["scenes"][0]["end"] = 2.0
    Studio3DEngine.render_reel(spec, out)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", out],
        capture_output=True, text=True,
    ).stdout.strip()
    scale = load_json("render.json")["output"]["scale"]
    assert probe.strip(",") == f"{round(1080 * scale)},{round(1920 * scale)}"


def test_director_rejects_plan_that_skips_beats(monkeypatch, tmp_path):
    canned = json.load(open(os.path.join(CONFIG_DIR, "prompts", "scene3d_example.json")))
    canned["scenes"] = canned["scenes"][:1]
    monkeypatch.setattr(
        "src.agents.scene3d_director.LLMFactory.generate_json",
        lambda **kw: ReelVisualPlan.model_validate(canned),
    )
    from src.agents.scene3d_director import Scene3DPlanError
    with pytest.raises(Scene3DPlanError):
        Scene3DDirector.direct_storyboard(_script(), "Physics", 9, "SCHOOL", assets_dir=str(tmp_path))


def test_prop_fixture_lints_clean():
    """Every prefab (people, crowd, hall, flag...) expands, evaluates and renders a non-black, non-blown-out frame."""
    path = os.path.join(STUDIO_DIR, "fixtures", "props.json")
    assert _hard(Studio3DEngine.lint(json.load(open(path)))) == []


def test_pulley_fixture_lints_clean_and_layout_window_is_used():
    """Pulley prefabs, rope primitive, header block and the explainer window layout render without problems."""
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "pulley.json")))
    assert spec["layout"] == "explainer_window_v1" and spec["header"]   # an older storyboard renders in the window it was designed for
    assert Studio3DEngine.lint(spec) == []


def test_layout_prompt_reports_window_geometry():
    text = Scene3DDirector._layouts_text()
    assert "explainer_window" in text and "1080x1180" in text and "full" in text


def _pulley_spec(distance, card_anchor):
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "pulley.json")))
    sc = spec["scenes"][0]
    sc["camera"] = {"position": [0.2, 2.1, distance], "target": [0.2, 2.1, 0], "fov": 40}
    sc["overlays"] = [{"kind": "formula", "latex": "F = \\frac{W}{2}", "anchor": card_anchor, "at": 0.0}]
    spec["scenes"] = [sc]
    spec["duration"] = sc["end"]
    return spec


def test_layout_qa_flags_cropped_subject():
    problems = Studio3DEngine.lint(_pulley_spec(distance=3.5, card_anchor="top"))
    assert any("cropped by the edge" in p for p in problems)


def test_layout_qa_flags_card_covering_subject():
    problems = Studio3DEngine.lint(_pulley_spec(distance=7.6, card_anchor="center"))
    assert any("card" in p and "covers" in p for p in problems)


def test_layout_qa_passes_when_framed_and_card_is_clear():
    assert Studio3DEngine.lint(_pulley_spec(distance=7.6, card_anchor="top")) == []


def _canned_storyboard(monkeypatch, tmp_path):
    canned = json.load(open(os.path.join(CONFIG_DIR, "prompts", "scene3d_example.json")))
    monkeypatch.setattr("src.agents.scene3d_director.LLMFactory.generate_json",
                        lambda **kw: ReelVisualPlan.model_validate(canned))
    return Scene3DDirector.direct_storyboard(_script(), "Physics", 9, "SCHOOL", assets_dir=str(tmp_path / "assets")), canned


def test_vision_review_uses_one_call_per_stage_and_retries_weak_beats_once(monkeypatch, tmp_path):
    sb, canned = _canned_storyboard(monkeypatch, tmp_path)
    judged = []

    def judge(items, note):
        judged.append([i["beat"] for i in items])
        first = len(judged) == 1
        return {i["beat"]: ({"score": 3, "issues": ["abstract shapes"]} if (first and i["beat"] == 1) else {"score": 9, "issues": []}) for i in items}

    redesigns = []
    replacement = dict(canned["scenes"][1]); replacement["beat"] = 1

    def fake_redesign(cls, topic, jobs, *a, **k):
        redesigns.append([j["beat"]["beat"] for j in jobs])
        return {j["beat"]["beat"]: replacement for j in jobs}

    monkeypatch.setattr(Scene3DDirector, "_redesign_beats", classmethod(fake_redesign))
    notes = Scene3DDirector.vision_review(sb, str(tmp_path / "assets"), str(tmp_path / "frames"), judge=judge)
    assert notes == []
    assert judged == [[1, 2], [1]]      # all frames judged in one call, then only the retried beat in one more
    assert redesigns == [[1]]           # one batched re-design call
    assert sb.scenes[0].scene3d["intent"] == replacement["intent"]
    assert all(os.path.getsize(s.image_path) > 20_000 for s in sb.scenes)


def test_vision_review_gives_up_after_one_retry(monkeypatch, tmp_path):
    sb, canned = _canned_storyboard(monkeypatch, tmp_path)
    replacement = dict(canned["scenes"][1]); replacement["beat"] = 1
    monkeypatch.setattr(Scene3DDirector, "_redesign_beats",
                        classmethod(lambda cls, topic, jobs, *a, **k: {j["beat"]["beat"]: replacement for j in jobs}))
    judge = lambda items, note: {i["beat"]: {"score": 2, "issues": ["wrong subject"]} for i in items}
    notes = Scene3DDirector.vision_review(sb, str(tmp_path / "assets"), str(tmp_path / "frames"), judge=judge)
    assert any("still 2/10 after one retry" in n for n in notes)


def test_vision_review_survives_judge_outage(monkeypatch, tmp_path):
    sb, _ = _canned_storyboard(monkeypatch, tmp_path)

    def judge(items, note):
        raise RuntimeError("429 quota")
    notes = Scene3DDirector.vision_review(sb, str(tmp_path / "assets"), str(tmp_path / "frames"), judge=judge)
    assert notes and "unavailable" in notes[0]
    assert all(os.path.exists(s.image_path) for s in sb.scenes)


def test_one_call_writer_returns_all_three_parts(monkeypatch):
    from src.agents.writer_agent import WriterAgent, WriterOutput
    from src.models.schemas import QuizPayload, QuizQuestion, QuizOption, DomainPedagogyDossier, ReelGenerationTier
    script = _script()
    script.acts += [
        ActScript(act_number=3, title="Core", start_sec=12, end_sec=18, visual_direction="", spoken_text="The effort is half the load."),
        ActScript(act_number=4, title="CTA", start_sec=18, end_sec=24, visual_direction="", spoken_text="Tap the quiz below!"),
    ]
    dossier = DomainPedagogyDossier(
        canonical_topic="t", domain_field="Physics", exam_track="SCHOOL", target_class_level="9", core_misconception="m", root_flaw="r",
        counter_intuitive_hook="h", curiosity_gap="c", must_include_concept="x", concrete_visual_metaphor="v", visual_transformation_beat="b", atomic_takeaway="a")
    quiz = QuizPayload(topicTitle="t", questions=[QuizQuestion(id="q1", text="?", options=[QuizOption(id=i, text=i) for i in "abcd"], correctOptionId="a", explanation="e")])
    seen = {}

    def fake(**kw):
        seen.update(kw)
        return WriterOutput(dossier=dossier, script=script, quiz=quiz)
    monkeypatch.setattr("src.agents.writer_agent.LLMFactory.generate_json", fake)
    from src.services.config_loader import load_json
    monkeypatch.setitem(load_json("pipeline.json")["narration_rewrite"], "enabled", False)   # this test is about the one-call contract, not the optional rewrite
    d, s, q = WriterAgent.write("Pulleys", "SCHOOL", 9, "Physics", ReelGenerationTier.FREE, topic_id="tid")
    assert seen["response_model"] is WriterOutput and seen["profile"] == "writer"
    assert "PART A" in seen["system_prompt"] and "PART B" in seen["system_prompt"] and "PART C" in seen["system_prompt"]
    assert s.total_word_count == sum(len(a.spoken_text.split()) for a in s.acts) and q.topicId == "tid"


def test_pending_quiz_is_tied_to_the_exact_script():
    from src.pipeline.orchestrator import PipelineOrchestrator
    s = _script()
    f1 = PipelineOrchestrator._script_fingerprint(s)
    s.acts[0].spoken_text += " Edited."
    assert PipelineOrchestrator._script_fingerprint(s) != f1


def test_equilibrium_fixture_lints_clean_and_curves_keep_growing_across_frames(tmp_path):
    """Chemistry prefabs expand and render; a self-drawing curve must lengthen from frame to frame (a stale GPU buffer once froze it)."""
    from PIL import Image
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "equilibrium.json")))
    assert _hard(Studio3DEngine.lint(spec)) == []
    files = Studio3DEngine.render_stills(spec, [1.5, 7.5], str(tmp_path))
    k = load_json("render.json")["output"]["scale"]
    box = tuple(round(v * k) for v in (560, 900, 1060, 1300))   # right-hand graph area inside the 3D window (design px, scaled to the output)
    def ink(path):
        im = Image.open(path).convert("RGB").crop(box)
        return sum(1 for px in im.getdata() if px[0] > 200 and 120 < px[1] < 190 and px[2] < 120)  # orange curve pixels
    assert ink(files[1]) > ink(files[0]) * 2


def test_physics_simulator_matches_textbook_formulas():
    """node --test runs 11 checks: projectile, incline, rolling, pendulum, spring, collisions, Atwood, orbit, magnetic circle."""
    node = Studio3DEngine._node()
    res = subprocess.run([node, "--test", os.path.join(STUDIO_DIR, "tests")], capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stdout[-2000:] + res.stderr[-500:]


def test_physics_projectile_fixture_uses_the_simulator_and_graph():
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "physics_projectile.json")))
    assert "sim" in spec["scenes"][0] and any(o.get("prefab") == "graph" for o in spec["scenes"][0]["objects"])
    assert _hard(Studio3DEngine.lint(spec)) == []


def test_physics_reel_without_simulator_gets_one_repair(monkeypatch, tmp_path):
    canned = json.load(open(os.path.join(CONFIG_DIR, "prompts", "scene3d_example_narrative.json")))   # no sim, no physics prefab
    with_sim = json.loads(json.dumps(canned))
    with_sim["scenes"][0]["sim"] = {"surfaces": [{"p1": [-1, 0], "p2": [6, 0], "mu": 0.5}], "bodies": [{"id": "ball", "kind": "ball", "pos": [0, 1], "vel": [3, 4]}]}
    with_sim["scenes"][0]["camera"]["fit"] = False   # keep the example camera; this test is about the repair flow
    calls = []

    def fake(**kw):
        calls.append(kw["user_prompt"])
        return ReelVisualPlan.model_validate(canned if len(calls) == 1 else with_sim)
    monkeypatch.setattr("src.agents.scene3d_director.LLMFactory.generate_json", fake)
    sb = Scene3DDirector.direct_storyboard(_script(), "Physics", 11, "SCHOOL", assets_dir=str(tmp_path))
    assert "no scene uses the motion simulator" not in calls[0]
    assert sum("no scene uses the motion simulator" in c for c in calls) == 1   # exactly one whole-plan repair
    assert "sim" in sb.scenes[0].scene3d
    calls.clear()
    Scene3DDirector.direct_storyboard(_script(), "Chemistry", 11, "SCHOOL", assets_dir=str(tmp_path))
    assert not any("no scene uses the motion simulator" in c for c in calls)   # the simulator is only demanded for physics


def test_sim_scene_is_framed_automatically():
    """A scene with a sim block and no camera hints still shows the whole motion (no cropping, floor of the look hidden)."""
    spec = {"version": 1, "look": "obsidian_lab", "layout": "explainer_window_v1", "header": ["Projectile", "Motion"], "duration": 5, "scenes": [{
        "id": "a", "start": 0, "end": 5, "camera": {"position": [0, 0, 5], "target": [0, 0, 0]},
        "sim": {"surfaces": [{"p1": [-1, 0], "p2": [9, 0], "mu": 0.8, "e": 0.2}],
                "bodies": [{"id": "ball", "kind": "ball", "r": 0.25, "pos": [0, 0.3], "vel": [4, 6], "restitution": 0.4}]},
        "objects": []}]}
    problems = Studio3DEngine.lint(spec)
    assert not any("cropped" in p for p in problems), problems


def test_llm_payload_coercion_repairs_list_and_string_slips():
    from src.services.llm_factory import LLMFactory
    from src.models.schemas import DomainPedagogyDossier
    raw = {"canonical_topic": "t", "domain_field": "Physics", "exam_track": "S", "target_class_level": "11", "core_misconception": "m",
           "root_flaw": "r", "counter_intuitive_hook": "h", "curiosity_gap": "c", "must_include_concept": "x",
           "strictly_excluded_topics": "Air resistance; relativity.", "marking_scheme_keywords": "range, time of flight, apex",
           "concrete_visual_metaphor": ["a", "b"], "visual_transformation_beat": "b", "atomic_takeaway": "a"}
    m = DomainPedagogyDossier.model_validate(LLMFactory._coerce_payload(raw, DomainPedagogyDossier))
    assert m.strictly_excluded_topics == ["Air resistance", "relativity."]
    assert m.marking_scheme_keywords == ["range", "time of flight", "apex"] and m.concrete_visual_metaphor == "a; b"


def test_sim_without_surfaces_gets_a_ground_and_stays_in_view():
    spec = {"version": 1, "look": "obsidian_lab", "layout": "explainer_window_v1", "header": ["A", "B"], "duration": 4, "scenes": [{
        "id": "a", "start": 0, "end": 4, "camera": {"position": [0, 0, 5], "target": [0, 0, 0]},
        "sim": {"bodies": [{"id": "ball", "kind": "ball", "r": 0.25, "pos": [0, 3], "vel": [2, 0]}]}, "objects": []}]}
    problems = Studio3DEngine.lint(spec)
    assert not any("black" in p or "travel far" in p for p in problems), problems


def test_a_floor_that_is_too_short_is_extended_automatically():
    spec = {"version": 1, "look": "obsidian_lab", "layout": "explainer_window_v1", "header": ["A", "B"], "duration": 6, "scenes": [{
        "id": "a", "start": 0, "end": 6, "camera": {"position": [0, 0, 5], "target": [0, 0, 0]},
        "sim": {"surfaces": [{"p1": [0, 0], "p2": [3, 0], "mu": 0.2, "e": 0.3}],
                "bodies": [{"id": "ball", "kind": "ball", "r": 0.2, "pos": [1, 2], "vel": [4, 0]}]}, "objects": []}]}
    problems = Studio3DEngine.lint(spec)
    assert not any("black" in p or "travel far" in p for p in problems), problems


def test_springs_and_rods_are_drawn_automatically_and_the_fixture_is_clean(tmp_path):
    from PIL import Image
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "physics_spring.json")))
    assert _hard(Studio3DEngine.lint(spec)) == []
    f = Studio3DEngine.render_stills(spec, [1.0], str(tmp_path))[0]
    im = Image.open(f).convert("RGB").crop((0, 540, 540, 1390))   # left part of the window: wall and the coil
    light = sum(1 for px in im.getdata() if px[0] > 150 and px[1] > 150 and px[2] > 150)
    assert light > 800   # the coil adds many pale pixels to the area between the wall and the block


def test_scene_change_sound_effects_are_off_by_default(monkeypatch, tmp_path):
    import wave
    from src.engines.render.audio_mixer import AudioMixer
    from src.engines.render import sound_fx_engine
    from src.services.config_loader import load_json
    assert load_json("audio.json")["scene_change_sfx"] is False
    speech = str(tmp_path / "speech.wav")
    with wave.open(speech, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(22050); w.writeframes(b"\x00\x00" * 2 * 22050)
    called = []
    monkeypatch.setattr(sound_fx_engine.SoundFXEngine, "overlay_storyboard_sfx", classmethod(lambda cls, **kw: called.append(1) or kw["base_samples"]))
    AudioMixer.mix_speech_and_bgm(speech, str(tmp_path / "mixed.wav"), storyboard=object())
    assert called == []


def test_explainer_kit_demo_lints_clean_and_pop_word_must_be_spoken():
    path = os.path.join(STUDIO_DIR, "fixtures", "kit_demo.json")
    spec = json.load(open(path))
    assert _hard(Studio3DEngine.lint(spec)) == []
    spec["scenes"][0]["overlays"].append({"kind": "pop", "word": "elephant"})
    problems = Studio3DEngine.lint(spec)
    assert any("elephant" in p for p in problems)
    from src.agents.scene3d_director import Scene3DDirector
    assert all(Scene3DDirector._is_soft(p) for p in problems if "elephant" in p)   # a decorative word never fails the reel


def test_kit_kinds_are_in_the_vocabulary_the_director_sees():
    from src.agents.scene3d_director import Scene3DDirector
    prompt = Scene3DDirector._system_prompt("biology")
    for word in ('"flow"', '"pop"', '"sticker"', "camera.tour", "style 'pin'"):
        assert word in prompt or word.strip('"') in prompt, word


def test_maths_parabola_fixture_lints_clean_and_uses_the_maths_kit():
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "maths_parabola.json")))
    assert spec["look"] == "maths_navy" and spec["layout"] == "maths_v1" and len(spec["header"]) == 3
    assert Studio3DEngine.lint(spec) == []
    prefabs = {o.get("prefab") for sc in spec["scenes"] for o in sc["objects"]}
    assert {"cartesian", "value_table", "mascot_m"} <= prefabs


def test_maths_table_values_match_the_function():
    # the fixture's table is y = x^2 at x = -2, 0, 2
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "maths_parabola.json")))
    table = next(o for sc in spec["scenes"] for o in sc["objects"] if o.get("prefab") == "value_table")["params"]
    for k in (1, 2, 3):
        assert float(table[f"y{k}"]) == float(table[f"x{k}"]) ** 2


def test_maths_pack_prompt_carries_kit_manual_and_example():
    from src.agents.scene3d_director import Scene3DDirector
    prompt = Scene3DDirector._system_prompt("maths")
    for needle in ("cartesian", "value_table", "mascot_m", "maths_navy", "exactly 3 lines", "follow its style closely"):
        assert needle in prompt, needle
    assert "follow its style closely" not in Scene3DDirector._system_prompt("physics")


def test_parabola_focus_fixture_lints_clean_and_header_fits():
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "maths_focus.json")))
    assert Studio3DEngine.lint(spec) == []
    assert [sc["objects"][0]["params"].get("orient", 0) for sc in spec["scenes"]] == [0, 1]   # upward and sideways


def test_parabola_focus_prefab_computes_everything_from_p():
    # the curve is X^2/(4p) in the along-axis coordinate and every drawn point derives from p, so PF == PM by construction
    prefab = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "props", "parabola_focus.json")))
    text = json.dumps(prefab["objects"])
    assert text.count("-(${p})") >= 5 and text.count("${p}") >= 15
    assert prefab["params"]["w"] / (prefab["params"]["xmax"] - prefab["params"]["xmin"]) == prefab["params"]["h"] / (prefab["params"]["ymax"] - prefab["params"]["ymin"])   # equal axis scales


def test_parabola_focus_supports_both_orientations_with_the_focus_derived_from_p():
    prefab = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "props", "parabola_focus.json")))
    assert prefab["params"]["orient"] == 0 and "orient" in prefab["params_doc"]
    cart = next(o for o in prefab["objects"] if o.get("prefab") == "cartesian")["params"]
    assert "X^2/(4*${p})" in cart["x1"] and "X^2/(4*${p})" in cart["y1"]   # one formula, axes swapped by orient


def test_narrator_follows_the_routed_pack_persona():
    from src.services.concept_router import route
    physics = Studio3DEngine.narrator_spec(route("Physics", "x", use_llm=False))
    chem = Studio3DEngine.narrator_spec(route("Chemistry", "x", use_llm=False))
    albie = os.path.exists(os.path.join(STUDIO_DIR, "library", "avatars", "professor_albie.glb"))   # built by scripts/build_professor.py
    if albie:   # one presenter everywhere: Professor Albie
        assert physics["name"] == chem["name"] == "presenter_albie" and physics["file"].endswith(".glb")
    else:   # not built on this machine: each pack falls back to its earlier character
        assert physics["name"] == "einstein_like" and chem["name"] == "rutherford_like" and chem["kind"] == "rig"
    ready = Studio3DEngine.narrator_spec({"persona": {"archetype": "einstein_photo", "status": "ready", "fallback": "einstein_like"}})   # the code and the character files are kept and still work
    assert ready["name"] == "einstein_photo" and ready["kind"] == "photo" and ready["photo"]["voice"]["id"]
    maths = Studio3DEngine.narrator_spec(route("Mathematics", "x", use_llm=False))
    assert (maths or {}).get("name") == ("presenter_albie" if albie else None)
    assert Studio3DEngine.narrator_spec(None) is None
    assert {"distance", "pose_by_overlay", "default_pose", "voice", "photo"} <= set(ready)


def test_character_configs_only_set_parameters_the_narrator_prefab_has():
    prefab = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "props", "narrator.json")))
    cfg_dir = os.path.join(os.path.dirname(STUDIO_DIR), "config", "characters")
    assert os.listdir(cfg_dir)
    for f in os.listdir(cfg_dir):
        if not f.endswith(".json"):
            continue
        char = json.load(open(os.path.join(cfg_dir, f)))
        if char.get("kind") == "photo":
            assert {"image", "crop", "landmarks", "motion", "frame", "voice"} <= set(char), f
            continue
        if char.get("kind") == "vrm":   # a VRM character: its asset must be in the avatar library
            lib = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "assets", "library.json")))
            assert char["asset"] in {a["id"] for a in lib.get("avatars", [])}, f
            continue
        assert set(char["params"]) <= set(prefab["params"]), f
    poses = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "poses.json")))
    nar = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "narrator.json")))
    for pose in [nar["default_pose"], nar["last_scene_pose"], *nar["pose_by_overlay"].values()]:
        assert pose in poses, pose


def test_narrator_demo_lints_clean_and_layouts_without_a_slot_get_no_narrator():
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "narrator_demo.json")))
    assert Studio3DEngine.lint(spec) == []
    spec["layout"] = "maths_v1"   # no narrator slot in this layout: the character is simply not drawn
    assert Studio3DEngine.lint(spec) == []


def test_build_spec_embeds_the_narrator_and_the_director_is_told_to_keep_the_corner_free():
    from types import SimpleNamespace
    from src.agents.scene3d_director import Scene3DDirector
    from src.services.concept_router import route
    scene = SimpleNamespace(scene_number=1, scene3d={"beat": 1, "camera": {"position": [0, 1, 6], "target": [0, 1, 0]}, "objects": []}, start_sec=0, end_sec=3)
    sb = SimpleNamespace(scenes=[scene], layout="explainer_window", header=["A", "B"], route={"persona": {"archetype": "einstein_photo", "status": "ready", "fallback": "einstein_like"}})
    assert Studio3DEngine.build_spec(sb, look="obsidian_lab")["narrator"]["name"] == "einstein_photo"   # the code works when the persona is switched back on
    sb.route = route("Physics", "x", use_llm=False)
    assert "narrator" in Studio3DEngine.build_spec(sb, look="obsidian_lab")   # every pack has the presenter (or its fallback)
    sb.route = {"persona": {"archetype": "einstein_photo", "status": "paused"}}
    assert "narrator" not in Studio3DEngine.build_spec(sb, look="maths_navy")   # a paused persona shows nobody
    for pack in ("chemistry", "physics", "maths"):
        assert "narrator character stands" in Scene3DDirector._system_prompt(pack)   # a ready persona keeps the corner free


def test_photo_narrator_has_its_source_and_licence_recorded_and_falls_back_to_the_rig_without_it(monkeypatch):
    base = os.path.join(os.path.dirname(STUDIO_DIR), "config", "characters")
    photo = json.load(open(os.path.join(base, "einstein_photo.json")))
    src = json.load(open(os.path.join(base, "photos", "einstein_turner_1947.source.json")))
    assert src["source"].startswith("https://commons.wikimedia.org/") and "EU/UK" in src["licence_note"]
    import hashlib
    assert hashlib.sha1(open(os.path.join(base, "photos", src["file"]), "rb").read()).hexdigest() == src["sha1_expected"]
    assert os.path.exists(os.path.join(os.path.dirname(STUDIO_DIR), photo["image"].lstrip("/")))
    from src.services.concept_router import route
    monkeypatch.setattr("os.path.exists", lambda p: False if str(p).endswith("_puppet.jpg") else os.path.isfile(p) or os.path.isdir(p))
    einstein = {"persona": {"archetype": "einstein_photo", "status": "ready", "fallback": "einstein_like"}}
    assert Studio3DEngine.narrator_spec(einstein)["kind"] == "rig"   # photo missing: cartoon rig fallback


def test_photo_narrator_demo_lints_clean():
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "narrator_demo_photo.json")))
    assert spec["narrator"]["kind"] == "photo" and Studio3DEngine.lint(spec) == []


def test_an_invented_material_preset_is_replaced_by_the_closest_real_one_and_never_fails_the_reel():
    from src.agents.scene3d_director import Scene3DDirector
    spec = json.load(open(FIXTURE))
    spec["scenes"][0]["objects"].append({"type": "sphere", "radius": 0.3, "position": [0, 1, 0], "material": "dark_steel"})
    spec["scenes"][0]["objects"].append({"type": "sphere", "radius": 0.3, "position": [1, 1, 0], "material": "zzz_unknown"})
    problems = [p for p in Studio3DEngine.lint(spec) if "material" in p]
    assert any('"dark_steel", using "metal"' in p for p in problems)
    assert any('"zzz_unknown"' in p for p in problems)
    assert all(Scene3DDirector._is_soft(p) for p in problems)


def test_subject_must_fill_the_picture_and_stay_clear_of_the_narrator_corner():
    from src.agents.scene3d_director import Scene3DDirector
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "narrator_demo_photo.json")))
    spec["scenes"][0]["objects"].append({"id": "ball", "type": "sphere", "radius": 0.5, "position": [1.6, 0.5, 0]})   # lands behind the portrait
    problems = Studio3DEngine.lint(spec)
    assert any("behind the narrator's portrait" in p for p in problems)
    tiny = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "narrator_demo_photo.json")))
    tiny["scenes"][0]["camera"] = {"position": [0, 1.4, 30], "target": [0, 1.0, 0], "fov": 40}
    small = Studio3DEngine.lint(tiny)
    assert any("the subject fills only" in p for p in small)
    assert all(Scene3DDirector._is_soft(p) for p in problems + small if "narrator" in p or "fills only" in p)


def _lab_spec(params):
    return {"version": 1, "look": "daylight_studio", "layout": "explainer_window_v1", "header": ["Chem", "Lab"], "duration": 8, "fps": 30, "captions": [],
            "scenes": [{"id": "a", "start": 0, "end": 8, "floor": False, "camera": {"position": [0.3, 1.8, 7.6], "target": [0.3, 2.0, 0]},
                        "objects": [{"type": "prop", "prefab": "particle_lab", "params": params, "position": [-0.4, 0, 0]}], "overlays": []}]}


def test_every_chemistry_recipe_renders_without_unknown_variables_or_functions():
    recipes = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "chem_recipes.json")))
    assert {"le_chatelier_pressure", "le_chatelier_concentration", "le_chatelier_temperature_exothermic", "equal_moles_no_shift", "boyle_law"} <= set(recipes)
    for name, r in recipes.items():
        problems = [p for p in Studio3DEngine.lint(_lab_spec(r["params"])) if "Unknown" in p or "black" in p or "NaN" in p]
        assert problems == [], (name, problems)


def test_particle_lab_documents_its_parameters_and_uses_the_solver_for_every_species():
    lab = json.load(open(os.path.join(os.path.dirname(STUDIO_DIR), "config", "props", "particle_lab.json")))
    assert set(lab["params"]) - {"K"} <= set(lab["params_doc"])
    species = [o for o in lab["objects"] if o["type"] == "particles"]
    assert len(species) == 4 and all("eqext(" in o["vars"]["xi"] and "xi" in o["radius"] for o in species)   # counts come from the solver
    assert lab["params"]["K"].startswith("Keq(")


def test_chemistry_claims_catch_unbalanced_equations_and_wrong_molar_masses():
    from src.services import math_verifier as mv
    C = lambda **k: mv.MathClaim(quote="q", **k)
    for ok in ("N2 + 3H2 <=> 2NH3", "2H2 + O2 -> 2H2O", "Ca(OH)2 + 2HCl -> CaCl2 + 2H2O", "CuSO4.5H2O -> CuSO4 + 5H2O", "C3H8 + 5O2 → 3CO2 + 4H2O", "H2(g) + I2(g) ⇌ 2HI(g)"):
        assert mv.check_claim(C(kind="balanced", expr=ok)) is None, ok
    bad = mv.check_claim(C(kind="balanced", expr="N2 + H2 -> NH3"))
    assert "not balanced" in bad and "N: 2 on the left, 1 on the right" in bad
    assert mv.check_claim(C(kind="balanced", expr="2 + 3")) is not None
    assert mv.check_claim(C(kind="molar_mass", expr="H2O", equals=18)) is None
    assert mv.check_claim(C(kind="molar_mass", expr="Ca(OH)2", equals=74.1)) is None
    assert "18.02" in mv.check_claim(C(kind="molar_mass", expr="H2O", equals=19))
    assert mv.check_claim(C(kind="molar_mass", expr="Xx2", equals=5)) is not None


def test_chemistry_prompt_requires_the_lab_and_balanced_ce_equations():
    from src.agents.scene3d_director import Scene3DDirector
    p = Scene3DDirector._system_prompt("chemistry")
    for needle in ("particle_lab", "eqext", "\\ce{N2(g)", "le_chatelier_temperature_exothermic", "molecule_h2o", "balanced"):
        assert needle in p, needle
    assert "{{" not in p and "le_chatelier_pressure" not in Scene3DDirector._system_prompt("maths")   # the recipes are only in the chemistry pack text


def test_lab_is_one_experiment_across_scenes_and_pop_words_are_checked_against_estimated_timings():
    lab = lambda **p: {"type": "prop", "id": "lab", "prefab": "particle_lab", "params": p}
    designs = {1: {"objects": [lab(a=2, b=1, c=2, d=0, nA=16, nB=8, nC=12, cA="#111111", lA="NO", vol=1)]},
               2: {"objects": [lab(a=1, b=3, c=2, d=0, nA=5, vol="mix(1,0.4,t)", dA=3)]}}
    Scene3DDirector._unify_labs(designs)
    second = designs[2]["objects"][0]["params"]
    assert (second["a"], second["b"], second["nA"], second["cA"], second["lA"]) == (2, 1, 16, "#111111", "NO")
    assert second["vol"] == "mix(1,0.4,t)" and second["dA"] == 3
    caps = Studio3DEngine.estimate_captions([("Squeeze the gas now", 2.0, 6.0)])
    assert [c["w"] for c in caps] == ["Squeeze", "the", "gas", "now"] and caps[0]["t0"] == 2.0 and caps[-1]["t1"] == 6.0
    spec = _lab_spec({})
    spec["captions"] = caps; spec["scenes"][0].update({"start": 2.0, "end": 6.0})
    spec["scenes"][0]["overlays"] = [{"kind": "pop", "word": "squeeze"}, {"kind": "pop", "word": "volcano"}]
    problems = [p for p in Studio3DEngine.lint(spec) if "pop word" in p]
    assert len(problems) == 1 and "volcano" in problems[0]


def test_triatomic_molecule_prefab_and_lab_legend_render_with_true_geometry():
    spec = _lab_spec({"lA": "NO", "lB": "O₂", "lC": "NO₂", "a": 2, "b": 1, "c": 2, "d": 0})
    spec["scenes"][0]["objects"].append({"type": "prop", "prefab": "molecule_triatomic", "position": [1.5, 1.0, 0], "params": {"angle": 134}})
    assert [p for p in Studio3DEngine.lint(spec) if "Unknown" in p or "NaN" in p] == []
    assert "molecule_triatomic" in json.dumps(load_json("props", "molecule_triatomic.json")["about"] and Scene3DDirector._prop_library())
    assert load_json("layouts", "explainer_window.json")["header"]["fit"] is True


def _gate_script(**over):
    scenes = [{"scene_number": i + 1, "start_sec": i * 6.0, "end_sec": (i + 1) * 6.0, "spoken_line": line,
               "scene3d": {"overlays": [{"kind": k}] if k else []}}
              for i, (line, k) in enumerate([("Why does a wall push back?", "title"), ("It is a pair of forces of ten newtons.", "stat"), ("Each acts on a different body.", "callout"),
                                              ("So they never cancel.", "sticker"), ("Remember the pair.", "tag"), ("Test yourself.", "formula")])]
    script = {"storyboard": {"scenes": scenes, "header": ["Newton's Third", "Action & Reaction"], "qa": []}, "math_verification": {"status": "verified", "claims": 1, "notes": []}, "math_claims": []}
    script.update(over)
    return script


def test_quality_gate_passes_a_good_reel_and_flags_figures_quiz_and_pacing():
    from src.services import quality_gate
    good = quality_gate.evaluate(_gate_script())
    assert good["passed"], [c for c in good["checks"] if not c["ok"]]
    bad = _gate_script()
    bad["storyboard"]["scenes"][1]["scene3d"]["overlays"] = [{"kind": "stat", "value": "72", "label": "newtons"}]   # nobody says 72
    bad["storyboard"]["scenes"][0]["spoken_line"] = "A statement."
    flagged = quality_gate.evaluate(bad, quiz_issues=["q1: key disagrees"])
    failed = {c["id"] for c in flagged["checks"] if not c["ok"]}
    assert {"figures", "hook", "quiz"} <= failed and not flagged["passed"]
    assert quality_gate.figure_problems(_gate_script()) == []


def test_quiz_check_flags_disagreement_and_survives_model_outage(monkeypatch):
    from src.services import quality_gate
    quiz = {"questions": [{"id": "q1", "text": "Force pair?", "options": [{"id": "a", "text": "same body"}, {"id": "b", "text": "different bodies"}], "correctOptionId": "a", "explanation": "x"}]}
    monkeypatch.setattr("src.services.llm_factory.LLMFactory.generate_json",
                        lambda **kw: quality_gate._QuizVerdict(questions=[quality_gate._QuestionVerdict(id="q1", ok=False, issue="narration says different bodies")]))
    assert quality_gate.quiz_problems(quiz, _gate_script()) == ["q1: narration says different bodies"]
    def boom(**kw):
        raise RuntimeError("429")
    monkeypatch.setattr("src.services.llm_factory.LLMFactory.generate_json", boom)
    assert quality_gate.quiz_problems(quiz, _gate_script()) == []


def test_output_is_rendered_at_the_configured_scale(tmp_path):
    cfg = load_json("render.json")
    spec = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "chem_lab.json"))); spec["duration"] = 0.5
    out = str(tmp_path / "r.mp4")
    Studio3DEngine.render_reel(spec, out, assets_dir=str(tmp_path))
    dims = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    s = cfg["output"]["scale"]
    assert [int(x) for x in dims.split(",") if x][:2] == [round(cfg['canvas']['width'] * s), round(cfg['canvas']['height'] * s)]   # ffprobe may add a trailing comma


def _publish_job(video_url="https://media.example.com/reels/x.mp4", gate_ok=True):
    from types import SimpleNamespace
    script = {"title": "Newton", "key_takeaway": "Pairs act on different bodies.", "summary_notes": ["a", "b"], "estimated_duration_sec": 41,
              "quality_gate": {"passed": gate_ok, "checks": [{"id": "quiz", "label": "Quiz agrees", "ok": gate_ok, "blocking": True}]}}
    quiz = {"questions": [{"id": "q1", "text": "Which?", "options": [{"id": i, "text": i} for i in "abcd"], "correctOptionId": "b", "explanation": "because"}]}
    return SimpleNamespace(id="j1", topic_id="phys:n3", topic_title="Newton", video_url=video_url, duration_sec=41.4, script_data=json.dumps(script), quiz_data=json.dumps(quiz))


def test_publisher_follows_the_contract_and_never_fakes_success(monkeypatch):
    import httpx
    from src.agents import publisher_agent as pa
    monkeypatch.setattr(pa.settings, "CONCEPTLY_API_KEY", "k")
    calls = []

    def handler(req):
        calls.append((req.url.path, req.headers["authorization"]))
        return httpx.Response(201, json={"id": "srv-1"})
    agent = pa.PublisherAgent(base_url="https://core.example.com/v1", api_key="k", client=httpx.Client(transport=httpx.MockTransport(handler)))
    job = _publish_job()
    rec = agent.publish_reel(job)
    assert [c[0] for c in calls] == ["/v1/curriculum/reels", "/v1/quizzes"] and calls[0][1] == "Bearer k"
    assert rec["reel"]["ok"] and rec["quiz"]["ok"] and "published_utc" in rec
    pre = pa.preflight(job)
    assert pre["reel"]["durationSec"] == 41 and pre["quiz"]["questions"][0]["correctOptionId"] == "b"
    # local video, failing quality gate and a missing key all block; force only waives the soft ones
    assert any("public URL" in p for p in pa.preflight(_publish_job(video_url="/media/jobs/x.mp4"))["problems"])
    assert any("quality gate" in p for p in pa.preflight(_publish_job(gate_ok=False))["problems"])
    assert pa.preflight(_publish_job(gate_ok=False), force=True)["ready"]
    monkeypatch.setattr(pa.settings, "CONCEPTLY_API_KEY", None)
    assert any("CONCEPTLY_API_KEY" in p for p in pa.preflight(job)["problems"])


def test_publisher_resumes_a_half_published_reel_and_reports_failures(monkeypatch):
    import httpx
    from src.agents import publisher_agent as pa
    monkeypatch.setattr(pa.settings, "CONCEPTLY_API_KEY", "k")
    seen = []

    def handler(req):
        seen.append(req.url.path)
        return httpx.Response(500) if req.url.path.endswith("quizzes") else httpx.Response(201, json={})
    agent = pa.PublisherAgent(base_url="https://core.example.com/v1", api_key="k", client=httpx.Client(transport=httpx.MockTransport(handler)))
    job = _publish_job()
    with pytest.raises(pa.PublishError) as e:
        agent.publish_reel(job)
    assert e.value.result["reel"]["ok"] and not e.value.result["quiz"]["ok"] and seen.count("/v1/quizzes") == 2   # one retry on 5xx
    script = json.loads(job.script_data); script["publish"] = e.value.result; job.script_data = json.dumps(script)
    seen.clear()
    monkeypatch.setattr(agent, "client", httpx.Client(transport=httpx.MockTransport(lambda r: (seen.append(r.url.path), httpx.Response(201, json={}))[1])))
    agent.publish_reel(job)
    assert seen == ["/v1/quizzes"]   # the reel is not posted twice


_LIB = os.path.join(STUDIO_DIR, "library")


def _model_spec(asset, **extra):
    return {"version": 1, "look": "lab_photoreal", "layout": "full", "duration": 2, "captions": [],
            "scenes": [{"beat": 1, "start": 0, "end": 2, "floor": False, "units_per_metre": 10, "camera": {"position": [0, 3, 9], "target": [0, 1, 0], "fov": 32},
                        "objects": [{"id": "m", "type": "model", "asset": asset, **extra}]}]}


def test_model_type_is_in_the_vocabulary_and_schema():
    from src.models.scene3d import Object3D
    assert "model" in load_json("scene_vocabulary.json")["object_types"]
    Object3D.model_validate({"type": "model", "asset": "bunsen_burner"})


def test_every_library_model_records_licence_source_and_checksums():
    lib = load_json("assets", "library.json")
    assert lib["models"] and lib["hdri"]
    for m in lib["models"]:
        assert m["source"].startswith("https://") and m["entry"] == m["files"][0]["file"]
        # free licences only; CC BY needs its attribution stored with the model
        assert m["licence"].startswith(("CC0", "CC BY 4.0")) and (m["licence"].startswith("CC0") or m.get("attribution"))
        # every file is either checksum-verified on download or rebuilt by a script from a checksum-verified archive
        assert all(f.get("md5") or f.get("build") for f in m["files"])


def test_unknown_model_asset_is_reported_by_lint():
    problems = Studio3DEngine.lint(_model_spec("no_such_model"))
    assert any("Unknown model asset" in p for p in problems)


@pytest.mark.skipif(not os.path.exists(os.path.join(_LIB, "models", "bunsen_burner")), reason="asset library not fetched (scripts/fetch_assets.py)")
def test_a_library_model_loads_and_renders_cleanly(tmp_path):
    problems = Studio3DEngine.lint(_model_spec("bunsen_burner"))
    assert not [p for p in problems if "model" in p.lower() or "hdri" in p.lower()], problems
    files = Studio3DEngine.render_stills(_model_spec("bunsen_burner"), [1.0], str(tmp_path))
    assert os.path.getsize(files[0]) > 50_000   # a real textured object, not an empty frame


def _space_spec(**obj):
    return {"version": 1, "look": "deep_space", "layout": "full", "duration": 2, "captions": [],
            "scenes": [{"beat": 1, "start": 0, "end": 2, "floor": False, "sky": "stars", "camera": {"position": [0, 0.4, 9], "target": [0, 0, 0], "fov": 32},
                        "objects": [{"id": "p", "type": "planet", **obj}]}]}


def test_body_data_matches_nasa_fact_sheet_values():
    b = load_json("assets", "bodies.json")
    assert b["earth"]["radius_km"] == 6371.0 and b["earth"]["tilt_deg"] == 23.44
    assert b["jupiter"]["radius_km"] / b["earth"]["radius_km"] == pytest.approx(10.97, abs=0.01)   # Jupiter is about 11 Earths wide
    assert b["venus"]["rotation_h"] < 0 and b["uranus"]["rotation_h"] < 0                          # the two retrograde spinners
    r = b["saturn"]["rings"]; assert r["inner"] < r["cassini"][0] < r["cassini"][1] < r["outer"]


def test_planet_and_animal_types_are_in_the_vocabulary():
    v = load_json("scene_vocabulary.json")["object_types"]
    assert "planet" in v and "longitude" in v["planet"]["fields"] and "model" in v


def test_unknown_planet_is_reported_by_lint():
    assert any("Unknown body" in p for p in Studio3DEngine.lint(_space_spec(body="vulcan")))


@pytest.mark.skipif(not os.path.exists(os.path.join(_LIB, "textures", "planets", "earth.jpg")), reason="asset library not fetched")
def test_planets_render_with_their_nasa_maps(tmp_path):
    for body in ("earth", "saturn"):
        spec = _space_spec(body=body, radius=1.2)
        assert not [p for p in Studio3DEngine.lint(spec) if "texture" in p.lower() or "body" in p.lower()]
        assert os.path.getsize(Studio3DEngine.render_stills(spec, [1.0], str(tmp_path / body))[0]) > 60_000


@pytest.mark.skipif(not os.path.exists(os.path.join(_LIB, "models", "quaternius", "Horse.fbx")), reason="asset library not fetched")
def test_an_animated_fbx_animal_plays_its_walk_clip_without_warnings():
    spec = _model_spec("animal_horse", clip="walk")
    assert not [p for p in Studio3DEngine.lint(spec) if "clip" in p or "model" in p.lower()]


def test_animal_entries_come_from_verified_archives():
    animals = [m for m in load_json("assets", "library.json")["models"] if m["id"].startswith("animal_")]
    assert len(animals) == 12
    for m in animals:
        f = m["files"][0]
        assert m["licence"].startswith("CC0") and f["archive"]["md5"] and f["member"].endswith(".fbx") and f["md5"] and m["real_height_m"] > 0


def test_anatomy_config_records_licence_and_attribution():
    a = load_json("assets", "anatomy.json")
    assert a["source"]["licence"] == "CC BY 4.0" and "BodyParts3D" in a["source"]["attribution"] and a["source"]["md5"]
    lib = {m["id"]: m for m in load_json("assets", "library.json")["models"]}
    for organ in a["organs"]:
        m = lib[f"anatomy_{organ}"]
        assert m["licence"].startswith("CC BY") and "BodyParts3D" in m["attribution"] and m["files"][0]["build"].startswith("scripts/build_anatomy.py")


def test_anatomy_colour_rules_follow_textbook_convention():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ba", os.path.join(os.path.dirname(STUDIO_DIR), "scripts", "build_anatomy.py"))
    ba = importlib.util.module_from_spec(spec); spec.loader.exec_module(ba)
    a = load_json("assets", "anatomy.json")
    heart = a["organs"]["heart"].get("colors", []) + a["colors"]; lungs = a["organs"]["lungs"].get("colors", []) + a["colors"]
    assert ba.colour_for("trunk of right coronary artery", heart) == "#c4343c"          # systemic arteries red
    assert ba.colour_for("anterior cardiac venous tree", heart) == "#3d5fb8"            # veins blue
    assert ba.colour_for("left anterior segmental artery", lungs) == "#3d5fb8"          # pulmonary arteries carry used blood: blue
    assert ba.colour_for("left posterior segmental vein", lungs) == "#c4343c"           # pulmonary veins carry oxygen: red


@pytest.mark.skipif(not os.path.exists(os.path.join(_LIB, "models", "anatomy", "heart.glb")), reason="anatomy not built (scripts/build_anatomy.py)")
def test_a_named_heart_part_can_be_tagged():
    spec = _model_spec("anatomy_heart", height=1.8)
    spec["scenes"][0]["overlays"] = [{"kind": "tag", "target": "m/wall of right atrium", "text": "right atrium", "at": 0.1}]
    assert not [p for p in Studio3DEngine.lint(spec) if "not found" in p or "model" in p.lower()]


def test_molecules_are_cc0_and_checksummed():
    mols = load_json("assets", "library.json")["molecules"]
    ids = {m["id"] for m in mols}
    assert {"dna_1bna", "haemoglobin_4hhb", "chlorophyll_a", "glucose", "atp", "water"} <= ids
    for m in mols:
        assert m["licence"].startswith("CC0") and m["md5"] and m["format"] in ("pdb", "sdf")
    assert "molecule" in load_json("scene_vocabulary.json")["object_types"]


def test_unknown_molecule_is_reported_by_lint():
    spec = _model_spec("bunsen_burner"); spec["scenes"][0]["objects"] = [{"id": "x", "type": "molecule", "molecule": "unobtainium"}]
    assert any("Unknown molecule" in p for p in Studio3DEngine.lint(spec))


@pytest.mark.skipif(not os.path.exists(os.path.join(_LIB, "molecules", "dna_1bna.pdb")), reason="asset library not fetched")
def test_dna_renders_as_a_ribbon_with_base_pairs(tmp_path):
    spec = _model_spec("bunsen_burner"); spec["scenes"][0]["objects"] = [{"id": "dna", "type": "molecule", "molecule": "dna_1bna", "style": "ribbon", "size": 2, "position": [0, 1, 0]}]
    assert not [p for p in Studio3DEngine.lint(spec) if "molecule" in p.lower()]
    assert os.path.getsize(Studio3DEngine.render_stills(spec, [1.0], str(tmp_path))[0]) > 50_000


def test_lipsync_adds_visemes_only_for_vrm_narrators(monkeypatch):
    from src.services import lipsync
    monkeypatch.setattr(lipsync, "visemes", lambda *a, **k: [{"t0": 0.0, "t1": 0.2, "v": "D"}])
    rig = {"narrator": {"kind": "rig"}}
    assert lipsync.apply(rig, "x.wav") == 0 and "visemes" not in rig["narrator"]
    vrm = {"narrator": {"kind": "vrm"}}
    assert lipsync.apply(vrm, "x.wav") == 1 and vrm["narrator"]["visemes"][0]["v"] == "D"


def test_presenter_walks_across_the_scene(tmp_path):
    """A `presenter` block puts the walking narrator (Professor Albie) inside the scene: he is somewhere else later in the beat."""
    glb = os.path.join(STUDIO_DIR, "library", "avatars", "professor_albie.glb")
    if not os.path.exists(glb):
        pytest.skip("Professor Albie is not built here (scripts/build_professor.py)")
    from PIL import Image
    from src.services.config_loader import load_json
    nr = {k: v for k, v in load_json("narrator.json").items() if k != "enabled"}
    nr.update({"name": "presenter_albie", "kind": "vrm", "file": "avatars/professor_albie.glb"})
    spec = {"version": 1, "look": "daylight_studio", "layout": "full", "duration": 6, "captions": [], "narrator": nr,
            "scenes": [{"id": "a", "start": 0, "end": 6, "camera": {"position": [0, 1.2, 8], "target": [0, 0.9, 0], "fov": 40},
                        "presenter": {"at": [0.9, 0], "moves": [{"at": 0.5, "walk_to": [-0.8, 0]}, {"at": 4.5, "point_at": "box"}]},
                        "objects": [{"type": "box", "id": "box", "position": [-1.4, 0.2, 0], "size": [0.4, 0.4, 0.4], "color": "#3366cc"}]}]}
    files = Studio3DEngine.render_stills(spec, [0.2, 5.5], str(tmp_path))

    def dark_x(f):   # mean x of the dark trousers and shoes, as a share of the width
        im = Image.open(f).convert("L"); w, h = im.size; px = im.load()
        xs = [x for y in range(int(h * 0.3), int(h * 0.85), 4) for x in range(0, w, 4) if px[x, y] < 70]
        assert len(xs) > 40, f   # he is in the picture
        return sum(xs) / len(xs) / w
    assert dark_x(files[0]) > 0.6 and dark_x(files[1]) < 0.4


def test_presenter_sits_down(tmp_path):
    """`sit_on` lowers the presenter onto a seat: his legs fold, so the dark trousers sit lower in the picture."""
    glb = os.path.join(STUDIO_DIR, "library", "avatars", "professor_albie.glb")
    if not os.path.exists(glb):
        pytest.skip("Professor Albie is not built here (scripts/build_professor.py)")
    from PIL import Image
    from src.services.config_loader import load_json
    nr = {k: v for k, v in load_json("narrator.json").items() if k != "enabled"}
    nr.update({"name": "presenter_albie", "kind": "vrm", "file": "avatars/professor_albie.glb"})
    spec = {"version": 1, "look": "daylight_studio", "layout": "full", "duration": 4, "captions": [], "narrator": nr,
            "scenes": [{"id": "a", "start": 0, "end": 4, "camera": {"position": [2.5, 1.0, 5], "target": [0, 0.8, 0], "fov": 40},
                        "presenter": {"at": [0, 0], "moves": [{"at": 1.0, "sit_on": [0, 0], "height": 0.46}]}, "objects": []}]}
    files = Studio3DEngine.render_stills(spec, [0.3, 3.5], str(tmp_path))

    def dark_top(f):   # highest dark (trousers) pixel, as a share of the height
        im = Image.open(f).convert("L"); w, h = im.size; px = im.load()
        ys = [y for y in range(0, h, 3) for x in range(0, w, 3) if px[x, y] < 70]
        assert len(ys) > 40, f
        return min(ys) / h
    assert dark_top(files[1]) > dark_top(files[0]) + 0.03


def test_must_show_items_are_checked_by_the_renderer():
    """Each promised visual must exist, be showing at its moment, and be big enough; otherwise lint says MISSING KEY VISUAL."""
    spec = {"version": 1, "look": "daylight_studio", "layout": "full", "duration": 4, "captions": [],
            "scenes": [{"id": "a", "beat": 1, "start": 0, "end": 4,
                        "camera": {"position": [0, 1, 6], "target": [0, 0.6, 0], "fov": 40},
                        "must_show": [{"what": "a big red ball", "ids": ["ball"], "at": 2},
                                      {"what": "three glasses", "ids": ["glasses"]},
                                      {"what": "a blue strip", "ids": ["strip"], "at": 1},
                                      {"what": "a speck", "ids": ["speck"], "at": 2}],
                        "objects": [{"type": "sphere", "id": "ball", "radius": 0.6, "position": [0, 0.6, 0], "material": {"color": "#cc2222"}},
                                    {"type": "box", "id": "strip", "size": [0.3, 0.8, 0.05], "position": [1, 0.5, 0], "appear": {"at": 3}},
                                    {"type": "sphere", "id": "speck", "radius": 0.01, "position": [-1, 0.5, 0]}]}]}
    msgs = [m for m in Studio3DEngine.lint(spec) if "MISSING KEY VISUAL" in m]
    assert not any('"a big red ball"' in m for m in msgs), msgs
    assert any('"three glasses"' in m and 'no object has id "glasses"' in m for m in msgs), msgs
    assert any('"a blue strip"' in m and "not showing" in m for m in msgs), msgs
    assert any('"a speck"' in m and "too small" in m for m in msgs), msgs
    assert not any(Scene3DDirector._is_soft(m) for m in msgs)



def test_objects_hiding_behind_others_are_spread_apart_and_tags_must_point_at_their_object():
    base = json.load(open(os.path.join(STUDIO_DIR, "fixtures", "garden_demo.json")))
    objs = [{"id": "beaker", "type": "cylinder", "radius": 0.35, "height": 1.0, "position": [0, 0.5, 1]},
            {"id": "flask", "type": "sphere", "radius": 0.45, "position": [0.1, 0.45, -1]},
            {"id": "burner", "type": "box", "size": [0.6, 1.2, 0.6], "position": [-0.1, 0.6, -3]}]
    def lint(spread, overlays=()):
        cam = {"fit": [o["id"] for o in objs], "elevation": 18, **({} if spread else {"spread": False})}
        scene = {"beat": 1, "start": 0, "end": 4, "camera": cam, "objects": objs, "overlays": list(overlays)}
        return Studio3DEngine.lint({**base, "scenes": [scene], "duration": 4, "captions": []})
    assert any("overlap each other" in p for p in lint(False))   # lined up along the view: hidden
    probs = lint(True, [{"kind": "tag", "text": "Air", "target": "flask", "offset": [3, 0, 0], "at": 0}])
    assert not any("overlap each other" in p for p in probs)   # spread apart before framing
    assert any("points at empty space" in p for p in probs)


def test_material_words_map_to_registered_cc0_surfaces():
    lib = load_json(os.path.join("assets", "library.json"))
    surfaces = {s["id"]: s for s in lib["surfaces"]}
    words = load_json("render.json")["surfaceWords"]
    assert {"wood", "steel", "cardboard", "marble", "sand", "plastic", "cloth"} <= set(words)
    for w, sid in words.items():
        assert sid in surfaces, f"{w} -> {sid} is not in the asset library"
        assert surfaces[sid]["licence"].startswith("CC0"), sid
        assert {"map", "normalMap", "roughnessMap"} <= set(surfaces[sid]["maps"]), sid
    assert surfaces["brushed_steel"].get("metal") and surfaces["plastic"].get("detail")
    for look in ("maths_navy", "deep_space"):   # diagram looks stay clean
        assert load_json(os.path.join("looks", f"{look}.json"))["autoSurfaces"] is False
    js = open(os.path.join(STUDIO_DIR, "web", "engine.js"), encoding="utf-8").read()
    assert "surfaceFor(" in js and "boxUV" in js
