"""Tests never spend money (live model calls are blocked unless the run is started with --live) and never touch the\nstudio's own database (each run works on a throwaway copy).
Tests that genuinely need a real model are marked @pytest.mark.live and are skipped by default."""
import os
import tempfile

import pytest


def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", default=False, help="allow tests marked 'live' to call paid models (costs money)")


def pytest_configure(config):
    config.addinivalue_line("markers", "live: test calls a real paid model; skipped unless --live is given")
    if not config.getoption("--live"):
        os.environ["CONCEPTLY_BLOCK_LIVE"] = "1"   # checked by every paid-call site (src/services/media/usage.py)
    os.environ.setdefault("CONCEPTLY_USAGE_LOG", os.path.join(tempfile.gettempdir(), "conceptly_test_usage_log.jsonl"))
    # Tests never write into the studio's own database (their jobs used to appear in the queue as real reels): each run
    # gets a fresh copy, so tests can still read real jobs, and everything they create is thrown away.
    if not os.environ.get("CONCEPTLY_TEST_DB_READY"):
        import shutil
        real = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "conceptly_studio.db")
        copy = os.path.join(tempfile.mkdtemp(prefix="conceptly_test_db_"), "conceptly_test.db")
        if os.path.exists(real):
            shutil.copyfile(real, copy)
        os.environ["DATABASE_URL"] = f"sqlite:///{copy}"
        os.environ["CONCEPTLY_TEST_DB_READY"] = "1"


def pytest_collection_modifyitems(config, items):
    if config.getoption("--live"):
        return
    skip = pytest.mark.skip(reason="calls a paid model; run with --live to include")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def _keep_test_renders_out_of_the_reels_library(monkeypatch):
    """The reels library holds real renders for review; no test may add to it."""
    from src.pipeline.orchestrator import PipelineOrchestrator
    monkeypatch.setattr(PipelineOrchestrator, "_archive_reel", staticmethod(lambda *a, **k: None))


@pytest.fixture(scope="session", autouse=True)
def _database_has_the_current_columns():
    """Tests that write job rows directly need a database that has every column the models define (the app does this at startup)."""
    from src.database.session import ensure_columns
    from src.models import entities  # noqa: F401  registers the models
    ensure_columns()
