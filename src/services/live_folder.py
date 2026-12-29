"""A mirror of every reel that is live in the Conceptly app, on the Desktop:

  ~/Desktop/Conceptly live/Class 1 Mathematics/01 Finding the Furry Cat!/01 Finding The Furry Cat.mp4

The app database (through the app backend's Prisma client) is the truth: every Reel row's videoUrl is the video students get. A file
is copied from the studio's own render when one with that file name exists, else downloaded from the public URL. A reel whose live
video changed (a republish, a rollback) is replaced; a reel no longer live is removed. Only files this mirror wrote are ever
removed (manifest .conceptly_live.json). Called after every publish; also `venv/bin/python scripts/sync_live_folder.py`.
"""
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from typing import Any, Dict, List

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP_BACKEND = os.path.join(os.path.dirname(ROOT), "Conceptly", "apps", "backend")
DEST = os.environ.get("CONCEPTLY_LIVE_DIR", os.path.join(os.path.expanduser("~"), "Desktop", "Conceptly live"))
MANIFEST = ".conceptly_live.json"

_NODE = r'''
const { PrismaClient } = require("@prisma/client"); const p = new PrismaClient({ datasourceUrl: process.env.DIRECT_URL || undefined });
(async () => {
  const rows = await p.reel.findMany({ select: { id: true, title: true, videoUrl: true, topic: { select: { id: true, title: true,
    chapter: { select: { titleEn: true, order: true, subject: { select: { name: true, labelEn: true, classLevel: true } } } } } } } });
  console.log(JSON.stringify(rows)); await p.$disconnect();
})().catch(async (e) => { console.error(e.message); await p.$disconnect(); process.exit(1); });'''


def live_reels() -> List[Dict[str, Any]]:
    r = subprocess.run(["node", "-e", _NODE], cwd=APP_BACKEND, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"could not read the app's reels: {r.stderr.strip()[:200]}")
    return [x for x in json.loads(r.stdout) if (x.get("videoUrl") or "").startswith("http")
            and x["topic"]["chapter"]["subject"].get("classLevel")]   # school classes only (the other tracks hold placeholders the app hides)


def _safe(s: str) -> str:
    return re.sub(r"[\\/:*?\"<>|]+", "-", str(s or "")).strip(" .-")[:90] or "untitled"


def _local_copy(name: str) -> str:
    """The studio's own file with this name (output/jobs/<job>/, output/republish/...), if it exists."""
    m = re.match(r"reel_([0-9a-f-]{36})", name)
    if m:
        p = os.path.join(ROOT, "output", "jobs", m.group(1), name)
        if os.path.exists(p):
            return p
    for base in ("output/republish", "output/redesign", "For Youtube"):
        for dp, _, fs in os.walk(os.path.join(ROOT, base)):
            if name in fs:
                return os.path.join(dp, name)
    return ""


def sync(dest: str = DEST, log=print) -> Dict[str, int]:
    os.makedirs(dest, exist_ok=True)
    man_path = os.path.join(dest, MANIFEST)
    old = json.load(open(man_path)) if os.path.exists(man_path) else {}
    new: Dict[str, Dict[str, str]] = {}
    stats = {"live": 0, "copied": 0, "downloaded": 0, "kept": 0, "removed": 0, "failed": 0, "not_playable": 0}
    rows = live_reels()
    by_topic: Dict[str, List[Dict[str, Any]]] = {}
    for x in rows:
        by_topic.setdefault(x["topic"]["id"], []).append(x)
    chapters: Dict[tuple, int] = {}
    for x in rows:   # topic order inside a chapter: the topic id carries it (topic-maths1-01-...), else alphabetical
        ch = x["topic"]["chapter"]; key = (ch["subject"]["name"], ch["order"])
        chapters.setdefault(key, 0)
    for x in sorted(rows, key=lambda r: (r["topic"]["chapter"]["subject"].get("classLevel") or 99, r["topic"]["chapter"]["subject"]["name"], r["topic"]["chapter"]["order"], r["topic"]["id"], r["id"])):
        ch = x["topic"]["chapter"]; sub = ch["subject"]
        cls = f"Class {sub['classLevel']} " if sub.get("classLevel") else ""
        subj = re.sub(r"\s*\(Class \d+\)\s*", "", sub.get("labelEn") or sub["name"]).strip()
        course = _safe(f"{cls}{subj}" if cls and not sub["name"].lower().startswith("class") else sub["name"])
        siblings = sorted({r["topic"]["id"] for r in rows if r["topic"]["chapter"]["subject"]["name"] == sub["name"] and r["topic"]["chapter"]["order"] == ch["order"]})
        t_no = siblings.index(x["topic"]["id"]) + 1
        extra = f" ({by_topic[x['topic']['id']].index(x) + 1})" if len(by_topic[x["topic"]["id"]]) > 1 else ""
        rel = os.path.join(course, _safe(f"{ch['order']:02d} {ch['titleEn']}"), _safe(f"{t_no:02d} {x['topic']['title']}{extra}") + ".mp4")
        url = x["videoUrl"]; path = os.path.join(dest, rel); stats["live"] += 1
        if old.get(rel, {}).get("url") == url and os.path.exists(path):
            new[rel] = old[rel]; stats["kept"] += 1; continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        name = url.rsplit("/", 1)[-1].split("?")[0]; src = _local_copy(name)
        try:
            if src:
                shutil.copy2(src, path + ".part"); stats["copied"] += 1
            else:
                urllib.request.urlretrieve(url, path + ".part"); stats["downloaded"] += 1
            os.replace(path + ".part", path)
            new[rel] = {"url": url, "reel": x["id"]}
        except urllib.error.HTTPError as e:   # 403/404: the app hides a reel with no playable video, so it is not live
            stats["not_playable"] += 1
            if os.path.exists(path + ".part"):
                os.remove(path + ".part")
            continue
        except Exception as e:
            stats["failed"] += 1; log(f"  could not get {rel}: {e}")
            if os.path.exists(path + ".part"):
                os.remove(path + ".part")
            if rel in old:
                new[rel] = old[rel]
    for rel in set(old) - set(new):   # no longer live: remove what this mirror wrote, and folders it leaves empty
        p = os.path.join(dest, rel)
        if os.path.exists(p):
            os.remove(p); stats["removed"] += 1
        d = os.path.dirname(p)
        while d.startswith(dest) and d != dest and os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d); d = os.path.dirname(d)
    for dp, ds, fs in sorted(os.walk(dest), key=lambda w: -len(w[0])):   # folders left empty (a course with nothing playable)
        if dp != dest and not os.listdir(dp):
            os.rmdir(dp)
    stats["live"] -= stats["not_playable"]
    json.dump(new, open(man_path, "w"), indent=1, ensure_ascii=False)
    log(f"Conceptly live: {stats['live']} live reels in {dest} ({stats['copied']} copied, {stats['downloaded']} downloaded, {stats['kept']} unchanged, {stats['removed']} removed, {stats['failed']} failed)")
    return stats


def sync_quietly() -> None:
    """For the publish scripts: never let a mirror problem fail a publish."""
    try:
        sync(log=lambda m: print(m, flush=True))
    except Exception as e:
        print(f"  (Conceptly live folder not updated: {e})", flush=True)
