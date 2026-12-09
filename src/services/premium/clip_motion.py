"""Free local check of a returned clip, run before the paid reviewer: does it hold one continuous shot, and does anything actually move?
Works on tiny grey frames, so it costs nothing. Thresholds are in config/premium.json clips.motion_check and were set on real Gemini Omni clips."""
import subprocess
from typing import Any, Dict, List

from src.services.premium import clip_prompt, style


def analyze(mp4_path: str) -> Dict[str, Any]:
    """Returns {"cuts": [seconds], "median": x, "max": x, "frames": n, "problems": [..]}; problems is empty when the clip passes."""
    import numpy as np
    c = style.cfg()["clips"]["motion_check"]
    ffmpeg = clip_prompt._binary("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    w = int(c["width"]); fps = int(c["fps"])
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", mp4_path, "-vf", f"fps={fps},scale={w}:-2,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=120, check=True).stdout
    probe = subprocess.run([ffmpeg, "-v", "error", "-i", mp4_path, "-vf", f"fps={fps},scale={w}:-2", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, timeout=60, check=True).stdout
    from PIL import Image
    import io
    h = Image.open(io.BytesIO(probe)).size[1]
    a = np.frombuffer(raw, dtype=np.uint8)
    n = len(a) // (w * h)
    if n < 3:
        return {"cuts": [], "median": 0.0, "max": 0.0, "frames": n, "problems": ["too few frames to check"]}
    frames = a[:n * w * h].reshape(n, h, w).astype(float)
    d = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2))
    median, peak = float(np.median(d)), float(d.max())
    cuts = [round((i + 1) / fps, 2) for i in range(len(d)) if d[i] > c["cut_diff"] and d[i] > c["cut_ratio"] * max(median, 0.5)]
    problems: List[str] = []
    if cuts:
        problems.append(f"cut(s) at {', '.join(str(t) + 's' for t in cuts)}: the clip is not one continuous shot")
    if median < c["frozen_median"]:
        problems.append("the picture barely moves (a frozen clip)")
    if median > c["chaotic_median"]:
        problems.append("the picture changes too much from frame to frame (flicker or smear)")
    return {"cuts": cuts, "median": round(median, 2), "max": round(peak, 2), "frames": n, "problems": problems}
