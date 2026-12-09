"""Free dry run: prints the exact prompt each planned clip would send, with the free motion check, and what it would reserve. Calls nothing.
Usage: python scripts/preview_clip_prompts.py <path to a job's premium_checkpoint.json>
       python scripts/preview_clip_prompts.py --demo "<motion>" "<ambient>" <camera> <shot_type> "<style note>"   (one prompt, to paste into the Gemini website with the still)"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.services.media.providers import clip_price_per_second, video_config
from src.services.premium import clip_prompt, style


def show(beat, motion, ambient, camera, shot_type, note):
    problems = clip_prompt.lint_motion(motion, ambient)
    print(f"--- beat {beat}: {'OK' if not problems else 'WOULD BE DROPPED: ' + '; '.join(problems)}")
    print(clip_prompt.build_prompt(motion, shot_type, camera, ambient, note)); print()


if sys.argv[1] == "--demo":
    show("demo", *sys.argv[2:6], sys.argv[6] if len(sys.argv) > 6 else "")
else:
    data = json.load(open(sys.argv[1])); plan = data["plan"]
    for s in plan["shots"]:
        if s.get("clip_motion"):
            show(s["beat"], s["clip_motion"], s.get("clip_ambient"), s.get("clip_camera"), s.get("shot_type", "medium"), plan.get("style_note", ""))
cfg = style.cfg()["clips"]
print(f"Reserved per clip until one is measured: {cfg['reserve_seconds']} s x ${clip_price_per_second(video_config()['default_model']):.2f}/s = ${cfg['reserve_seconds'] * clip_price_per_second(video_config()['default_model']):.2f}")
