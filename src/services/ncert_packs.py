"""Reads the NCERT prompt packs (curriculum/ncert/**/topic.json) and turns one into the fields of a studio reel job.

The pack's own storyboard and per-model prompts are for external video generators; the local engine needs the lesson:
the core fact, the beats in order, the audience and the on-screen rules. brief() packs those into the job's
`custom_prompt` (the writer's notes, limited to 1500 characters).
"""
import json
import os
from typing import Any, Dict, Iterator, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, "curriculum", "ncert")
BRIEF_LIMIT = 1500
SUBJECT_LABEL = {"science": "Science", "maths": "Mathematics"}
# the pack's own subject_rule is for external video generators (no text in frames); the local engine draws labels and numbers itself
LOCAL_RULE = {"science": "Name the key parts with short on-screen labels, and show each term as it is introduced.",
              "maths": "Show every number and equation on screen as it is said, and keep all arithmetic exact; use objects, shapes and motion to make the idea visible."}


def iter_packs(cls: Optional[int] = None, subject: Optional[str] = None, chapter: Optional[int] = None, base: str = BASE) -> Iterator[Dict[str, Any]]:
    """Packs in class, subject, chapter, topic order, optionally narrowed. Each dict is the topic.json plus `_dir`."""
    found: List[Dict[str, Any]] = []
    for dp, _, files in os.walk(base):
        if "topic.json" not in files:
            continue
        with open(os.path.join(dp, "topic.json"), encoding="utf-8") as f:
            pack = json.load(f)
        n = pack["ncert"]
        if cls is not None and n["class"] != cls:
            continue
        if subject is not None and n["subject"] != subject:
            continue
        if chapter is not None and n["chapter_no"] != chapter:
            continue
        pack["_dir"] = dp
        found.append(pack)
    found.sort(key=lambda p: (p["ncert"]["class"], p["ncert"]["subject"], p["ncert"]["chapter_no"], p["topic"]["order"]))
    return iter(found)


def beats_of(pack: Dict[str, Any]) -> List[str]:
    """The lesson's beats in order, each once (the storyboard repeats a beat across shots)."""
    seen: List[str] = []
    for shot in pack["storyboard"]:
        if shot["beat"] not in seen:
            seen.append(shot["beat"])
    return seen


def brief(pack: Dict[str, Any], limit: int = BRIEF_LIMIT) -> str:
    n, learning = pack["ncert"], pack["learning"]
    lines = [
        f"NCERT Class {n['class']} {SUBJECT_LABEL.get(n['subject'], n['subject'])}, chapter {n['chapter_no']}: {n['chapter_title']}.",
        f"Teach exactly one idea: {learning['core_fact']}",
        "Show these steps, in this order, one visible thing at a time: " + " Then ".join(f"({i}) {b}." for i, b in enumerate(beats_of(pack), 1)),
        f"Audience: students aged {pack['audience']['age']}. {learning['narration_style']}. About {learning['narration_word_budget']} words of narration.",
        LOCAL_RULE.get(n["subject"], ""),
        "Do not add facts beyond the idea above. End with a one-line takeaway, then invite the viewer to try the quiz.",
    ]
    text = "\n".join(lines)
    if len(text) > limit:   # drop the longest step text until it fits, never cut mid-word
        steps = beats_of(pack)
        while len(text) > limit and len(" ".join(steps)) > 60:
            steps = [s[: max(20, int(len(s) * 0.85))].rsplit(" ", 1)[0] for s in steps]
            lines[2] = "Show these steps, in this order: " + " Then ".join(f"({i}) {b}." for i, b in enumerate(steps, 1))
            text = "\n".join(lines)
    return text[:limit]


def job_fields(pack: Dict[str, Any], tier: str = "FREE") -> Dict[str, Any]:
    n = pack["ncert"]
    return {"exam_type": "NCERT", "class_level": n["class"], "subject": SUBJECT_LABEL.get(n["subject"], n["subject"]), "topic_title": pack["topic"]["title"],
            "topic_id": pack["id"], "generation_tier": tier, "script_generator": "AUTO", "custom_prompt": brief(pack)}


def existing_job(db, pack: Dict[str, Any]):
    """A job already made or running for this pack, if any. A failed job does not count: it may be run again."""
    from src.models.entities import ReelJob
    return (db.query(ReelJob).filter(ReelJob.topic_id == pack["id"], ReelJob.status != "FAILED").order_by(ReelJob.created_at.desc()).first())
