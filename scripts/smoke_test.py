"""Quick check before a batch (about 2 minutes): every teaching piece builds from its defaults, and the real renderer draws
stills of a few published reels and of the young pieces without an engine error.
  venv/bin/python scripts/smoke_test.py            exit code 0 = pass
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BAD = ("Cannot read", "TypeError", "ReferenceError", "is not a function", "is not defined", "NaN")


def pieces() -> list:
    """Every teaching move expanded with no fields of its own: none may throw."""
    from src.services import teach, teach_kit  # noqa: F401  (teach_kit registers the moves)
    bad = []
    for mv in sorted(teach.MOVES):
        d = {"objects": [{"type": "teach", "id": "p", "move": mv, "at": 0.5}]}
        try:
            teach.expand(d)
        except Exception as e:   # the expander reports bad fields as problems; an exception is a bug
            bad.append(f"teach {mv}: {type(e).__name__}: {e}")
    return bad


def renders(n_jobs: int = 3) -> list:
    import rerender_job
    from src.database.session import SessionLocal
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    from src.engines.tts.tts_engine import WordTimestamp
    from src.models.entities import ReelJob
    from src.models.schemas import ReelScript
    from src.services import teach
    db = SessionLocal(); bad = []
    jobs = (db.query(ReelJob).filter(ReelJob.status == "PUBLISHED", ReelJob.local_video_path.isnot(None))
            .order_by(ReelJob.updated_at.desc()).limit(n_jobs).all())
    spec0 = None
    for j in jobs:
        job = rerender_job.load(j.id[:8]); folder = os.path.dirname(job.local_video_path)
        meta = os.path.join(folder, "speech_meta.json")
        if not os.path.exists(meta):
            continue
        sb = ReelScript.model_validate(json.loads(job.script_data)).storyboard
        words = [WordTimestamp(**w) for w in json.load(open(meta, encoding="utf-8"))["words"]]
        spec = Studio3DEngine.build_spec(sb, look=sb.style_bible, word_timestamps=words); spec0 = spec0 or (spec, folder)
        times = [round((float(s["start"]) + float(s["end"])) / 2, 2) for s in spec["scenes"]][::3]
        bad += check(Studio3DEngine, spec, times, os.path.join(folder, "assets"), job.topic_title)
    if spec0:   # the young pieces, in the first reel's world
        spec, folder = json.loads(json.dumps(spec0[0])), spec0[1]
        demo = [("tens_ones", {"number": 43}), ("picture_graph", {"data": [{"label": "A", "value": 3}, {"label": "B", "value": 5}], "ask": "most"}),
                ("seasons", {"now": "Monsoon"}), ("shadow_match", {"items": [{"item": {"type": "prop", "prefab": "mango"}}, {"item": {"type": "prop", "prefab": "carrot"}}]}),
                ("combine", {"groups": [{"item": {"type": "prop", "prefab": "mango"}, "count": 3}, {"item": {"type": "prop", "prefab": "mango"}, "count": 2}], "count_along": True})]
        sc0, out, t = spec["scenes"][0], [], 0.0
        for mv, a in demo:
            d = {"objects": [{"type": "teach", "id": "p", "move": mv, "at": 0.3, **a}]}; teach.expand(d)
            s = dict(sc0); s.update({"id": mv, "start": t, "end": t + 6, "objects": d["objects"], "camera": {"fit": ["p"], "elevation": 30}, "overlays": []})
            s.pop("presenter", None); s.pop("narrator_cues", None); out.append(s); t += 6
        spec.update({"scenes": out, "duration": t, "captions": []})
        bad += check(Studio3DEngine, spec, [i * 6 + 5 for i in range(len(out))], os.path.join(folder, "assets"), "young pieces", lint=True)
    return bad


def check(engine, spec, times, assets, name, lint: bool = False) -> list:
    out = tempfile.mkdtemp(prefix="smoke_")
    try:
        files = engine.render_stills(spec, times, out, assets_dir=assets)
    except Exception as e:
        return [f"{name}: render failed: {str(e)[:300]}"]
    bad = [f"{name}: {len(files)} of {len(times)} stills" ] if len(files) != len(times) else []
    if not lint:
        print(f"  {name}: {len(files)} stills"); return bad
    try:
        warns = engine.lint(spec, assets_dir=assets)
    except Exception as e:
        return bad + [f"{name}: lint failed: {str(e)[:300]}"]
    bad += [f"{name}: {w[:200]}" for w in warns if any(k in w for k in BAD)]
    print(f"  {name}: {len(files)} stills, {len(warns)} warnings")
    return bad


def main() -> int:
    bad = pieces()
    print(f"teaching pieces: {'ok' if not bad else len(bad)} problems")
    bad += renders()
    for b in bad:
        print("FAIL", b)
    print("SMOKE TEST", "PASSED" if not bad else "FAILED")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
