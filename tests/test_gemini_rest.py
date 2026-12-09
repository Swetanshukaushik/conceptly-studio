"""The REST stand-in for the old SDK: same call shape, same token accounting, errors that the failure classifier understands."""
import pytest
from PIL import Image

from src.services import reliability
from src.services.media import gemini_rest as g


def ok(payload_text='{"a": 1}', usage=None):
    seen = {}

    def transport(url, body, headers, timeout):
        seen.update(url=url, body=body, headers=headers, timeout=timeout)
        return 200, {"candidates": [{"content": {"parts": [{"text": payload_text}]}}], "usageMetadata": usage or {"promptTokenCount": 100, "candidatesTokenCount": 20, "totalTokenCount": 150}}
    return transport, seen


def test_a_call_is_built_like_the_sdk_would_and_reports_tokens(monkeypatch):
    t, seen = ok(); monkeypatch.setattr(g, "transport", t); g.configure(api_key="KEY")
    m = g.GenerativeModel(model_name="models/gemini-x", system_instruction="be brief", generation_config={"temperature": 0.2, "max_output_tokens": 99, "response_mime_type": "application/json"})
    r = m.generate_content(["hello", Image.new("RGB", (8, 8))], request_options={"timeout": 30})
    assert r.text == '{"a": 1}' and r.usage_metadata.prompt_token_count == 100 and r.usage_metadata.thoughts_token_count == 0 and r.usage_metadata.total_token_count == 150
    assert seen["url"].endswith("/models/gemini-x:generateContent") and seen["headers"]["x-goog-api-key"] == "KEY" and seen["timeout"] == 30
    b = seen["body"]
    assert b["systemInstruction"]["parts"][0]["text"] == "be brief" and b["generationConfig"] == {"temperature": 0.2, "maxOutputTokens": 99, "responseMimeType": "application/json"}
    assert b["contents"][0]["parts"][0] == {"text": "hello"} and b["contents"][0]["parts"][1]["inlineData"]["mimeType"] == "image/jpeg"


def test_thinking_text_is_not_returned_and_errors_keep_their_status_so_they_are_classified(monkeypatch):
    monkeypatch.setattr(g, "transport", lambda *a: (200, {"candidates": [{"content": {"parts": [{"text": "plan...", "thought": True}, {"text": "{}"}]}}]}))
    assert g.GenerativeModel("m").generate_content("x").text == "{}"
    monkeypatch.setattr(g, "transport", lambda *a: (402, {"error": {"message": "Your prepayment credits are depleted"}}))
    with pytest.raises(RuntimeError) as e:
        g.GenerativeModel("m").generate_content("x")
    assert reliability.classify_error(e.value) == "quota"
    monkeypatch.setattr(g, "transport", lambda *a: (503, {"error": {"message": "overloaded"}}))
    with pytest.raises(RuntimeError) as e:
        g.GenerativeModel("m").generate_content("x")
    assert reliability.classify_error(e.value) == "provider"


def test_the_usage_wrapper_prices_a_rest_call_like_an_sdk_call(monkeypatch):
    from src.services.config_loader import load_json
    from src.services.media import usage
    monkeypatch.setitem(load_json("llm_models.json"), "transport", "rest")
    t, _ = ok(usage={"promptTokenCount": 1000, "candidatesTokenCount": 500, "totalTokenCount": 1700})   # 200 thinking tokens bill as output
    monkeypatch.setattr(g, "transport", t); monkeypatch.setattr(usage, "check_live", lambda *a, **k: None)
    rec = []
    monkeypatch.setattr(usage, "record_llm", lambda provider, model, i, o, label="": rec.append((model, i, o)))
    mod = usage.genai_module(); mod.configure(api_key="k")
    mod.GenerativeModel("gemini-x").generate_content("hi")
    assert rec == [("gemini-x", 1000, 700)]
