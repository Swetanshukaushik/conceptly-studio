"""Everything that happens before a clip is paid for: the prompt, a free check of the motion description, and the preflight.
Nothing here calls a provider. A clip that fails any of these checks is skipped for free and the beat keeps its still."""
import re
import shutil
from typing import Any, Dict, List, Optional

from src.services.premium import style


def camera_text(shot_type: str, camera: Optional[str] = None) -> str:
    """Camera move in words the video model follows. `camera` is a key of clips.cameras (planner's choice); anything else falls back to the shot type's default."""
    c = style.cfg()["clips"]
    key = camera if camera in c["cameras"] else c["default_camera"].get(shot_type, c["default_camera"]["_"])
    return c["cameras"][key]


def build_prompt(motion: str, shot_type: str, camera: Optional[str] = None, ambient: Optional[str] = None, style_note: str = "") -> str:
    """Image-to-video prompt: the picture already defines subject, style and light, so the prompt says only what moves, how the camera
    moves, what must stay unchanged, and what must not appear (stated as things that stay true, which video models follow more reliably).
    Lines whose value is empty are left out. The wording of every line lives in config/premium.json clips.prompt_lines."""
    c = style.cfg()["clips"]
    values = {"seconds": str(c["target_seconds"]), "motion": (motion or "").strip().rstrip("."), "ambient": (ambient or "").strip().rstrip("."),
              "camera": camera_text(shot_type, camera), "style": (style_note or "").strip().rstrip(".") if c["include_style_anchor"] else ""}
    lines = []
    for line in c["prompt_lines"]:
        needed = re.findall(r"\{(\w+)\}", line)
        if any(not values.get(k) for k in needed):
            continue
        lines.append(re.sub(r"\{(\w+)\}", lambda m: values[m.group(1)], line))
    return "\n".join(lines)


def lint_motion(motion: Optional[str], ambient: Optional[str] = None) -> List[str]:
    """Free check of the planner's motion text. Returns the reasons it would probably give a bad clip (empty list = fine)."""
    lint = style.cfg()["clips"]["motion_lint"]
    text = " ".join(t for t in (motion, ambient) if t).strip()
    problems = []
    if not (motion or "").strip():
        return ["no motion described"]
    if len(text.split()) > lint["max_words"]:
        problems.append(f"too long ({len(text.split())} words; one continuous action in at most {lint['max_words']})")
    for rule in lint["rules"]:
        m = re.search(rule["pattern"], text, re.I)
        if m:
            problems.append(f"'{m.group(0)}': {rule['why']}")
    return problems


def _binary(name: str) -> Optional[str]:
    import os
    return shutil.which(name) or next((p for p in (f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}", f"/usr/bin/{name}") if os.path.exists(p)), None)


def preflight(gateway: Any, planned: int) -> List[str]:
    """Things that would make every clip fail AFTER it was paid for. Checked before the first paid call."""
    problems = []
    if not planned:
        return problems
    if not _binary("ffmpeg"):
        problems.append("ffmpeg is not installed, so a clip could not be turned into frames")
    if not _binary("ffprobe"):
        problems.append("ffprobe is not installed, so a clip's real length and cost could not be measured")
    if gateway.clip_provider is None:
        problems.append("no clip provider is configured")
    else:
        from src.services.media.providers import ClipRequest
        estimate = gateway.clip_provider.estimate(ClipRequest(b"", "image/png", ""))
        if not gateway.ledger.can_afford(estimate):
            problems.append(f"the spend cap cannot cover even one clip (${estimate:.2f} reserved per clip)")
    return problems
