"""Listens to a finished reel, so audio problems are found by the studio and not by the child:
- loudness of the final video (target -14 LUFS, peaks under -1 dBTP: what phones and social apps play at);
- the music under the voice: how much quieter the pauses are than the speech (music that nearly matches the voice drowns it);
- what a listener hears: Whisper transcribes the voice with NO script hint, and script words it hears as something else are
  listed (a mispronounced Indian word, a slurred number). Words that keep failing go into config/pronunciations.json.
Pure measurement: nothing is changed. Used by scripts/audio_report.py and the batch report.
"""
import json
import os
import re
import subprocess
from typing import Any, Dict, List

TARGET_LUFS, MAX_TP, MIN_GAP_DB, MIN_HEARD = -14.0, -1.0, 12.0, 0.88


_U = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_T = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _say(d: str) -> List[str]:
    """A number as the words a voice says ("43" -> forty three; written-together forms like "fortythree" compare equal)."""
    n = int(d)
    if n < 20:
        return [_U[n]]
    if n < 100:
        return [_T[n // 10] + (_U[n % 10] if n % 10 else "")]
    return [d]


def loudness(path: str) -> Dict[str, float]:
    """Integrated loudness and true peak of a file's audio (ffmpeg loudnorm analysis)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if not m:
        return {}
    d = json.loads(m.group(0))
    return {"lufs": float(d["input_i"]), "true_peak": float(d["input_tp"])}


def music_gap(mix_wav: str, words: List[Dict[str, Any]]) -> float:
    """dB between the speech and the pauses of the final mix (pauses carry only music and effects). Bigger is clearer."""
    import numpy as np
    import wave
    with wave.open(mix_wav, "rb") as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    speech = np.zeros(len(a), dtype=bool)
    for x in words:
        t0, t1 = float(x.get("start_sec", x.get("start", 0))), float(x.get("end_sec", x.get("end", 0)))
        speech[int(t0 * sr):int(t1 * sr)] = True
    pad = int(0.15 * sr)   # keep word edges and breaths out of the pauses
    edge = np.convolve(speech.astype(np.float32), np.ones(2 * pad + 1), "same") > 0
    rms = lambda s: 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-6)
    quiet = a[~edge]
    if len(quiet) < sr // 2 or not speech.any():
        return 99.0
    return round(float(rms(a[speech]) - rms(quiet)), 1)


def heard(voice_wav: str, script: List[str], language: str = "en") -> Dict[str, Any]:
    """Blind transcription against the script: share of script words heard, and the script words heard as something else."""
    import difflib
    from src.services import word_align
    if not word_align.available():
        return {}
    import numpy as np
    with np.errstate(all="ignore"):
        segs, _ = word_align._whisper().transcribe(voice_wav, language=language, word_timestamps=False, beam_size=5, condition_on_previous_text=False)
        text = " ".join(s.text for s in segs)
    toks = lambda ws: [x for t in (word_align.norm(w) for w in ws) if t for x in (_say(t) if t.isdigit() else [t])]
    a, b = toks(script), toks(text.split())
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    got = sum(blk.size for blk in sm.get_matching_blocks())
    wrong = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "replace" and i2 - i1 <= 3:
            wrong.append((" ".join(a[i1:i2]), " ".join(b[j1:j2])))
    return {"heard": round(got / max(1, len(a)), 3), "misheard": wrong}


def check(job_folder: str, script_words: List[str]) -> Dict[str, Any]:
    """All three checks for one rendered reel folder (the mp4, speech_raw.wav, speech_meta.json)."""
    out: Dict[str, Any] = {"problems": []}
    mp4 = next((os.path.join(job_folder, f) for f in os.listdir(job_folder) if f.startswith("reel_") and f.endswith(".mp4")), None)
    if mp4:
        out.update(loudness(mp4))
        if "lufs" in out and abs(out["lufs"] - TARGET_LUFS) > 2:
            out["problems"].append(f"loudness {out['lufs']} LUFS (target {TARGET_LUFS})")
        if out.get("true_peak", -99) > MAX_TP:
            out["problems"].append(f"peaks at {out['true_peak']} dBTP (clipping risk, keep under {MAX_TP})")
    meta = os.path.join(job_folder, "speech_meta.json")
    voice_f, bgm_f = os.path.join(job_folder, "speech_raw.wav"), os.path.join(job_folder, "audio_mixed_bgm.wav")
    if os.path.exists(voice_f) and os.path.exists(bgm_f):   # the voice and the music bed as they go into the mix: how far under the voice the music sits
        v, m = loudness(voice_f).get("lufs"), loudness(bgm_f).get("lufs")
        if v is not None and m is not None:
            out["music_gap_db"] = round(v - m, 1)
    elif mp4 and os.path.exists(meta):   # no separate music file: the pauses of the final sound against its speech
        import tempfile
        wav = os.path.join(tempfile.mkdtemp(prefix="aud_"), "mix.wav")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mp4, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav])
        out["music_gap_db"] = music_gap(wav, json.load(open(meta, encoding="utf-8")).get("words") or [])
    if out.get("music_gap_db") is not None and out["music_gap_db"] < MIN_GAP_DB:
            out["problems"].append(f"music only {out['music_gap_db']} dB under the voice (keep it {MIN_GAP_DB}+ dB under)")
    voice = os.path.join(job_folder, "speech_raw.wav")
    if os.path.exists(voice) and script_words:
        h = heard(voice, script_words)
        out.update(h)
        if h and h["heard"] < MIN_HEARD:
            out["problems"].append(f"only {h['heard']:.0%} of the words were heard as written")
    return out
