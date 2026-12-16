"""Vision QA for a rendered frame: asks a vision model whether the beat really shows what the narration says."""
import json
import re
from typing import Any, Dict

from src.core.config import settings
from src.services.media.usage import check_budget
from src.services.config_loader import load_json


def judge_frame(image_path: str, beat: int, narration: str, intent: str, layout_note: str) -> Dict[str, Any]:
    """Returns {"score": int, "issues": [str]}. Raises on provider errors so callers decide what to do."""
    check_budget('judge_frame')   # refused when the reel's budget is used up
    cfg = load_json("qa.json")
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("Vision QA needs GEMINI_API_KEY (or set qa.json enabled=false).")
    from src.services.media.usage import genai_module
    genai = genai_module()
    from PIL import Image
    genai.configure(api_key=settings.GEMINI_API_KEY)
    profile = load_json("llm_models.json")["gemini"][cfg["vision_profile"]]
    prompt = (cfg["prompt"].replace("{beat}", str(beat)).replace("{narration}", narration)
              .replace("{intent}", intent or "").replace("{layout_note}", layout_note or ""))
    last: Exception = RuntimeError("no model")
    with Image.open(image_path) as im:
        im = im.convert("RGB"); im.thumbnail((cfg["image_max_px"], cfg["image_max_px"]))
        for name in profile["models"]:
            try:
                model = genai.GenerativeModel(model_name=name, generation_config={**profile["generation"], "response_mime_type": "application/json"})
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", model.generate_content([prompt, im]).text.strip())
                data = json.loads(text)
                return {"score": int(data.get("score", 0)), "issues": [str(i) for i in data.get("issues", [])]}
            except Exception as e:
                last = e
    raise last


def _contact_sheet(items: list, out_dir: str, width: int) -> str:
    """All frames in one labelled image (one image costs far fewer tokens than one per frame)."""
    import math, os
    from PIL import Image, ImageDraw
    ims = []
    for it in items:
        with Image.open(it["path"]) as im:
            im = im.convert("RGB"); im.thumbnail((width, width * 2)); ims.append(im.copy())
    cols = min(4, len(ims)); rows = math.ceil(len(ims) / cols); w, h = ims[0].size
    sheet = Image.new("RGB", (cols * w, rows * (h + 28)), "white"); d = ImageDraw.Draw(sheet)
    for i, (it, im) in enumerate(zip(items, ims)):
        x, y = (i % cols) * w, (i // cols) * (h + 28)
        d.text((x + 8, y + 6), f"Frame {i + 1} (beat {it['beat']})", fill="black"); sheet.paste(im, (x, y + 28))
    os.makedirs(out_dir, exist_ok=True); path = os.path.join(out_dir, "review_sheet.jpg"); sheet.save(path, quality=85)
    return path


def _judge_with_claude_code(items: list, prompt: str, cfg: dict) -> Dict[int, Dict[str, Any]]:
    import os, tempfile
    from pydantic import BaseModel
    from src.services.llm_factory import LLMFactory

    class _B(BaseModel):
        beat: int
        score: int
        issues: list = []

    class _V(BaseModel):
        beats: list[_B]

    folder = tempfile.mkdtemp(prefix="frame_review_")
    sheet = _contact_sheet(items, folder, int(cfg.get("sheet_frame_px", 300)))
    user = f"Open and look at the image {sheet} (use the Read tool), then answer.\n\n" + prompt
    res = LLMFactory._claude_code_generate("You review frames of educational videos. Reply with the JSON only.", user, _V, "vision_qa", read_dir=folder)
    return {b.beat: {"score": b.score, "issues": [str(x) for x in b.issues]} for b in res.beats}


def judge_frames(items: list, layout_note: str, prompt_key: str = "batch_prompt") -> Dict[int, Dict[str, Any]]:
    """One request for many frames. items: [{beat, path, narration, intent}]. Returns {beat: {"score", "issues"}}.
    Uses Gemini when it has a key; otherwise (or if Gemini fails) the signed-in Claude Code, looking at one contact sheet of all frames."""
    check_budget('judge_frames')   # refused when the reel's budget is used up
    cfg = load_json("qa.json")
    header = "\n".join(f"- Frame {i + 1} = beat {it['beat']}. Narration: \"{it['narration']}\". Meant to show: \"{it.get('intent') or ''}\"" + (f" Must clearly show: {'; '.join(it['must_show'])}." if it.get('must_show') else "") for i, it in enumerate(items))
    if settings.GEMINI_API_KEY and cfg.get("vision_engine") != "claude_code":
        try:
            return _judge_with_gemini(items, layout_note, cfg, prompt_key)
        except Exception as e:
            from src.services.llm_factory import LLMFactory
            if not LLMFactory.claude_code_status().get("logged_in"):
                raise
            print(f"👁️ Gemini frame review failed ({str(e)[:80]}); using Claude Code")
    prompt = cfg[prompt_key].replace("{count}", str(len(items))).replace("{frames}", header).replace("{layout_note}", layout_note or "")
    from src.services.llm_factory import LLMFactory
    if not LLMFactory.claude_code_status().get("logged_in"):
        raise RuntimeError("Vision QA needs GEMINI_API_KEY or a signed-in Claude Code (or set qa.json enabled=false).")
    return _judge_with_claude_code(items, prompt, cfg)


def _judge_with_gemini(items: list, layout_note: str, cfg: dict, prompt_key: str = "batch_prompt") -> Dict[int, Dict[str, Any]]:
    from src.services.media.usage import genai_module
    genai = genai_module()
    from PIL import Image
    genai.configure(api_key=settings.GEMINI_API_KEY)
    profile = load_json("llm_models.json")["gemini"][cfg["vision_profile"]]
    header = "\n".join(f"- Frame {i + 1} = beat {it['beat']}. Narration: \"{it['narration']}\". Meant to show: \"{it.get('intent') or ''}\"" + (f" Must clearly show: {'; '.join(it['must_show'])}." if it.get('must_show') else "") for i, it in enumerate(items))
    prompt = cfg[prompt_key].replace("{count}", str(len(items))).replace("{frames}", header).replace("{layout_note}", layout_note or "")
    parts: list = [prompt]
    for i, it in enumerate(items):
        with Image.open(it["path"]) as im:
            im = im.convert("RGB"); im.thumbnail((cfg["image_max_px"], cfg["image_max_px"]))
            parts += [f"Frame {i + 1} (beat {it['beat']}):", im.copy()]
    last: Exception = RuntimeError("no model")
    for name in profile["models"]:
        try:
            model = genai.GenerativeModel(model_name=name, generation_config={**profile["generation"], "response_mime_type": "application/json"})
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", model.generate_content(parts).text.strip())
            data = json.loads(text)
            out = {int(b["beat"]): {"score": int(b.get("score", 0)), "issues": [str(x) for x in b.get("issues", [])]} for b in data.get("beats", [])}
            missing = [it["beat"] for it in items if it["beat"] not in out]
            if missing:
                raise ValueError(f"judge returned no verdict for beats {missing}")
            return out
        except Exception as e:
            last = e
    raise last
