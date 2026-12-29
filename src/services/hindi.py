"""Hindi version of a finished reel: same 3D scenes, Hindi narration, captions, on-screen text and quiz, voiced by a teacher voice.

  make_hindi(job_id) -> {"video": path, ...}

1. One LLM call (the job's own script engine) writes the Hindi: each beat's narration as a teacher would say it in a Hindi-medium
   class (NCERT Hindi terms), the headline, every on-screen text (titles, callouts, labels, stickers, pop words, stats) and the quiz.
2. The narration is voiced (config/local_voice.json -> "hindi": the local Kokoro Hindi voice hm_omega, or a Microsoft voice) and its word
   timings are measured with Whisper (src/services/word_align.py).
3. The storyboard is re-timed to the Hindi narration (scenes stretch or shrink to fit), the scenes' texts are swapped, and the
   reel is rendered to reel_<id>_hi.mp4 next to the English one. Saved in script_data["hindi"].
"""
import copy
import json
import os
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from src.core.config import settings

TEXT_KEYS = ("text", "label", "question", "caption", "word", "value_label")


class _Line(BaseModel):
    beat: int
    spoken: str


class _Text(BaseModel):
    id: str
    hi: str


class _Q(BaseModel):
    text: str
    options: List[str]
    explanation: str = ""


class HindiVersion(BaseModel):
    title: str
    header: List[str] = []
    beats: List[_Line]
    texts: List[_Text] = []
    key_terms: List[str] = []
    quiz: List[_Q] = []


def _cfg() -> Dict[str, Any]:
    from src.services.config_loader import load_json
    return {"voice": "hi-IN-SwaraNeural", "rate": "-8%", "pitch": "+0Hz", **(load_json("local_voice.json").get("hindi") or {})}


def _texts(scene3d: Dict[str, Any], beat: int) -> List[Dict[str, Any]]:
    """Every on-screen string of one beat's design, with a stable id (beat.path)."""
    out = []
    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in TEXT_KEYS and isinstance(v, str) and v.strip() and not v.strip().startswith("\\"):
                    out.append({"id": f"{beat}.{path}{k}", "en": v})
                elif k == "options" and isinstance(v, list) and all(isinstance(o, str) for o in v):
                    for i, o in enumerate(v):
                        out.append({"id": f"{beat}.{path}{k}.{i}", "en": o})
                elif k not in ("latex", "lines", "asset", "id", "target", "prefab", "kind", "type", "look", "anchor"):
                    walk(v, f"{path}{k}.")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{path}{i}.")
    walk(scene3d or {}, "")
    return out


def _set(scene3d: Dict[str, Any], path: str, value: str) -> None:
    parts = path.split("."); node = scene3d
    for p in parts[:-1]:
        node = node[int(p)] if isinstance(node, list) else node[p]
    last = parts[-1]
    if isinstance(node, list): node[int(last)] = value
    else: node[last] = value


def translate(job, script: Dict[str, Any], quiz: Optional[Dict[str, Any]]) -> HindiVersion:
    from src.services.llm_factory import LLMFactory
    from src.models.schemas import ReelGenerationTier
    sb = script["storyboard"]
    beats = [{"beat": sc["scene_number"], "en": sc["spoken_line"]} for sc in sb["scenes"]]
    texts = [t for sc in sb["scenes"] for t in _texts(sc.get("scene3d") or {}, sc["scene_number"])]
    qs = [{"text": q["text"], "options": [o["text"] for o in q["options"]], "explanation": q.get("explanation", "")} for q in (quiz or {}).get("questions", [])]
    system = (
        "You are an experienced Hindi-medium school teacher and NCERT Hindi textbook editor. You turn an English teaching reel into "
        "natural spoken Hindi for Indian students, the way a warm, clear teacher explains in class: simple sentences, Devanagari script, "
        f"and the standard terms of the NCERT Hindi-medium textbooks for Class {job.class_level} (e.g. प्रकाश संश्लेषण, भिन्न, समांतर रेखाएँ). "
        "Do not translate word for word; keep every fact, number and step exactly. Keep digits, maths expressions and units as they are. "
        "Each beat's Hindi narration must say what the English beat says, at about the same length (it is spoken over the same scene). "
        "On-screen texts stay short (as short as the English). A text whose id ends in 'word' is a word flashed on screen while it is "
        "spoken: it must be a word that appears exactly in that beat's Hindi narration. Translate every id given; return them all."
    )
    user = json.dumps({"topic": job.topic_title, "class": job.class_level, "subject": job.subject, "title": script.get("title") or job.topic_title,
                       "header": sb.get("header") or [], "beats": beats, "texts": [{"id": t["id"], "en": t["en"]} for t in texts],
                       "key_terms_hint": "the 3-6 key terms of this lesson, in Hindi, exactly as they will be spoken", "quiz": qs}, ensure_ascii=False)
    tier = ReelGenerationTier(job.generation_tier) if job.generation_tier in ReelGenerationTier._value2member_map_ else ReelGenerationTier.FREE
    return LLMFactory.generate_json(system_prompt=system, user_prompt=user, response_model=HindiVersion, tier=tier,
                                    provider=job.script_generator or "CLAUDE", profile="writer")


def _kokoro_by_beat(lines: List[str], out_wav: str, cfg: Dict[str, Any]) -> list:
    """Voices each beat with Kokoro, measures its words on that short clip, and joins the clips with a short pause, shifting the
    word times by each clip's start. Returns the joined WordTimestamps; writes out_wav."""
    import wave
    from src.engines.tts.tts_engine import KokoroEngine
    gap = float(cfg.get("beat_gap", 0.25)); words, frames, params, t0 = [], [], None, 0.0
    tmp_dir = os.path.dirname(out_wav)
    for i, line in enumerate(lines):
        clip = os.path.join(tmp_dir, f"_hi_beat_{i:02d}.wav")
        ws = KokoroEngine().synthesize(line, clip, voice=cfg["voice"], lang=cfg.get("lang", "hi"), speed=cfg.get("speed", 0.95))
        with wave.open(clip, "rb") as w:
            params = params or w.getparams(); data = w.readframes(w.getnframes()); dur = w.getnframes() / float(w.getframerate())
        for x in ws:
            x.start_sec += t0; x.end_sec += t0
        words += ws; frames.append(data)
        pad = b"\x00" * int(gap * params.framerate) * params.sampwidth * params.nchannels
        frames.append(pad); t0 += dur + gap
        os.remove(clip)
    with wave.open(out_wav, "wb") as w:
        w.setparams(params); w.writeframes(b"".join(frames))
    return words


def make_hindi(job_id: str, force: bool = False, revoice: bool = False) -> Dict[str, Any]:
    from src.database.session import SessionLocal
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    from src.engines.tts.tts_engine import EdgeTTSEngine, _measured
    from src.models.entities import ReelJob
    from src.models.schemas import Storyboard
    from src.pipeline.orchestrator import PipelineOrchestrator
    from src.services import reel_options
    from src.engines.render.audio_mixer import AudioMixer
    db = SessionLocal()
    job = db.query(ReelJob).filter(ReelJob.id.like(f"{job_id}%")).first()
    if not job:
        raise KeyError(job_id)
    out_dir = os.path.join(settings.LOCAL_STORAGE_DIR, "jobs", job.id)
    out_mp4 = os.path.join(out_dir, f"reel_{job.id}_hi.mp4")
    script = json.loads(job.script_data or "{}"); quiz = json.loads(job.quiz_data or "{}")
    if not (force or revoice) and (script.get("hindi") or {}).get("video") and os.path.exists(script["hindi"]["video"]):
        return script["hindi"]
    # 1. the Hindi text (kept, so a re-render does not ask again)
    cache = os.path.join(out_dir, "hindi.json")
    if os.path.exists(cache) and (revoice or not force):   # revoice: new voice and render, same Hindi text
        hv = HindiVersion.model_validate(json.load(open(cache, encoding="utf-8")))
    else:
        hv = translate(job, script, quiz)
        json.dump(hv.model_dump(), open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    by_beat = {b.beat: b.spoken.strip() for b in hv.beats}
    missing = [sc["scene_number"] for sc in script["storyboard"]["scenes"] if not by_beat.get(sc["scene_number"])]
    if missing:
        raise RuntimeError(f"the Hindi version has no narration for beats {missing}")
    # 2. voice + measured timings
    cfg = _cfg(); raw = os.path.join(out_dir, "speech_raw_hi.wav")
    sb = Storyboard.model_validate(copy.deepcopy(script["storyboard"]))
    for sc in sb.scenes:
        sc.spoken_line = by_beat[sc.scene_number]
    text = "  ".join(sc.spoken_line for sc in sb.scenes)
    if cfg.get("engine") == "kokoro":   # local Kokoro Hindi voice (Apache-2.0): each beat voiced and timed on its own (Whisper loses its way in long Hindi audio), then joined
        words = _kokoro_by_beat([sc.spoken_line for sc in sb.scenes], raw, cfg)
    else:
        words = EdgeTTSEngine().synthesize(text, raw, voice=cfg["voice"], rate=cfg["rate"], pitch=cfg["pitch"])
    if not words:   # the Microsoft voice reports its own word timings; measure only when it gave none
        from src.engines.tts.tts_engine import GeminiTTSEngine
        import wave
        with wave.open(raw, "rb") as w:
            dur = w.getnframes() / float(w.getframerate())
        words = _measured(GeminiTTSEngine._weighted_timestamps(text, dur), raw, "hi")
    # 3. re-time scenes to the Hindi narration; swap the on-screen texts
    PipelineOrchestrator._align_storyboard_to_word_timestamps(sb, words)
    tx = {t.id: t.hi for t in hv.texts}
    for sc in sb.scenes:
        s3 = getattr(sc, "scene3d", None) or {}
        for t in _texts(s3, sc.scene_number):
            if t["id"] in tx:
                _set(s3, t["id"].split(".", 1)[1], tx[t["id"]])
    if hv.header:
        sb.header = hv.header
    mixed = os.path.join(out_dir, "audio_mixed_hi.wav")
    AudioMixer.mix_speech_and_bgm(raw, mixed, storyboard=sb)
    spec = Studio3DEngine.build_spec(sb, look=sb.style_bible, word_timestamps=words)
    from src.services import lipsync
    lipsync.apply(spec, raw, language="hi")
    hquiz = {"questions": [{"id": q0["id"], "text": hq.text, "options": [{"id": o["id"], "text": ho} for o, ho in zip(q0["options"], hq.options)],
                            "correctOptionId": q0["correctOptionId"], "explanation": hq.explanation}
                           for q0, hq in zip(quiz.get("questions", []), hv.quiz)]} if quiz.get("questions") and hv.quiz else None
    if hv.key_terms:
        spec["keywords"] = hv.key_terms[:8]
    notes = reel_options.apply(spec, job, hquiz)
    # 4. render
    info = Studio3DEngine.render_reel(spec, out_mp4, audio_path=mixed, assets_dir=os.path.join(out_dir, "assets"))
    rec = {"video": out_mp4, "title": hv.title, "voice": cfg["voice"], "words": len(words), "duration": round(words[-1].end_sec, 2) if words else 0,
           "quiz": hquiz, "key_terms": hv.key_terms, "notes": notes, "warnings": (info or {}).get("warnings", [])[:10]}
    script["hindi"] = rec; job.script_data = json.dumps(script, ensure_ascii=False); db.commit(); db.close()
    return rec
