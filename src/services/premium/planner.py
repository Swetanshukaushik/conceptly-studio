"""Shot planner: one LLM call turns the narration beats into a shot list (image prompt, framing, camera move, tags)."""
import math
import re
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from src.services.config_loader import load_text
from src.services.premium import style


class Pin(BaseModel):
    text: str
    x: float = 0.5
    y: float = 0.5


class Shot(BaseModel):
    beat: int
    shot_type: Literal["establishing", "medium", "detail", "wide", "diagram"] = "medium"
    prompt: str
    named_people: List[str] = Field(default_factory=list)
    real_photo_query: Optional[str] = None
    motion: Literal["push_in", "pull_out", "pan_left", "pan_right", "drift_up", "drift_down"] = "push_in"
    title: Optional[str] = None
    pop_word: Optional[str] = None
    pins: List[Pin] = Field(default_factory=list)
    reuse_previous: bool = False
    formula: Optional[str] = None   # one LaTeX equation shown as a card, only when the narration of this beat says it
    formula_caption: Optional[str] = None
    stat_value: Optional[str] = None   # one headline number with its unit, only when the narration says it
    stat_label: Optional[str] = None
    clip_motion: Optional[str] = None   # Premium Video only: what moves in the picture, in one sentence; empty keeps the still
    clip_ambient: Optional[str] = None   # up to three atmospheric movements already visible in the picture (smoke, banners, dust, water)
    clip_camera: Optional[str] = None   # a key of clips.cameras in config/premium.json; empty uses the shot type's default


class ShotPlan(BaseModel):
    style_note: str = ""
    shots: List[Shot]


def _clip_text(name: str) -> str:
    c = style.cfg()["clips"]
    return load_text("prompts", name).replace("{{MAX}}", str(c["max_clips_per_reel"])).replace("{{TARGET}}", str(c["target_seconds"])).replace("{{CHOOSE}}", c["choose_rule"])


def system_prompt(pack_name: Optional[str], clips: bool = False) -> str:
    from src.services.concept_router import get_pack, pack_prompt
    pack = get_pack(pack_name)
    pack_text = f"Domain: {pack['label']}. " + pack.get("summary", "")
    extra = style.style_for(pack_name)
    pack_text += f"\nHouse style: {extra['medium']}; palette {extra['palette']}; {extra['lighting']}; {extra['era_note']}"
    text = load_text("prompts", "premium_planner.md").replace("{{PACK}}", pack_text)
    guide = _subject_guidance(pack_name)
    if guide:
        text += "\n\n" + guide
    if clips:
        text += "\n\n" + _clip_text("premium_clips.md")
    return text


def _subject_guidance(pack_name: Optional[str]) -> str:
    """Per-subject rules for pictures that stand for an idea and for the cards that carry the exact content (config/prompts/premium_packs/<pack>.md)."""
    import os
    from src.services.config_loader import CONFIG_DIR
    path = os.path.join(CONFIG_DIR, "prompts", "premium_packs", f"{pack_name or 'generic'}.md")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def enforce_figures(shots: List[Shot], beats: List[Dict[str, Any]]) -> List[str]:
    """A formula or number card may only show numbers the narration of that beat says (small numbers like coefficients are ignored); otherwise the card is dropped."""
    from src.services.config_loader import load_json
    from src.services.math_verifier import numbers_in
    floor = load_json("quality_gate.json")["figure_ignore_below"]; said = {b["beat"]: set(numbers_in(b["text"])) for b in beats}; notes: List[str] = []
    for s in shots:
        for field, label in (("formula", "formula"), ("stat_value", "number")):
            text = getattr(s, field)
            if not text:
                continue
            extra = [n for n in numbers_in(re.sub(r"\\[a-zA-Z]+", " ", text)) if n >= floor and n not in said.get(s.beat, set())]
            if extra:
                setattr(s, field, None)
                if field == "formula":
                    s.formula_caption = None
                else:
                    s.stat_label = None
                notes.append(f"beat {s.beat}: dropped the {label} card because the narration does not say {extra[0]:g}")
    return notes


def user_prompt(topic: str, subject: str, beats: List[Dict[str, Any]], clips: bool = False) -> str:
    floor = style.cfg()["clips"]["min_beat_seconds"]
    cfg = style.cfg()["clips"]
    def mark(b):   # the planner is told what the checks will accept, and which beats use nearly the whole clip (the model returns about target_seconds)
        if not clips:
            return ""
        if b["seconds"] < floor:
            return " | too short for a clip"
        return " | clip fits well" if abs(b["seconds"] - cfg["target_seconds"]) <= cfg["fit_window_seconds"] else " | clip OK"
    lines = "\n".join(f"Beat {b['beat']} | ~{b['seconds']}s{mark(b)} | \"{b['text']}\"" for b in beats)
    return f"Topic: {topic}\nSubject: {subject}\n\nPlan one shot per beat:\n{lines}"


def _word_in(text: str, word: str) -> bool:
    return bool(word) and re.search(r"(?<!\w)" + re.escape(word.strip(" .,!?").lower()) + r"(?!\w)", text.lower()) is not None


def enforce_clips(shots: List[Shot], beats: List[Dict[str, Any]], enabled: bool) -> List[str]:
    """Only plain, long-enough beats become clips, and no more than the per-reel limit (cost stays predictable). The rest keep their still."""
    cfg = style.cfg()["clips"]; secs = {b["beat"]: b["seconds"] for b in beats}; notes: List[str] = []; kept = 0
    for s in shots:
        if not s.clip_motion:
            continue
        from src.services.premium.clip_prompt import lint_motion
        bad = lint_motion(s.clip_motion, s.clip_ambient) if enabled else []
        why = ("clips are off for this tier" if not enabled else "motion text likely to give a bad clip (" + "; ".join(bad) + ")" if bad
               else "beat too short for a clip" if secs.get(s.beat, 0) < cfg["min_beat_seconds"]
               else "a shared, pinned or archive-photo beat stays a still" if (s.reuse_previous or s.pins or s.real_photo_query or s.shot_type == "diagram")
               else "clip limit reached" if kept >= cfg["max_clips_per_reel"] else "")
        if why:
            s.clip_motion = s.clip_ambient = s.clip_camera = None
            if enabled:
                notes.append(f"beat {s.beat}: no clip ({why})")
        else:
            kept += 1
    return notes


class ClipPick(BaseModel):
    beat: int
    clip_motion: str
    clip_ambient: Optional[str] = None
    clip_camera: Optional[str] = None


class ClipPass(BaseModel):
    picks: List[ClipPick] = Field(default_factory=list)


def eligible_clip_beats(shots: List[Shot], beats: List[Dict[str, Any]]) -> List[int]:
    """Beats a clip may be made for: long enough, a plain picture of its own (not a diagram, photo, pinned text or a picture a neighbour shares)."""
    floor = style.cfg()["clips"]["min_beat_seconds"]; secs = {b["beat"]: b["seconds"] for b in beats}
    out = []
    for i, s in enumerate(shots):
        shared = i + 1 < len(shots) and shots[i + 1].reuse_previous
        if secs.get(s.beat, 0) >= floor and not (s.reuse_previous or shared or s.pins or s.real_photo_query or s.shot_type == "diagram"):
            out.append(s.beat)
    return out


def plan_clip_pass(topic: str, subject: str, shots: List[Shot], beats: List[Dict[str, Any]], tier: Any, provider: str = "AUTO") -> List[str]:
    """One small call that picks clip beats and describes their motion from pictures that already exist; used when the shot plan itself came back with no
    usable clip. Fills clip fields on `shots` in place and returns notes. Nothing is generated and no picture changes."""
    from src.services.llm_factory import LLMFactory
    cfg = style.cfg()["clips"]; shot_by_beat = {s.beat: s for s in shots}
    ok = [n for n in eligible_clip_beats(shots, beats) if not shot_by_beat[n].clip_motion]   # beats that already have a clip are not asked about again
    if not ok:
        return ["no beat is long enough and plain enough for a clip"]
    by_beat = {b["beat"]: b for b in beats}
    system = _clip_text("premium_clip_pass.md") + "\n" + _clip_text("premium_clips.md")
    fit = lambda n: " | clip fits well" if abs(by_beat[n]["seconds"] - cfg["target_seconds"]) <= cfg["fit_window_seconds"] else ""
    listing = "\n".join(f"Beat {n} | ~{by_beat[n]['seconds']}s{fit(n)} | narration: \"{by_beat[n]['text']}\" | picture: {shot_by_beat[n].prompt}" for n in ok)
    try:
        plan = LLMFactory.generate_json(system_prompt=system, user_prompt=f"Topic: {topic}\nSubject: {subject}\n\nEligible beats:\n{listing}", response_model=ClipPass,
                                        tier=tier, provider=provider, profile="director")
    except Exception as e:   # a failed pick leaves the stills as they are; it is not an error for the reel
        return [f"clip pass failed ({type(e).__name__}); the pictures stay as stills"]
    for p in plan.picks:
        if p.beat in ok and not shot_by_beat[p.beat].clip_motion:
            sh = shot_by_beat[p.beat]; sh.clip_motion, sh.clip_ambient, sh.clip_camera = p.clip_motion, p.clip_ambient, p.clip_camera
    return enforce_clips(shots, beats, True)


def clean_plan(plan: ShotPlan, beats: List[Dict[str, Any]], pack_name: Optional[str], clips: bool = False) -> Dict[str, Any]:
    """Enforces the people/text policy and drops anything the narration does not support. Returns {shots, notes}."""
    by_beat = {s.beat: s for s in plan.shots}; notes: List[str] = []; shots: List[Shot] = []
    for b in beats:
        shot = by_beat.get(b["beat"])
        if shot is None:   # the planner skipped a beat: reuse the neighbouring look with the narration as the prompt
            shot = Shot(beat=b["beat"], prompt=b["text"][:300]); notes.append(f"beat {b['beat']}: no shot planned, used the narration as the prompt")
        clean = style.sanitize_prompt(shot.prompt, shot.named_people)
        shot.prompt = clean["prompt"] or b["text"][:300]
        notes += [f"beat {b['beat']}: {n}" for n in clean["notes"]]
        if shot.pop_word and not _word_in(b["text"], shot.pop_word):
            shot.pop_word = None
        shots.append(shot)
    notes += enforce_sharing(shots)
    notes += enforce_figures(shots, beats)
    notes += enforce_clips(shots, beats, clips)
    return {"shots": shots, "notes": notes}


def enforce_sharing(shots: List[Shot]) -> List[str]:
    """A still may only be shared by plain shots, and the share count is capped by config so cost stays predictable."""
    cfg = style.cfg()["sharing"]; comp = cfg["complement"]; notes: List[str] = []
    for i, s in enumerate(shots):
        prev = shots[i - 1] if i else None
        if s.reuse_previous and (prev is None or s.pins or s.real_photo_query or prev.real_photo_query or prev.pins):
            s.reuse_previous = False; notes.append(f"beat {s.beat}: cannot share the previous still, gets its own")
    limit = max(1, math.ceil(len(shots) * cfg["max_unique_fraction"]))
    for i, s in enumerate(shots):   # too many unique images: share every second plain shot, from the end of each run, until within the limit
        if sum(1 for x in shots if not x.reuse_previous) <= limit:
            break
        prev = shots[i - 1] if i else None
        if prev and not s.reuse_previous and not (s.pins or s.real_photo_query or prev.real_photo_query or prev.pins) and not prev.reuse_previous:
            s.reuse_previous = True; notes.append(f"beat {s.beat}: shares beat {prev.beat}'s still to stay within {limit} images")
    for i, s in enumerate(shots):
        if s.reuse_previous and s.motion == shots[i - 1].motion:
            s.motion = comp[s.motion]
    return notes


def plan_shots(topic: str, subject: str, beats: List[Dict[str, Any]], pack_name: Optional[str], tier: Any, provider: str = "AUTO") -> Dict[str, Any]:
    from src.services.llm_factory import LLMFactory
    from src.services.tiers import get_tier
    clips = get_tier(getattr(tier, "value", tier)).get("scene_mode") == "generated_clips" and bool(style.cfg()["clips"]["enabled"])
    plan = LLMFactory.generate_json(system_prompt=system_prompt(pack_name, clips), user_prompt=user_prompt(topic, subject, beats, clips),
                                    response_model=ShotPlan, tier=tier, provider=provider, profile="director")
    out = clean_plan(plan, beats, pack_name, clips); out["style_note"] = plan.style_note
    return out
