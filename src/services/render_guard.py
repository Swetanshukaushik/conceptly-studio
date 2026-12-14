"""Keeps local renders from crashing each other.

Each 3D render launches its own headless Chrome. Two at once (two queue workers, or a worker plus a script) made the
renderer die with "Target closed", and with little free memory a render crawled for an hour. This module gives every
heavy render:
  * a cross-process slot (file locks, so it also holds across separate Python processes), `max_parallel_renders` wide;
  * a free-memory check before it starts, waiting for memory to come back instead of starting and thrashing;
  * a crash detector so the caller can retry once on a renderer crash.

Limits live in config/render.json under "limits"; the defaults below apply when they are missing.
Waiting too long raises RenderBusy / LowMemory with "timed out" in the message, which the queue classifies as a
provider-type problem and retries later with a growing delay.
"""
import contextlib
import fcntl
import os
import re
import subprocess
import sys
import time
from typing import Callable, Dict, Iterator, Optional

from src.services.config_loader import load_json

DEFAULTS: Dict[str, float] = {"max_parallel_renders": 1, "min_free_mb": 1500, "slot_wait_seconds": 3600, "memory_wait_seconds": 900,
                              "poll_seconds": 3, "crash_retries": 1, "crash_retry_pause_seconds": 5}
CRASH_PATTERNS = ("target closed", "session closed", "protocol error", "browser has disconnected", "navigating frame was detached", "page crashed")


class RenderBusy(RuntimeError):
    """No render slot became free in time."""


class LowMemory(RuntimeError):
    """Free memory stayed below the minimum for too long."""


def limits() -> Dict[str, float]:
    try:
        cfg = load_json("render.json").get("limits") or {}
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("render_guard.limits", _e)
        cfg = {}
    return {**DEFAULTS, **cfg}


def looks_like_crash(message: object) -> bool:
    low = str(message or "").lower()
    return any(p in low for p in CRASH_PATTERNS)


def parse_vm_stat(text: str) -> Optional[float]:
    """Memory a new process can use on macOS, in MB: free + inactive + speculative + purgeable pages."""
    m = re.search(r"page size of (\d+) bytes", text)
    if not m:
        return None
    page = int(m.group(1)); pages = 0
    for key in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"):
        k = re.search(rf"{key}:\s+(\d+)", text)
        if k:
            pages += int(k.group(1))
    return pages * page / (1024 * 1024)


def parse_meminfo(text: str) -> Optional[float]:
    m = re.search(r"MemAvailable:\s+(\d+) kB", text)
    return int(m.group(1)) / 1024 if m else None


def available_mb() -> Optional[float]:
    """Available memory in MB, or None when it cannot be read (then the check is skipped, never blocking)."""
    try:
        if sys.platform == "darwin":
            return parse_vm_stat(subprocess.run(["vm_stat"], stdout=subprocess.PIPE, text=True, timeout=5).stdout)
        if os.path.exists("/proc/meminfo"):
            return parse_meminfo(open("/proc/meminfo").read())
    except Exception as _e:
        from src.services.errors import swallowed; swallowed("render_guard.available_mb", _e)
        return None
    return None


def _lock_dir() -> str:
    from src.core.config import settings
    d = os.path.join(settings.LOCAL_STORAGE_DIR, "locks")
    os.makedirs(d, exist_ok=True)
    return d


def wait_for_memory(minimum_mb: float, wait_seconds: float, poll: float, read: Callable[[], Optional[float]] = available_mb,
                    sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic) -> Optional[float]:
    """Blocks until `minimum_mb` is available. Returns the last reading. Raises LowMemory after `wait_seconds`."""
    deadline = clock() + wait_seconds
    while True:
        mb = read()
        if mb is None or mb >= minimum_mb:
            return mb
        if clock() >= deadline:
            raise LowMemory(f"timed out waiting for memory: {mb:.0f} MB available, {minimum_mb:.0f} MB needed to start a render")
        sleep(poll)


@contextlib.contextmanager
def render_slot(label: str = "render", lock_dir: Optional[str] = None, read_memory: Callable[[], Optional[float]] = available_mb,
                sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic) -> Iterator[int]:
    """Holds one render slot for the duration of the block. Yields the slot number."""
    cfg = limits()
    slots = max(1, int(cfg["max_parallel_renders"]))
    folder = lock_dir or _lock_dir()
    deadline = clock() + float(cfg["slot_wait_seconds"])
    held = None
    while held is None:
        for i in range(slots):
            fh = open(os.path.join(folder, f"render-{i}.lock"), "a+")
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = (i, fh)
                break
            except OSError:
                fh.close()
        if held is None:
            if clock() >= deadline:
                raise RenderBusy(f"timed out waiting for a render slot ({slots} in use) for {label}")
            sleep(float(cfg["poll_seconds"]))
    try:
        wait_for_memory(float(cfg["min_free_mb"]), float(cfg["memory_wait_seconds"]), float(cfg["poll_seconds"]), read_memory, sleep, clock)
        yield held[0]
    finally:
        fcntl.flock(held[1], fcntl.LOCK_UN)
        held[1].close()


def run_guarded(fn: Callable[[], object], label: str = "render", sleep: Callable[[float], None] = time.sleep, **slot_kwargs):
    """Runs `fn` inside a render slot and retries it after a renderer crash (the slot is kept between tries)."""
    cfg = limits()
    with render_slot(label, sleep=sleep, **slot_kwargs):
        tries = int(cfg["crash_retries"]) + 1
        for attempt in range(1, tries + 1):
            try:
                return fn()
            except Exception as e:
                if attempt >= tries or not looks_like_crash(e):
                    raise
                print(f"⚠️ {label}: renderer crashed ({str(e)[:120]}); trying again ({attempt}/{tries - 1})")
                sleep(float(cfg["crash_retry_pause_seconds"]))
