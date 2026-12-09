"""Premium visual director: plan shots, produce stills under the spend cap, compose studio3d scenes, check facts, report cost."""
import copy
import hashlib
import json
import os
from typing import Any, Callable, Dict, List, Optional

from src.agents.scene3d_director import Scene3DDirector
from src.models.schemas import ReelScript, SceneBeat, Storyboard
from src.services.config_loader import load_json
from src.services.media.providers import MediaGateway, new_gateway
from src.services.premium import clips as clips_mod, composer, facts, planner, stills, style
from src.services.premium.planner import Shot

CHECKPOINT = "premium_checkpoint.json"


class Checkpoint:
    """Saves the shot plan and every finished still next to the job, so a rerun after a failure keeps all finished work
    and only plans/produces what is missing. Valid only for the same narration and domain pack."""

    def __init__(self, job_dir: str, beats: List[Dict[str, Any]], pack: str):
        self.path = os.path.join(job_dir, CHECKPOINT)
        self.key = hashlib.sha1(("|".join(b["text"] for b in beats) + "#" + str(pack)).encode()).hexdigest()[:16]
        self.data: Dict[str, Any] = {"key": self.key, "plan": None, "results": {}}
        try:
            with open(self.path, encoding="utf-8") as f:
                old = json.load(f)
            if old.get("key") == self.key:
                self.data = old
        except (OSError, ValueError):
            pass

    @property
    def plan(self) -> Optional[Dict[str, Any]]:
        saved = self.data.get("plan")
        return {"style_note": saved["style_note"], "notes": saved.get("notes", []), "shots": [Shot(**s) for s in saved["shots"]]} if saved else None

    @property
    def results(self) -> Dict[int, Dict[str, Any]]:
        return {int(k): v for k, v in self.data["results"].items()}

    def save_plan(self, plan: Dict[str, Any]) -> None:
        self.data["plan"] = {"style_note": plan.get("style_note", ""), "notes": plan.get("notes", []), "shots": [s.model_dump() for s in plan["shots"]]}
        self._write()

    def stage(self, name: str, key: str) -> Optional[Any]:
        """A finished paid stage (consistency review, fact check) saved for this exact input, or None."""
        saved = self.data.get("stages", {}).get(name)
        return saved["value"] if saved and saved.get("key") == key else None

    def save_stage(self, name: str, key: str, value: Any) -> None:
        self.data.setdefault("stages", {})[name] = {"key": key, "value": value}
        self._write()

    def save_result(self, beat: int, result: Dict[str, Any]) -> None:
        self.data["results"][str(beat)] = result
        self._write()

    def _write(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f)
        os.replace(tmp, self.path)


def direct_premium_storyboard(script: ReelScript, subject: str, class_level: Optional[int], exam_type: str, assets_dir: str, tier: Any, provider: str, route: Dict[str, Any], **kw) -> Dict[str, Any]:
    """Returns {"storyboard": Storyboard, "premium": record}. The tier's own settings (clip limit and rules) apply for the whole run."""
    with style.tier_scope(tier):
        return _direct(script, subject, class_level, exam_type, assets_dir, tier, provider, route, **kw)


def _in_tier(fn):
    """The later actions on a stored job (retry a clip, approve held clips) run under the tier the job was made with."""
    import functools

    @functools.wraps(fn)
    def run(storyboard, premium, *a, **k):
        with style.tier_scope(premium.get("tier") or "premium_video"):
            return fn(storyboard, premium, *a, **k)
    return run


def _direct(script: ReelScript, subject: str, class_level: Optional[int], exam_type: str, assets_dir: str, tier: Any, provider: str,
                              route: Dict[str, Any], gateway: Optional[MediaGateway] = None, planner_fn: Optional[Callable] = None,
                              judge: Optional[Callable] = None, resolver: Optional[Callable] = None, fact_fn: Optional[Callable] = None,
                              judge_sheet: Optional[Callable] = None, cache: Any = "default", checkpoint: bool = True, clip_judge: Optional[Callable] = None, clip_pass_fn: Optional[Callable] = None) -> Dict[str, Any]:
    """Returns {"storyboard": Storyboard, "premium": record}. The record is stored with the job: cost report, image sources, reviews, facts."""
    from src.services.tiers import get_tier
    beats = Scene3DDirector.split_beats(script, wps=load_json("pacing.json")["tiers"]["premium"]["words_per_second"])
    pack = route["pack"]
    tier_cfg = get_tier(getattr(tier, "value", tier))
    clips_on = tier_cfg.get("scene_mode") == "generated_clips" and bool(style.cfg()["clips"]["enabled"])
    hold = clips_on and bool(style.cfg()["clips"].get("hold"))   # plan and make the stills, show the clip plan and its price, and pay for clips only when asked
    gateway = gateway or new_gateway(tier_cfg["cost_cap_usd"], clips=clips_on)
    ckpt = Checkpoint(os.path.dirname(assets_dir) or ".", beats, pack) if checkpoint else None
    earlier = copy.deepcopy(ckpt.results) if ckpt else {}   # what a failed run already finished, before this run touches it
    plan = ckpt.plan if ckpt else None
    if not plan:   # the plan is one paid call; after a failure later in the stage it is reused, not re-asked
        plan = (planner_fn or planner.plan_shots)(script.topic_title, subject, beats, pack, tier, provider)
        if ckpt:
            ckpt.save_plan(plan)
    shots = plan["shots"]
    if clips_on and not any(s.clip_motion for s in shots):   # the shot plan chose no usable clip beat: one small call picks them from what exists, before any picture is paid for
        _fill_clip_plan(ckpt, plan, beats, script.topic_title, subject, tier, provider, clip_pass_fn)
    if clips_on and style.cfg()["clips"].get("fill_all") and any(not s.clip_motion for s in shots if s.beat in planner.eligible_clip_beats(shots, beats)):
        _fill_clip_plan(ckpt, plan, beats, script.topic_title, subject, tier, provider, clip_pass_fn, key="fill_all")   # a tier that wants motion on every beat asks once for the rest
    results = stills.produce_stills(shots, beats, pack, gateway, assets_dir, judge=judge, resolver=resolver, topic=script.topic_title, cache=cache,
                                    prior=earlier, on_result=ckpt.save_result if ckpt else None)
    if clips_on and not hold:   # a few beats become video; each clip starts from its accepted still and falls back to it on any problem
        if cache == "default":
            from src.services.media.cache import default_cache
            cache = default_cache()
        clips_mod.produce_clips(shots, results, beats, gateway, assets_dir, judge=clip_judge, cache=cache, prior=earlier, on_result=ckpt.save_result if ckpt else None,
                                style_note=plan.get("style_note", ""))

    scenes, qa_notes, t = [], list(plan.get("notes", [])), 0.0
    shot_by_beat = {s.beat: s for s in shots}
    for b in beats:
        shot, still = shot_by_beat[b["beat"]], results[b["beat"]]
        backdrop = None
        if still.get("src") and still.get("aspect") and abs(still["aspect"] - style.cfg()["plane"]["aspect"]) >= 0.08:
            backdrop = composer.make_backdrop(assets_dir, still["src"])
        scene3d = composer.compose_scene(shot, still, b, backdrop=backdrop)
        scenes.append(SceneBeat(scene_number=b["beat"], act_number=b["act"], start_sec=t, end_sec=t + b["seconds"], spoken_line=b["text"],
                                visual_prompt=shot.prompt, style_bible=style.style_for(pack)["look"], scene3d=scene3d))
        t += b["seconds"]
        if still.get("shared_with"):
            pass
        elif still["source"] in ("archive_fallback", "none"):
            qa_notes.append(f"beat {b['beat']}: {still.get('note') or 'no generated image'}")
        elif still.get("score") is not None and still["score"] < style.cfg()["judge"]["min_score"]:
            qa_notes.append(f"beat {b['beat']}: generated image scored {still['score']}/10 after one retry: {'; '.join(still['issues'])}")

    for b in beats:   # clips that were planned but did not happen are said plainly
        if results[b["beat"]].get("clip_note") and shot_by_beat[b["beat"]].clip_motion:
            qa_notes.append(f"beat {b['beat']}: {results[b['beat']]['clip_note']}")
    gen_paths = [os.path.join(assets_dir, r["src"]) for r in results.values() if r["source"] == "generated" and r.get("src")]
    narration = " ".join(b["text"] for b in beats)
    sheet_key = hashlib.sha1("|".join(f"{b}:{r.get('src')}:{r.get('score')}" for b, r in sorted(results.items()) if r["source"] == "generated").encode()).hexdigest()[:16]
    consistency = ckpt.stage("consistency", sheet_key) if ckpt and gen_paths else None   # a paid review already done for exactly these pictures is not asked again
    if consistency is None:
        consistency = stills.consistency_review(gen_paths, os.path.join(os.path.dirname(assets_dir) or ".", "stills_sheet.jpg"), judge_sheet) if gen_paths else {"score": None, "issues": [], "note": "no generated images"}
        if ckpt and gen_paths:
            ckpt.save_stage("consistency", sheet_key, consistency)
    fact_key = hashlib.sha1((script.topic_title + "|" + narration).encode()).hexdigest()[:16]
    fact_report = ckpt.stage("facts", fact_key) if ckpt else None
    if fact_report is None:
        fact_report = (fact_fn or facts.verify_narration)(narration, script.topic_title, subject, tier=tier, provider=provider) if fact_fn or load_json("premium.json").get("facts") else {}
        if ckpt and fact_report:
            ckpt.save_stage("facts", fact_key, fact_report)

    counts = {k: sum(1 for r in results.values() if r["source"] == k and not r.get("shared_with")) for k in ("generated", "archive", "archive_fallback", "none")}
    counts["shared"] = sum(1 for r in results.values() if r.get("shared_with"))
    record = {
        "style_note": plan.get("style_note", ""), "pack": pack, "shots": len(shots), "images": counts,
        "per_beat": {str(k): {kk: vv for kk, vv in v.items() if kk != "src"} for k, v in results.items()},
        "consistency": consistency, "facts": fact_report, "cost": gateway.ledger.to_dict(), "policy_notes": plan.get("notes", []), "tier": tier_cfg["key"],
    }
    if clips_on:
        planned = [sh for sh in shots if sh.clip_motion]; got = [r["clip"] for r in results.values() if r.get("clip")]
        if hold:
            record["clips"] = {"planned": len(planned), "made": 0, "seconds": 0.0, "cost_usd": 0.0, "held": True, "estimate_usd": clips_mod.estimate_usd(len(planned)),
                               "beats": [{"beat": sh.beat, "motion": sh.clip_motion, "ambient": sh.clip_ambient, "camera": sh.clip_camera} for sh in planned],
                               "notes": ["Clips are on hold: nothing has been paid for yet. Approve them to generate the clips from the accepted pictures."]}
        else:
            record["clips"] = {"planned": len(planned), "made": len(got), "seconds": round(sum(c["seconds"] for c in got), 1), "cost_usd": round(sum(c.get("cost_usd", 0) for c in got), 4),
                           "calibration": [{"beat": b, **{k: v for k, v in r["clip"].items() if k in ("returned_seconds", "reserved_usd", "cost_usd")}} for b, r in sorted(results.items()) if r.get("clip") and r["clip"].get("returned_seconds") is not None],
                           "notes": [results[sh.beat]["clip_note"] for sh in planned if results[sh.beat].get("clip_note")]}
    for e in record["cost"]["entries"]:
        e.pop("token", None)
    storyboard = Storyboard(topic_title=script.topic_title, total_scenes=len(scenes), style_bible=style.style_for(pack)["look"], layout="full",
                            header=None, qa=qa_notes or None, route=route, scenes=scenes)
    return {"storyboard": storyboard, "premium": record}


def _fill_clip_plan(ckpt: Optional["Checkpoint"], plan: Dict[str, Any], beats: List[Dict[str, Any]], topic: str, subject: str, tier: Any, provider: str,
                    fn: Optional[Callable] = None, key: str = "v1") -> List[str]:
    """Asks for clip beats once per job and kind (even when it picks none), saves the result in the shot plan and returns the notes."""
    if ckpt and ckpt.stage("clip_pass", key) is not None:
        return []
    notes = (fn or planner.plan_clip_pass)(topic, subject, plan["shots"], beats, tier, provider)
    plan["notes"] = list(plan.get("notes", [])) + notes
    if ckpt:
        ckpt.save_plan(plan)
        ckpt.save_stage("clip_pass", key, {"picked": sum(1 for s in plan["shots"] if s.clip_motion)})
    return notes


@_in_tier
def plan_clips_for_job(storyboard: Dict[str, Any], premium: Dict[str, Any], assets_dir: str, tier: Any = "premium_video", provider: str = "AUTO",
                       clip_pass_fn: Optional[Callable] = None) -> List[int]:
    """For a job whose plan has no clips: picks the beats from the pictures already made (one small call, nothing generated) and updates the clip plan
    and its price in the stored record. Returns the beats now planned."""
    beats = _beats_of(storyboard)
    pack = (storyboard.get("route") or {}).get("pack") or premium.get("pack")
    ckpt = Checkpoint(os.path.dirname(assets_dir) or ".", beats, pack)
    plan = ckpt.plan
    if not plan:
        raise ValueError("This job has no saved shot plan; it cannot plan clips.")
    if not any(s.clip_motion for s in plan["shots"]):
        _fill_clip_plan(ckpt, plan, beats, storyboard.get("topic_title", ""), premium.get("subject", ""), tier, provider, clip_pass_fn)
    planned = [s for s in plan["shots"] if s.clip_motion]
    done = {int(k) for k, v in (premium.get("per_beat") or {}).items() if v.get("clip")}
    old = premium.get("clips", {})
    waiting = [s for s in planned if s.beat not in done]
    premium["clips"] = {**old, "planned": len(planned), "estimate_usd": clips_mod.estimate_usd(len(waiting)),
                        "beats": [{"beat": s.beat, "motion": s.clip_motion, "ambient": s.clip_ambient, "camera": s.clip_camera} for s in planned],
                        "notes": [n for n in plan.get("notes", []) if "clip" in n]}
    return [s.beat for s in planned]


def _merge_cost(premium: Dict[str, Any], ledger: Any) -> None:
    """Adds what a later, separate action spent to the job's stored cost report, so the report always shows the whole reel."""
    add, cost = ledger.to_dict(), premium.setdefault("cost", {"cap_usd": ledger.cap_usd, "spent_usd": 0.0, "calls": 0, "cache_hits": 0, "failed_calls": 0, "by_kind": {}, "entries": []})
    for e in add["entries"]:
        e.pop("token", None)
    cost["spent_usd"] = round(cost.get("spent_usd", 0.0) + add["spent_usd"], 6)
    for k in ("calls", "cache_hits", "failed_calls"):
        cost[k] = cost.get(k, 0) + add[k]
    for kind, usd in add["by_kind"].items():
        cost.setdefault("by_kind", {})[kind] = round(cost["by_kind"].get(kind, 0.0) + usd, 6)
    cost["entries"] = list(cost.get("entries", [])) + add["entries"]
    cost["remaining_usd"] = round(max(0.0, cost.get("cap_usd", 0.0) - cost["spent_usd"]), 6)


def _remaining_cap(premium: Dict[str, Any], tier_key: str) -> float:
    from src.services.tiers import get_tier
    return max(0.0, float(get_tier(tier_key)["cost_cap_usd"]) - float((premium.get("cost") or {}).get("spent_usd", 0.0)))


def _recompose(storyboard: Dict[str, Any], premium: Dict[str, Any], shots: List[Any], results: Dict[int, Dict[str, Any]], beats: List[Dict[str, Any]], assets_dir: str, only: List[int]) -> None:
    """Puts the new clips into the stored scenes and updates the per-beat record and clip totals in place."""
    scenes = {s["scene_number"]: s for s in storyboard["scenes"]}
    by_beat = {b["beat"]: b for b in beats}
    shot_by_beat = {s.beat: s for s in shots}
    for n in only:
        res = results[n]
        backdrop = None
        if res.get("src") and res.get("aspect") and abs(res["aspect"] - style.cfg()["plane"]["aspect"]) >= 0.08:
            backdrop = composer.make_backdrop(assets_dir, res["src"])
        scenes[n]["scene3d"] = composer.compose_scene(shot_by_beat[n], res, by_beat[n], backdrop=backdrop)
        premium.setdefault("per_beat", {})[str(n)] = {k: v for k, v in res.items() if k != "src"}
    got = [v["clip"] for v in premium["per_beat"].values() if v.get("clip")]
    old = premium.get("clips", {})
    waiting = [b for b in old.get("beats", []) if not (premium["per_beat"].get(str(b["beat"])) or {}).get("clip")]   # clips planned but not paid for yet stay on hold
    premium["clips"] = {**{k: v for k, v in old.items() if k not in ("held", "estimate_usd")}, "made": len(got), "seconds": round(sum(c["seconds"] for c in got), 1),
                        "cost_usd": round(sum(c.get("cost_usd", 0) for c in got), 4),
                        "notes": [v["clip_note"] for v in premium["per_beat"].values() if v.get("clip_note")]}
    if old.get("held") and waiting:
        premium["clips"].update({"held": True, "estimate_usd": clips_mod.estimate_usd(len(waiting))})


def _beats_of(storyboard: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [{"beat": s["scene_number"], "act": s.get("act_number", 1), "text": s["spoken_line"], "seconds": float(s["end_sec"]) - float(s["start_sec"])} for s in storyboard["scenes"]]


@_in_tier
def make_held_clips(storyboard: Dict[str, Any], premium: Dict[str, Any], assets_dir: str, gateway: Optional[MediaGateway] = None, judge: Optional[Callable] = None,
                    cache: Any = "default") -> List[int]:
    """Pays for the clips a held run planned, once, from the stills it already made: nothing earlier is asked again. Beats that already have a clip
    are left alone. The job's cap covers stills and clips together. Returns the beats that now have a clip."""
    from src.services.tiers import get_tier
    beats = _beats_of(storyboard)
    pack = (storyboard.get("route") or {}).get("pack") or premium.get("pack")
    ckpt = Checkpoint(os.path.dirname(assets_dir) or ".", beats, pack)
    plan = ckpt.plan
    if not plan:
        raise ValueError("This job has no saved shot plan; it cannot make clips.")
    todo = [s for s in plan["shots"] if s.clip_motion and not (ckpt.results.get(s.beat) or {}).get("clip")]
    if not todo:
        return []
    if cache == "default":
        from src.services.media.cache import default_cache
        cache = default_cache()
    gateway = gateway or new_gateway(_remaining_cap(premium, premium.get("tier") or "premium_video"), clips=True)
    results = ckpt.results
    prior = copy.deepcopy(results)
    clips_mod.produce_clips(todo, results, beats, gateway, assets_dir, judge=judge, cache=cache, prior=prior, on_result=ckpt.save_result, style_note=plan.get("style_note", ""))
    _recompose(storyboard, premium, plan["shots"], results, beats, assets_dir, [s.beat for s in todo])
    premium["clips"]["calibration"] = [{"beat": b, **{k: v for k, v in r["clip"].items() if k in ("returned_seconds", "reserved_usd", "cost_usd")}}
                                       for b, r in sorted(results.items()) if r.get("clip") and r["clip"].get("returned_seconds") is not None]
    _merge_cost(premium, gateway.ledger)
    return [s.beat for s in todo if results[s.beat].get("clip")]


@_in_tier
def regenerate_beat_still(storyboard: Dict[str, Any], premium: Dict[str, Any], beat: int, assets_dir: str, new_prompt: Optional[str] = None,
                          gateway: Optional[MediaGateway] = None, judge: Optional[Callable] = None, resolver: Optional[Callable] = None) -> List[int]:
    """Redoes the still of one beat (and the beats that share it) from the saved shot plan, composes only those scenes again and
    updates the stored storyboard and cost record in place. Nothing else is touched. Returns the beats that changed."""
    from src.services.tiers import get_tier
    scenes = {s["scene_number"]: s for s in storyboard["scenes"]}
    beats = [{"beat": s["scene_number"], "act": s.get("act_number", 1), "text": s["spoken_line"], "seconds": float(s["end_sec"]) - float(s["start_sec"])}
             for s in storyboard["scenes"]]
    pack = (storyboard.get("route") or {}).get("pack") or premium.get("pack")
    plan = Checkpoint(os.path.dirname(assets_dir) or ".", beats, pack).plan
    if not plan:
        raise ValueError("This job has no saved shot plan; it cannot redo a single image.")
    shots = plan["shots"]
    idx = next((i for i, s in enumerate(shots) if s.beat == beat), None)
    if idx is None:
        raise ValueError(f"Beat {beat} is not in the shot plan.")
    group = [shots[idx]]
    for nxt in shots[idx + 1:]:
        if not nxt.reuse_previous:
            break
        group.append(nxt)
    first = group[0].model_copy(update={"reuse_previous": False, **({"prompt": new_prompt} if new_prompt else {})})
    group[0] = first
    gateway = gateway or new_gateway(get_tier("premium")["cost_cap_usd"])
    by_beat = {b["beat"]: b for b in beats}
    earlier = Checkpoint(os.path.dirname(assets_dir) or ".", beats, pack).results
    had_clip = [s.beat for s in group if (earlier.get(s.beat) or {}).get("clip")]   # a clip was made from the old picture, so it cannot stay on the new one
    results = stills.produce_stills(group, [by_beat[s.beat] for s in group], pack, gateway, assets_dir, judge=judge, resolver=resolver,
                                    topic=storyboard.get("topic_title", ""), cache=None, allow_hero=False)
    ckpt = Checkpoint(os.path.dirname(assets_dir) or ".", beats, pack)
    for s in group:
        still, b = results[s.beat], by_beat[s.beat]
        backdrop = None
        if still.get("src") and still.get("aspect") and abs(still["aspect"] - style.cfg()["plane"]["aspect"]) >= 0.08:
            backdrop = composer.make_backdrop(assets_dir, still["src"])
        scenes[s.beat]["scene3d"] = composer.compose_scene(s, still, b, backdrop=backdrop)
        scenes[s.beat]["visual_prompt"] = s.prompt
        premium.setdefault("per_beat", {})[str(s.beat)] = {k: v for k, v in still.items() if k != "src"}
        ckpt.save_result(s.beat, still)
    if new_prompt:
        plan["shots"][idx] = first
        ckpt.save_plan(plan)
    spent = round(gateway.ledger.spent, 6)
    _merge_cost(premium, gateway.ledger)
    entry = {"beat": beat, "cost_usd": spent}
    if had_clip:   # said plainly: the picture changed, so the clip is gone and a new one is a separate, paid choice
        entry["dropped_clips"] = had_clip
        got = [v["clip"] for v in premium["per_beat"].values() if v.get("clip")]
        premium["clips"] = {**premium.get("clips", {}), "made": len(got), "seconds": round(sum(c["seconds"] for c in got), 1), "cost_usd": round(sum(c.get("cost_usd", 0) for c in got), 4)}
    premium["regenerated"] = list(premium.get("regenerated", [])) + [entry]
    return [s.beat for s in group]


@_in_tier
def regenerate_beat_clip(storyboard: Dict[str, Any], premium: Dict[str, Any], beat: int, assets_dir: str, new_motion: Optional[str] = None, force: bool = False,
                         gateway: Optional[MediaGateway] = None, judge: Optional[Callable] = None, cache: Any = "default") -> bool:
    """Redoes only the clip of one beat, from its already accepted still. A clip that is finished and unchanged costs nothing; `force` asks the
    model for a new take (one clip is paid for). A clip the reviewer rejected earlier is retried here, since asking is the explicit choice.
    Updates the stored scene, per-beat record and clip totals in place. Returns True when the beat now has a clip."""
    from src.services.tiers import get_tier
    scenes = {s["scene_number"]: s for s in storyboard["scenes"]}
    beats = [{"beat": s["scene_number"], "act": s.get("act_number", 1), "text": s["spoken_line"], "seconds": float(s["end_sec"]) - float(s["start_sec"])} for s in storyboard["scenes"]]
    pack = (storyboard.get("route") or {}).get("pack") or premium.get("pack")
    ckpt = Checkpoint(os.path.dirname(assets_dir) or ".", beats, pack)
    plan = ckpt.plan
    if not plan:
        raise ValueError("This job has no saved shot plan; it cannot redo a single clip.")
    shot = next((s for s in plan["shots"] if s.beat == beat), None)
    still = ckpt.results.get(beat)
    if shot is None or still is None:
        raise ValueError(f"Beat {beat} is not in the shot plan.")
    if new_motion:
        shot.clip_motion = new_motion
    if not shot.clip_motion:
        raise ValueError(f"Beat {beat} has no clip motion; give one to make a clip.")
    if cache == "default":
        from src.services.media.cache import default_cache
        cache = default_cache()
    prior = {beat: copy.deepcopy(still)} if not force else None   # the working result is edited in place, so the earlier one is kept apart
    gateway = gateway or new_gateway(_remaining_cap(premium, premium.get("tier") or "premium_video"), clips=True)
    by_beat = {b["beat"]: b for b in beats}
    out = clips_mod.produce_clips([shot], {beat: still}, [by_beat[beat]], gateway, assets_dir, judge=judge, cache=None if force else cache, prior=prior,
                                  on_result=ckpt.save_result, style_note=plan.get("style_note", ""), retry_rejected=True, fresh=force)
    res = out[beat]
    _recompose(storyboard, premium, plan["shots"], {**ckpt.results, beat: res}, beats, assets_dir, [beat])
    _merge_cost(premium, gateway.ledger)
    premium["regenerated"] = list(premium.get("regenerated", [])) + [{"beat": beat, "kind": "clip", "cost_usd": round(gateway.ledger.spent, 6)}]
    return bool(res.get("clip"))
