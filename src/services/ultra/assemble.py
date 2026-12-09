"""Turns generated footage plus a beat script into a finished 9:16 reel: narration per beat, shots stretched to the speech,
blurred-fill canvas, watermark patch, title and word-timed captions. Every size and offset comes from config/assemble.json."""
import os
import subprocess
from typing import Any, Dict, List, Optional

from src.services.config_loader import load_json


def cfg() -> Dict[str, Any]:
    return load_json("assemble.json")


def plan_beats(beats: List[Dict[str, Any]], durations: List[float]) -> List[Dict[str, Any]]:
    """Beat length = its narration plus padding; every shot of the beat is stretched by the same factor so the picture ends with the speech.
    A beat that would need more slowing than `max_slowdown` is reported, not silently stretched."""
    c, t, out = cfg(), 0.0, []
    for b, d in zip(beats, durations):
        length = d + c["pad_seconds"]
        source = sum(s["len"] for s in b["segments"])
        factor = length / source
        out.append({"start": t, "length": length, "factor": factor,
                    "warning": None if c["min_speedup"] <= factor <= c["max_slowdown"] else f"footage {source:.1f}s stretched x{factor:.2f} to fit {length:.1f}s of narration"})
        t += length
    return out


def caption_chunks(words: List[Dict[str, Any]], offset: float, end: float, per: Optional[int] = None) -> List[Dict[str, Any]]:
    """Groups the beat's timed words into short caption cards; each card shows from its first word until the next card starts."""
    per = per or cfg()["captions"]["words_per_chunk"]
    out = []
    for k in range(0, len(words), per):
        ch = words[k:k + per]
        nxt = offset + words[k + per]["start_sec"] if k + per < len(words) else end
        out.append({"text": " ".join(w["word"] for w in ch), "start": offset + ch[0]["start_sec"], "end": nxt})
    return out


def _wrap(draw, text, font, width):
    lines, cur = [], ""
    for w in text.split():
        if draw.textlength((cur + " " + w).strip(), font=font) <= width:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur); cur = w
    return lines + [cur]


def text_card(text: str, size: int, y: int, color, stroke: int, margin: int, path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont
    c = cfg(); w, h = c["canvas"]["width"], c["canvas"]["height"]
    font = ImageFont.truetype(c["font"], size)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    lines = _wrap(d, text, font, w - 2 * margin); lh = size + 12; y0 = y - lh * len(lines) // 2
    for n, ln in enumerate(lines):
        d.text(((w - d.textlength(ln, font=font)) / 2, y0 + n * lh), ln, font=font, fill=tuple(color), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    im.save(path)


def _run(*args: str) -> None:
    subprocess.run(args, check=True)


def assemble_reel(spec: Dict[str, Any], out_path: str, work_dir: str, tts: Any = None) -> Dict[str, Any]:
    """spec = {"footage": path, "title": str, "tier": "ultra", "beats": [{"text": str, "segments": [{"start": s, "len": s, "zoom": bool}]}]}.
    Returns {"path", "seconds", "warnings", "voice"}."""
    import wave
    c = cfg(); cv = c["canvas"]; W, H = cv["width"], cv["height"]
    os.makedirs(work_dir, exist_ok=True)
    if tts is None:
        from src.engines.tts.tts_engine import TTSFactory
        tts = TTSFactory.get_engine(spec.get("tier", "ultra"))
    words, durations, audio = [], [], []
    for i, b in enumerate(spec["beats"]):
        p = os.path.join(work_dir, f"voice{i}.wav")
        words.append([w.model_dump() if hasattr(w, "model_dump") else w for w in tts.synthesize(b["text"], p)])
        with wave.open(p) as wf:
            durations.append(wf.getnframes() / wf.getframerate())
        audio.append(p)
    plan = plan_beats(spec["beats"], durations)

    wm = c["watermark"]; segs = []
    for i, (b, pl) in enumerate(zip(spec["beats"], plan)):
        parts = []
        for j, s in enumerate(b["segments"]):
            part = os.path.join(work_dir, f"shot{i}_{j}.mp4"); span = s["len"] * pl["factor"]
            zoom = f",crop=iw/{c['zoom_crop']}:ih/{c['zoom_crop']},scale={1280}:{720}" if s.get("zoom") else ""
            _run("ffmpeg", "-v", "error", "-y", "-ss", str(s["start"]), "-t", str(s["len"]), "-i", spec["footage"], "-an",
                 "-vf", f"delogo=x={wm['x']}:y={wm['y']}:w={wm['w']}:h={wm['h']}{zoom},setpts={pl['factor']:.4f}*PTS,fps={cv['fps']}",
                 "-t", f"{span:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", part)
            parts.append(part)
        lst = os.path.join(work_dir, f"beat{i}.txt")
        with open(lst, "w") as fh:
            fh.writelines(f"file '{os.path.abspath(x)}'\n" for x in parts)
        seg = os.path.join(work_dir, f"seg{i}.mp4")
        fc = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur={cv['blur']},eq=brightness={cv['dim']}[bg];"
              f"[b]scale={W}:-2[fg];[bg][fg]overlay=0:(H-h)/2+{cv['video_offset_y']}[v];"
              f"[1:a]apad,atrim=0:{pl['length']:.3f},aformat=sample_rates=44100:channel_layouts=stereo[a]")
        _run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", audio[i], "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
             "-t", f"{pl['length']:.3f}", "-r", str(cv["fps"]), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-c:a", "aac", seg)
        segs.append(seg)
    joined = os.path.join(work_dir, "joined.mp4")
    with open(os.path.join(work_dir, "all.txt"), "w") as fh:
        fh.writelines(f"file '{os.path.abspath(x)}'\n" for x in segs)
    _run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(work_dir, "all.txt"), "-c", "copy", joined)

    tc, cc = c["title"], c["captions"]
    cards = [{"png": os.path.join(work_dir, "title.png"), "start": None, "end": None}]
    text_card(spec["title"], tc["font_size"], tc["y"], tc["color"], tc["stroke"], cc["side_margin"], cards[0]["png"])
    for b, pl, wd in zip(spec["beats"], plan, words):
        for ch in caption_chunks(wd, pl["start"], pl["start"] + pl["length"]):
            png = os.path.join(work_dir, f"cap{len(cards)}.png")
            text_card(ch["text"], cc["font_size"], cc["y"], cc["color"], cc["stroke"], cc["side_margin"], png)
            cards.append({"png": png, "start": ch["start"], "end": ch["end"]})
    inputs, flt, last = ["-i", joined], [], "0:v"
    for n, k in enumerate(cards, start=1):
        inputs += ["-i", k["png"]]
        en = "" if k["start"] is None else f":enable='between(t,{k['start']:.2f},{k['end']:.2f})'"
        flt.append(f"[{last}][{n}:v]overlay=0:0{en}[o{n}]"); last = f"o{n}"
    _run("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(flt), "-map", f"[{last}]", "-map", "0:a", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", str(c["crf"]), "-c:a", "copy", "-movflags", "+faststart", out_path)
    return {"path": out_path, "seconds": round(sum(p["length"] for p in plan), 2), "warnings": [p["warning"] for p in plan if p["warning"]],
            "voice": type(tts).__name__}
