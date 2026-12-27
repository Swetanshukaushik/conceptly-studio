"""Run the job queue in this process until nothing is queued or running (no server needed).
  ENGINE=CLAUDE_CODE venv/bin/python scripts/work_queue.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.database.session import SessionLocal  # noqa: E402
from src.models.entities import QueuedTask  # noqa: E402
from src.services import queue  # noqa: E402

if __name__ == "__main__":
    queue.start_worker()
    db = SessionLocal(); idle = 0
    while idle < 3:
        time.sleep(60); db.expire_all()
        busy = db.query(QueuedTask).filter(QueuedTask.state.in_(["queued", "running"])).count()
        idle = idle + 1 if busy == 0 else 0
        print(time.strftime("%H:%M"), busy, "tasks queued or running", flush=True)
