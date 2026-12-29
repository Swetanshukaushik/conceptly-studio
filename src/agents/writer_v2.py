"""Writer v2: plan → draft → critique → revise, for scripts that teach, hold attention and sound like a real teacher.

1. PLAN (config/prompts/writer_v2/plan.md): audience by class, the one idea, the aha, the trap and why it tempts, an everyday
   Indian anchor scene, a story frame, three hooks (best chosen), 5–7 beats each with a showable visual event, a checked worked
   example, the payoff line and a retrieval question. Grounded in the NCERT text passed as notes.
2. DRAFT (craft.md): narration from the plan with age-calibrated voice and craft rules; same output contract as v1
   (dossier, script, quiz, claims), so everything downstream (maths verification, quiz, designer) is unchanged.
3. CRITIQUE (critic.md): 8 scores out of 10 with quoted evidence and concrete line fixes.
4. REVISE once if any score is below the bar (config/pipeline.json -> writer_v2.min_score), then re-score for the record.
The plan, scores and fixes are kept in WriterV2.last_report (saved by the pipeline as script["writer_report"]).
"""
import json
import os
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from src.agents.domain_intelligence_agent import DomainIntelligenceAgent
from src.agents.quiz_agent import QuizAgent
from src.agents.script_agent import ScriptAgent
from src.agents.writer_agent import WriterAgent, WriterOutput
from src.models.schemas import DomainPedagogyDossier, QuizPayload, ReelGenerationTier, ReelScript
from src.services.config_loader import CONFIG_DIR, load_json
from src.services.llm_factory import LLMFactory

SCORES = ("hook", "clarity", "reasoning", "accuracy", "engagement", "visual", "voice", "payoff")


def _prompt(name: str) -> str:
    with open(os.path.join(CONFIG_DIR, "prompts", "writer_v2", f"{name}.md"), encoding="utf-8") as f:
        return f.read().strip()


class PlanBeat(BaseModel):
    n: int
    purpose: str
    idea: str
    visual: str
    hero: str = Field("", description="The beat's hero visual from the studio menu, with its numbers: a teaching piece "
                      "('fraction_shape: roti, 6 parts, 3 shaded, label 3/6'), a presenter move ('presenter: Albie dips the strip'), "
                      "'sim: ...' for simulated motion, or 'scene' when the set and its objects carry the beat")
    seconds: float


class TeachingPlan(BaseModel):
    audience: str
    one_idea: str
    aha_line: str
    trap: str
    trap_why_tempting: str
    anchor: str
    story_frame: str
    frame_reason: str
    hooks: List[str]
    chosen_hook: str
    hook_reason: str
    beats: List[PlanBeat]
    worked_example: str = ""
    payoff_line: str
    retrieval_question: str
    visual_world: str = ""
    depth_limits: List[str] = Field(default_factory=list)


class Critique(BaseModel):
    hook: int
    clarity: int
    reasoning: int
    accuracy: int
    engagement: int
    visual: int
    voice: int
    payoff: int
    evidence: Dict[str, str] = Field(default_factory=dict)
    fixes: List[str] = Field(default_factory=list)

    def low(self) -> int:
        return min(getattr(self, k) for k in SCORES)

    def total(self) -> int:
        return sum(getattr(self, k) for k in SCORES)


class FactIssue(BaseModel):
    quote: str = Field(description="the narration's words, exactly as written")
    problem: str = Field(description="what is wrong: contradicts the textbook, scientifically wrong, or beyond the class")
    fix: str = Field(description="a corrected statement at the class's level")


class FactReview(BaseModel):
    issues: List[FactIssue] = Field(default_factory=list)


FACT_PROMPT = (
    "You are a strict subject teacher checking a short narrated lesson for school students against the NCERT textbook text given. "
    "List only real problems: a statement that contradicts the textbook, a statement that is scientifically or mathematically wrong, "
    "or a term or idea well beyond the class (only if it would confuse a student). Simplifications the textbook itself makes are fine, "
    "and so is an everyday example the textbook does not use, as long as it is correct. Quote the narration exactly. "
    "Do not flag a correct term only because the textbook words it differently (for example 'first quarter'), wording you would merely "
    "polish, or anything you yourself judge to be fine. Each item must be something a teacher would correct in class. "
    "When `must_teach` is given (the one fact the reel exists to teach, from the syllabus) and the narration never teaches it, or "
    "teaches it wrongly, report that too, quoting the narration line closest to it. When `quiz` is given, also check each question: "
    "its marked answer must be right and must agree with the narration; quote the question for a problem. "
    "If there is nothing wrong, return an empty list. Reply with the JSON only.")


class WriterV2(WriterAgent):
    last_report: Dict[str, Any] = {}

    PREAMBLE_V2 = (
        "You will do four jobs in order inside ONE response, and return all four results, following the TEACHING PLAN in the request.\n"
        "JOB 1 (`dossier`): fill the dossier (PART A) FROM THE PLAN: core_misconception = the plan's trap, counter_intuitive_hook = the plan's chosen hook, "
        "must_include_concept = the plan's one idea, atomic_takeaway = the plan's payoff line, concrete_visual_metaphor = the plan's anchor, "
        "diagnostic_question = the plan's retrieval question. Leave character fields empty unless the plan uses a character.\n"
        "JOB 2 (`script`): write the narration following PART B exactly: one act per planned beat, in order; `hook` = the first sentence; "
        "`key_takeaway` = the payoff line; `summary_notes` = 3 short notes a student would write in their notebook; `interview_pitch` = one question that tests understanding. "
        "Count the words of your acts before answering; the total must be inside the range in the request.\n"
        "JOB 3 (`quiz`): PART C, from your script; question 1 is the plan's retrieval question with the trap as one option.\n"
        "JOB 4 (`claims`): list every checkable number or equation the narration speaks, as described below. Compute every value before you write it.\n"
    ) + WriterAgent.PREAMBLE.split("JOB 4 (`claims`):", 1)[1].split("\n", 1)[0].join(["JOB 4 (`claims`):", "\n"]) + (
        "Return one JSON object with exactly the keys `dossier`, `script`, `quiz`, `claims`, each matching its schema."
    )

    @classmethod
    def system_prompt(cls) -> str:
        return (f"{cls.PREAMBLE_V2}\n\n=== PART A: DOSSIER (fields to fill) ===\n{DomainIntelligenceAgent.SYSTEM_PROMPT}\n\n"
                f"=== PART B: NARRATION CRAFT ===\n{_prompt('craft')}\n\n=== PART C: QUIZ ===\n{QuizAgent.SYSTEM_PROMPT}")

    @classmethod
    def _cfg(cls) -> Dict[str, Any]:
        return {"min_score": 8, "revisions": 1, **(load_json("pipeline.json").get("writer_v2") or {})}

    @staticmethod
    def studio_catalogue() -> str:
        """A compact list of what the 3D studio can build (names only), so the plan's visuals are ones the designer can make."""
        import glob
        props = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(CONFIG_DIR, "props", "*.json")))
        try:
            lib = load_json("assets", "library.json").get("models", [])
            root = os.path.join(os.path.dirname(CONFIG_DIR), "studio3d", "library")
            models = sorted(m["id"] for m in lib if os.path.exists(os.path.join(root, m["entry"])))
        except FileNotFoundError:
            models = []
        from src.services.teach_kit import WRITER_MENU
        return ("WHAT OUR 3D STUDIO CAN SHOW (plan visuals from this; anything else must be built from simple shapes):\n"
                "- TEACHING PIECES (drawn by code, exact and correct; build each beat's key idea on one of these whenever it fits, and give its numbers in the beat's `hero`):\n"
                + "".join(f"  - {k}: {v}\n" for k, v in WRITER_MENU.items())
                + "- THE ONE CHARACTER: Professor Albie (the presenter) can step into the scene, walk to things, point, pick up, carry and put down "
                "small objects, sit, and look at what he handles. There are no other characters: no students or other people.\n"
                "- Always: simple 3D shapes (boxes, spheres, cylinders, cones, rings, tubes) in any colour and size, countable sets of them "
                "(marbles, coins, blocks), arrows, self-drawing lines and curves, graphs and number lines, particles (vapour, dust, sparks, molecules), "
                "flows along a path, glowing highlights, short labels and one formula card, "
                "a moving camera that can tour from part to part.\n"
                "- Ready-made props: " + ", ".join(props) + "\n"
                + ("- Real 3D models: " + ", ".join(models) + "\n" if models else "")
                + "- Not possible: photoreal faces, realistic liquids pouring, long text on screen, live video footage.")

    @classmethod
    def plan(cls, topic_title: str, exam_type: str, class_level, subject: str, duration: int, notes: Optional[str], tier, provider) -> TeachingPlan:
        user = json.dumps({"topic": topic_title, "class": class_level, "subject": subject, "exam": exam_type, "duration_seconds": duration,
                           "syllabus_and_creator_notes": (notes or "")[:5000]}, ensure_ascii=False)
        return LLMFactory.generate_json(system_prompt=_prompt("plan") + "\n\n" + cls.studio_catalogue(), user_prompt=user, response_model=TeachingPlan, tier=tier, provider=provider, profile="writer")

    CTA = r"\b(quiz|checkpoint|test (yourself|your)|button|like and subscribe|comment below|try it below)\b"

    @classmethod
    def rule_problems(cls, out: WriterOutput, min_words: int = 0) -> List[str]:
        """Free checks the editor must not miss: the reel's own quality gate (enough cause-and-effect links, specifics, no filler) and no quiz invitation."""
        import re
        from src.services import quality_gate
        probs = list(quality_gate.explain_problems({"acts": [{"spoken_text": a.spoken_text} for a in out.script.acts]}))
        text = " ".join(a.spoken_text for a in out.script.acts)
        lens = [len(x.split()) for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()]
        cfg = cls._cfg()
        if lens and sum(lens) / len(lens) < float(cfg.get("min_avg_sentence_words", 8)):
            probs.append(f"sentences average {sum(lens) / len(lens):.1f} words: it reads like notes; join them into flowing, connected spoken sentences of about 10–12 words")
        frags = sum(1 for n in lens if n <= 3)
        if frags > int(cfg.get("max_fragments", 2)):
            probs.append(f"{frags} fragments of three words or fewer: keep at most two punch lines and turn the rest into full sentences")
        if min_words and len(text.split()) < min_words:
            probs.append(f"only {len(text.split())} words: the reel needs at least {min_words}; deepen the explanation (a reason, an example), never padding")
        if out.script.acts and re.search(cls.CTA, out.script.acts[-1].spoken_text, re.I):
            probs.append("the last beat invites the viewer to a quiz or button: end on the payoff line itself (the app shows the quiz on its own)")
        return probs

    @classmethod
    def _drop_cta(cls, out: WriterOutput) -> None:
        """Last resort if a revision still ends with a quiz invitation: drop that sentence when the beat has others and no checked claim quotes it."""
        import re
        last = out.script.acts[-1]
        parts = re.split(r"(?<=[.!?])\s+", last.spoken_text.strip())
        keep = [p for p in parts if not re.search(cls.CTA, p, re.I) or any(c.quote in p for c in out.claims)]
        if keep and len(keep) < len(parts):
            last.spoken_text = " ".join(keep)

    @classmethod
    def critique(cls, out: WriterOutput, plan: TeachingPlan, class_level, subject: str, tier, provider) -> Critique:
        narration = "\n".join(f"Beat {a.act_number} ({a.title}): {a.spoken_text}" for a in out.script.acts)
        user = json.dumps({"class": class_level, "subject": subject, "one_idea": plan.one_idea, "trap": plan.trap, "audience": plan.audience,
                           "narration": narration, "visuals": [a.visual_direction for a in out.script.acts]}, ensure_ascii=False)
        return LLMFactory.generate_json(system_prompt=_prompt("critic"), user_prompt=user, response_model=Critique, tier=tier, provider=provider, profile="writer")

    @classmethod
    def fact_check(cls, out: WriterOutput, topic_title: str, class_level, subject: str, tier, provider) -> Dict[str, Any]:
        """The narration checked against the NCERT sections for the topic (local corpus). Returns {status, refs, issues}; never blocks the reel:
        no corpus, no matching section or a failed call is recorded and the script goes on unchanged."""
        must = ""
        try:
            from src.services import ncert_packs
            from src.services.reel_options import SUBJECT_KEY
            subj = SUBJECT_KEY.get((subject or "").strip().lower())
            hit = ncert_packs.retrieve(topic_title, cls=int(class_level), subject=subj, k=3, limit=3500) if subj and str(class_level).isdigit() else {"text": ""}
            pack = next((p for p in ncert_packs.iter_packs(int(class_level), subj) if p["topic"]["title"].strip().lower() == (topic_title or "").strip().lower()), None) if subj and str(class_level).isdigit() else None
            if pack:   # the book pages the pack was made from come first: a search alone often brings other chapters
                own = ncert_packs.syllabus_text(pack, limit=2500)
                if own.strip():
                    hit = {"text": (own + "\n\n" + (hit.get("text") or ""))[:4500], "sections": (pack.get("syllabus_context") or {}).get("sections", []) + list(hit.get("sections", []))}
                must = (pack.get("learning") or {}).get("core_fact", "")
        except Exception as e:
            return {"status": "no_text", "error": str(e)[:200]}
        if not (hit.get("text") or "").strip():
            return {"status": "no_text"}
        refs = list(dict.fromkeys(x.get("ref") for x in hit.get("sections", [])))
        narration = "\n".join(f"Beat {a.act_number}: {a.spoken_text}" for a in out.script.acts)
        quiz = []
        for q in (getattr(getattr(out, "quiz", None), "questions", None) or [])[:5]:
            opts = {o.id: o.text for o in q.options}
            quiz.append({"question": q.text, "options": list(opts.values()), "marked_answer": opts.get(q.correctOptionId, "")})
        user = json.dumps({"class": class_level, "subject": subject, "topic": topic_title, "ncert_text": hit["text"], "must_teach": must, "narration": narration, "quiz": quiz}, ensure_ascii=False)
        try:
            rev = LLMFactory.generate_json(system_prompt=FACT_PROMPT, user_prompt=user, response_model=FactReview, tier=tier, provider=provider, profile="writer")
        except Exception as e:
            from src.services.errors import swallowed; swallowed("writer_v2.fact_check", e)
            return {"status": "failed", "refs": refs, "error": str(e)[:200]}
        if not isinstance(rev, FactReview):   # an answer of the wrong shape counts as no check, never as a crash
            return {"status": "failed", "refs": refs, "error": f"unexpected answer {type(rev).__name__}"}
        issues = [i.model_dump() for i in rev.issues if i.quote.strip()]
        return {"status": "issues" if issues else "clean", "refs": refs, "issues": issues}

    @classmethod
    def write(cls, topic_title: str, exam_type: str, class_level: Optional[int], subject: str, tier: ReelGenerationTier, avatar_name: Optional[str] = None,
              provider: Optional[str] = "AUTO", target_duration_sec: int = 60, topic_id: Optional[str] = None,
              notes: Optional[str] = None) -> Tuple[DomainPedagogyDossier, ReelScript, QuizPayload]:
        provider = provider or "AUTO"; cfg = cls._cfg()
        duration = max(30, min(90, target_duration_sec))
        tier_pace = load_json("pacing.json").get("tiers", {}).get(getattr(tier, "value", str(tier)).lower())
        if tier_pace:
            min_words, max_words = max(70, int(duration * tier_pace["min_wps"])), min(190, int(duration * tier_pace["max_wps"]))
        else:
            min_words, max_words = max(90, int(duration * 2.1)), min(190, int(duration * 2.7))
        plan = cls.plan(topic_title, exam_type, class_level, subject, duration, notes, tier, provider)
        user = (f"Topic: {topic_title} | Class {class_level or 'general'} | {subject} | Exam: {exam_type}\n"
                f"Spoken duration about {duration} s; total words across all acts strictly between {min_words} and {max_words}.\n"
                f"Quiz: 2 MCQs, topic id {topic_id or 'unassigned'}.\n\nTEACHING PLAN:\n{plan.model_dump_json(indent=1)}")
        if notes and notes.strip():
            user += "\n\nSYLLABUS / CREATOR NOTES (stay within them):\n" + notes.strip()[:3600]
        profile = load_json("pipeline.json").get("writer_profile", "default")
        out = LLMFactory.generate_json(system_prompt=cls.system_prompt(), user_prompt=user, response_model=WriterOutput, tier=tier, provider=provider, profile=profile)
        history = []
        crit = cls.critique(out, plan, class_level, subject, tier, provider)
        rules = cls.rule_problems(out, min_words)
        if rules:   # the deterministic gate would block the reel later: make it the editor's first fixes and force the revision
            crit.fixes = [f"MUST FIX: {p}" for p in rules] + crit.fixes
        history.append(crit.model_dump())
        for _ in range(int(cfg["revisions"])):
            if crit.low() >= int(cfg["min_score"]) and not rules:
                break
            revise = (user + "\n\nYOUR DRAFT:\n" + out.model_dump_json() + "\n\nEDITOR'S REVIEW (scores out of 10 and fixes). Apply every fix, raise every score "
                      "below " + str(cfg["min_score"]) + ", keep everything that already works, keep the same beats and facts, and return the full corrected answer:\n"
                      + crit.model_dump_json(indent=1))
            out = LLMFactory.generate_json(system_prompt=cls.system_prompt(), user_prompt=revise, response_model=WriterOutput, tier=tier, provider=provider, profile=profile)
            if int(cfg["revisions"]) > 1:   # re-scoring is needed only to decide on another revision; the last one is not re-scored (saves a call)
                crit = cls.critique(out, plan, class_level, subject, tier, provider); history.append(crit.model_dump())
        cls._drop_cta(out)
        out, verification = cls._verified(out, subject, user, tier, provider, profile)
        facts = cls.fact_check(out, topic_title, class_level, subject, tier, provider) if cfg.get("fact_check", True) else {"status": "off"}
        if facts.get("issues"):   # one rewrite with the teacher's corrections, then the numbers are checked again
            fix = (user + "\n\nYOUR ANSWER:\n" + out.model_dump_json() + "\n\nA teacher checked the narration against the NCERT textbook and found these "
                   "problems. MUST FIX every one (use the given fix or an equally correct wording at the class's level), keep everything else, "
                   "and return the full corrected answer:\n" + "\n".join(f"- \"{i['quote']}\": {i['problem']} -> {i['fix']}" for i in facts["issues"]))
            out = LLMFactory.generate_json(system_prompt=cls.system_prompt(), user_prompt=fix, response_model=WriterOutput, tier=tier, provider=provider, profile=profile)
            cls._drop_cta(out)
            out, verification = cls._verified(out, subject, user, tier, provider, profile)
            facts["status"] = "fixed"
        dossier, script, quiz = out.dossier, out.script, out.quiz
        script.math_claims = [c.model_dump(exclude_none=True) for c in out.claims] or None
        script.math_verification = verification
        if len(script.acts) < 4:
            raise RuntimeError(f"Writer returned {len(script.acts)} acts; at least 4 are required.")
        dossier.provider_used = f"Writer v2 ({provider})"
        script.total_word_count = sum(len(a.spoken_text.split()) for a in script.acts)
        script.estimated_duration_sec = duration
        script.script_generator = provider
        script.tts_vocal_direction = ScriptAgent.TTS_VOCAL_DIRECTION
        quiz.topicId = topic_id; quiz.topicTitle = script.topic_title
        script.visual_world = plan.visual_world or None
        for act, beat in zip(script.acts, plan.beats):   # the plan's hero visual travels with the act to the 3D designer
            if beat.hero and beat.hero.strip().lower() not in ("scene", "none") and "hero piece:" not in act.visual_direction.lower():
                act.visual_direction = f"{act.visual_direction.rstrip()} Hero piece: {beat.hero.strip()}."
        cls.last_report = {"version": 2, "plan": plan.model_dump(), "critiques": history, "fact_check": facts,
                           "draft_scores": {k: history[0][k] for k in SCORES},
                           "revised": int(history[0] and min(history[0][k] for k in SCORES) < int(cfg["min_score"]))}
        return dossier, script, quiz
