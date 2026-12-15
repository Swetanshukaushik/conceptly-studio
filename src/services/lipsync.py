"""Mouth shapes for the narrator from the recorded speech, with Rhubarb Lip Sync (MIT, installed in tools/rhubarb).

Rhubarb listens to the speech track and returns timed mouth shapes (A-H, X). The renderer turns them into the VRM character's
visemes and crossfades between them. English speech uses its English recogniser with the script as a hint; other languages
use its language-independent phonetic recogniser. Without Rhubarb, or if it fails, the renderer shapes the mouth from the
word timings instead, so this step never blocks a render.
"""
from __future__ import annotations

import glob
import json
import os
import subprocess
import tempfile
from typing import Any, Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def rhubarb_path() -> Optional[str]:
    hits = glob.glob(os.path.join(ROOT, "tools", "rhubarb", "*", "rhubarb"))
    return hits[0] if hits else None


def visemes(speech_wav: str, text: str = "", language: str = "en", timeout: int = 600) -> List[Dict[str, Any]]:
    """Timed mouth shapes [{t0, t1, v}] for a speech file, or [] when Rhubarb is unavailable or fails."""
    exe = rhubarb_path()
    if not exe or not os.path.exists(speech_wav):
        return []
    cmd = [exe, "-f", "json", "--extendedShapes", "GHX", "-r", "pocketSphinx" if language == "en" else "phonetic", "-q"]
    tmp, pcm = None, None
    try:
        pcm = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name   # Rhubarb reads only PCM WAV (speech files may be MP3 inside)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", speech_wav, "-ac", "1", "-ar", "16000", pcm], check=True, timeout=120)
        if text and language == "en":
            tmp = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8"); tmp.write(text); tmp.close()
            cmd += ["-d", tmp.name]
        res = subprocess.run(cmd + [pcm], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
        if res.returncode != 0:
            print(f"lipsync: rhubarb failed ({res.stderr.strip()[-200:]}); mouth follows the word timings")
            return []
        cues = json.loads(res.stdout).get("mouthCues", [])
        return [{"t0": round(c["start"], 3), "t1": round(c["end"], 3), "v": c["value"]} for c in cues]
    except Exception as e:   # never block a render on lip sync
        print(f"lipsync: {type(e).__name__}: {e}; mouth follows the word timings")
        return []
    finally:
        if tmp:
            os.unlink(tmp.name)
        if pcm and os.path.exists(pcm):
            os.unlink(pcm)


def apply(spec: Dict[str, Any], speech_wav: str, text: str = "", language: str = "en") -> int:
    """Adds `narrator.visemes` to a render spec whose narrator is a VRM character. Returns the number of cues added."""
    nr = spec.get("narrator") or {}
    if nr.get("kind") != "vrm" or nr.get("visemes"):
        return 0
    cues = visemes(speech_wav, text, language)
    if cues:
        nr["visemes"] = cues
    return len(cues)
