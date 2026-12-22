"""Give a live Class 6 reel new scenes from today's scene designer, and republish it only if the reviewer scores it clearly better.
  venv/bin/python scripts/redesign_live.py <job prefix>            design, render frames, score old vs new, publish nothing
  venv/bin/python scripts/redesign_live.py <job prefix> --apply    also publish (scripts/publish_revisual.py) when the new design wins

The reel keeps its approved script, recorded voice, word timings, captions and quiz: the designer works on the reel's own beats,
so every new scene starts and ends where the old one did. Old and new frames (start and end of each beat) are judged by the same
reviewer for looks and for correctness; the new design must win on the sum by at least --margin (default 1.0 out of 20) and must
not lose correctness. Results: output/redesign/<job8>/ (design.json, frames, verdict.json).
"""
import argparse
import json
import os
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rerender_job  # noqa: E402

OUT = os.path.join(ROOT, "output", "redesign")


def live_beats(script):
    """The live storyboard's beats in the designer's own form (text, act, the act's planned visual, seconds)."""
    acts = {a.act_number: a for a in script.acts}
    beats = []
    for sc in script.storyboard.scenes:
        a = acts.get(sc.act_number)
        beats.append({"beat": sc.scene_number, "act": sc.act_number, "act_title": a.title if a else "", "acts": [sc.act_number],
                      "text": sc.spoken_line, "visual": (a.visual_direction if a else "") or "", "seconds": round(max(1.5, sc.end_sec - sc.start_sec), 1)})
    return beats


def score(spec, scenes, folder, assets):
    """Looks and correctness, judged at the same time on the start and end frame of every beat."""
    from src.services import frame_qa
    stills = frame_qa.render_beat_pairs(spec, scenes, folder, assets_dir=assets)
    items = [{"beat": sc.scene_number, "path": p, "narration": sc.spoken_line, "intent": (sc.scene3d or {}).get("intent", "") or sc.visual_prompt,
              "must_show": [str(m.get("what", "")) for m in (sc.scene3d or {}).get("must_show", []) if isinstance(m, dict)]} for sc, p in zip(scenes, stills)]
    with ThreadPoolExecutor(2) as ex:
        look, acc = ex.submit(frame_qa.judge_frames, items, ""), ex.submit(frame_qa.judge_frames, items, "", prompt_key="accuracy_prompt")
        look, acc = look.result(), acc.result()
    mean = lambda v: round(statistics.mean(x["score"] for x in v.values()), 2) if v else 0.0
    return {"looks": mean(look), "accuracy": mean(acc), "issues": {int(b): v["issues"][:2] for b, v in look.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("job"); ap.add_argument("--apply", action="store_true"); ap.add_argument("--margin", type=float, default=1.0)
    ap.add_argument("--engine", default=os.environ.get("ENGINE", "CLAUDE_CODE"))
    a = ap.parse_args(argv)
    from src.agents.scene3d_director import Scene3DDirector
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    from src.engines.tts.tts_engine import WordTimestamp
    from src.models.schemas import ReelGenerationTier, ReelScript

    job = rerender_job.load(a.job)
    folder = os.path.dirname(job.local_video_path); assets = os.path.join(folder, "assets")
    script = ReelScript.model_validate(json.loads(job.script_data))
    words = [WordTimestamp(**w) for w in json.load(open(os.path.join(folder, "speech_meta.json"), encoding="utf-8"))["words"]]
    work = os.path.join(OUT, job.id[:8]); os.makedirs(work, exist_ok=True)
    old_sb = script.storyboard
    old_spec = Studio3DEngine.build_spec(old_sb, look=old_sb.style_bible, word_timestamps=words)

    design_path = os.path.join(work, "design.json")
    if os.path.exists(design_path):   # a rerun reuses the design already made (no designer calls)
        design = json.load(open(design_path, encoding="utf-8"))
        new_sb = old_sb.model_copy(update={"scenes": [sc.model_copy(update={"scene3d": design["scene3d"][str(sc.scene_number)]}) for sc in old_sb.scenes],
                                           "style_bible": design["look"], "layout": design["layout"], "header": design.get("header")})
    else:
        sb = Scene3DDirector.direct_storyboard(script=script, subject=job.subject, class_level=job.class_level, exam_type="NCERT", assets_dir=assets,
                                               tier=ReelGenerationTier.FREE, provider=a.engine, beats=live_beats(script))
        by = {sc.scene_number: sc.scene3d for sc in sb.scenes}
        new_sb = old_sb.model_copy(update={"scenes": [sc.model_copy(update={"scene3d": by[sc.scene_number]}) for sc in old_sb.scenes],
                                           "style_bible": sb.style_bible, "layout": sb.layout, "header": sb.header, "visual_world": sb.visual_world})
    new_spec = Studio3DEngine.build_spec(new_sb, look=new_sb.style_bible, word_timestamps=words)
    json.dump({"look": new_sb.style_bible, "layout": new_sb.layout, "header": new_sb.header,
               "scene3d": {str(sc.scene_number): sc.scene3d for sc in new_sb.scenes},
               "scenes": {str(s["beat"]): s for s in new_spec["scenes"]}, "narrator": new_spec.get("narrator") or False},
              open(design_path, "w", encoding="utf-8"), ensure_ascii=False)

    old = score(old_spec, old_sb.scenes, os.path.join(work, "old"), assets)
    new = score(new_spec, new_sb.scenes, os.path.join(work, "new"), assets)
    gain = round((new["looks"] + new["accuracy"]) - (old["looks"] + old["accuracy"]), 2)
    wins = gain >= a.margin and new["accuracy"] >= old["accuracy"]
    verdict = {"job": job.id[:8], "title": script.topic_title, "old": old, "new": new, "gain": gain, "wins": wins}
    if wins:   # the design publish_revisual.py takes, kept so a winner can be published later (scripts/redesign_live_batch.py --publish-winners)
        d = json.load(open(design_path, encoding="utf-8"))
        file_design = {k: v for k, v in {"look": d["look"], "layout": d["layout"], "scenes": d["scenes"], "narrator": d.get("narrator")}.items() if v is not None}
        pub = os.path.join(work, "publish_design.json"); json.dump(file_design, open(pub, "w", encoding="utf-8"), ensure_ascii=False)
    if wins and a.apply:
        import publish_revisual
        verdict["publish_exit"] = publish_revisual.main([job.id[:8], "--design", pub, "--apply"])
    verdict["result"] = ("published" if verdict.get("publish_exit") == 0 else "publish refused") if "publish_exit" in verdict else ("better (not published)" if wins else "kept the live version")
    json.dump(verdict, open(os.path.join(work, "verdict.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: verdict[k] for k in ("job", "title", "gain", "wins", "result")} | {"old": {k: old[k] for k in ("looks", "accuracy")}, "new": {k: new[k] for k in ("looks", "accuracy")}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
