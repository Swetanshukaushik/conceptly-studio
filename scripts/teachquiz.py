"""TeachQuiz (after Code2Video): does the PICTURE teach? The local vision model sees a reel's frames in order, without sound, and
answers the reel's own quiz; it also answers once with no pictures. The score is what the pictures added: with minus without.
  venv/bin/python scripts/teachquiz.py --job 2053c147 1b5d9997 ...       or  --class 2
Writes output/teachquiz/<job>.json and prints one line per reel. Free (Qwen3-VL on this Mac).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "output", "teachquiz")


def sheet(video: str, scenes: list, path: str) -> str:
    """One picture: the middle of every beat in a grid of three columns, numbered in order."""
    from PIL import Image, ImageDraw
    tmp = tempfile.mkdtemp(prefix="tq_"); ims = []
    for i, sc in enumerate(scenes):
        t = sc["start_sec"] + 0.6 * (sc["end_sec"] - sc["start_sec"]); p = os.path.join(tmp, f"{i}.jpg")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=300:-1", p], check=True)
        ims.append(Image.open(p).convert("RGB"))
    w, h = ims[0].size; cols = 3; rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (cols * w, rows * (h + 30)), "white"); d = ImageDraw.Draw(out)
    for i, im in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + 30); d.text((x + 8, y + 8), f"Picture {i + 1}", fill="black"); out.paste(im, (x, y + 30))
    out.save(path, quality=85); return path


def ask_quiz(questions, image=None):
    from src.services import local_vlm
    items = []
    for q in questions:
        opts = "\n".join(f"{chr(65 + k)}. {o['text']}" for k, o in enumerate(q["options"]))
        lead = ("These numbered pictures are a short lesson for young children, in order, with no sound. Using only what the pictures show, "
                if image else "Without any pictures, using only what you already know, ")
        items.append({"images": [image] if image else [], "prompt": f"{lead}answer the question.\n\n{q['text']}\n{opts}\n\nReply with the letter only."})
    ans = local_vlm.ask(items, max_tokens=8)
    got = []
    for q, a in zip(questions, ans):
        m = re.search(r"[A-D]", a or ""); k = ord(m.group(0)) - 65 if m else -1
        got.append(k >= 0 and k < len(q["options"]) and q["options"][k]["id"] == q["correctOptionId"])
    return got


def run(job) -> dict:
    sb = json.loads(job.script_data)["storyboard"]; quiz = json.loads(job.quiz_data or "{}").get("questions") or []
    video = next((os.path.join(os.path.dirname(job.local_video_path), f) for f in os.listdir(os.path.dirname(job.local_video_path))
                  if f.startswith("reel_") and f.endswith(".mp4") and "_hi" not in f), None)
    if not quiz or not video:
        return {}
    os.makedirs(OUT, exist_ok=True)
    img = sheet(video, sb["scenes"], os.path.join(OUT, f"{job.id[:8]}_sheet.jpg"))
    with_p, without = ask_quiz(quiz, img), ask_quiz(quiz)
    r = {"job": job.id, "topic": job.topic_title, "questions": len(quiz), "with_pictures": sum(with_p), "without": sum(without),
         "teachquiz": round((sum(with_p) - sum(without)) / len(quiz), 2), "detail": [{"q": q["text"], "with": a, "without": b} for q, a, b in zip(quiz, with_p, without)]}
    json.dump(r, open(os.path.join(OUT, f"{job.id[:8]}.json"), "w"), indent=1, ensure_ascii=False)
    return r


COUNT_MOVES = {"combine": lambda o: sum(int(g.get("count", 0)) for g in o.get("groups") or [] if isinstance(g, dict)) or None,
               "groups": lambda o: int(o.get("rows", 2)) * int(o.get("per", 3)),
               "take_away": lambda o: int(o.get("count", 5)) - int(o.get("take", 1)),
               "share": lambda o: int(o.get("count", 6)),
               "tens_ones": lambda o: int(o.get("number", 0)) // 10 or None}


def _thing(o):
    it = o.get("item") or ((o.get("groups") or [{}])[0].get("item") if isinstance((o.get("groups") or [{}])[0], dict) else None) or {}
    name = (it.get("prefab") or it.get("asset") or it.get("label") or "things").replace("food_", "").replace("_01", "").replace("_", " ")
    return "bundles of ten sticks" if o.get("move") == "tens_ones" else (name if name.endswith("s") else name + "s")


def visual(job) -> dict:
    """Can a child count what the picture shows? For every beat with a counting piece: its END frame, 'how many <things>?', four
    choices around the true count (from the design). The share answered right is the reel's visual score."""
    import random
    sb = json.loads(job.script_data)["storyboard"]
    video = next((os.path.join(os.path.dirname(job.local_video_path), f) for f in os.listdir(os.path.dirname(job.local_video_path))
                  if f.startswith("reel_") and f.endswith(".mp4") and "_hi" not in f), None)
    qs, truth = [], []
    tmp = tempfile.mkdtemp(prefix="tqv_")
    for sc in sb["scenes"]:
        for o in (sc.get("scene3d") or {}).get("objects") or []:
            name = None
            if isinstance(o, dict) and o.get("kit") and o.get("children"):   # an expanded teaching piece: count its real things, the most common kind
                kinds = {}
                for c in o["children"]:
                    if isinstance(c, dict) and c.get("type") in ("prop", "model"):
                        k = c.get("prefab") or c.get("asset"); kinds[k] = kinds.get(k, 0) + 1
                k, n = max(kinds.items(), key=lambda kv: kv[1]) if kinds else (None, None)
                if k in ("rupee_coin",) or not k:
                    name = "coins" if k else None
                else:
                    name = k.replace("food_", "").replace("_01", "").replace("_", " ") + "s"
            elif isinstance(o, dict) and o.get("type") == "teach" and o.get("move") in COUNT_MOVES:
                try:
                    n = COUNT_MOVES[o["move"]](o); name = _thing(o)
                except (TypeError, ValueError):
                    n = None
            else:
                continue
            o = {**o, "_name": name}
            if not n or n > 20:
                continue
            p = os.path.join(tmp, f"{sc['scene_number']}.jpg")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{sc['end_sec'] - 0.3:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=540:-1", p], check=True)
            opts = sorted({n, max(0, n - 1), n + 1, n + 2} if n > 1 else {1, 2, 3, 4})[:4]; random.Random(n).shuffle(opts)
            qs.append({"images": [p], "prompt": f"Count carefully. How many {o.get('_name') or _thing(o)} can you see in this picture?\n" + "\n".join(f"{chr(65 + k)}. {v}" for k, v in enumerate(opts)) + "\nReply with the letter only."})
            truth.append(opts.index(n)); break
    if not qs:
        return {}
    from src.services import local_vlm
    ans = local_vlm.ask(qs, max_tokens=8)
    right = sum(1 for a, t in zip(ans, truth) if (re.search(r"[A-D]", a or "") or [None])[0] == chr(65 + t) if re.search(r"[A-D]", a or ""))
    return {"job": job.id, "topic": job.topic_title, "count_questions": len(qs), "counted_right": right, "visual": round(right / len(qs), 2)}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--job", nargs="*", default=[]); ap.add_argument("--class", dest="cls", type=int); ap.add_argument("--visual", action="store_true", help="counting questions only the pictures can answer")
    a = ap.parse_args(argv)
    from src.database.session import SessionLocal
    from src.models.entities import ReelJob
    db = SessionLocal(); q = db.query(ReelJob).filter(ReelJob.status == "PUBLISHED")
    jobs = [j for j in (q.filter(ReelJob.class_level == a.cls).all() if a.cls else q.all()) if not a.job or any(j.id.startswith(p) for p in a.job)]
    if a.visual:
        res = [r for r in (visual(j) for j in jobs) if r]
        for r in res:
            print(f"{r['topic'][:34]:34s} counted right {r['counted_right']}/{r['count_questions']}", flush=True)
        if res:
            print(f"visual count score {sum(r['counted_right'] for r in res)}/{sum(r['count_questions'] for r in res)} over {len(res)} reels")
        return
    tot = []
    for j in jobs:
        r = run(j)
        if r:
            tot.append(r); print(f"{r['topic'][:34]:34s} with pictures {r['with_pictures']}/{r['questions']}, without {r['without']}/{r['questions']}, TeachQuiz {r['teachquiz']:+.2f}", flush=True)
    if tot:
        print(f"mean TeachQuiz {sum(r['teachquiz'] for r in tot) / len(tot):+.2f} over {len(tot)} reels; with pictures {sum(r['with_pictures'] for r in tot)}/{sum(r['questions'] for r in tot)}")


if __name__ == "__main__":
    main()
