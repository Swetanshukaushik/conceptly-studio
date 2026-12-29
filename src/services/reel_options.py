"""The creator's choices from the New reel form, and where the pipeline honours them.

options (stored as JSON on ReelJob.options; every key optional):
  look       "auto" or a look name (config/looks): the visual world every scene uses.
  grounding  "on" (default) | "off": the writer gets the NCERT section text for the topic and must stay within it.
  quiz       "end" (default) | "off": the last beat ends on a "pause and think" quiz card made from the reel's own quiz.
  keywords   "auto" (default) | "off": the syllabus key terms are coloured in the captions whenever they are spoken.
  camera     "auto" (default: a slight hand-held drift in photographed worlds only) | "cinematic" (everywhere) | "steady" (never).
  batch      set by the server for a whole chapter or book: {id, index, size, label, sequential}; the queue runs a sequential
             batch one reel at a time, in order (src/services/queue.py).
"""
import json
import re
from typing import Any, Dict, List, Optional

DEFAULTS = {"look": "auto", "grounding": "on", "quiz": "end", "keywords": "auto", "camera": "auto"}
CHOICES = {"grounding": {"on", "off"}, "quiz": {"end", "off"}, "keywords": {"auto", "off"}, "camera": {"auto", "cinematic", "steady"}}
SUBJECT_KEY = {"science": "science", "physics": "physics", "chemistry": "chemistry", "mathematics": "maths", "maths": "maths", "math": "maths",
               "biology": "science", "environmental science": "science", "evs": "science"}


def _clip(text: str, n: int) -> str:
    """Shorten at a word boundary with an ellipsis, never mid-word."""
    text = " ".join(str(text).split())
    if len(text) <= n:
        return text
    cut = text[: n - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return (cut or text[: n - 1]) + "…"


def clean(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Known keys with allowed values only; anything else falls back to the default."""
    from src.services.config_loader import load_looks
    out = dict(DEFAULTS)
    b = (raw or {}).get("batch")
    if isinstance(b, dict) and b.get("id"):   # set by the server for whole-chapter / whole-book requests
        out["batch"] = {"id": str(b["id"])[:40], "index": int(b.get("index", 0)), "size": int(b.get("size", 1)), "label": str(b.get("label", ""))[:120], "sequential": bool(b.get("sequential", True))}
    for k, v in (raw or {}).items():
        if k == "batch":
            continue
        v = str(v)
        if k == "look" and (v == "auto" or v in load_looks()):
            out[k] = v
        elif k in CHOICES and v in CHOICES[k]:
            out[k] = v
    return out


def clean_json(raw: Optional[Dict[str, Any]]) -> Optional[str]:
    return json.dumps(clean(raw)) if raw else None


def of(job) -> Dict[str, Any]:
    try:
        return clean(json.loads(getattr(job, "options", None) or "{}"))
    except ValueError:
        return dict(DEFAULTS)


def _pack(pack_id: Optional[str]):
    if not pack_id:
        return None
    from src.api.tools import _packs   # cached by the index's timestamp
    return _packs()["packs"].get(pack_id)


def fields_from_pack(pack_id: str, notes: Optional[str] = None) -> Dict[str, Any]:
    """Job fields for an NCERT topic pack; the creator's own notes are appended to the pack's brief. KeyError if unknown."""
    from src.services import ncert_packs
    p = _pack(pack_id)
    if not p:
        raise KeyError(pack_id)
    f = ncert_packs.job_fields(p)
    f.pop("generation_tier", None); f.pop("script_generator", None)
    if notes:
        f["custom_prompt"] = (f["custom_prompt"] + "\n\nThe creator also asks:\n" + notes)[:1500]
    return f


def grounding_notes(job) -> str:
    """The NCERT text the writer must stay within: the pack's own sections, or the best sections for a typed school topic."""
    if of(job)["grounding"] == "off":
        return ""
    from src.services import ncert_packs
    try:
        p = _pack(job.topic_id)
        if p:
            text = ncert_packs.syllabus_text(p, limit=1800)
        elif (job.exam_type or "").upper() in ("SCHOOL", "NCERT") and job.class_level:
            subj = SUBJECT_KEY.get((job.subject or "").strip().lower())
            text = ncert_packs.retrieve(job.topic_title, cls=int(job.class_level), subject=subj, k=2, limit=1800)["text"] if subj else ""
        else:
            text = ""
    except Exception as _e:   # no local corpus yet: write without it rather than fail the reel
        from src.services.errors import swallowed; swallowed("reel_options.grounding_notes", _e)
        return ""
    return ("The NCERT syllabus text for this topic (stay within it; use its level, words and examples; do not copy sentences):\n" + text) if text.strip() else ""


def look_for(job) -> Optional[str]:
    look = of(job)["look"]
    return None if look == "auto" else look


def _key_terms(job) -> List[str]:
    from src.services import ncert_packs
    p = _pack(job.topic_id)
    if p:
        return list((p.get("syllabus_context") or {}).get("key_terms") or [])
    try:
        subj = SUBJECT_KEY.get((job.subject or "").strip().lower())
        if (job.exam_type or "").upper() in ("SCHOOL", "NCERT") and job.class_level and subj:
            secs = ncert_packs.retrieve(job.topic_title, cls=int(job.class_level), subject=subj, k=2, limit=10)["sections"]
            return [t for s in secs for t in (s.get("terms") or [])]
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("reel_options._key_terms", _e)
        pass
    return []


def apply(spec: Dict[str, Any], job, quiz: Optional[Dict[str, Any]] = None) -> List[str]:
    """Applies the options to a render spec in place. Returns notes for QA (what was added or skipped, and why)."""
    from src.services.config_loader import load_looks
    o, notes, looks = of(job), [], load_looks()
    scenes = spec.get("scenes") or []
    spoken = {re.sub(r"[^a-z0-9]", "", str(w.get("w", "")).lower()) for w in spec.get("captions", [])}

    # keyword captions: syllabus key terms that are actually spoken
    if o["keywords"] == "auto" and not spec.get("keywords"):
        terms = []
        for t in _key_terms(job):
            words = [re.sub(r"[^a-z0-9]", "", w.lower()) for w in str(t).split()]
            if words and all(any(s.startswith(w[:max(4, len(w) - 2)]) for s in spoken) for w in words if len(w) >= 3) and t not in terms:
                terms.append(t)
        if terms:
            spec["keywords"] = terms[:8]; notes.append(f"keyword captions: {', '.join(spec['keywords'])}")

    # camera feel
    for sc in scenes:
        cam = sc.setdefault("camera", {})
        look = looks.get(sc.get("look") or spec.get("look")) or {}
        photographed = bool((look.get("environment") or {}).get("ground"))
        if o["camera"] == "steady":
            cam.pop("handheld", None)
        elif "handheld" not in cam and (o["camera"] == "cinematic" or photographed):
            cam["handheld"] = 0.6 if o["camera"] == "cinematic" else 0.5

    # quiz moment on the last beat, from the reel's own quiz
    if o["quiz"] == "end" and quiz and scenes:
        qs = [q for q in (quiz.get("questions") or []) if 2 <= len(q.get("options") or []) <= 4]
        last = scenes[-1]; dur = float(last["end"]) - float(last["start"])
        if not qs:
            notes.append("quiz moment skipped: the quiz has no 2-4 option question")
        elif dur < 5.5:
            notes.append(f"quiz moment skipped: the last beat is {dur:.1f} s (needs 5.5 s)")
        elif not any(ov.get("kind") == "quiz" for ov in last.get("overlays", [])):
            fits = [x for x in qs if len(x["text"]) <= 80 and all(len(op["text"]) <= 32 for op in x["options"])]   # never cut a question mid-word on screen
            t_from = float(scenes[max(0, len(scenes) - 3)].get("start", 0) or 0)
            said = " ".join(str(w.get("w", "")) for w in spec.get("captions", []) if float(w.get("t0", 0) or 0) >= t_from).lower()   # what the last three beats said
            words = lambda x: set(re.findall(r"[a-z]{3,}|\d+", x.lower()))
            near = lambda x: len(words(x["text"] + " " + " ".join(op["text"] for op in x["options"])) & words(said))   # about what the reel just showed
            q = max(fits or qs, key=lambda x: (near(x), -(len(x["text"]) + sum(len(op["text"]) for op in x["options"]))))   # then the shortest reads best on a phone
            ids = [op["id"] for op in q["options"]]
            at = round(max(0.3, dur - 5.2), 2)
            last.setdefault("overlays", [])
            last["overlays"] = [ov for ov in last["overlays"] if ov.get("anchor", "upper") not in ("top", "upper") or float(ov.get("until", dur) or dur) <= at] + [
                {"kind": "quiz", "question": _clip(q["text"], 80), "options": [_clip(op["text"], 32) for op in q["options"]], "answer": ids.index(q["correctOptionId"]) if q["correctOptionId"] in ids else 0,
                 "anchor": "top", "at": at, "reveal": round(at + 3.0, 2)}]
            notes.append(f"quiz moment on beat {last.get('beat')}: {q['text'][:60]}")
    return notes
