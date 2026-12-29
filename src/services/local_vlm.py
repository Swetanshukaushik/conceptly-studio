"""The local vision model (Qwen3-VL 8B, 4-bit, Apache-2.0) on this Mac through mlx-vlm: free and unlimited frame reviews.

  ask([{"images": [...], "prompt": "..."}]) -> [answer, ...]
  judge_frames(items, prompt_key) -> {beat: {"score", "issues"}}   same shape as frame_qa.judge_frames

Runs in its own environment (models/vlm/venv, Python 3.12) so the studio's packages never change; config qa.json -> "local_vlm".
"""
import json
import os
import re
import subprocess
from typing import Any, Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _cfg() -> Dict[str, Any]:
    from src.services.config_loader import load_json
    return {"python": "models/vlm/venv/bin/python", "model": "models/vlm/qwen3-vl-8b", "timeout_seconds": 1800, "max_tokens": 400,
            **(load_json("qa.json").get("local_vlm") or {})}


def available() -> bool:
    c = _cfg()
    return os.path.exists(os.path.join(ROOT, c["python"])) and os.path.exists(os.path.join(ROOT, c["model"], "config.json"))


def ask(items: List[Dict[str, Any]], max_tokens: int = 0) -> List[str]:
    c = _cfg()
    job = {"model": os.path.join(ROOT, c["model"]), "max_tokens": max_tokens or c["max_tokens"],
           "items": [{"images": [os.path.abspath(p) for p in it.get("images") or []], "prompt": it["prompt"]} for it in items]}
    r = subprocess.run([os.path.join(ROOT, c["python"]), "-P", os.path.join(ROOT, "src", "services", "vlm_worker.py")], input=json.dumps(job),
                       capture_output=True, text=True, timeout=c["timeout_seconds"])
    if r.returncode != 0:
        raise RuntimeError(f"local vision model failed: {(r.stderr.strip().splitlines() or ['?'])[-1][:300]}")
    return json.loads(r.stdout[r.stdout.find("{"):])["answers"]


ONE_BEAT = (
    "You review ONE beat of a short educational video for children. {shows}\n"
    "Narration during the beat: \"{narration}\"\nIt is meant to show: \"{intent}\"{must}\n"
    "Score the picture 0 to 10 for a child on a phone: is the thing being taught big, whole (not cut off at an edge), clear and "
    "real-looking, does it show what the narration says, are labels readable and not covering things, is anything floating or "
    "passing into something else? List the real problems in a few words each (at most 4). Reply with JSON only: "
    "{{\"score\": <0-10>, \"issues\": [\"...\"]}}")


def _parse(text: str) -> Dict[str, Any]:
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
    s = d.get("score")
    if not isinstance(s, (int, float)):
        n = re.search(r"\"?score\"?\s*[:=]\s*(\d+(?:\.\d+)?)", text or "")
        s = float(n.group(1)) if n else None
    return {"score": None if s is None else max(0, min(10, round(float(s)))), "issues": [str(x) for x in (d.get("issues") or [])][:4]}


def judge_frames(items: List[Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
    """One beat per question (a small model reads one picture far better than a contact sheet). items as frame_qa.judge_frames."""
    from PIL import Image
    def shows(p):
        with Image.open(p) as im:
            return "The image shows the START of the beat (left) and its END (right)." if im.width > im.height * 0.9 else "The image is one frame from the middle of the beat."
    qs = [{"images": [it["path"]], "prompt": ONE_BEAT.format(shows=shows(it["path"]), narration=it.get("narration", ""), intent=it.get("intent") or "",
                                                            must=("\nIt must clearly show: " + "; ".join(it["must_show"]) + ".") if it.get("must_show") else "")}
          for it in items]
    out = {}
    for it, a in zip(items, ask(qs)):
        r = _parse(a)
        if r["score"] is not None:
            out[it["beat"]] = r
    return out
