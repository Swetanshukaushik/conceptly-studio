"""Export the finished Class 6 NCERT Science reels as one JSON bundle shaped like the Conceptly app's database
(Subject > Chapter > Topic > Reel + QuizQuestion), ready for scripts/seed_class6_app_db.js.

  venv/bin/python scripts/export_class6_for_app.py            writes output/class6_app_bundle.json

The video URL is left as a file name (`videoFile`); the seeder joins it to the public base URL where the videos are hosted.
Hindi chapter titles are a first draft for a Hindi reader to check.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import ReelJob  # noqa: E402

HINDI = {1: "विज्ञान की अद्भुत दुनिया", 2: "जीव जगत में विविधता", 3: "सोच-समझकर भोजन: स्वस्थ शरीर की राह", 4: "चुंबकों की खोज",
         5: "लंबाई और गति का मापन", 6: "हमारे आसपास के पदार्थ", 7: "तापमान और उसका मापन", 8: "जल की अवस्थाओं की यात्रा",
         9: "दैनिक जीवन में पृथक्करण की विधियाँ", 10: "जीवित प्राणी: उनकी विशेषताओं की खोज", 11: "प्रकृति के खज़ाने", 12: "पृथ्वी से परे"}


def main():
    syl = json.load(open("config/syllabus/science_6.json"))
    db = SessionLocal()
    jobs = {j.id[:8]: j for j in db.query(ReelJob).filter(ReelJob.class_level == 6, ReelJob.exam_type == "NCERT").all()}
    bundle = {"subject": {"id": "science-6", "name": "Class 6 Science", "labelEn": "Science (Class 6)", "labelHi": "विज्ञान (कक्षा 6)",
                          "examType": "SCHOOL", "classLevel": 6, "iconName": "flask-outline"}, "chapters": []}
    for ch in syl["chapters"]:
        chap = {"id": f"chap-science6-{ch['no']:02d}", "titleEn": ch["title"], "titleHi": HINDI[ch["no"]], "order": ch["no"], "topics": []}
        for r in ch["reels"]:
            j = jobs[r["job"]]
            script, quiz = json.loads(j.script_data), json.loads(j.quiz_data)
            slug = re.sub(r"^ch\d+_", "", r["slug"]).replace("_", "-")
            tid = f"topic-science6-{ch['no']:02d}-{slug}"
            notes = script.get("summary_notes") or []
            chap["topics"].append({
                "id": tid, "title": script.get("title") or j.topic_title, "difficulty": "easy", "cheatSheet": notes,
                "studioJobId": j.id, "videoFile": os.path.basename(j.local_video_path), "videoPath": j.local_video_path,
                "reel": {"id": f"reel-science6-{ch['no']:02d}-{slug}-1", "title": script.get("title") or j.topic_title, "durationSec": int(j.duration_sec),
                         "keyTakeaway": script.get("key_takeaway", ""), "summaryNotes": notes, "interviewPitch": script.get("interview_pitch") or ""},
                "quiz": [{"id": f"quiz-science6-{ch['no']:02d}-{slug}-{n}", "text": q["text"], "options": [{"id": o["id"], "text": o["text"]} for o in q["options"]],
                          "correctOptionId": q["correctOptionId"], "explanation": q.get("explanation", ""), "order": n}
                         for n, q in enumerate(quiz["questions"], 1)]})
        bundle["chapters"].append(chap)
    topics = [t for c in bundle["chapters"] for t in c["topics"]]
    assert len(topics) == 48 and len({t["id"] for t in topics}) == 48
    os.makedirs("output", exist_ok=True)
    json.dump(bundle, open("output/class6_app_bundle.json", "w"), indent=1, ensure_ascii=False)
    print(f"wrote output/class6_app_bundle.json: 1 subject, {len(bundle['chapters'])} chapters, {len(topics)} topics, {sum(len(t['quiz']) for t in topics)} quiz questions")


if __name__ == "__main__":
    main()
