"""Premium covers every subject by generating pictures: no subject is handed to the Free engine. Exact content (formulas, numbers) is a card over the picture."""
import json
import os

import pytest

from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
from src.services.media.ledger import SpendLedger
from src.services.media.providers import FakeImageProvider, ImageResult, MediaGateway, _png
from src.services.config_loader import CONFIG_DIR, load_json
from src.services.premium import composer, planner, style
from src.services.premium.planner import Shot
from tests.test_premium_pipeline import Scene3DDirectorSoft, _planner, _run

PACKS = ["history_civics", "biology", "maths", "physics", "chemistry", "tech", "generic"]


def test_every_subject_is_supported_and_has_its_own_look_and_guidance():
    cfg = load_json("premium.json")
    pack_files = {f[:-5] for f in os.listdir(os.path.join(CONFIG_DIR, "packs")) if f.endswith(".json")}
    assert pack_files <= set(cfg["supported_packs"])                       # a new pack must be added to Premium on purpose, and none is left out
    for pack in ("maths", "physics", "chemistry", "tech"):
        assert pack in cfg["styles"] and json.load(open(os.path.join(CONFIG_DIR, "packs", f"{pack}.json")))["tiers"]["premium"] == "ready"
        assert style.style_for(pack)["medium"] != style.style_for("nonexistent")["medium"]
        guide = planner.system_prompt(pack, False)
        assert "Subject guidance" in guide and "formula" in guide and "never drawn by the image" in guide


def test_a_card_may_only_show_numbers_the_narration_says():
    beats = [{"beat": 1, "text": "The speed is nine point eight metres per second squared.", "seconds": 6},
             {"beat": 2, "text": "Force equals mass times acceleration.", "seconds": 6}]
    shots = [Shot(beat=1, prompt="a falling ball", stat_value="9.8 m/s^2", stat_label="gravity"),
             Shot(beat=2, prompt="a cart", formula="F = m a", formula_caption="Newton's second law", stat_value="120 N", stat_label="force")]
    notes = planner.enforce_figures(shots, beats)
    assert shots[0].stat_value and shots[1].formula == "F = m a" and shots[1].formula_caption
    assert shots[1].stat_value is None and shots[1].stat_label is None and any("120" in n for n in notes)   # 120 is never said


class _MidGrey(FakeImageProvider):
    """The stock fake picks a shade from the prompt, and a few are nearly black, which the renderer lint rightly flags; these tests are about subjects, not shades."""
    def generate(self, req):
        self.calls.append(req)
        return ImageResult(_png(rgb=(140, 140, 140)), "image/png", req.model or "fake", self.estimate(req))


def _physics_planner(topic, subject, beats, pack, tier, provider):
    out = _planner(topic, subject, beats, pack, tier, provider)
    for s in out["shots"]:
        s.named_people, s.real_photo_query, s.title, s.pop_word = [], None, None, None
    out["shots"][0].formula = r"F = m a"; out["shots"][0].formula_caption = "Newton's second law"
    out["shots"][1].stat_value = "9.8 m/s^2"; out["shots"][1].stat_label = "gravity"
    return out


@pytest.mark.parametrize("pack", ["maths", "physics", "chemistry", "tech", "biology", "generic"])
def test_a_non_history_subject_runs_through_premium_with_cards_and_passes_the_renderer_lint(tmp_path, pack):
    route = {"pack": pack, "label": pack, "method": "rule", "status": "ready", "persona": None, "kits": [], "verification": []}
    res, assets = _run(tmp_path, MediaGateway(SpendLedger(1.5), _MidGrey()), route=route, planner_fn=_physics_planner)
    sb = res["storyboard"]
    kinds = [o["kind"] for s in sb.scenes for o in s.scene3d["overlays"]]
    assert "formula" in kinds and "stat" in kinds
    assert sb.style_bible == style.style_for(pack)["look"]
    spec = Studio3DEngine.build_spec(sb, look=sb.style_bible)
    hard = [p for p in Studio3DEngine.lint(spec, assets_dir=assets) if not Scene3DDirectorSoft(p)]
    assert not hard, hard


def test_the_orchestrator_has_no_subject_it_hands_to_the_free_engine():
    import glob
    src = "".join(open(p, encoding="utf-8").read() for p in glob.glob("src/pipeline/*.py"))   # the stages live in their own modules
    cfg = load_json("premium.json")
    assert "renders on the in-house 3D engine inside Premium" in src            # the guard still exists for a pack nobody has added yet
    assert all(p in cfg["supported_packs"] for p in PACKS)


def test_the_picture_judge_is_told_to_reject_a_cause_the_narration_denies():
    prompt = style.cfg()["judge_prompt"]
    assert "contradicts the cause the narration gives" in prompt and "must score 5 or lower" in prompt and "{narration}" in prompt and "{prompt}" in prompt
