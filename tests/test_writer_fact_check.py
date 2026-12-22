import types

from src.agents import writer_v2
from src.agents.writer_v2 import FactIssue, FactReview, WriterV2


def _out(text):
    return types.SimpleNamespace(script=types.SimpleNamespace(acts=[types.SimpleNamespace(act_number=1, spoken_text=text)]))


def test_fact_check_reports_issues_with_refs(monkeypatch):
    import src.services.ncert_packs as np
    monkeypatch.setattr(np, "retrieve", lambda *a, **k: {"text": "Phases are not caused by Earth's shadow.", "sections": [{"ref": "hecu111#11.1.1"}]})
    seen = {}

    def fake(**kw):
        seen.update(kw)
        return FactReview(issues=[FactIssue(quote="Earth's shadow makes the phases", problem="contradicts the textbook", fix="the Sun-Moon-Earth positions do")])
    monkeypatch.setattr(writer_v2.LLMFactory, "generate_json", staticmethod(fake))
    r = WriterV2.fact_check(_out("Earth's shadow makes the phases"), "Phases of the Moon", 8, "Science", None, "AUTO")
    assert r["status"] == "issues" and r["refs"] == ["hecu111#11.1.1"] and r["issues"][0]["fix"]
    assert "ncert_text" in seen["user_prompt"] and seen["response_model"] is FactReview


def test_fact_check_skips_without_textbook_text(monkeypatch):
    import src.services.ncert_packs as np
    monkeypatch.setattr(np, "retrieve", lambda *a, **k: {"text": "", "sections": []})
    assert WriterV2.fact_check(_out("anything"), "Some topic", 8, "Science", None, "AUTO")["status"] == "no_text"
    assert WriterV2.fact_check(_out("anything"), "Harappa", 6, "History", None, "AUTO")["status"] == "no_text"
