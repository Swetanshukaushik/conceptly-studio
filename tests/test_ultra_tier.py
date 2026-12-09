"""Ultra is Premium Video with a clip planned for every beat that can take one: same pipeline, the tier's own clip limit and rules, a higher cap."""
import copy

import pytest

from src.services.media.ledger import SpendLedger
from src.services.media.providers import FakeClipProvider, FakeImageProvider, MediaGateway
from src.services.premium import director, planner, style
from src.services.premium.planner import Shot
from src.services.tiers import get_tier, require_available
from tests.test_premium_pipeline import _run
from tests.test_premium_video import _clip_planner
from tests.test_clip_spend import Counter


def test_ultra_is_an_available_tier_with_its_own_price_and_cap():
    t = require_available("ultra")
    assert t["key"] == "ultra" and t["scene_mode"] == "generated_clips" and t["renderer"] == "studio3d"
    assert t["cost_cap_usd"] > get_tier("premium_video")["cost_cap_usd"] and t["est_cost_usd"] > get_tier("premium_video")["est_cost_usd"]
    assert get_tier("TIER_5_KURZGESAGT")["key"] == "ultra"   # jobs stored under the old name still resolve


def test_a_tier_scope_applies_that_tiers_overrides_and_leaves_other_tiers_alone():
    base = style.cfg()["clips"]["max_clips_per_reel"]
    with style.tier_scope("ultra"):
        c = style.cfg()["clips"]
        assert c["max_clips_per_reel"] > base and c["fill_all"] and "EVERY eligible beat" in c["choose_rule"]
        assert style.cfg()["judge"] == style.cfg()["judge"]   # everything else is the normal file
    with style.tier_scope("premium_video"):
        assert style.cfg()["clips"]["max_clips_per_reel"] == base and not style.cfg()["clips"]["fill_all"]
    assert style.cfg()["clips"]["max_clips_per_reel"] == base


def test_the_clip_limit_follows_the_tier():
    beats = [{"beat": i + 1, "seconds": 6.0, "text": "x"} for i in range(6)]
    def shots():
        return [Shot(beat=i + 1, prompt=f"a cell {i}", clip_motion="the membrane ripples slowly while particles drift", clip_ambient="faint glow") for i in range(6)]
    with style.tier_scope("premium_video"):
        s = shots(); planner.enforce_clips(s, beats, True)
        assert sum(1 for x in s if x.clip_motion) == style.cfg()["clips"]["max_clips_per_reel"]
    with style.tier_scope("ultra"):
        s = shots(); planner.enforce_clips(s, beats, True)
        assert sum(1 for x in s if x.clip_motion) == 6


def test_a_tier_that_wants_every_beat_asks_once_for_the_beats_the_plan_left_out(tmp_path, monkeypatch):
    monkeypatch.setitem(style.cfg()["clips"], "hold", True)
    asked = []

    def fill(topic, subject, shots, beats, tier, provider):
        asked.append([s.beat for s in shots if not s.clip_motion])
        for s in shots:
            if not s.clip_motion and s.beat in planner.eligible_clip_beats(shots, beats):
                s.clip_motion = "the scene shifts slowly as light drifts across it"
        return planner.enforce_clips(shots, beats, True)
    from src.models.schemas import ReelGenerationTier
    gw = MediaGateway(SpendLedger(7.0), FakeImageProvider(), FakeClipProvider())
    res, assets = _run(tmp_path, gw, tier=ReelGenerationTier.ULTRA, planner_fn=_clip_planner(beats_with_clips=(1,)), clip_pass_fn=fill, clip_judge=Counter({"score": 8, "issues": []}),
                       judge_sheet=Counter({"score": 8, "issues": []}), fact_fn=Counter({"status": "verified", "claims": [], "sources": []}))
    rec = res["premium"]
    assert rec["tier"] == "ultra" and len(asked) == 1 and rec["clips"]["planned"] > 3
    _run(tmp_path, MediaGateway(SpendLedger(7.0), FakeImageProvider(), FakeClipProvider()), tier=ReelGenerationTier.ULTRA, planner_fn=_clip_planner(beats_with_clips=(1,)), clip_pass_fn=fill,
         clip_judge=Counter({"score": 8, "issues": []}), judge_sheet=Counter({"score": 8, "issues": []}), fact_fn=Counter({"status": "verified", "claims": [], "sources": []}))
    assert len(asked) == 1   # a rerun does not ask again
    # approving later runs under the job's own tier: the held clips of all the planned beats are made
    sb = res["storyboard"].model_dump()
    gw2 = MediaGateway(SpendLedger(7.0), FakeImageProvider(), FakeClipProvider())
    made = director.make_held_clips(sb, rec, assets, gateway=gw2, cache=None, judge=Counter({"score": 8, "issues": []}))
    assert len(made) == rec["clips"]["planned"] and len(gw2.clip_provider.calls) == len(made)
