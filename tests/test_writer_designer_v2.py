"""Writer v2 (plan → draft → critique → revise) and the designer's visual world, prop focus and Claude Code frame review."""
import os
from types import SimpleNamespace

from PIL import Image

from src.agents import writer_v2
from src.agents.scene3d_director import Scene3DDirector
from src.agents.writer_agent import WriterOutput
from src.models.schemas import ReelGenerationTier


def _plan(**kw):
    base = dict(audience="Class 7", one_idea="x", aha_line="a", trap="t", trap_why_tempting="w", anchor="a tin of marbles", story_frame="mystery",
                frame_reason="r", hooks=["h1", "h2", "h3"], chosen_hook="h1", hook_reason="r",
                beats=[{"n": 1, "purpose": "hook", "idea": "i", "visual": "v", "seconds": 5}], payoff_line="p", retrieval_question="q",
                visual_world="A tin of 30 marbles on a school desk; five paper packets of four beside it.")
    base.update(kw)
    return writer_v2.TeachingPlan(**base)


def _out():
    acts = [{"act_number": i, "title": f"A{i}", "start_sec": 0, "end_sec": 1, "spoken_text": "Thirty marbles sit in a steel tin on the school desk today. Because five packets hold four marbles each, they make twenty more marbles. So the tin ends with fifty marbles in all, which means packets come first.", "visual_direction": "tin"} for i in range(1, 5)]
    return WriterOutput.model_validate({
        "dossier": {"canonical_topic": "t", "domain_field": "m", "exam_track": "N", "target_class_level": "7", "core_misconception": "c", "root_flaw": "r",
                    "counter_intuitive_hook": "h", "curiosity_gap": "g", "must_include_concept": "m", "concrete_visual_metaphor": "v",
                    "visual_transformation_beat": "b", "atomic_takeaway": "a"},
        "script": {"title": "T", "topic_title": "Order", "hook": "h", "key_takeaway": "k", "summary_notes": ["n"], "acts": acts, "total_word_count": 0},
        "quiz": {"topicTitle": "Order", "questions": []}, "claims": []})


def _crit(score):
    return writer_v2.Critique(**{k: score for k in writer_v2.SCORES}, fixes=["say it plainly"])


def test_writer_v2_revises_once_when_a_score_is_low_and_keeps_the_visual_world(monkeypatch):
    calls = []

    def fake(system_prompt, user_prompt, response_model, **kw):
        calls.append(response_model.__name__)
        if response_model is writer_v2.TeachingPlan:
            return _plan()
        if response_model is writer_v2.Critique:
            return _crit(5)
        return _out()

    monkeypatch.setattr(writer_v2.LLMFactory, "generate_json", staticmethod(fake))
    monkeypatch.setattr(writer_v2.WriterV2, "_verified", classmethod(lambda cls, out, *a: (out, {"status": "no_numbers"})))
    monkeypatch.setattr(writer_v2.WriterV2, "fact_check", classmethod(lambda cls, *a, **k: {"status": "off"}))   # covered in test_writer_fact_check
    _, script, _ = writer_v2.WriterV2.write("Order", "NCERT", 7, "Mathematics", ReelGenerationTier.FREE, provider="CLAUDE_CODE")
    assert calls == ["TeachingPlan", "WriterOutput", "Critique", "WriterOutput"]   # plan, draft, critique, one revision (not re-scored)
    assert script.visual_world.startswith("A tin of 30 marbles")
    assert writer_v2.WriterV2.last_report["revised"] == 1


def test_writer_v2_skips_the_revision_when_the_draft_is_good(monkeypatch):
    calls = []

    def fake(system_prompt, user_prompt, response_model, **kw):
        calls.append(response_model.__name__)
        return _plan() if response_model is writer_v2.TeachingPlan else _crit(9) if response_model is writer_v2.Critique else _out()

    monkeypatch.setattr(writer_v2.LLMFactory, "generate_json", staticmethod(fake))
    monkeypatch.setattr(writer_v2.WriterV2, "_verified", classmethod(lambda cls, out, *a: (out, {"status": "no_numbers"})))
    monkeypatch.setattr(writer_v2.WriterV2, "fact_check", classmethod(lambda cls, *a, **k: {"status": "off"}))   # covered in test_writer_fact_check
    writer_v2.WriterV2.write("Order", "NCERT", 7, "Mathematics", ReelGenerationTier.FREE, provider="CLAUDE_CODE")
    assert calls == ["TeachingPlan", "WriterOutput", "Critique"]


def test_designer_gets_the_visual_world_and_the_writers_planned_visual():
    acts = [SimpleNamespace(act_number=1, title="Hook", spoken_text="Thirty marbles sit in a tin. Five packets of four lie beside it.", visual_direction="The tin and the packets on a desk.")]
    script = SimpleNamespace(acts=acts, topic_title="Order", hook="h", key_takeaway="k", visual_world="A school desk with a tin of marbles.")
    beats = Scene3DDirector.split_beats(script)
    assert beats[0]["visual"] == "The tin and the packets on a desk."
    user = Scene3DDirector._user_prompt(script, "Mathematics", 7, "NCERT", [dict(b, beat=1, seconds=4) for b in beats])
    assert "VISUAL WORLD" in user and "school desk" in user and "planned this visual" in user


def test_prop_docs_are_focused_on_the_reel():
    full = Scene3DDirector._prop_library()
    focused = Scene3DDirector._prop_library("how the heart pumps blood to the lungs", "biology")
    assert len(focused) < len(full)
    assert "- pulley_compound:" in focused and "(default params)" in focused.split("- pulley_compound:")[1].split("\n")[0]   # unrelated: one line
    assert "- base_slab:" in focused and "Params:" in focused.split("- base_slab:")[1].split("\n")[0]   # core prop: full docs


def test_frame_review_falls_back_to_claude_code_with_one_contact_sheet(monkeypatch, tmp_path):
    from src.services import frame_qa
    from src.services.llm_factory import LLMFactory
    paths = []
    for i in range(3):
        p = tmp_path / f"f{i}.png"; Image.new("RGB", (540, 960), (20 * i, 30, 40)).save(p); paths.append(str(p))
    seen = {}

    def fake_cc(system, user, model, profile, read_dir=None):
        seen["dir"], seen["user"] = read_dir, user
        return model.model_validate({"beats": [{"beat": i + 1, "score": 6, "issues": ["only text"]} for i in range(3)]})

    monkeypatch.setattr(frame_qa.settings, "GEMINI_API_KEY", "")
    monkeypatch.setattr(LLMFactory, "claude_code_status", classmethod(lambda cls: {"installed": True, "logged_in": True}))
    monkeypatch.setattr(LLMFactory, "_claude_code_generate", classmethod(lambda cls, *a, **k: fake_cc(*a, **k)))
    monkeypatch.setattr(frame_qa, "check_budget", lambda *_: None)
    out = frame_qa.judge_frames([{"beat": i + 1, "path": p, "narration": "n", "intent": ""} for i, p in enumerate(paths)], "")
    assert out[2]["score"] == 6
    assert os.path.exists(os.path.join(seen["dir"], "review_sheet_1.jpg")) and "review_sheet_1.jpg" in seen["user"]


def test_a_long_act_spread_over_beats_shows_stages_of_its_visual_and_the_plan_knows_the_studio():
    long = " ".join(f"Sentence number {i} tells the viewer one more careful thing about the marbles in the tin." for i in range(8))
    acts = [SimpleNamespace(act_number=1, title="Build", spoken_text=long, visual_direction="Packets open one by one."),
            SimpleNamespace(act_number=2, title="End", spoken_text="So the answer is fifty marbles in the tin, not one hundred forty.", visual_direction="The tin glows.")]
    beats = Scene3DDirector.split_beats(SimpleNamespace(acts=acts))
    first = [b for b in beats if b["acts"] == [1]]
    assert len(first) > 1 and first[0]["visual_part"] == f"1 of {len(first)}"
    assert all(b["visual"] for b in beats)
    assert "pulley_fixed" in writer_v2.WriterV2.studio_catalogue()


INDIAN_PROPS = ["sabzi_stall", "rupee_coin", "rupee_note", "railway_track", "kitchen_counter", "cricket_pitch", "school_desk", "chai_glass",
                "clay_matka", "steel_bucket", "clothesline", "steel_tiffin"]


def test_indian_everyday_props_build_without_renderer_errors():
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    scenes = [{"id": p, "start": i, "end": i + 1, "camera": {"position": [0, 3, 12], "target": [0, 0.5, 0]},
               "objects": [{"type": "prop", "prefab": p, "id": p + "_x"}]} for i, p in enumerate(INDIAN_PROPS)]
    spec = {"version": 1, "look": "daylight_studio", "layout": "full", "duration": len(scenes), "scenes": scenes, "captions": []}
    errors = [m for m in Studio3DEngine.lint(spec) if "cropped" not in m and "tiny" not in m and "fills only" not in m]
    assert errors == []


def test_writer_rule_checks_force_a_revision_and_drop_a_quiz_invitation():
    out = _out()
    out.script.acts[-1].spoken_text = "So the tin holds fifty marbles, because packets come first. Now try the quiz below!"
    assert any("quiz" in p for p in writer_v2.WriterV2.rule_problems(out))
    writer_v2.WriterV2._drop_cta(out)
    assert "quiz" not in out.script.acts[-1].spoken_text and "fifty marbles" in out.script.acts[-1].spoken_text
