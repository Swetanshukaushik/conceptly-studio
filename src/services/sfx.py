"""Sound design for rendered reels, synthesised locally (no sample library, so no licences): a soft whoosh on every beat change,
a gentle pop when a card or tag appears, a chime for the closing sticker, and a ticking countdown for quiz moments. Mixed well under the voice; the renderer's
loudness normalisation then levels the whole track. Settings: config/audio.json -> "sfx".
"""
import math
import os
import wave
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from src.services.config_loader import load_json

DEFAULTS = {"enabled": True, "whoosh_db": -27, "pop_db": -25, "chime_db": -23, "tick_db": -30, "clink_db": -27, "thud_db": -26, "swish_db": -31,
            "min_gap": 0.35, "object_sounds_per_beat": 4}
MONEY = ("rupee_coin", "rupee_note")


def _cfg() -> Dict[str, Any]:
    try:
        return {**DEFAULTS, **(load_json("audio.json").get("sfx") or {})}
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("sfx._cfg", _e)
        return dict(DEFAULTS)


def _db(x: float) -> float:
    return 10 ** (x / 20)


def whoosh(sr: int, dur: float = 0.5, seed: int = 1) -> np.ndarray:
    """Band-passed noise whose centre frequency sweeps up then down, with a smooth swell: an air movement, not a hit."""
    n = int(sr * dur); rng = np.random.default_rng(seed); noise = rng.standard_normal(n)
    t = np.linspace(0, 1, n); centre = 300 + 2200 * np.sin(np.pi * t) ** 1.5
    spec = np.fft.rfft(noise); freqs = np.fft.rfftfreq(n, 1 / sr)
    shaped = np.zeros(n)
    for k in range(8):   # piecewise sweep: filter 8 slices with their own band
        a, b = k * n // 8, (k + 1) * n // 8
        c = float(centre[(a + b) // 2]); band = np.exp(-((freqs - c) / (0.6 * c)) ** 2)
        shaped[a:b] = np.fft.irfft(spec * band, n)[a:b]
    env = np.sin(np.pi * t) ** 2
    out = shaped * env
    return out / (np.max(np.abs(out)) + 1e-9)


def pop(sr: int, freq: float = 880.0) -> np.ndarray:
    """A short soft bubble: a sine that glides down with a fast decay."""
    n = int(sr * 0.12); t = np.arange(n) / sr
    f = freq * (1.0 + 0.6 * np.exp(-t * 40)); phase = 2 * np.pi * np.cumsum(f) / sr
    out = np.sin(phase) * np.exp(-t * 32) * (1 - np.exp(-t * 900))
    return out / (np.max(np.abs(out)) + 1e-9)


def chime(sr: int) -> np.ndarray:
    """Two soft bell partials, a major third apart."""
    n = int(sr * 0.9); t = np.arange(n) / sr
    out = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(1046.5, 1.0, 5), (1318.5, 0.6, 6), (2093, 0.25, 9)])
    out *= (1 - np.exp(-t * 600))
    return out / (np.max(np.abs(out)) + 1e-9)


def tick(sr: int) -> np.ndarray:
    """A soft woodblock tick for a quiz countdown: a short high partial over a low knock."""
    n = int(sr * 0.06); t = np.arange(n) / sr
    out = (np.sin(2 * np.pi * 1900 * t) * 0.6 + np.sin(2 * np.pi * 620 * t)) * np.exp(-t * 90) * (1 - np.exp(-t * 2000))
    return out / (np.max(np.abs(out)) + 1e-9)


def clink(sr: int) -> np.ndarray:
    """A coin: a few bright inharmonic partials with a fast metallic decay."""
    n = int(sr * 0.35); t = np.arange(n) / sr
    out = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(3150, 1.0, 14), (4720, 0.7, 18), (6180, 0.45, 24), (2240, 0.3, 11)])
    out *= (1 - np.exp(-t * 3000))
    return out / (np.max(np.abs(out)) + 1e-9)


def thud(sr: int) -> np.ndarray:
    """Something set down on a table: a low knock with a short body."""
    n = int(sr * 0.16); t = np.arange(n) / sr
    f = 150 * (1 + 0.8 * np.exp(-t * 60)); out = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 28) * (1 - np.exp(-t * 1500))
    return out / (np.max(np.abs(out)) + 1e-9)


def swish(sr: int) -> np.ndarray:
    """A short, light whoosh for an object sliding across the scene."""
    return whoosh(sr, dur=0.28, seed=7)


def _when(v: Any, i: int = 0) -> Optional[float]:
    """A time that is a number, or simple arithmetic (a `repeat` copy's "3.0+${i}*0.25"); else None."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    if isinstance(v, str):
        e = v.replace("${i}", str(i))
        if e and all(ch in "0123456789.+-*/() " for ch in e):
            try:
                return float(eval(e, {"__builtins__": {}}, {}))   # digits and operators only
            except Exception:
                return None
    return None


def object_events(sc: Dict[str, Any]) -> List[Tuple[float, str]]:
    """Sounds for what objects do in one scene: a pop (a clink for money) as they appear, a swish when they move,
    a thud (or clink) as they land, a soft pop for a pulse, a tick for a 'no' shake. Scene-relative times."""
    out: List[Tuple[float, str]] = []
    stack = list(sc.get("objects") or [])
    while stack:
        o = stack.pop()
        if not isinstance(o, dict):
            continue
        stack += list(o.get("children") or [])
        if o.get("type") in ("label", "light", "particles", "atmosphere", "glow"):
            continue
        money = o.get("prefab") in MONEY
        for i in range(min(int(o.get("repeat") or 1), 3)):   # a row of copies sounds once or a few times, not 30
            ap = o.get("appear") or {}
            t = _when(ap.get("at"), i) if ap else None
            if t is not None and t > 0.15:
                out.append((t, "clink" if money else "pop"))
            for a in o.get("do") or []:
                if not isinstance(a, dict):
                    continue
                at, dur = _when(a.get("at", 0), i), _when(a.get("dur", 0.8), i) or 0.8
                if at is None:
                    continue
                if "move" in a or "onto" in a:
                    out += [(at, "swish"), (at + dur, "clink" if money else "thud")]
                elif "pulse" in a:
                    out.append((at, "pop"))
                elif "shake" in a:
                    out.append((at, "tick"))
    return out


def _quiz_think() -> float:
    try:
        return float(load_json("render.json").get("overlays", {}).get("quizThinkSeconds", 3))
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("sfx._quiz_think", _e)
        return 3.0


def events(spec: Dict[str, Any]) -> List[Tuple[float, str]]:
    """When each sound plays, from the render spec: beat changes, cards and tags appearing, the closing sticker."""
    out: List[Tuple[float, str]] = []
    for i, sc in enumerate(spec.get("scenes", [])):
        if i > 0:
            out.append((float(sc["start"]) - 0.2, "whoosh"))
        for o in sc.get("overlays", []):
            at = o.get("at", 0)
            if not isinstance(at, (int, float)):
                continue
            kind = o.get("kind")
            if kind in ("tag", "callout", "stat", "formula"):
                out.append((float(sc["start"]) + at, "pop"))
            elif kind == "sticker":
                out.append((float(sc["start"]) + at, "chime"))
            elif kind == "quiz":   # pop as it opens, a tick each second while the viewer thinks, a chime on the answer
                reveal = float(o.get("reveal", at + _quiz_think())); s0 = float(sc["start"])
                out.append((s0 + at, "pop"))
                k = 1.0
                while at + k < reveal - 0.3:
                    out.append((s0 + at + k, "tick")); k += 1.0
                out.append((s0 + reveal, "chime"))
        objs = sorted(object_events(sc))[: int(_cfg()["object_sounds_per_beat"])]
        out += [(float(sc["start"]) + t, k) for t, k in objs if t < float(sc["end"]) - float(sc["start"])]
    out.sort()
    gap, kept, last = _cfg()["min_gap"], [], -9.0
    for t, k in out:   # never stack sounds: a cluttered track sounds cheap
        if t - last >= gap:
            kept.append((t, k)); last = t
    return kept


def mix_into(audio_path: str, spec: Dict[str, Any], out_path: str) -> str:
    """Write audio_path plus the sound effects to out_path (16-bit WAV). Returns out_path (or audio_path when sfx are off)."""
    cfg = _cfg()
    if not cfg["enabled"]:
        return audio_path
    with wave.open(audio_path, "rb") as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        return audio_path
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32).reshape(-1, ch) / 32768.0
    bank = {"whoosh": (whoosh(sr), cfg["whoosh_db"]), "pop": (pop(sr), cfg["pop_db"]), "chime": (chime(sr), cfg["chime_db"]), "tick": (tick(sr), cfg["tick_db"]),
            "clink": (clink(sr), cfg["clink_db"]), "thud": (thud(sr), cfg["thud_db"]), "swish": (swish(sr), cfg["swish_db"])}
    for t, kind in events(spec):
        snd, db = bank[kind]; start = int(max(0.0, t) * sr)
        if start >= len(x):
            continue
        seg = snd[: len(x) - start] * _db(db)
        x[start:start + len(seg)] += seg[:, None]
    peak = float(np.max(np.abs(x)))
    if peak > 0.99:
        x *= 0.99 / peak
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    return out_path
