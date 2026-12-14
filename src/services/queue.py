"""Durable task queue for the reel pipeline (table `queued_tasks`), replacing in-process background tasks.

enqueue() records the work; a Worker claims tasks under a lease, runs the orchestrator stage and looks at how the job ended:
done -> done; quota -> pause the queue and run again later without using an attempt; provider -> retry with backoff; validation or bug -> parked as failed.
A task whose lease expired (the server died while it ran) is put back and resumed from the job's checkpoints.
"""
import datetime
import json
import threading
import time
import uuid
from typing import Any, Callable, Dict, Optional

from src.models.schemas import JobStatus
from src.services import reliability
from src.services.config_loader import load_json

# the job status each task starts from (the same mapping the retry endpoint uses)
START_STATUS = {"end_to_end": JobStatus.PENDING.value, "stage1": JobStatus.PENDING.value, "stage2": JobStatus.GATE_1_APPROVED.value, "stage3": JobStatus.GATE_2_APPROVED.value}
ACTIVE = ("queued", "running")


def _tasks() -> Dict[str, Callable]:
    from src.pipeline.orchestrator import PipelineOrchestrator as P
    return {"end_to_end": lambda jid, a: P.run_pipeline_end_to_end(jid, a.get("avatar_id", "AUTO")),
            "stage1": lambda jid, a: P.run_stage1_blueprint(jid, a.get("avatar_id", "AUTO")),
            "stage2": lambda jid, a: P.run_stage2_quiz(jid),
            "stage3": lambda jid, a: P.run_stage3_video_synthesis(jid)}


TASKS_OVERRIDE: Dict[str, Callable] = {}   # tests put fakes here


def now() -> datetime.datetime:
    return datetime.datetime.utcnow()


def runnable_stage(job) -> Optional[str]:
    """Which task a failed job should be run again from, judged by what it already has."""
    if not job.script_data:
        return "stage1"
    return "stage2" if not job.quiz_data else "stage3"


def enqueue(db, job_id: str, task: str, args: Optional[Dict[str, Any]] = None, max_attempts: Optional[int] = None, delay_seconds: float = 0):
    """Adds a task unless the same job already has that task waiting or running (a double click must not run a reel twice)."""
    from src.models.entities import QueuedTask
    existing = db.query(QueuedTask).filter(QueuedTask.job_id == job_id, QueuedTask.task == task, QueuedTask.state.in_(ACTIVE)).first()
    if existing:
        return existing
    t = QueuedTask(id=str(uuid.uuid4()), job_id=job_id, task=task, args=json.dumps(args or {}), state="queued", attempts=0,
                   max_attempts=max_attempts or int(load_json("queue.json")["max_attempts"]), run_after=now() + datetime.timedelta(seconds=delay_seconds))
    db.add(t); db.commit()
    return t


def _set_job(db, job_id: str, status: str, error: Optional[str] = None) -> None:
    from src.models.entities import ReelJob
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    if job:
        job.status = status; job.error_message = error
        db.commit()


def recover_expired(db) -> int:
    """Tasks that were running when the process died: put them back (or give up after max attempts). Returns how many."""
    from src.models.entities import QueuedTask
    n = 0
    for t in db.query(QueuedTask).filter(QueuedTask.state == "running", QueuedTask.lease_until < now()).all():
        t.attempts = (t.attempts or 0) + 1
        if t.attempts >= t.max_attempts:
            t.state, t.error_class, t.error = "failed", "bug", "worker stopped repeatedly while running this task"
        else:
            t.state, t.lease_until, t.worker = "queued", None, None
            _set_job(db, t.job_id, START_STATUS[t.task])
        db.commit(); n += 1
    return n


def _waiting_for_batch(db, job_id: str) -> bool:
    """True when the job belongs to a sequential batch (options.batch, from a whole-chapter or whole-book request) and an
    earlier reel of that batch still has work queued or running."""
    import json as _json
    from src.models.entities import QueuedTask, ReelJob
    job = db.query(ReelJob).filter(ReelJob.id == job_id).first()
    try:
        batch = (_json.loads(job.options or "{}") or {}).get("batch") if job else None
    except ValueError:
        batch = None
    if not batch or not batch.get("sequential", True):
        return False
    bid, idx = batch.get("id"), int(batch.get("index", 0))
    earlier = [j for j in db.query(ReelJob.id, ReelJob.options).filter(ReelJob.options.like(f'%"{bid}"%')).all()
               if (_json.loads(j[1] or "{}").get("batch") or {}).get("id") == bid and int((_json.loads(j[1] or "{}").get("batch") or {}).get("index", 0)) < idx]
    if not earlier:
        return False
    return db.query(QueuedTask).filter(QueuedTask.job_id.in_([j[0] for j in earlier]), QueuedTask.state.in_(["queued", "running"])).count() > 0


def claim_next(db, worker_id: str):
    from src.models.entities import QueuedTask
    cfg = load_json("queue.json")
    for t in db.query(QueuedTask).filter(QueuedTask.state == "queued", QueuedTask.run_after <= now()).order_by(QueuedTask.created_at).limit(50).all():
        if _waiting_for_batch(db, t.job_id):   # a chapter/book batch runs one reel at a time, in order
            continue
        updated = db.query(QueuedTask).filter(QueuedTask.id == t.id, QueuedTask.state == "queued").update(
            {"state": "running", "worker": worker_id, "lease_until": now() + datetime.timedelta(seconds=float(cfg["lease_seconds"]))})
        db.commit()
        if updated:   # another worker may have taken it first
            return db.query(QueuedTask).filter(QueuedTask.id == t.id).first()
    return None


def finish(db, task_id: str) -> str:
    """Decides what happens to a task after its stage returned, from the job's final status. Returns the task's new state."""
    from src.models.entities import QueuedTask, ReelJob
    t = db.query(QueuedTask).filter(QueuedTask.id == task_id).first(); db.refresh(t)
    job = db.query(ReelJob).filter(ReelJob.id == t.job_id).first(); db.refresh(job)
    cfg = load_json("queue.json")
    t.lease_until = None
    if not job or job.status != JobStatus.FAILED.value:
        t.state, t.error, t.error_class = "done", None, None
        db.commit(); return "done"
    klass = reliability.classify_error(job.error_message)
    t.error_class, t.error = klass, (job.error_message or "")[:500]
    if klass == "quota":
        reliability.Breaker.trip("quota", job.error_message or "credits")
        t.state = "queued"   # waits for the pause to end and for credits; does not use an attempt
        t.run_after = now() + datetime.timedelta(minutes=float(load_json("budget.json")["breaker_minutes"]["quota"]))
        _set_job(db, t.job_id, START_STATUS[t.task], None)
    elif klass == "provider" and (t.attempts or 0) + 1 < t.max_attempts:
        t.attempts = (t.attempts or 0) + 1; t.state = "queued"
        t.run_after = now() + datetime.timedelta(seconds=float(cfg["backoff_seconds"]) * (2 ** (t.attempts - 1)))
        _set_job(db, t.job_id, START_STATUS[t.task], None)
    else:
        t.attempts = (t.attempts or 0) + 1; t.state = "failed"   # validation and bugs are not retried blindly: the job stays FAILED with its message
    db.commit()
    return t.state


class Worker:
    """Runs queued tasks in threads (at most `workers` at once) until stopped. Safe to start once per process."""

    def __init__(self, session_factory: Callable, name: str = ""):
        self.sf, self.name = session_factory, name or f"w-{uuid.uuid4().hex[:6]}"
        self._stop = threading.Event(); self._slots = threading.Semaphore(int(load_json("queue.json")["workers"])); self._thread: Optional[threading.Thread] = None

    def start(self) -> "Worker":
        self._thread = threading.Thread(target=self._loop, name="reel-queue", daemon=True); self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()

    def _loop(self) -> None:
        poll = float(load_json("queue.json")["poll_seconds"])
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as e:   # the loop itself must never die
                print(f"⚠️ queue loop error: {type(e).__name__}: {e}")
            self._stop.wait(poll)

    def tick(self) -> bool:
        """One pass: recover dead tasks, honour pauses and budgets, start one task if a slot is free. Returns True when a task was started."""
        db = self.sf()
        try:
            recover_expired(db)
            if not reliability.can_start_paid_work()["ok"]:
                return False
            if not self._slots.acquire(blocking=False):
                return False
            task = claim_next(db, self.name)
            if not task:
                self._slots.release(); return False
            threading.Thread(target=self._run, args=(task.id, task.job_id, task.task, json.loads(task.args or "{}")), daemon=True).start()
            return True
        finally:
            db.close()

    def _run(self, task_id: str, job_id: str, task: str, args: Dict[str, Any]) -> None:
        beat = threading.Event()

        def heartbeat():
            cfg = load_json("queue.json")
            while not beat.wait(float(cfg["heartbeat_seconds"])):
                db = self.sf()
                try:
                    from src.models.entities import QueuedTask
                    db.query(QueuedTask).filter(QueuedTask.id == task_id, QueuedTask.state == "running").update({"lease_until": now() + datetime.timedelta(seconds=float(cfg["lease_seconds"]))})
                    db.commit()
                finally:
                    db.close()
        threading.Thread(target=heartbeat, daemon=True).start()
        try:
            fn = {**_tasks(), **TASKS_OVERRIDE}[task]
            try:
                fn(job_id, args)
            except Exception as e:   # the orchestrator normally records its own failure; this covers one that escaped
                from src.services.errors import swallowed; swallowed("queue._run", e)
                db = self.sf()
                try:
                    _set_job(db, job_id, JobStatus.FAILED.value, f"{type(e).__name__}: {e}")
                finally:
                    db.close()
        finally:
            beat.set()
            db = self.sf()
            try:
                finish(db, task_id)
            finally:
                db.close(); self._slots.release()


_worker: Optional[Worker] = None


def start_worker(session_factory: Optional[Callable] = None) -> Worker:
    global _worker
    if _worker is None:
        from src.database.session import SessionLocal
        _worker = Worker(session_factory or SessionLocal).start()
    return _worker


def release_interrupted(db, worker: str) -> int:
    """The server is stopping on purpose (restart, reload): this worker's running tasks go back to the queue WITHOUT using up an attempt,
    so a restart never turns into "worker stopped repeatedly". Only a crash (lease expiry, see recover_expired) counts as an attempt."""
    from src.models.entities import QueuedTask
    n = 0
    for t in db.query(QueuedTask).filter(QueuedTask.state == "running", QueuedTask.worker == worker).all():
        t.state, t.lease_until, t.worker, t.run_after = "queued", None, None, now()
        _set_job(db, t.job_id, START_STATUS[t.task]); n += 1
    db.commit()
    return n


def stop_worker() -> int:
    """Stops the worker and hands its running tasks back to the queue. Returns how many were handed back."""
    global _worker
    if _worker is None:
        return 0
    _worker.stop()
    db = _worker.sf()
    try:
        n = release_interrupted(db, _worker.name)
    finally:
        db.close()
    if n:
        print(f"⏸️ server stopping: {n} running task(s) put back in the queue (no attempt used)")
    _worker = None
    return n
