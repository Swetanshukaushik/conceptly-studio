"""Whole-chapter / whole-book batches run one reel at a time in order, and Claude is the default script engine.
Uses a throwaway in-memory database, never the studio's own."""
import json
import os
import sys
import uuid

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath("."))
from src.database.session import Base  # noqa: E402
from src.models import entities  # noqa: E402,F401  (registers the tables)
from src.models.entities import QueuedTask, ReelJob  # noqa: E402
from src.services import queue, reel_options  # noqa: E402


def _db():
    eng = create_engine("sqlite://")
    Base.metadata.create_all(eng)
    return sessionmaker(bind=eng)()


def _job(db, batch, i, state):
    j = ReelJob(id=str(uuid.uuid4()), subject="Science", topic_title=f"t{i}", status="PENDING",
                options=reel_options.clean_json({"batch": {"id": batch, "index": i, "size": 3, "label": "test"}}))
    db.add(j); db.commit()
    db.add(QueuedTask(id=str(uuid.uuid4()), job_id=j.id, task="end_to_end", args="{}", state=state, attempts=0, max_attempts=3,
                      run_after=queue.now(), created_at=queue.now(), updated_at=queue.now()))
    db.commit()
    return j


def test_batch_waits_for_the_reel_before_it():
    db = _db(); b = "batch1"
    first = _job(db, b, 0, "running"); second = _job(db, b, 1, "queued")
    assert queue._waiting_for_batch(db, second.id) is True
    assert queue._waiting_for_batch(db, first.id) is False
    db.query(QueuedTask).filter(QueuedTask.job_id == first.id).update({"state": "done"}); db.commit()
    assert queue._waiting_for_batch(db, second.id) is False


def test_jobs_outside_a_batch_never_wait():
    db = _db()
    j = ReelJob(id=str(uuid.uuid4()), subject="Science", topic_title="solo", status="PENDING", options=None)
    db.add(j); db.commit()
    assert queue._waiting_for_batch(db, j.id) is False


def test_batch_survives_option_cleaning():
    o = json.loads(reel_options.clean_json({"look": "field_real", "batch": {"id": "x", "index": 2, "size": 5, "label": "Class 7 Science"}}))
    assert o["batch"]["index"] == 2 and o["batch"]["sequential"] is True and o["look"] == "field_real"


def test_claude_is_the_default_engine():
    from src.models.schemas import CreateReelRequest
    assert CreateReelRequest(topic_title="x").script_generator == "CLAUDE"
    cfg = json.load(open("config/llm_models.json"))["claude"]
    assert cfg["model"] == "claude-sonnet-5-5"
