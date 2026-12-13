"""The render guard: one render slot at a time, a memory check, and one retry after a renderer crash. No real renders."""
import threading

import pytest

from src.services import render_guard as g

VM_STAT = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                                    1000.
Pages active:                                  5000.
Pages inactive:                                3000.
Pages speculative:                              500.
Pages purgeable:                                500.
"""


def test_parse_vm_stat_sums_usable_pages():
    assert g.parse_vm_stat(VM_STAT) == pytest.approx(5000 * 16384 / 1048576)
    assert g.parse_vm_stat("garbage") is None


def test_parse_meminfo():
    assert g.parse_meminfo("MemTotal: 100 kB\nMemAvailable:    2048 kB\n") == 2.0
    assert g.parse_meminfo("nothing") is None


def test_crash_detection():
    assert g.looks_like_crash("studio3d failed: Protocol error (Target.closeTarget): Target closed")
    assert not g.looks_like_crash("scene plan has no beat 3")


def test_second_slot_waits_until_first_is_released(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "limits", lambda: {**g.DEFAULTS, "max_parallel_renders": 1, "min_free_mb": 0, "slot_wait_seconds": 5})
    order, inside = [], threading.Event()

    def first():
        with g.render_slot("a", lock_dir=str(tmp_path), read_memory=lambda: None):
            order.append("a-in"); inside.set(); release.wait(3); order.append("a-out")

    release = threading.Event()
    t = threading.Thread(target=first); t.start(); assert inside.wait(3)

    def waiter_sleep(_):
        release.set()   # the second caller is polling: let the first finish
        t.join(3)

    with g.render_slot("b", lock_dir=str(tmp_path), read_memory=lambda: None, sleep=waiter_sleep):
        order.append("b-in")
    assert order == ["a-in", "a-out", "b-in"]


def test_slot_times_out_when_nothing_frees(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "limits", lambda: {**g.DEFAULTS, "max_parallel_renders": 1, "min_free_mb": 0, "slot_wait_seconds": 2})
    clock = iter(range(0, 100, 3))
    with g.render_slot("a", lock_dir=str(tmp_path), read_memory=lambda: None):
        with pytest.raises(g.RenderBusy) as e:
            with g.render_slot("b", lock_dir=str(tmp_path), read_memory=lambda: None, sleep=lambda s: None, clock=lambda: next(clock)):
                pass
    assert "timed out" in str(e.value)   # the queue treats this as retryable


def test_two_slots_allow_two_renders(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "limits", lambda: {**g.DEFAULTS, "max_parallel_renders": 2, "min_free_mb": 0})
    with g.render_slot("a", lock_dir=str(tmp_path), read_memory=lambda: None) as s1, g.render_slot("b", lock_dir=str(tmp_path), read_memory=lambda: None) as s2:
        assert {s1, s2} == {0, 1}


def test_memory_wait_returns_when_memory_recovers():
    readings = iter([500, 800, 2000])
    assert g.wait_for_memory(1500, 100, 1, read=lambda: next(readings), sleep=lambda s: None, clock=lambda: 0) == 2000


def test_memory_wait_gives_up_with_a_retryable_message():
    t = iter(range(0, 1000, 10))
    with pytest.raises(g.LowMemory) as e:
        g.wait_for_memory(1500, 25, 1, read=lambda: 400, sleep=lambda s: None, clock=lambda: next(t))
    assert "timed out" in str(e.value)


def test_unknown_memory_never_blocks():
    assert g.wait_for_memory(1500, 1, 1, read=lambda: None) is None


def test_crash_is_retried_once_then_succeeds(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "limits", lambda: {**g.DEFAULTS, "min_free_mb": 0, "crash_retries": 1})
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("Protocol error: Target closed")
        return "ok"
    assert g.run_guarded(flaky, lock_dir=str(tmp_path), read_memory=lambda: None, sleep=lambda s: None) == "ok"
    assert len(calls) == 2


def test_real_errors_are_not_retried(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "limits", lambda: {**g.DEFAULTS, "min_free_mb": 0, "crash_retries": 3})
    calls = []

    def bad():
        calls.append(1); raise ValueError("scene plan has no beat 3")
    with pytest.raises(ValueError):
        g.run_guarded(bad, lock_dir=str(tmp_path), read_memory=lambda: None, sleep=lambda s: None)
    assert len(calls) == 1


def test_crash_retries_are_limited(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "limits", lambda: {**g.DEFAULTS, "min_free_mb": 0, "crash_retries": 1})
    calls = []

    def always():
        calls.append(1); raise RuntimeError("Target closed")
    with pytest.raises(RuntimeError):
        g.run_guarded(always, lock_dir=str(tmp_path), read_memory=lambda: None, sleep=lambda s: None)
    assert len(calls) == 2


def test_slot_is_released_after_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "limits", lambda: {**g.DEFAULTS, "min_free_mb": 0, "crash_retries": 0})
    with pytest.raises(ValueError):
        g.run_guarded(lambda: (_ for _ in ()).throw(ValueError("x")), lock_dir=str(tmp_path), read_memory=lambda: None)
    with g.render_slot("again", lock_dir=str(tmp_path), read_memory=lambda: None):
        pass


def test_config_declares_the_limits():
    cfg = g.limits()
    assert cfg["max_parallel_renders"] == 1 and cfg["min_free_mb"] > 0
