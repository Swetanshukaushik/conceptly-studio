"""Old writer (the published v1 scripts) vs the new writer (v2) on the same topics, judged blind, with free rule checks alongside.

  venv/bin/python scripts/eval_writer.py [--engine CLAUDE_CODE] [--n 12]

Topics: N published reels spread over classes and subjects. The v1 side is the script that was actually published (no call spent
re-writing it); v2 writes the same topic with the same NCERT grounding. A judge sees the two narrations as A and B in random order,
scores both on 8 qualities out of 10 and picks a winner. Each topic's result is cached in output/writer_eval/cache/, so a run stopped
by a usage limit continues where it stopped. Writes docs/writer_eval.md.

Limits, stated in the report: the judge is the same model family as the writer, so the rule checks (cause links, quiz invitations,
sentence length, words) are reported next to the judge's scores as a model-free signal.
"""
import argparse
import json
import os
import random
import re
import statistics
import sys
from collections import defaultdict
from typing import Dict, List

from pydantic import BaseModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.agents.writer_v2 import SCORES, WriterV2  # noqa: E402
from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import ReelJob  # noqa: E402
from src.models.schemas import ReelGenerationTier  # noqa: E402
from src.services import quality_gate, reel_options  # noqa: E402
from src.services.llm_factory import LLMFactory  # noqa: E402

CACHE = os.path.join(ROOT, "output", "writer_eval", "cache")


class Side(BaseModel):
    hook: int
    clarity: int
    reasoning: int
    accuracy: int
    engagement: int
    visual: int
    voice: int
    payoff: int


class Verdict(BaseModel):
    A: Side
    B: Side
    winner: str
    why: str


JUDGE = ("You are judging two narrations of the same 30–60 second teaching reel for Indian school students, written by two different writers. "
         "Score each out of 10 on: hook (stops a scrolling 13-year-old), clarity (could explain it to a friend after one watch), reasoning (every step caused, "
         "nothing circular), accuracy (facts, numbers, NCERT level), engagement (questions/surprises, pull to keep watching), visual (every beat showable as a "
         "concrete moving scene), voice (right for the age, natural spoken rhythm, no filler or theatrics), payoff (ending answers the hook memorably). "
         "Be strict and fair; judge only what is written. Then name the winner ('A' or 'B') and say why in two sentences.")


def narration(acts) -> str:
    return "\n".join(f"[{a['title']}] {a['spoken_text']}" for a in acts)


def rules(acts) -> Dict:
    text = " ".join(a["spoken_text"] for a in acts)
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    lens = [len(s.split()) for s in sents]
    return {"words": len(text.split()), "explain_problems": len(quality_gate.explain_problems({"acts": acts})),
            "quiz_invite": bool(re.search(WriterV2.CTA, acts[-1]["spoken_text"], re.I)),
            "avg_sentence": round(statistics.mean(lens), 1) if lens else 0, "short_fragments": sum(1 for n in lens if n <= 3)}


def pick(n: int) -> List[ReelJob]:
    db = SessionLocal()
    jobs = db.query(ReelJob).filter(ReelJob.status == "PUBLISHED").order_by(ReelJob.topic_title).all()
    groups = defaultdict(list)
    for j in jobs:
        groups[(j.class_level, j.subject)].append(j)
    rnd = random.Random(7); out = []
    for g in groups.values():
        rnd.shuffle(g)
    while len(out) < n and any(groups.values()):   # round-robin over class+subject so every group is represented
        for k in list(groups):
            if groups[k] and len(out) < n:
                out.append(groups[k].pop())
    return out


def one(job: ReelJob, engine: str) -> Dict:
    path = os.path.join(CACHE, f"{job.id}.json")
    if os.path.exists(path):
        return json.load(open(path))
    v1 = json.loads(job.script_data)
    v1_acts = [{"title": a["title"], "spoken_text": a["spoken_text"]} for a in v1["acts"]]
    _, s2, _ = WriterV2.write(topic_title=job.topic_title, exam_type=job.exam_type or "NCERT", class_level=job.class_level, subject=job.subject,
                              tier=ReelGenerationTier.FREE, provider=engine, target_duration_sec=int(v1.get("estimated_duration_sec") or 45),
                              topic_id=job.topic_id, notes=reel_options.grounding_notes(job) or None)
    rep = WriterV2.last_report
    v2_acts = [{"title": a.title, "spoken_text": a.spoken_text} for a in s2.acts]
    flip = random.random() < 0.5
    A, B = (v2_acts, v1_acts) if flip else (v1_acts, v2_acts)
    v = LLMFactory.generate_json(system_prompt=JUDGE, user_prompt=json.dumps({"topic": job.topic_title, "class": job.class_level, "subject": job.subject,
                                 "A": narration(A), "B": narration(B)}, ensure_ascii=False), response_model=Verdict, tier=ReelGenerationTier.FREE, provider=engine, profile="writer")
    s_v1, s_v2 = (v.B, v.A) if flip else (v.A, v.B)
    a_won = v.winner.strip().upper().startswith("A")
    row = {"job": job.id, "topic": job.topic_title, "class": job.class_level, "subject": job.subject,
           "v1": {"title": v1.get("title"), "narration": narration(v1_acts), "scores": s_v1.model_dump(), "total": sum(s_v1.model_dump().values()), "rules": rules(v1_acts)},
           "v2": {"title": s2.title, "narration": narration(v2_acts), "scores": s_v2.model_dump(), "total": sum(s_v2.model_dump().values()), "rules": rules(v2_acts),
                  "revised": rep["revised"], "draft_scores": rep["draft_scores"], "visual_world": rep["plan"].get("visual_world")},
           "winner": ("v2" if a_won else "v1") if flip else ("v1" if a_won else "v2"), "why": v.why}
    os.makedirs(CACHE, exist_ok=True); json.dump(row, open(path, "w"), ensure_ascii=False, indent=1)
    return row


def report(rows: List[Dict], engine: str) -> None:
    if not rows:
        return
    m = lambda side, k: round(statistics.mean(r[side]["scores"][k] for r in rows), 1)
    tot = lambda side: round(statistics.mean(r[side]["total"] for r in rows), 1)
    rule = lambda side, k: round(statistics.mean(float(r[side]["rules"][k]) for r in rows), 2)
    wins = sum(r["winner"] == "v2" for r in rows)
    md = ["# Writer v1 (published) vs v2 (blind judge)", "", f"Engine: {engine}. {len(rows)} topics. v2 won {wins} of {len(rows)}.", "",
          f"Average total out of 80: **v1 {tot('v1')}**, **v2 {tot('v2')}**.", "",
          "| Quality | v1 | v2 |", "|---|---|---|"] + [f"| {k} | {m('v1', k)} | {m('v2', k)} |" for k in SCORES] + [
          "", "Model-free rule checks (averages): fewer explain problems, no quiz invitations, fewer 1–3 word fragments is better.", "",
          "| Check | v1 | v2 |", "|---|---|---|",
          f"| explain-gate problems | {rule('v1', 'explain_problems')} | {rule('v2', 'explain_problems')} |",
          f"| ends with a quiz invitation (share) | {rule('v1', 'quiz_invite')} | {rule('v2', 'quiz_invite')} |",
          f"| average sentence length (words) | {rule('v1', 'avg_sentence')} | {rule('v2', 'avg_sentence')} |",
          f"| 1–3 word fragments | {rule('v1', 'short_fragments')} | {rule('v2', 'short_fragments')} |",
          f"| words | {rule('v1', 'words')} | {rule('v2', 'words')} |", "",
          "Caveat: the judge is the same model family as the writer. Treat the scores as a direction and the rule checks as the model-free cross-check.", "",
          "| Topic | v1 /80 | v2 /80 | Winner |", "|---|---|---|---|"] + [f"| {r['topic']} (Class {r['class']} {r['subject']}) | {r['v1']['total']} | {r['v2']['total']} | {r['winner']} |" for r in rows]
    for r in rows:
        md += ["", f"## {r['topic']} (Class {r['class']} {r['subject']})", "", f"Judge: {r['why']}", "",
               f"### v1 (published): {r['v1']['title']}", "", r["v1"]["narration"], "", f"### v2: {r['v2']['title']}", "", r["v2"]["narration"], "",
               f"Visual world: {r['v2'].get('visual_world') or '-'}"]
    open(os.path.join(ROOT, "docs", "writer_eval.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--engine", default="CLAUDE_CODE"); ap.add_argument("--n", type=int, default=12)
    a = ap.parse_args(argv)
    rows = []
    for job in pick(a.n):
        try:
            r = one(job, a.engine)
        except Exception as e:
            print(f"STOP at {job.topic_title}: {type(e).__name__}: {str(e)[:200]} (rerun to continue)", flush=True)
            break
        rows.append(r); print(f"{r['topic']}: v1 {r['v1']['total']} v2 {r['v2']['total']} -> {r['winner']}", flush=True)
    report(rows, a.engine); print(f"wrote docs/writer_eval.md ({len(rows)} topics)", flush=True)


if __name__ == "__main__":
    main()
