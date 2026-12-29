"""Audio check of every published reel of one class: loudness, music under the voice, and the words a listener hears.
  venv/bin/python scripts/audio_report.py --class 2        writes output/class<N>/audio.md (and audio.json)
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--class", dest="cls", type=int, required=True); a = ap.parse_args(argv)
    from src.database.session import SessionLocal
    from src.models.entities import ReelJob
    from src.services import audio_check
    db = SessionLocal(); res, mis = {}, collections.Counter()
    for j in db.query(ReelJob).filter(ReelJob.class_level == a.cls, ReelJob.status == "PUBLISHED").order_by(ReelJob.created_at).all():
        f = os.path.dirname(j.local_video_path or "")
        meta = os.path.join(f, "speech_meta.json")
        if not os.path.exists(meta):
            continue
        r = audio_check.check(f, [w["word"] for w in json.load(open(meta, encoding="utf-8"))["words"]]); res[j.topic_title] = {"job": j.id[:8], **r}
        for x, y in r.get("misheard", []):
            mis[(x, y)] += 1
        print(j.topic_title, r.get("lufs"), r.get("music_gap_db"), r.get("heard"), r["problems"], flush=True)
    out = os.path.join("output", f"class{a.cls}"); os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, "audio.json"), "w"), indent=1)
    L = [f"# Class {a.cls}: audio check", "", f"Targets: {audio_check.TARGET_LUFS} LUFS, peaks under {audio_check.MAX_TP} dBTP, music {audio_check.MIN_GAP_DB}+ dB under the voice, "
         f"{audio_check.MIN_HEARD:.0%}+ of the words heard as written (Whisper, no script hint).", "",
         "| Reel | LUFS | Peak | Music under voice (dB) | Words heard | Problems |", "|---|---|---|---|---|---|"]
    for t, r in res.items():
        L.append(f"| {t} | {r.get('lufs')} | {r.get('true_peak')} | {r.get('music_gap_db')} | {r.get('heard', 0):.0%} | {'; '.join(r['problems'])} |")
    L += ["", "## Words heard as something else (most often first)", ""] + [f"- {c} x \"{x}\" heard as \"{y}\"" for (x, y), c in mis.most_common(30)]
    open(os.path.join(out, "audio.md"), "w").write("\n".join(L) + "\n")
    print("wrote", os.path.join(out, "audio.md"))


if __name__ == "__main__":
    main()
