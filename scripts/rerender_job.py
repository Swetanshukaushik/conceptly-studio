"""Re-render a finished Free-tier job with the current 3D engine, to compare engine versions on real reels.

  venv/bin/python scripts/rerender_job.py <job id or prefix> [--out path.mp4] [--blur N] [--sheet]

Reads only what the job already has (storyboard, recorded voice, word timings, assets); makes no model calls and
writes nothing to the database. --sheet also writes a contact sheet (one frame per beat, middle of the beat) next to the video.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import ReelJob  # noqa: E402


def load(job_ref):
    db = SessionLocal()
    try:
        jobs = db.query(ReelJob).filter(ReelJob.id.like(f"{job_ref}%")).all()
        if len(jobs) != 1:
            raise SystemExit(f"{len(jobs)} jobs match '{job_ref}'")
        return jobs[0]
    finally:
        db.close()


def build(job):
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    from src.engines.tts.tts_engine import WordTimestamp
    from src.models.schemas import ReelScript
    folder = os.path.dirname(job.local_video_path)
    script = ReelScript.model_validate(json.loads(job.script_data))
    with open(os.path.join(folder, "speech_meta.json"), encoding="utf-8") as f:
        words = [WordTimestamp(**w) for w in json.load(f)["words"]]
    spec = Studio3DEngine.build_spec(script.storyboard, look=script.storyboard.style_bible, word_timestamps=words)
    return spec, folder


def contact_sheet(spec, mp4, out_png, width=270):
    times = [(s["start"] + s["end"]) / 2 for s in spec["scenes"]]
    tiles = []
    for i, t in enumerate(times):
        tile = f"{out_png}.{i}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", "-vf", f"scale={width}:-1", tile], check=True)
        tiles.append(tile)
    args = ["ffmpeg", "-v", "error", "-y"] + sum((["-i", t] for t in tiles), []) + ["-filter_complex", f"hstack=inputs={len(tiles)}" if len(tiles) > 1 else "null", out_png]
    subprocess.run(args, check=True)
    for t in tiles:
        os.remove(t)
    return out_png


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("job")
    ap.add_argument("--out")
    ap.add_argument("--blur", type=int, help="motion-blur samples for this render (overrides config/render.json)")
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args(argv)
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    job = load(a.job)
    spec, folder = build(job)
    out = a.out or os.path.join(folder, "rerender.mp4")
    if a.blur is not None:
        spec.setdefault("_render", {})["blur"] = a.blur
    info = Studio3DEngine.render_reel(spec, out, audio_path=os.path.join(folder, "audio_mixed.wav"), assets_dir=os.path.join(folder, "assets"))
    print(json.dumps({"out": out, "frames": info.get("frames"), "seconds": info.get("seconds"), "warnings": info.get("warnings", [])}))
    if a.sheet:
        print("sheet", contact_sheet(spec, out, os.path.splitext(out)[0] + "_sheet.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
