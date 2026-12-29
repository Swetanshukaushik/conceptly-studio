"""Real word timings for narration (English and Hindi): Whisper (faster-whisper, local, offline) listens to the finished
audio with the script as a hint, the script's own words are matched to the words it heard, and each script word gets the
time it was actually spoken. Words Whisper missed are placed between their matched neighbours in proportion to their length.

The script words are kept exactly (captions show what was written); only the times change. If Whisper is unavailable or
matches too little of the script, the estimated timings are kept and the reason is returned.
Config: config/local_voice.json -> "align" {enabled, model, min_match}.
"""
import difflib
import os
import re
import threading
from typing import Any, Dict, List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_model = None
_lock = threading.Lock()


def _cfg() -> Dict[str, Any]:
    from src.services.config_loader import load_json
    return {"enabled": True, "model": "models/whisper/small", "min_match": 0.6, **(load_json("local_voice.json").get("align") or {})}


def available() -> bool:
    c = _cfg()
    if not c["enabled"]:
        return False
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return False
    return os.path.isdir(os.path.join(ROOT, c["model"]))


def _whisper():
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(os.path.join(ROOT, _cfg()["model"]), device="cpu", compute_type="int8")
        return _model


def norm(w: str) -> str:
    """Comparable form of a word: lower case, letters and digits only (Devanagari kept, with its vowel signs)."""
    w = re.sub(r"[ऀ-ः़]", "", (w or "").lower())   # nasal marks, visarga and nukta: Whisper often drops them (तीलियाँ / तीलिया), so they never decide a match
    return re.sub(r"[^0-9a-zऀ-ॿ]", "", w)


def heard_words(audio_path: str, text: str, language: str = "en") -> List[Tuple[str, float, float]]:
    import numpy as np
    with np.errstate(all="ignore"):   # harmless float warnings from the mel filter on silent frames
        segs, _ = _whisper().transcribe(audio_path, language=language, word_timestamps=True, initial_prompt=text[:800],
                                    beam_size=5, condition_on_previous_text=False, vad_filter=(language == "hi"))   # long Hindi audio: the speech filter stops Whisper inventing words at the start
        segs = list(segs)
    return [(w.word.strip(), float(w.start), float(w.end)) for s in segs for w in (s.words or [])]


def align_words(script: List[str], heard: List[Tuple[str, float, float]], total: float) -> Tuple[List[Tuple[float, float]], float]:
    """Times for each script word from the heard words. Returns ([(t0, t1)], share of script words matched)."""
    a, b = [norm(w) for w in script], [norm(h[0]) for h in heard]
    times: List[Optional[Tuple[float, float]]] = [None] * len(script)
    for blk in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            if a[blk.a + k]:
                times[blk.a + k] = (heard[blk.b + k][1], heard[blk.b + k][2])
    matched = sum(1 for t in times if t) / max(1, sum(1 for w in a if w))
    # fill the gaps between anchors in proportion to word length
    i = 0
    while i < len(script):
        if times[i]:
            i += 1; continue
        j = i
        while j < len(script) and not times[j]:
            j += 1
        start = times[i - 1][1] if i > 0 else 0.0
        end = times[j][0] if j < len(script) else max(start, total)
        span = max(0.0, end - start); weights = [max(1, len(a[k])) for k in range(i, j)]; tot = sum(weights); t = start
        for k, wgt in zip(range(i, j), weights):
            d = span * wgt / tot; times[k] = (t, t + d); t += d
        i = j
    out, last = [], 0.0
    for t0, t1 in times:   # monotonic and never zero-length
        t0 = max(t0, last); t1 = max(t1, t0 + 0.05); out.append((t0, t1)); last = t1
    if total > 0 and last > total:   # never past the end of the audio
        k = total / last; out = [(t0 * k, t1 * k) for t0, t1 in out]
    return [(round(t0, 3), round(t1, 3)) for t0, t1 in out], matched


def _duration(audio_path: str) -> float:
    try:
        import wave
        with wave.open(audio_path, "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("word_align._duration", _e)
        return 0.0


def refine(words: List[Any], audio_path: str, language: str = "en") -> Tuple[List[Any], str]:
    """Replaces the times of WordTimestamp-like objects (fields word, start_sec/end_sec or start/end) with measured ones.
    Returns (words, note). On any problem the input words are returned unchanged with the reason."""
    if not words or not available():
        return words, "word alignment unavailable (estimated timings kept)"
    try:
        script = [getattr(w, "word", None) or getattr(w, "w", "") for w in words]
        text = " ".join(script)
        heard = heard_words(audio_path, text, language)
        if not heard:
            return words, "Whisper heard no words (estimated timings kept)"
        total = _duration(audio_path) or heard[-1][2]
        times, matched = align_words(script, heard, total)
        if matched < _cfg()["min_match"]:
            return words, f"only {matched:.0%} of the script was recognised (estimated timings kept)"
        s_attr = "start_sec" if hasattr(words[0], "start_sec") else "start"
        e_attr = "end_sec" if hasattr(words[0], "end_sec") else "end"
        for w, (t0, t1) in zip(words, times):
            setattr(w, s_attr, t0); setattr(w, e_attr, t1)
        return words, f"word timings measured ({matched:.0%} of words heard exactly)"
    except Exception as e:   # never fail a reel over timing
        return words, f"word alignment failed ({type(e).__name__}: {str(e)[:120]}); estimated timings kept"
