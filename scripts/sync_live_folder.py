"""Bring ~/Desktop/Conceptly live up to date with every reel live in the app (one folder per class and subject, then chapter).
  venv/bin/python scripts/sync_live_folder.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.services import live_folder  # noqa: E402

if __name__ == "__main__":
    s = live_folder.sync()
    sys.exit(1 if s["failed"] else 0)
