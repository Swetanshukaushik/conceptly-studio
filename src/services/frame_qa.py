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


def render_beat_pairs(spec: dict, scenes: list, folder: str, assets_dir=None) -> list:
    """One review image per beat: an early frame (left) beside the last moment (right), so a reviewer sees the change the
    beat makes, not one arbitrary instant before it happens. scenes: objects with start_sec/end_sec. Returns the image paths."""
    import os
    from PIL import Image, ImageDraw
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    times = [t for sc in scenes for t in (sc.start_sec + 0.3 * (sc.end_sec - sc.start_sec), sc.start_sec + 0.92 * (sc.end_sec - sc.start_sec))]
    stills = Studio3DEngine.render_stills(spec, times, folder, assets_dir=assets_dir)
    out = []
    for k, sc in enumerate(scenes):
        a, b = Image.open(stills[2 * k]).convert("RGB"), Image.open(stills[2 * k + 1]).convert("RGB")
        gap = 16; im = Image.new("RGB", (a.width + b.width + gap, a.height + 60), "white"); d = ImageDraw.Draw(im)
        im.paste(a, (0, 60)); im.paste(b, (a.width + gap, 60))
        d.text((20, 18), "START of beat", fill="black"); d.text((a.width + gap + 20, 18), "END of beat", fill="black")
        path = os.path.join(folder, f"beat_{getattr(sc, 'scene_number', k + 1):02d}.png"); im.save(path)
        out.append(path)
        for p in (stills[2 * k], stills[2 * k + 1]):
            os.remove(p)
    return out


def _contact_sheet(items: list, out_dir: str, width: int, first: int = 0, name: str = "review_sheet.jpg") -> str:
    """Frames in one labelled image (one image costs far fewer tokens than one per frame). `first`: the number of frames before these."""
    import math, os
    from PIL import Image, ImageDraw
    ims = []
    for it in items:
        with Image.open(it["path"]) as im:
            im = im.convert("RGB"); pair = im.width > im.height * 0.9   # a start/end pair is twice as wide
            im.thumbnail((width * 2 if pair else width, width * 2)); ims.append(im.copy())
    cols = min(2 if ims and ims[0].width > ims[0].height * 0.9 else 4, len(ims)); rows = math.ceil(len(ims) / cols); w, h = ims[0].size
    sheet = Image.new("RGB", (cols * w, rows * (h + 28)), "white"); d = ImageDraw.Draw(sheet)
    for i, (it, im) in enumerate(zip(items, ims)):
        x, y = (i % cols) * w, (i // cols) * (h + 28)
        d.text((x + 8, y + 6), f"Frame {first + i + 1} (beat {it['beat']})", fill="black"); sheet.paste(im, (x, y + 28))
    os.makedirs(out_dir, exist_ok=True); path = os.path.join(out_dir, name); sheet.save(path, quality=85)
    return path


def _judge_with_claude_code(items: list, prompt: str, cfg: dict) -> Dict[int, Dict[str, Any]]:
    import tempfile
    from pydantic import BaseModel
    from src.services.llm_factory import LLMFactory

    class _B(BaseModel):
        beat: int
        score: int
        issues: list = []

    class _V(BaseModel):
        beats: list[_B]

    folder = tempfile.mkdtemp(prefix="frame_review_")
    per = max(1, int(cfg.get("sheet_beats", 4)))   # a few beats per image, so no image is shrunk below what a phone shows
    sheets = [_contact_sheet(items[k:k + per], folder, int(cfg.get("sheet_frame_px", 300)), first=k, name=f"review_sheet_{k // per + 1}.jpg")
              for k in range(0, len(items), per)]
    user = (f"Open and look at {'the image' if len(sheets) == 1 else 'all ' + str(len(sheets)) + ' images, in order'} "
            f"{', '.join(sheets)} (use the Read tool), then answer.\n\n" + prompt)
    for attempt in (1, 2):   # a reply that is not valid JSON (a stray quote in an issue) is asked once more, not a lost topic
        try:
            res = LLMFactory._claude_code_generate("You review frames of educational videos. Reply with the JSON only.", user, _V, "vision_qa", read_dir=folder)
            break
        except ValueError as e:   # json.JSONDecodeError and pydantic's ValidationError are ValueErrors
            if attempt == 2:
                raise
            print(f"  frame review reply was not valid JSON ({str(e)[:80]}); asking again")
    return {b.beat: {"score": b.score, "issues": [str(x) for x in b.issues]} for b in res.beats}


_GEMINI_OFF = False   # set after a no-credit answer, so every later review goes straight to Claude Code


def judge_frames(items: list, layout_note: str, prompt_key: str = "batch_prompt") -> Dict[int, Dict[str, Any]]:
    """One request for many frames. items: [{beat, path, narration, intent}]. Returns {beat: {"score", "issues"}}.
    Uses Gemini when it has a key; otherwise (or if Gemini fails) the signed-in Claude Code, looking at one contact sheet of all frames."""
    check_budget('judge_frames')   # refused when the reel's budget is used up
    cfg = load_json("qa.json")
    header = "\n".join(f"- Frame {i + 1} = beat {it['beat']}. Narration: \"{it['narration']}\". Meant to show: \"{it.get('intent') or ''}\"" + (f" Must clearly show: {'; '.join(it['must_show'])}." if it.get('must_show') else "") for i, it in enumerate(items))
    global _GEMINI_OFF
    if settings.GEMINI_API_KEY and cfg.get("vision_engine") != "claude_code" and not _GEMINI_OFF:
        try:
            return _judge_with_gemini(items, layout_note, cfg, prompt_key)
        except Exception as e:
            from src.services.llm_factory import LLMFactory
            if not LLMFactory.claude_code_status().get("logged_in"):
                raise
            if "402" in str(e) or "credit" in str(e).lower() or "quota" in str(e).lower():   # no credit: stop asking Gemini for the rest of this run
                _GEMINI_OFF = True
            print(f"👁️ Gemini frame review failed ({str(e)[:80]}); using Claude Code" + (" (Gemini off until restart: no credit)" if _GEMINI_OFF else ""))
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
