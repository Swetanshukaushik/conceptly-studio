"""Tests never spend money: live model calls are blocked unless the run is started with --live.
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
