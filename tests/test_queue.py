"""The durable queue: work survives a restart, failures are handled by class, credits running out pauses instead of failing the rest."""
import datetime
import json
import threading
import time

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.session import Base
from src.models.entities import QueuedTask, ReelJob
from src.models.schemas import JobStatus
from src.services import queue as q
from src.services import reliability


@pytest.fixture
def env(tmp_path, monkeypatch):
    from src.core.config import settings
    monkeypatch.setattr(settings, "LOCAL_STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(reliability, "can_start_paid_work", lambda *a, **k: {"ok": True, "why": ""})
    eng = create_engine(f"sqlite:///{tmp_path / 'q.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(eng)
    sf = sessionmaker(bind=eng, autocommit=False, autoflush=False)
    monkeypatch.setattr(q, "TASKS_OVERRIDE", {})
    return sf


def make_job(sf, status=JobStatus.PENDING.value):
    db = sf(); j = ReelJob(subject="Physics", topic_title="t", status=status); db.add(j); db.commit(); jid = j.id; db.close()
    return jid


def drain(sf, worker, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        db = sf(); busy = db.query(QueuedTask).filter(QueuedTask.state.in_(("queued", "running"))).filter(QueuedTask.run_after <= q.now()).count(); db.close()
        worker.tick()
        if not busy:
            return
        time.sleep(0.05)


def test_a_finished_task_is_done_and_a_double_enqueue_runs_once(env):
    ran = []
    q.TASKS_OVERRIDE["stage1"] = lambda jid, a: ran.append(jid)
    jid = make_job(env); db = env()
    a = q.enqueue(db, jid, "stage1"); b = q.enqueue(db, jid, "stage1")
    assert a.id == b.id   # a double click does not queue the reel twice
    w = q.Worker(env); drain(env, w)
    time.sleep(0.3)
    db = env(); assert db.query(QueuedTask).one().state == "done" and ran == [jid]


def test_a_provider_error_is_retried_with_backoff_then_parked(env):
    def fail(jid, a):
        db = env(); q._set_job(db, jid, JobStatus.FAILED.value, "image request failed: ReadTimeout"); db.close()
    q.TASKS_OVERRIDE["stage1"] = fail
    jid = make_job(env); db = env(); t = q.enqueue(db, jid, "stage1", max_attempts=2); w = q.Worker(env)
    assert w.tick(); time.sleep(0.4)
    db = env(); t = db.query(QueuedTask).one()
    assert t.state == "queued" and t.attempts == 1 and t.error_class == "provider" and t.run_after > q.now()   # waits before the retry
    t.run_after = q.now(); db.commit()
    assert w.tick(); time.sleep(0.4)
    db = env(); t = db.query(QueuedTask).one()
    assert t.state == "failed" and t.attempts == 2   # out of attempts: parked with its message


def test_credits_running_out_pauses_the_queue_and_does_not_use_an_attempt(env):
    def broke(jid, a):
        db = env(); q._set_job(db, jid, JobStatus.FAILED.value, "Credits Finished: prepayment credits are depleted"); db.close()
    q.TASKS_OVERRIDE["stage1"] = broke
    jid = make_job(env); db = env(); q.enqueue(db, jid, "stage1"); w = q.Worker(env)
    assert w.tick(); time.sleep(0.4)
    db = env(); t = db.query(QueuedTask).one(); job = db.query(ReelJob).one()
    assert t.state == "queued" and t.attempts == 0 and t.error_class == "quota" and t.run_after > q.now() + datetime.timedelta(minutes=20)
    assert reliability.Breaker.status()["open"] and job.status == JobStatus.PENDING.value   # the job waits, it is not left FAILED


def test_validation_errors_and_bugs_are_parked_not_retried(env):
    def bad(jid, a):
        db = env(); q._set_job(db, jid, JobStatus.FAILED.value, "3D scene plan failed validation:\n- scenes must cover beats"); db.close()
    q.TASKS_OVERRIDE["stage1"] = bad
    jid = make_job(env); db = env(); q.enqueue(db, jid, "stage1"); w = q.Worker(env)
    assert w.tick(); time.sleep(0.4)
    db = env(); t = db.query(QueuedTask).one()
    assert t.state == "failed" and t.error_class == "validation" and db.query(ReelJob).one().status == JobStatus.FAILED.value


def test_a_task_left_running_by_a_dead_server_is_found_and_resumed(env):
    ran = []
    q.TASKS_OVERRIDE["stage3"] = lambda jid, a: ran.append(jid)
    jid = make_job(env, JobStatus.PROCESSING.value if hasattr(JobStatus, "PROCESSING") else JobStatus.GATE_2_APPROVED.value)
    db = env(); t = q.enqueue(db, jid, "stage3")
    t.state, t.lease_until, t.worker = "running", q.now() - datetime.timedelta(seconds=5), "dead-worker"; db.commit()   # the lease ran out: nobody is working on it
    assert q.recover_expired(db) == 1
    w = q.Worker(env); drain(env, w); time.sleep(0.3)
    db = env(); t = db.query(QueuedTask).one()
    assert t.state == "done" and t.attempts == 1 and ran == [jid]
    # a task that keeps killing its worker is eventually parked
    t2 = q.enqueue(db, make_job(env), "stage3", max_attempts=1); t2.state, t2.lease_until = "running", q.now() - datetime.timedelta(seconds=1); db.commit()
    q.recover_expired(db); db.refresh(t2); assert t2.state == "failed"


def test_two_workers_never_claim_the_same_task(env):
    jid = make_job(env); db = env(); q.enqueue(db, jid, "stage1")
    got = []
    def grab(name):
        d = env(); t = q.claim_next(d, name); got.append(bool(t)); d.close()
    ts = [threading.Thread(target=grab, args=(f"w{i}",)) for i in range(4)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert got.count(True) == 1


def test_a_closed_budget_keeps_work_waiting(env, monkeypatch):
    ran = []
    q.TASKS_OVERRIDE["stage1"] = lambda jid, a: ran.append(jid)
    monkeypatch.setattr(reliability, "can_start_paid_work", lambda *a, **k: {"ok": False, "why": "daily budget"})
    jid = make_job(env); db = env(); q.enqueue(db, jid, "stage1")
    assert not q.Worker(env).tick() and ran == [] and db.query(QueuedTask).one().state == "queued"
