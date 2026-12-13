"""The NCERT pack runner: briefs fit the job field, a dry run creates nothing, reruns skip, the spend guard refuses. No LLM, no render."""
import importlib.util
import os

import pytest

from src.services import ncert_packs as np_

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _runner():
    spec = importlib.util.spec_from_file_location("ncert_run", os.path.join(ROOT, "scripts", "ncert_run.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def test_every_brief_fits_the_custom_prompt_field():
    packs = list(np_.iter_packs())
    assert len(packs) > 500
    assert max(len(np_.brief(p)) for p in packs) <= np_.BRIEF_LIMIT


def test_brief_carries_the_lesson_and_not_the_video_model_rules():
    pack = next(np_.iter_packs(6, "science", 8))
    text = np_.brief(pack)
    assert pack["learning"]["core_fact"] in text
    assert "(1)" in text and "Class 6" in text
    assert "inside generated frames" not in text   # that rule is for external video generators
    assert "labels" in text


def test_maths_brief_asks_for_exact_arithmetic_on_screen():
    assert "arithmetic exact" in np_.brief(next(np_.iter_packs(7, "maths", 1)))


def test_job_fields_match_the_job_table():
    pack = next(np_.iter_packs(3, "science", 4))
    f = np_.job_fields(pack, "FREE")
    assert f["exam_type"] == "NCERT" and f["class_level"] == 3 and f["subject"] == "Science" and f["topic_id"] == pack["id"]
    assert len(f["custom_prompt"]) <= 1500 and len(f["topic_title"]) <= 255


def test_selection_is_ordered_and_narrowed():
    packs = list(np_.iter_packs(6, "maths"))
    assert packs and all(p["ncert"]["class"] == 6 and p["ncert"]["subject"] == "maths" for p in packs)
    keys = [(p["ncert"]["chapter_no"], p["topic"]["order"]) for p in packs]
    assert keys == sorted(keys)


@pytest.fixture
def runner(monkeypatch, tmp_path):
    from src.database import session as sess
    mod = _runner()
    return mod, sess


def test_dry_run_creates_nothing_and_exits_zero(runner, capsys):
    mod, sess = runner
    from src.models.entities import ReelJob
    db = sess.SessionLocal(); before = db.query(ReelJob).count(); db.close()
    assert mod.main(["--class", "6", "--subject", "maths", "--chapter", "3"]) == 0
    out = capsys.readouterr().out
    assert "dry run" in out and "to run" in out
    db = sess.SessionLocal(); assert db.query(ReelJob).count() == before; db.close()


def test_spend_guard_refuses_before_creating_anything(runner, capsys):
    mod, sess = runner
    from src.models.entities import ReelJob
    db = sess.SessionLocal(); before = db.query(ReelJob).count(); db.close()
    assert mod.main(["--class", "3", "--subject", "science", "--chapter", "4", "--max-spend", "0.05", "--apply"]) == 2
    assert "refusing" in capsys.readouterr().out
    db = sess.SessionLocal(); assert db.query(ReelJob).count() == before; db.close()


def test_no_match_is_reported(runner):
    mod, _ = runner
    assert mod.main(["--class", "1", "--subject", "science"]) == 1   # Class 1 has no science book


def test_a_pack_with_a_live_job_is_skipped(runner):
    mod, sess = runner
    from src.models.entities import ReelJob
    pack = next(np_.iter_packs(6, "maths", 3))
    db = sess.SessionLocal()
    job = ReelJob(subject="Mathematics", topic_title=pack["topic"]["title"], topic_id=pack["id"], status="GATE_3_READY", exam_type="NCERT", class_level=6)
    db.add(job); db.commit()
    try:
        assert "already has job" in dict((p["id"], why) for p, why in mod.plan([pack], None, db))[pack["id"]]
        job.status = "FAILED"; db.commit()
        assert mod.plan([pack], None, db)[0][1] is None   # a failed job may be run again
    finally:
        db.delete(job); db.commit(); db.close()


def test_apply_creates_one_job_with_its_stages_and_queues_it(runner, monkeypatch, capsys):
    mod, sess = runner
    from src.models.entities import JobStage, ReelJob
    from src.services import queue
    queued = []
    monkeypatch.setattr(queue, "enqueue", lambda db, job_id, task, args=None, **k: queued.append((job_id, task)))
    pack = next(np_.iter_packs(6, "maths", 3))
    assert mod.main(["--class", "6", "--subject", "maths", "--chapter", "3", "--limit", "1", "--apply"]) == 0
    db = sess.SessionLocal()
    try:
        job = db.query(ReelJob).filter(ReelJob.topic_id == pack["id"]).one()
        assert job.exam_type == "NCERT" and job.class_level == 6 and job.generation_tier == "FREE" and job.status == "PENDING"
        assert pack["learning"]["core_fact"] in job.custom_prompt
        assert db.query(JobStage).filter(JobStage.job_id == job.id).count() == 11
        assert queued == [(job.id, "end_to_end")]
        # a second run finds the job and does nothing
        capsys.readouterr()
        assert mod.main(["--class", "6", "--subject", "maths", "--chapter", "3", "--limit", "1", "--apply"]) == 0
        assert "skip" in capsys.readouterr().out and len(queued) == 1
    finally:
        db.query(JobStage).filter(JobStage.job_id == job.id).delete(); db.delete(job); db.commit(); db.close()
