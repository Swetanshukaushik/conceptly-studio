"""A drop-in for the parts of the deprecated `google.generativeai` SDK this project uses (configure, GenerativeModel, generate_content), over the REST API.

Why: the SDK is no longer maintained and does not run on a current Python. Every text and vision call already goes through `usage.genai_module()`, so replacing that one
object moves the whole project off the SDK. Responses expose `.text` and `.usage_metadata` (prompt, candidate and thinking token counts) like the SDK's, so cost
tracking is unchanged. Select it with `"transport": "rest"` in config/llm_models.json.
"""
import base64
import io
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_key: Dict[str, Optional[str]] = {"api_key": None}
transport: Optional[Callable] = None   # tests replace this: (url, body, headers, timeout) -> (status, payload)


def configure(api_key: Optional[str] = None, **_: Any) -> None:
    _key["api_key"] = api_key


def _part(x: Any) -> Dict[str, Any]:
    if isinstance(x, str):
        return {"text": x}
    if isinstance(x, dict) and ("text" in x or "inline_data" in x or "inlineData" in x):
        return x
    try:   # a PIL image
        buf = io.BytesIO(); x.convert("RGB").save(buf, format="JPEG", quality=88)
        return {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}}
    except Exception:
        return {"text": str(x)}


class GenerativeModel:
    def __init__(self, model_name: str, system_instruction: Optional[str] = None, generation_config: Optional[Dict[str, Any]] = None, **_: Any):
        self.model_name = model_name.replace("models/", ""); self.system = system_instruction; self.gen = dict(generation_config or {})

    def generate_content(self, contents: Any, request_options: Optional[Dict[str, Any]] = None, **_: Any):
        parts = [_part(p) for p in (contents if isinstance(contents, list) else [contents])]
        cfg = {}
        for k, v in self.gen.items():   # the SDK's snake_case names become the REST names
            cfg[{"response_mime_type": "responseMimeType", "max_output_tokens": "maxOutputTokens"}.get(k, k)] = v
        body: Dict[str, Any] = {"contents": [{"role": "user", "parts": parts}], "generationConfig": cfg}
        if self.system:
            body["systemInstruction"] = {"parts": [{"text": self.system}]}
        headers = {"x-goog-api-key": _key["api_key"] or ""}
        timeout = float((request_options or {}).get("timeout", 120))
        url = API.format(model=self.model_name)
        if transport:
            status, payload = transport(url, body, headers, timeout)
        else:
            import httpx
            r = httpx.post(url, json=body, headers=headers, timeout=timeout)
            status, payload = r.status_code, (r.json() if r.content else {})
        if status != 200:
            msg = ((payload if isinstance(payload, dict) else {}).get("error") or {}).get("message", "") if isinstance(payload, dict) else str(payload)
            raise RuntimeError(f"{self.model_name} returned {status}: {str(msg)[:200]}")   # the status stays in the text so failures are classified (402 and 429 are quota)
        cand = ((payload or {}).get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []) if not p.get("thought"))
        if not text:
            raise RuntimeError(f"{self.model_name} returned no text (finish: {cand.get('finishReason')})")
        u = (payload or {}).get("usageMetadata") or {}
        meta = SimpleNamespace(prompt_token_count=u.get("promptTokenCount", 0), candidates_token_count=u.get("candidatesTokenCount", 0),
                               total_token_count=u.get("totalTokenCount", 0), thoughts_token_count=u.get("thoughtsTokenCount", 0))
        return SimpleNamespace(text=text, usage_metadata=meta)


GenerativeModel.__module__ = __name__
