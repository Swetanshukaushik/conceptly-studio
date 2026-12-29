"""Re-render a live reel (any class) with the current engine (optionally with a new scene design) and publish it, one reel at a time.

  venv/bin/python scripts/publish_revisual.py <job prefix> [--design content/revisuals/x.json]            check and render only
  venv/bin/python scripts/publish_revisual.py <job prefix> [--design ...] --apply                          also upload and repoint the live reel
  venv/bin/python scripts/publish_revisual.py <job prefix> --rollback                                     undo the last republish of that reel

The script, voice, word timings and quiz never change. Publishing is refused unless every check passes:
renderer lint has no hard problems, the video is 1080x1920 and as long as the voice, and the upload is publicly reachable.
The new video goes up under a new file name (<old>_vN.mp4), the old file stays in the bucket, only that one Reel row
changes, and every change is appended to output/republish/rollback.jsonl with the previous link.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import rerender_job  # noqa: E402
import revisualize_job  # noqa: E402

OUT = os.path.join(ROOT, "output", "republish")
APP_BACKEND = os.environ.get("APP_BACKEND_DIR", os.path.join(os.path.dirname(ROOT), "Conceptly", "apps", "backend"))
API = os.environ.get("CONCEPTLY_PUBLIC_API", "https://conceptly-api.onrender.com/v1")


def env():
    out = {}
    for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.rstrip("\n").split("=", 1); out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def live_entry(job):
    """The live app rows of a published reel: the Class 6 bundle, else the stable ids the app publisher gives every reel."""
    b = json.load(open(os.path.join(ROOT, "output", "class6_app_bundle.json")))
    for c in b["chapters"]:
        for t in c["topics"]:
            if t["studioJobId"] == job.id:
                return {**t, "folder": "class6"}
    if job.status != "PUBLISHED":
        raise SystemExit(f"job {job.id} is not published in the app")
    from src.services import app_publish
    t = app_publish.bundle_for(job)["chapters"][0]["topics"][0]
    return {**t, "folder": f"class{int(job.class_level or 0)}"}


def api_reel(topic_id):
    import time
    for wait in (0, 20, 60, 120):   # the public API rate-limits bursts (429): wait and ask again
        time.sleep(wait)
        try:
            data = json.load(urllib.request.urlopen(f"{API}/topics/{topic_id}/reels", timeout=90)); break
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait == 120:
                raise
    data = data if isinstance(data, list) else data.get("data", data)
    return data[0]


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", path], capture_output=True, text=True)
    d = json.loads(r.stdout); v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return v["width"], v["height"], float(d["format"]["duration"]), any(s["codec_type"] == "audio" for s in d["streams"])


def hard_problems(problems):
    from src.agents.scene3d_director import Scene3DDirector
    return [p for p in problems if not Scene3DDirector._is_soft(p) and not Scene3DDirector._is_must_show(p)]   # a missing key visual is a note, as in the designer


def repoint(reel_id, url):
    """Sets one Reel row's videoUrl in the app database (read back inside the transaction)."""
    node = r'''
const { PrismaClient } = require("@prisma/client"); const p = new PrismaClient({ datasourceUrl: process.env.DIRECT_URL || undefined });
(async () => { const id = process.env.REEL, url = process.env.NEW;
  const before = await p.reel.findUnique({ where: { id }, select: { videoUrl: true } }); if (!before) throw new Error("reel row not found");
  const r = await p.$transaction(async (tx) => { const x = await tx.reel.update({ where: { id }, data: { videoUrl: url } }); if (x.videoUrl !== url) throw new Error("read-back mismatch"); return x; });
  console.log(JSON.stringify({ before: before.videoUrl, after: r.videoUrl })); await p.$disconnect(); })().catch(async (e) => { console.error(e.message); await p.$disconnect(); process.exit(1); });'''
    return subprocess.run(["node", "-e", node], cwd=APP_BACKEND, capture_output=True, text=True, env={**os.environ, "REEL": reel_id, "NEW": url})


def rollback(entry):
    """Points the live reel back at the video it showed before its last republish, and logs that change too."""
    log = os.path.join(OUT, "rollback.jsonl"); last = None
    for line in open(log, encoding="utf-8"):
        e = json.loads(line)
        if e["reel"] == entry["reel"]["id"]: last = e
    if not last: print(json.dumps({"result": "refused: no republish of this reel to undo"})); return 7
    res = repoint(entry["reel"]["id"], last["previous"])
    if res.returncode != 0: print(json.dumps({"result": f"refused: database update failed ({res.stderr.strip()[-200:]})"})); return 5
    change = json.loads([l for l in res.stdout.splitlines() if l.startswith("{")][-1])
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"reel": entry["reel"]["id"], "topic": entry["id"], "previous": change["before"], "new": change["after"], "rollback": True}) + "\n")
    live = api_reel(entry["id"])["videoUrl"]
    print(json.dumps({"job": entry["studioJobId"][:8], "result": "rolled back" if live == last["previous"] else "rolled back, but the API still shows the newer link", "live_now": live.split("/")[-1]}, indent=1))
    return 0 if live == last["previous"] else 6


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("job"); ap.add_argument("--design"); ap.add_argument("--apply", action="store_true"); ap.add_argument("--rollback", action="store_true")
    a = ap.parse_args(argv)
    from src.engines.render.tier_free.studio3d_engine import Studio3DEngine
    job = rerender_job.load(a.job)
    entry = live_entry(job)
    if a.rollback:
        rc = rollback(entry)
        from src.services import live_folder
        live_folder.sync_quietly()
        return rc
    spec, folder = rerender_job.build(job)
    if a.design:
        spec = revisualize_job.apply(spec, json.load(open(a.design, encoding="utf-8")))
    assets = os.path.join(folder, "assets")
    lint = Studio3DEngine.lint(spec, assets_dir=assets)
    hard = hard_problems(lint)
    report = {"job": job.id[:8], "title": entry["title"], "design": a.design, "lint_total": len(lint), "lint_hard": hard}
    if hard:
        report["result"] = "refused: hard lint problems"; print(json.dumps(report, indent=1)); return 2
    os.makedirs(OUT, exist_ok=True)
    base = os.path.splitext(entry["videoFile"])[0]
    current = api_reel(entry["id"])["videoUrl"] if a.apply else ""
    m = re.search(rf"{re.escape(base)}_v(\d+)\.mp4$", current or "")
    version = (int(m.group(1)) + 1) if m else 2
    name = f"{base}_v{version}.mp4"; out = os.path.join(OUT, name)
    Studio3DEngine.render_reel(spec, out, audio_path=os.path.join(folder, "audio_mixed.wav"), assets_dir=assets)
    w, h, dur, has_audio = probe(out)
    report.update({"video": out, "size": [w, h], "duration": round(dur, 2), "voice_duration": round(spec["duration"], 2)})
    if (w, h) != (1080, 1920) or not has_audio or abs(dur - spec["duration"]) > 0.25 or os.path.getsize(out) < 300_000:
        report["result"] = "refused: video checks failed"; print(json.dumps(report, indent=1)); return 3
    if not a.apply:
        report["result"] = "rendered and checked (not published: pass --apply)"; print(json.dumps(report, indent=1)); return 0
    e = env(); url = e["SUPABASE_URL"].rstrip("/"); key = e["SUPABASE_SERVICE_KEY"]
    req = urllib.request.Request(f"{url}/storage/v1/object/reels/{entry['folder']}/{name}", data=open(out, "rb").read(), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "apikey": key, "Content-Type": "video/mp4", "x-upsert": "false", "Cache-Control": "public, max-age=31536000"})
    urllib.request.urlopen(req, timeout=600)
    public = f"{url}/storage/v1/object/public/reels/{entry['folder']}/{name}"
    head = urllib.request.urlopen(urllib.request.Request(public, method="HEAD"), timeout=60)
    if head.status != 200 or int(head.headers.get("Content-Length", 0)) != os.path.getsize(out):
        report["result"] = "refused: uploaded file not publicly reachable intact"; print(json.dumps(report, indent=1)); return 4
    res = repoint(entry["reel"]["id"], public)
    if res.returncode != 0:
        report["result"] = f"refused: database update failed ({res.stderr.strip()[-200:]})"; print(json.dumps(report, indent=1)); return 5
    change = json.loads([l for l in res.stdout.splitlines() if l.startswith("{")][-1])
    with open(os.path.join(OUT, "rollback.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"reel": entry["reel"]["id"], "topic": entry["id"], "previous": change["before"], "new": change["after"]}) + "\n")
    live = api_reel(entry["id"])["videoUrl"]
    report.update({"published": public.split("/")[-1], "live_now": live.split("/")[-1], "result": "published" if live == public else "published, but the API still shows the old link"})
    print(json.dumps(report, indent=1))
    from src.services import live_folder
    live_folder.sync_quietly()   # the Desktop mirror swaps in the new video
    return 0 if live == public else 6


if __name__ == "__main__":
    sys.exit(main())
