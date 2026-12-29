"""Spec for one beat of a saved storyboard, for a quick still: python scripts/one_beat_spec.py storyboard.json BEAT out.json -> prints the 90% time."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
from src.models.schemas import Storyboard

src, beat, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sb = Storyboard.model_validate(json.load(open(src))["storyboard"])
spec = Studio3DEngine.build_spec(sb, look=sb.style_bible)
spec["scenes"] = [s for s in spec["scenes"] if int(s.get("beat", 0)) == beat]
s = spec["scenes"][0]
json.dump(spec, open(out, "w"))
print(round(s["start"] + 0.9 * (s["end"] - s["start"]), 2))
