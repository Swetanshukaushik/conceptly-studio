"""The creator's key points reach the writer, are stored on the job, and an older database gets the new column."""
import os
import sys

from sqlalchemy import create_engine, inspect, text

sys.path.insert(0, os.path.abspath("."))
from src.agents.writer_agent import WriterAgent


def test_key_points_are_added_to_the_writer_request(monkeypatch):
    seen = {}

    def fake(system_prompt=None, user_prompt=None, **kw):
        seen["user"] = user_prompt
        raise RuntimeError("stop after the request is built")
    monkeypatch.setattr("src.agents.writer_agent.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: fake(*a, **k)))
    for notes in ("Cover the right-hand thumb rule\nMention motors", None, "   "):
        seen.clear()
        try:
            WriterAgent.write(topic_title="Moving Charges", exam_type="SCHOOL", class_level=12, subject="Physics", tier="FREE", notes=notes)
        except RuntimeError:
            pass
        assert ("Key points the creator wants covered" in seen["user"]) == bool(notes and notes.strip())
        if notes and notes.strip():
            assert "right-hand thumb rule" in seen["user"] and "leave it out rather than" in seen["user"]


def test_a_database_made_before_the_column_existed_gets_it(tmp_path):
    from src.database import session
    from src.models import entities   # noqa: F401  registers the models
    eng = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with eng.begin() as c:   # the table as an earlier version created it, without custom_prompt
        c.execute(text("CREATE TABLE reel_jobs (id VARCHAR(36) PRIMARY KEY, subject VARCHAR(100) NOT NULL, topic_title VARCHAR(255) NOT NULL)"))
    added = session.ensure_columns(eng)
    assert "reel_jobs.custom_prompt" in added
    assert "custom_prompt" in {c["name"] for c in inspect(eng).get_columns("reel_jobs")}
    assert session.ensure_columns(eng) == []   # nothing more to add the second time


def _writer_output(texts, quote_in_act=None):
    from src.agents.writer_agent import WriterOutput
    acts = [{"act_number": i + 1, "title": f"a{i}", "start_sec": 0, "end_sec": 5, "spoken_text": t, "visual_direction": "x"} for i, t in enumerate(texts)]
    dossier = {k: "x" for k in ("canonical_topic", "domain_field", "exam_track", "target_class_level", "core_misconception", "root_flaw", "counter_intuitive_hook", "curiosity_gap",
                                "must_include_concept", "concrete_visual_metaphor", "visual_transformation_beat", "atomic_takeaway")}
    quiz = {"topicTitle": "t", "questions": [{"id": "q1", "text": "q", "options": [{"id": "a", "text": "1"}, {"id": "b", "text": "2"}], "correctOptionId": "a", "explanation": "e"}]}
    script = {"title": "t", "topic_title": "Orbits", "hook": "h", "key_takeaway": "k", "summary_notes": [], "acts": acts, "total_word_count": 30}
    claims = [{"kind": "value", "quote": quote_in_act, "stated": [8], "expr": "8", "var": "x", "equals": 8}] if quote_in_act else []
    return WriterOutput.model_validate({"dossier": dossier, "script": script, "quiz": quiz, "claims": claims})


def test_a_descriptive_script_gets_one_rewrite_that_is_kept_only_when_it_is_better_and_keeps_the_claims(monkeypatch):
    from src.agents.writer_agent import WriterAgent
    vague = ["Things changed in the region and a powerful force emerged.", "Many factors led to a conflict.", "The speed is eight kilometers per second.", "It changed everything. Try the quiz!"]
    good = ["Why does it stay up? Because it is falling sideways fast.", "Gravity pulls it down five meters each second, so it keeps falling, which forces a curved path.", "The speed is eight kilometers per second.",
            "Because the ground curves away at the same rate, it never lands. Try the quiz!"]
    calls = []
    def fake(**kw):
        calls.append(kw["profile"])
        return WriterAgent._Rewrite(acts=[{"act_number": i + 1, "spoken_text": t} for i, t in enumerate(good)])
    monkeypatch.setattr("src.agents.writer_agent.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: fake(**k)))
    out = _writer_output(vague, quote_in_act="The speed is eight kilometers per second.")
    fixed = WriterAgent._explain_more(out, "FREE", "AUTO")
    assert calls == ["lite"] and fixed.script.acts[0].spoken_text.startswith("Why does it stay up") and fixed.claims[0].quote in " ".join(a.spoken_text for a in fixed.script.acts)
    assert out.script.acts[0].spoken_text.startswith("Things changed")   # the original object is not edited
    # a rewrite that breaks a claim's quote is thrown away
    bad = list(good); bad[2] = "It moves at eight km per s."
    monkeypatch.setattr("src.agents.writer_agent.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: WriterAgent._Rewrite(acts=[{"act_number": i + 1, "spoken_text": t} for i, t in enumerate(bad)])))
    kept = WriterAgent._explain_more(_writer_output(vague, quote_in_act="The speed is eight kilometers per second."), "FREE", "AUTO")
    assert kept.script.acts[0].spoken_text.startswith("Things changed")
    # a script that already explains is not touched and costs no call
    calls.clear(); monkeypatch.setattr("src.agents.writer_agent.LLMFactory.generate_json", classmethod(lambda cls, *a, **k: fake(**k)))
    WriterAgent._explain_more(_writer_output(good), "FREE", "AUTO"); assert calls == []
