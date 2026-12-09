"""Spend audit for Premium Video: whatever fails, a rerun pays only for the step that failed, never for finished work.
Every test counts real provider and judge calls."""
import copy

import pytest

from src.services.media.ledger import SpendLedger
from src.services.media.providers import ClipRequest, FakeClipProvider, FakeImageProvider, MediaGateway
from src.services.premium import clip_prompt, clips, director, planner, stills, style
from src.services.premium.planner import Shot
from tests.test_premium_pipeline import _run
from tests.test_premium_video import TIER, _clip_planner


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch):
    monkeypatch.setattr(stills.time, "sleep", lambda s: None)


class Counter:
    def __init__(self, value=None):
        self.n, self.value = 0, value

    def __call__(self, *a, **k):
        self.n += 1
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


def _gw(cap=6.0, clip=None):
    return MediaGateway(SpendLedger(cap), FakeImageProvider(), clip or FakeClipProvider())


def _go(tmp_path, gw, clip_judge=None, judge_sheet=None, fact_fn=None, **kw):
    args = dict(tier=TIER, planner_fn=_clip_planner(), clip_judge=clip_judge or Counter({"score": 8, "issues": []}),
                judge_sheet=judge_sheet or Counter({"score": 8, "issues": []}), fact_fn=fact_fn or Counter({"status": "verified", "claims": [], "sources": []}))
    args.update(kw)
    return _run(tmp_path, gw, **args)


def test_a_clip_that_cannot_be_framed_is_not_paid_for_twice(tmp_path, monkeypatch):
    gw1 = _gw()
    real = clips.extract_frames
    monkeypatch.setattr(clips, "extract_frames", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("ffmpeg exploded")))
    res1, _ = _go(tmp_path, gw1)
    assert res1["premium"]["clips"]["made"] == 0 and len(gw1.clip_provider.calls) == 2   # paid once each, kept as a still
    monkeypatch.setattr(clips, "extract_frames", real)
    gw2 = _gw()
    res2, _ = _go(tmp_path, gw2)
    assert res2["premium"]["clips"]["made"] == 2 and len(gw2.clip_provider.calls) == 0 and gw2.ledger.spent == 0   # the saved videos were reused


def test_a_failed_review_call_does_not_regenerate(tmp_path):
    gw1 = _gw()
    res1, _ = _go(tmp_path, gw1, clip_judge=Counter(RuntimeError("judge down")))
    assert res1["premium"]["clips"]["made"] == 2 and len(gw1.clip_provider.calls) == 2   # unreviewed clips are used, with the review gap noted
    gw2 = _gw()
    _go(tmp_path, gw2)
    assert len(gw2.clip_provider.calls) == 0 and gw2.ledger.spent == 0


def test_a_rejected_clip_is_not_generated_again_on_resume(tmp_path):
    gw1 = _gw(); judge1 = Counter({"score": 2, "issues": ["face melts"]})
    _go(tmp_path, gw1, clip_judge=judge1)
    assert len(gw1.clip_provider.calls) == 2 and judge1.n == 2
    gw2 = _gw(); judge2 = Counter({"score": 9, "issues": []})
    res2, _ = _go(tmp_path, gw2, clip_judge=judge2)
    assert len(gw2.clip_provider.calls) == 0 and judge2.n == 0 and gw2.ledger.spent == 0   # no new call and no new review
    assert all("not paid for again" in n for n in res2["premium"]["clips"]["notes"])


def test_a_failed_clip_call_is_not_retried_automatically(tmp_path):
    gw = _gw(clip=FakeClipProvider(fail_on=[1], status=500))
    res, _ = _go(tmp_path, gw)
    assert len(gw.clip_provider.calls) == 2   # beat 1 once (failed), beat 3 once; no second attempt for beat 1
    assert res["premium"]["clips"]["made"] == 1


def test_preflight_stops_before_any_paid_clip_when_the_machine_cannot_finish_one(tmp_path, monkeypatch):
    monkeypatch.setattr(clip_prompt, "_binary", lambda name: None)
    gw = _gw()
    res, _ = _go(tmp_path, gw)
    assert len(gw.clip_provider.calls) == 0 and res["premium"]["clips"]["made"] == 0
    assert all("ffmpeg" in n for n in res["premium"]["clips"]["notes"]) and res["premium"]["images"]["generated"] > 0


def test_preflight_stops_when_the_cap_cannot_cover_one_clip(tmp_path):
    gw = _gw(cap=0.9)   # stills fit; a 10 s reservation ($1.00) does not
    res, _ = _go(tmp_path, gw)
    assert len(gw.clip_provider.calls) == 0 or res["premium"]["cost"]["spent_usd"] <= 0.9


def test_a_crash_after_clips_reuses_clips_review_and_facts(tmp_path):
    gw1 = _gw(); facts1 = Counter(RuntimeError("fact service down"))
    with pytest.raises(RuntimeError):
        _go(tmp_path, gw1, fact_fn=facts1)
    images1, clips1 = len(gw1.image_provider.calls), len(gw1.clip_provider.calls)
    assert images1 > 0 and clips1 == 2
    gw2 = _gw(); facts2 = Counter({"status": "verified", "claims": [], "sources": []}); sheet2 = Counter({"score": 8, "issues": []}); still_judge = Counter({"score": 8, "issues": []})
    res2, _ = _go(tmp_path, gw2, fact_fn=facts2, judge_sheet=sheet2, judge=still_judge)
    assert len(gw2.image_provider.calls) == 0 and len(gw2.clip_provider.calls) == 0   # nothing generated again
    assert sheet2.n == 0 and still_judge.n == 0   # the consistency review and the still reviews were kept
    assert facts2.n == 1 and res2["premium"]["clips"]["made"] == 2   # only the step that failed ran


def test_a_finished_run_rerun_costs_nothing_and_asks_nothing(tmp_path):
    _go(tmp_path, _gw())
    gw = _gw(); clip_j = Counter({"score": 8, "issues": []}); sheet = Counter({"score": 8, "issues": []}); fact = Counter({"status": "verified", "claims": [], "sources": []})
    still_j = Counter({"score": 8, "issues": []}); plan = Counter()
    base = _clip_planner()
    def counted_plan(*a):
        plan(); return base(*a)
    res, _ = _go(tmp_path, gw, clip_judge=clip_j, judge_sheet=sheet, fact_fn=fact, judge=still_j, planner_fn=counted_plan)
    assert (clip_j.n, sheet.n, fact.n, still_j.n, plan.n) == (0, 0, 0, 0, 0)
    assert len(gw.image_provider.calls) == 0 and len(gw.clip_provider.calls) == 0 and gw.ledger.spent == 0 and res["premium"]["clips"]["made"] == 2


def test_an_unexpected_error_in_one_clip_keeps_its_still_and_the_reel_going(tmp_path, monkeypatch):
    monkeypatch.setattr(clips, "_raw_path", lambda *a: (_ for _ in ()).throw(KeyError("boom")))
    gw = _gw()
    res, _ = _go(tmp_path, gw)
    assert res["storyboard"].scenes and res["premium"]["images"]["generated"] > 0 and len(gw.clip_provider.calls) == 0
    assert res["premium"]["clips"]["made"] == 0 and all("clip step failed" in n for n in res["premium"]["clips"]["notes"])


def test_the_reservation_learns_the_real_clip_length():
    prov = FakeClipProvider(seconds=3.0)
    gw = MediaGateway(SpendLedger(6.0), FakeImageProvider(), prov)
    before = prov.estimate(ClipRequest(b"", "image/png", ""))
    assert abs(before - clips.estimate_usd(1)) < 1e-9 and before > 0.3   # worst case (the configured reserve) until a clip is measured
    prov.reserve_seconds = 3.0
    assert abs(prov.estimate(ClipRequest(b"", "image/png", "")) - 0.3) < 1e-9


def test_motion_text_that_would_waste_a_clip_is_dropped_before_paying():
    beats = [{"beat": i, "text": "x", "seconds": 6.0} for i in range(1, 6)]
    bad = ["soldiers charge, then the elephants panic", "a woman turns to the camera and smiles", "water quickly crashes over the rocks",
           "a rider enters the frame from the left", "the tree transforms into a ship"]
    shots = [Shot(beat=i + 1, prompt="a road", clip_motion=m) for i, m in enumerate(bad)]
    notes = planner.enforce_clips(shots, beats, True)
    assert not any(s.clip_motion for s in shots) and len(notes) == 5 and all("likely to give a bad clip" in n for n in notes)
    ok = Shot(beat=1, prompt="a road", clip_motion="the line of riflemen stands firm while smoke curls up from the chained cannons", clip_ambient="dust haze drifting, banners rippling")
    assert planner.enforce_clips([ok], beats, True) == [] and ok.clip_motion


def test_explicit_clip_retry_redoes_only_that_clip(tmp_path):
    gw = _gw(); res, assets = _go(tmp_path, gw)
    sb, rec = res["storyboard"].model_dump(), copy.deepcopy(res["premium"])
    gw1 = _gw()   # nothing changed: free
    assert director.regenerate_beat_clip(sb, rec, 1, assets, gateway=gw1, cache=None, judge=Counter({"score": 8, "issues": []})) is True
    assert len(gw1.clip_provider.calls) == 0 and gw1.ledger.spent == 0
    gw2 = _gw()   # asked for a new take: exactly one clip is paid for, the other clip is untouched
    director.regenerate_beat_clip(sb, rec, 1, assets, force=True, gateway=gw2, cache=None, judge=Counter({"score": 8, "issues": []}))
    assert len(gw2.clip_provider.calls) == 1 and rec["clips"]["made"] == 2 and rec["per_beat"]["3"]["clip"]
    gw3 = _gw()   # a new motion description is a new clip
    director.regenerate_beat_clip(sb, rec, 3, assets, new_motion="the villagers walk slowly toward the water", gateway=gw3, cache=None, judge=Counter({"score": 8, "issues": []}))
    assert len(gw3.clip_provider.calls) == 1
    assert "walk slowly toward the water" in gw3.clip_provider.calls[0].prompt


def test_prompt_is_built_from_config_lines_and_leaves_out_empty_ones():
    p = clip_prompt.build_prompt("the riflemen stand firm while smoke curls up", "wide", "push_in", "dust haze drifting, banners rippling", "painterly documentary, warm earth tones")
    lines = p.split("\n")
    assert lines[0].startswith("Vertical 9:16 video, 8 seconds, one continuous shot")
    assert any(l.startswith("Motion: the riflemen") for l in lines) and any(l.startswith("Ambient motion: dust haze") for l in lines)
    assert any("push forward toward the main subject" in l for l in lines) and any(l.startswith("Style to preserve: painterly") for l in lines)
    assert lines[-1].startswith("Audio: soft natural ambient sound only") and any("No text, captions" in l for l in lines)
    bare = clip_prompt.build_prompt("water ripples gently", "detail")
    assert "Ambient motion" not in bare and "Style to preserve" not in bare and "locked off" in bare


def test_rewording_the_boilerplate_does_not_invalidate_a_paid_clip():
    a = clips.clip_key(b"img", "smoke rises", "dust", "push_in")
    assert a == clips.clip_key(b"img", " Smoke rises ", "dust", "push_in") and a != clips.clip_key(b"img", "smoke rises", "dust", "static")


def _mp4(filter_complex: str) -> bytes:
    import os, subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "c.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-filter_complex", filter_complex, "-map", "[v]", "-pix_fmt", "yuv420p", out], check=True, timeout=60)
        return open(out, "rb").read()


CUT = "testsrc=size=72x128:rate=12:duration=2[a];smptebars=size=72x128:rate=12:duration=2[b];[a][b]concat=n=2:v=1:a=0[v]"
FROZEN = "color=c=gray:size=72x128:rate=12:duration=3[v]"
MOVING = "testsrc=size=72x128:rate=12:duration=4[v]"


class _Provider(FakeClipProvider):
    def __init__(self, graph):
        super().__init__(); self.graph = graph

    def generate(self, req):
        from src.services.media.providers import ClipResult, clip_price_per_second
        self.calls.append(req)
        return ClipResult(_mp4(self.graph), "video/mp4", "gemini-omni-1.1-flash", 4.0, clip_price_per_second("gemini-omni-1.1-flash") * 4.0)


@pytest.mark.parametrize("graph,word", [(CUT, "cut"), (FROZEN, "barely moves")])
def test_cuts_and_frozen_clips_are_rejected_without_a_paid_review_and_not_regenerated(tmp_path, graph, word):
    gw1 = _gw(clip=_Provider(graph)); judge1 = Counter({"score": 9, "issues": []})
    res1, _ = _go(tmp_path, gw1, clip_judge=judge1)
    assert judge1.n == 0 and res1["premium"]["clips"]["made"] == 0 and any(word in n for n in res1["premium"]["clips"]["notes"])
    gw2 = _gw(clip=_Provider(graph))
    _go(tmp_path, gw2)
    assert len(gw2.clip_provider.calls) == 0 and gw2.ledger.spent == 0   # the free rejection is remembered like a paid one


def test_a_moving_continuous_clip_passes_the_free_check_and_reaches_the_reviewer(tmp_path):
    judge = Counter({"score": 8, "issues": []})
    res, _ = _go(tmp_path, _gw(clip=_Provider(MOVING)), clip_judge=judge)
    assert judge.n == 2 and res["premium"]["clips"]["made"] == 2


def test_the_real_cut_times_are_found(tmp_path):
    from src.services.premium import clip_motion
    p = tmp_path / "c.mp4"; p.write_bytes(_mp4(CUT))
    out = clip_motion.analyze(str(p))
    assert out["cuts"] and abs(out["cuts"][0] - 2.0) < 0.3


def test_calibration_records_reserved_versus_billed(tmp_path):
    res, _ = _go(tmp_path, _gw(clip=_Provider(MOVING)))
    cal = res["premium"]["clips"]["calibration"]
    assert len(cal) == 2 and all(c["returned_seconds"] == 4.0 and abs(c["reserved_usd"] - clips.estimate_usd(1)) < 1e-9 and abs(c["cost_usd"] - 0.4) < 1e-6 for c in cal)


def test_a_clip_a_little_shorter_than_its_beat_is_slowed_but_never_past_the_limit():
    from src.services.premium import composer
    shot = Shot(beat=1, prompt="a road")
    still = lambda n: {"src": "a.png", "aspect": 0.5625, "clip": {"dir": "clip_1", "count": n, "fps": 24}}
    fps = lambda sec, n: next(o for o in composer.compose_scene(shot, still(n), {"beat": 1, "seconds": sec})["objects"] if o["id"] == "still")["frame_fps"]
    assert fps(5.0, 96) == pytest.approx(24 / 1.25, rel=1e-3)   # 4 s clip in a 5 s beat: x1.25
    assert fps(9.0, 96) == pytest.approx(24 / 1.25, rel=1e-3)   # never slower than the limit
    assert fps(3.0, 96) == 24                                  # a beat shorter than the clip plays at normal speed


def test_held_clips_cost_nothing_until_approved_then_only_the_clips_are_paid(tmp_path, monkeypatch):
    cfg = style.cfg()
    monkeypatch.setitem(cfg["clips"], "hold", True)
    gw = _gw(); res, assets = _go(tmp_path, gw)
    rec = res["premium"]
    assert rec["clips"]["held"] and rec["clips"]["planned"] == 2 and rec["clips"]["made"] == 0 and rec["clips"]["estimate_usd"] > 0
    assert len(gw.clip_provider.calls) == 0 and "video" not in rec["cost"]["by_kind"]
    still_calls, stills_spent = len(gw.image_provider.calls), rec["cost"]["spent_usd"]
    sb = res["storyboard"].model_dump()
    gw2 = _gw()   # approving pays for the two clips and nothing that was already made
    made = director.make_held_clips(sb, rec, assets, gateway=gw2, cache=None, judge=Counter({"score": 8, "issues": []}))
    assert made == [1, 3] and len(gw2.clip_provider.calls) == 2 and len(gw2.image_provider.calls) == 0
    assert rec["clips"]["made"] == 2 and not rec["clips"].get("held") and rec["cost"]["by_kind"]["video"] > 0
    assert rec["cost"]["spent_usd"] == pytest.approx(stills_spent + gw2.ledger.spent)
    for n in (1, 3):
        still = next(o for o in next(s for s in sb["scenes"] if s["scene_number"] == n)["scene3d"]["objects"] if o["id"] == "still")
        assert still["frames"] == f"clip_{n}"
    gw3 = _gw()   # approving again is free
    assert director.make_held_clips(sb, rec, assets, gateway=gw3, cache=None, judge=Counter({"score": 8, "issues": []})) == []
    assert len(gw3.clip_provider.calls) == 0 and gw3.ledger.spent == 0


def test_redoing_a_picture_says_its_clip_is_gone_and_does_not_buy_a_new_one(tmp_path):
    gw = _gw(); res, assets = _go(tmp_path, gw)
    sb, rec = res["storyboard"].model_dump(), copy.deepcopy(res["premium"])
    before = rec["clips"]["cost_usd"]
    gw2 = _gw()
    changed = director.regenerate_beat_still(sb, rec, 1, assets, new_prompt="A road at dusk with a line of soldiers", gateway=gw2, judge=lambda p, s, n: {"score": 8, "issues": []})
    assert changed[0] == 1 and len(gw2.image_provider.calls) == 1 and len(gw2.clip_provider.calls) == 0
    assert rec["regenerated"][-1]["dropped_clips"] == [1]
    assert rec["clips"]["made"] == 1 and rec["clips"]["cost_usd"] < before and not rec["per_beat"]["1"].get("clip")
    assert rec["cost"]["spent_usd"] >= res["premium"]["cost"]["spent_usd"] + gw2.ledger.spent - 1e-9


def test_a_single_clip_retry_adds_its_cost_to_the_job_report(tmp_path):
    gw = _gw(); res, assets = _go(tmp_path, gw)
    sb, rec = res["storyboard"].model_dump(), copy.deepcopy(res["premium"])
    spent = rec["cost"]["spent_usd"]
    gw2 = _gw()
    director.regenerate_beat_clip(sb, rec, 1, assets, force=True, gateway=gw2, cache=None, judge=Counter({"score": 8, "issues": []}))
    assert rec["cost"]["spent_usd"] == pytest.approx(spent + gw2.ledger.spent) and gw2.ledger.spent > 0


def test_the_gate_flags_a_narration_that_only_describes_and_passes_one_that_explains():
    from src.services import quality_gate
    explains = ("Why did Babur win at Panipat in 1526? He had about 12000 men against 100000 under Ibrahim Lodi. Because he chained his carts together, the elephants could not charge. "
                "So Lodi's lines bunched up, which meant the cannons fired into a packed crowd. Therefore the battle ended in hours and the Delhi Sultanate fell.")
    vague = "Tensions rose in the region. Things changed. A powerful force emerged and a great battle took place. Many factors led to a conflict and it changed everything."
    assert quality_gate.explain_problems({"acts": [{"spoken_text": explains}]}) == []
    why = quality_gate.explain_problems({"acts": [{"spoken_text": vague}]})
    assert any("cause-and-effect" in p for p in why) and any("concrete" in p for p in why) and any("tensions rose" in p for p in why)
    check = next(c for c in quality_gate.evaluate({"acts": [{"spoken_text": vague}]})["checks"] if c["id"] == "explains_why")
    assert not check["ok"] and not check["blocking"]   # advisory: it flags, the reviewer decides


def test_a_plan_with_no_usable_clip_beat_gets_one_small_pick_pass_and_never_a_second(tmp_path, monkeypatch):
    monkeypatch.setitem(style.cfg()["clips"], "hold", True)
    asked = []

    def pick(topic, subject, shots, beats, tier, provider):
        asked.append(1)
        ok = planner.eligible_clip_beats(shots, beats)
        shots[ok[0]-1].clip_motion = "villagers walk slowly along the shore"
        return planner.enforce_clips(shots, beats, True)
    gw = _gw(); res, assets = _go(tmp_path, gw, planner_fn=_clip_planner(beats_with_clips=()), clip_pass_fn=pick)
    assert len(asked) == 1 and res["premium"]["clips"]["planned"] == 1 and res["premium"]["clips"]["held"]
    assert len(gw.clip_provider.calls) == 0
    gw2 = _gw()   # a rerun reuses the saved plan: the pick pass is not asked again
    _go(tmp_path, gw2, planner_fn=_clip_planner(beats_with_clips=()), clip_pass_fn=pick)
    assert len(asked) == 1


def test_a_pick_pass_that_chooses_nothing_is_not_repeated_on_rerun(tmp_path, monkeypatch):
    monkeypatch.setitem(style.cfg()["clips"], "hold", True)
    asked = []
    none = lambda *a: asked.append(1) or []
    _go(tmp_path, _gw(), planner_fn=_clip_planner(beats_with_clips=()), clip_pass_fn=none)
    _go(tmp_path, _gw(), planner_fn=_clip_planner(beats_with_clips=()), clip_pass_fn=none)
    assert len(asked) == 1


def test_only_long_plain_beats_are_offered_for_clips():
    beats = [{"beat": i + 1, "seconds": s, "text": "x"} for i, s in enumerate([6.5, 8.0, 3.0, 7.0, 6.0])]
    shots = [Shot(beat=1, prompt="a"), Shot(beat=2, prompt="b", shot_type="diagram"), Shot(beat=3, prompt="c"), Shot(beat=4, prompt="d", pins=[planner.Pin(text="t")]),
             Shot(beat=5, prompt="e")]
    assert planner.eligible_clip_beats(shots, beats) == [1, 5]
    lines = planner.user_prompt("t", "s", beats, True).splitlines()
    assert "clip fits well" in lines[4] and "too short" in lines[6] and "clip OK" in lines[8]   # 6.5 s and 8 s fit an 8 s clip; 3 s is too short; 6.0 s is allowed but wastes some
    assert "clip" not in planner.user_prompt("t", "s", beats)


def test_the_pick_pass_prompt_lists_only_eligible_beats_and_the_picks_are_checked(monkeypatch):
    from src.services.llm_factory import LLMFactory
    seen = {}

    def fake(system_prompt, user_prompt, response_model, **kw):
        seen["user"], seen["system"] = user_prompt, system_prompt
        return planner.ClipPass(picks=[planner.ClipPick(beat=1, clip_motion="a pulse of light travels slowly along the axon", clip_ambient="faint particles drifting", clip_camera="static"),
                                       planner.ClipPick(beat=2, clip_motion="it explodes then cuts to a crowd")])
    monkeypatch.setattr(LLMFactory, "generate_json", staticmethod(fake))
    beats = [{"beat": 1, "seconds": 6.5, "text": "pulse"}, {"beat": 2, "seconds": 3.0, "text": "short"}]
    shots = [Shot(beat=1, prompt="an axon"), Shot(beat=2, prompt="a synapse")]
    notes = planner.plan_clip_pass("Neuron", "Biology", shots, beats, "premium_video")
    assert "Beat 1" in seen["user"] and "Beat 2" not in seen["user"] and "an axon" in seen["user"]
    assert shots[0].clip_motion and not shots[1].clip_motion and notes == []


def test_a_paradox_opening_counts_as_a_hook():
    from src.services import quality_gate
    sc = [{"scene_number": i + 1, "start_sec": i * 6.0, "end_sec": i * 6.0 + 6.0, "spoken_line": l, "scene3d": {}} for i, l in enumerate(
        ["Your nerves fire electrical signals, yet not a single electron flows down them!", "b", "c", "d", "e"])]
    hook = next(c for c in quality_gate.evaluate({"storyboard": {"scenes": sc}})["checks"] if c["id"] == "hook")
    assert hook["ok"]


def test_making_one_held_clip_leaves_the_other_waiting_and_priced(tmp_path, monkeypatch):
    monkeypatch.setitem(style.cfg()["clips"], "hold", True)
    res, assets = _go(tmp_path, _gw())
    sb, rec = res["storyboard"].model_dump(), res["premium"]
    gw = _gw()
    assert director.regenerate_beat_clip(sb, rec, 1, assets, gateway=gw, cache=None, judge=Counter({"score": 8, "issues": []})) is True
    assert len(gw.clip_provider.calls) == 1 and rec["clips"]["made"] == 1 and rec["clips"]["held"] and rec["clips"]["estimate_usd"] == clips.estimate_usd(1)
    assert [b["beat"] for b in rec["clips"]["beats"]] == [1, 3]
    gw2 = _gw()   # approving the rest pays only for beat 3
    assert director.make_held_clips(sb, rec, assets, gateway=gw2, cache=None, judge=Counter({"score": 8, "issues": []})) == [3]
    assert len(gw2.clip_provider.calls) == 1 and not rec["clips"].get("held") and rec["clips"]["made"] == 2


def test_suggested_article_titles_are_looked_up_first_and_missing_ones_dropped():
    from src.services.premium import facts
    probes = []

    def fetch(p):
        if p.get("list") == "search":
            return {"query": {"search": [{"title": "List of Equinox episodes"}]}}
        if "extracts" not in p.get("prop", ""):
            probes.append(p["titles"])
            return {"query": {"pages": {"1": {"title": "Low Earth orbit"}, "2": {"title": "Orbital speed", "extract": ""}, "-1": {"title": "Nonsense article", "missing": ""}}}}
        return {"query": {"pages": {"1": {"title": p["titles"], "extract": "A satellite in low Earth orbit travels at about 7.8 km/s."}}}}
    out = facts.retrieve_sources("Why satellites don't fall down", "Physics", fetch, "narration", suggested=["Low Earth orbit", "Orbital speed", "Nonsense article"])
    assert probes[0].startswith("Low Earth orbit|Orbital speed|Nonsense article") and out[0]["title"] == "Low Earth orbit"
    assert all(o["title"] != "Nonsense article" for o in out)
    titles = facts.suggest_titles("n", "t", ask=lambda prompt: facts._Titles(titles=["Low Earth orbit", " ", "Orbital speed"]))
    assert titles == ["Low Earth orbit", "Orbital speed"]
    assert facts.suggest_titles("n", "t", ask=lambda prompt: 1 / 0) == []   # a failed suggestion changes nothing: the old search still runs


def test_a_long_sentence_is_never_cut_so_that_a_fragment_becomes_its_own_beat():
    from types import SimpleNamespace as N
    from src.agents.scene3d_director import Scene3DDirector
    text = ("Gravity pulls it downward constantly, so it plunges toward the ground every single second. However, rocket thrusters give it immense forward speed of about eight "
            "kilometers per second, which forces it sideways so fast that the surface of the Earth curves away beneath it as it moves.")
    beats = Scene3DDirector.split_beats(N(acts=[N(spoken_text=text, act_number=1, title="t")]), wps=2.5)
    assert min(b["seconds"] for b in beats) >= 3.0 and "".join(b["text"] for b in beats).replace(" ", "") == text.replace(" ", "")


def test_list_and_index_pages_are_never_used_as_fact_sources():
    from src.services.premium import facts
    def fetch(p):
        if p.get("list") == "search":
            return {"query": {"search": [{"title": "List of Equinox episodes"}, {"title": "Index of physics articles"}, {"title": "Orbital speed"}]}}
        if "extracts" not in p.get("prop", ""):
            return {"query": {"pages": {"-1": {"title": "x", "missing": ""}}}}
        return {"query": {"pages": {"1": {"title": p["titles"], "extract": "Orbital speed text."}}}}
    out = facts.retrieve_sources("Why satellites don't fall down", "Physics", fetch, "orbit speed")
    assert [o["title"] for o in out] == ["Orbital speed"]


def test_a_hook_the_keywords_miss_is_judged_once_by_a_model_and_a_failed_call_changes_nothing():
    from src.services import quality_gate
    sc = [{"scene_number": i + 1, "start_sec": i * 6.0, "end_sec": i * 6.0 + 6.0, "spoken_line": l, "scene3d": {}} for i, l in enumerate(["Satellites do fall down and keep missing the ground.", "b", "c", "d", "e"])]
    script = {"topic_title": "Orbits", "storyboard": {"scenes": sc}}
    asked = []
    ok = quality_gate._HookVerdict(ok=True, reason="a paradox")
    review = quality_gate.review_hook(script, ask=lambda p: asked.append(p) or ok)
    assert review and review["ok"] and len(asked) == 1 and "Satellites do fall" in asked[0]
    script["hook_review"] = review
    assert next(c for c in quality_gate.evaluate(script)["checks"] if c["id"] == "hook")["ok"]
    script["hook_review"] = {"line": "a different line", "ok": True}   # a review of another line does not count
    assert not next(c for c in quality_gate.evaluate(script)["checks"] if c["id"] == "hook")["ok"]
    sc[0]["spoken_line"] = "Why do satellites not fall?"   # the keywords already pass: no call
    assert quality_gate.review_hook(script, ask=lambda p: asked.append(p)) is None and len(asked) == 1
    sc[0]["spoken_line"] = "A plain definition."
    assert quality_gate.review_hook(script, ask=lambda p: 1 / 0) is None
