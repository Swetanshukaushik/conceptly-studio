"""Our own background music: calm instrumental learning beds made locally with ACE-Step 1.5 (MIT; trained on licensed and
royalty-free music), one per mood, so no track ever needs a licence. Runs in models/music/venv:
  models/music/venv/bin/python scripts/music_beds.py [--only curious] [--seconds 75]
Writes assets/music/acestep_<mood>.mp3 and records each prompt and seed in assets/music/acestep_beds.json.
"""
import argparse
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOODS = {
    "curious": "gentle curious children's learning music, soft marimba and pizzicato strings, light hand percussion, warm, playful, instrumental, 96 bpm",
    "calm": "calm warm background music for a children's lesson, soft acoustic guitar and felt piano, slow, peaceful, instrumental, 80 bpm",
    "bright": "bright cheerful background music for kids, ukulele, glockenspiel, soft claps, happy and light, instrumental, 108 bpm",
    "wonder": "wonder and discovery, soft synth pads, celesta, gentle strings, airy and spacious, science documentary for children, instrumental, 84 bpm",
    "indian": "light Indian classroom background music, soft sitar and bansuri flute, gentle tabla, warm and friendly, instrumental, 90 bpm",
}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--only", nargs="*"); ap.add_argument("--seconds", type=int, default=75); ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(argv)
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music
    work = os.path.join(ROOT, "models", "music", "work"); os.makedirs(work, exist_ok=True)
    dit = AceStepHandler()
    status, ok = dit.initialize_service(project_root=os.path.join(ROOT, "models", "music"), config_path="acestep-v15-turbo", device="auto")
    if not ok:
        sys.exit(f"ACE-Step could not start: {status}")
    out_dir = os.path.join(ROOT, "assets", "music"); os.makedirs(out_dir, exist_ok=True)
    rec_path = os.path.join(out_dir, "acestep_beds.json"); rec = json.load(open(rec_path)) if os.path.exists(rec_path) else {}
    for mood, caption in MOODS.items():
        if a.only and mood not in a.only:
            continue
        params = GenerationParams(caption=caption, lyrics="[Instrumental]", instrumental=True, duration=a.seconds, inference_steps=8, seed=a.seed, thinking=False)
        cfg = GenerationConfig(batch_size=1, use_random_seed=False, seeds=[a.seed], audio_format="mp3")
        res = generate_music(dit, None, params, cfg, save_dir=work)
        files = [x.get("path") if isinstance(x, dict) else x for x in (getattr(res, "audios", None) or [])]
        files = [f for f in files if f and os.path.exists(f)]
        if not files:
            print(f"{mood}: no audio ({getattr(res, 'error', '') or getattr(res, 'status_message', '')})", flush=True); continue
        dst = os.path.join(out_dir, f"acestep_{mood}.mp3"); shutil.copy(files[0], dst)
        rec[mood] = {"file": os.path.basename(dst), "caption": caption, "seed": a.seed, "seconds": a.seconds, "model": "ACE-Step 1.5 turbo (MIT)"}
        json.dump(rec, open(rec_path, "w"), indent=1); print(f"{mood}: {dst}", flush=True)


if __name__ == "__main__":
    main()
