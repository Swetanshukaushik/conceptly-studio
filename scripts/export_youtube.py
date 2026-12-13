"""Copy published reels into the local "For Youtube" folder, one .mp4 and one .txt description per reel.

  venv/bin/python scripts/export_youtube.py --class 7 --subject Mathematics     one book
  venv/bin/python scripts/export_youtube.py --all                               every published reel

Layout:  For Youtube/<Class N Subject>/<NN - Chapter>/<NN - Topic>.mp4  and  .txt
Re-running only adds what is new (and refreshes the .txt files). The folder is local (git-ignored): it holds the final videos.
"""
import argparse
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import ReelJob  # noqa: E402
from src.services import app_publish  # noqa: E402

OUT = os.path.join(ROOT, "For Youtube")


def clean(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|]', "-", name or "")).strip()[:90]


def description(job, script, quiz, where_book, ch_no, ch_title, n) -> str:
    notes = script.get("summary_notes") or []
    qs = (quiz or {}).get("questions") or []
    tags = ["#NCERT", f"#Class{job.class_level}", "#" + re.sub(r"[^A-Za-z]", "", job.subject or ""), "#" + re.sub(r"[^A-Za-z0-9]", "", job.topic_title.title())[:40], "#Shorts"]
    lines = [
        script.get("title") or job.topic_title,
        "",
        f"{where_book} · Chapter {ch_no}: {ch_title} · Topic {n}: {job.topic_title}",
        f"Length: about {int(job.duration_sec or script.get('estimated_duration_sec') or 45)} seconds, vertical 9:16",
        "",
        "Short description:",
        f"{script.get('hook', '').strip()} {script.get('key_takeaway', '').strip()}".strip(),
        "",
        "What is inside:",
        *[f"- {x}" for x in notes],
    ]
    if qs:
        q = qs[0]; right = next((o["text"] for o in q["options"] if o["id"] == q["correctOptionId"]), "")
        lines += ["", f"Quiz at the end: {q['text']}", f"Answer: {right}"]
    lines += ["", " ".join(tags), "", "Made with Conceptly Studio, following the NCERT syllabus."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--class", dest="cls", type=int); ap.add_argument("--subject"); ap.add_argument("--all", action="store_true")
    a = ap.parse_args(argv)
    db = SessionLocal()
    q = db.query(ReelJob).filter(ReelJob.status == "PUBLISHED")
    if not a.all:
        q = q.filter(ReelJob.class_level == a.cls, ReelJob.subject == a.subject)
    jobs = q.all()
    rows = []
    for j in jobs:
        pack = app_publish.find_pack(j)
        ch_no = int(pack["ncert"]["chapter_no"]) if pack else 99
        ch_title = pack["ncert"].get("chapter_title", "More topics") if pack else "More topics"
        order = int(pack["topic"]["order"]) if pack else 99
        rows.append((ch_no, order, ch_title, j))
    added = 0
    for ch_no, order, ch_title, j in sorted(rows, key=lambda r: (r[3].class_level or 0, r[3].subject or "", r[0], r[1])):
        src = app_publish.local_video(j)
        if not src:
            print(f"skipped (no video file): {j.topic_title}"); continue
        book = f"Class {j.class_level} {j.subject}"
        folder = os.path.join(OUT, clean(book), clean(f"{ch_no:02d} - {ch_title}"))
        os.makedirs(folder, exist_ok=True)
        base = clean(f"{order:02d} - {j.topic_title}")
        mp4, txt = os.path.join(folder, base + ".mp4"), os.path.join(folder, base + ".txt")
        if not os.path.exists(mp4) or os.path.getsize(mp4) != os.path.getsize(src):
            shutil.copyfile(src, mp4); added += 1
        script, quiz = json.loads(j.script_data or "{}"), json.loads(j.quiz_data or "{}")
        open(txt, "w", encoding="utf-8").write(description(j, script, quiz, book, ch_no, ch_title, order))
    print(f"{len(rows)} published reels; {added} videos copied into '{OUT}'")


if __name__ == "__main__":
    main()
