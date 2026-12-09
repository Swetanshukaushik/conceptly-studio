import importlib.util
import json
import os
import sqlite3
import time

spec = importlib.util.spec_from_file_location("maintain", os.path.join("scripts", "maintain.py"))
mt = importlib.util.module_from_spec(spec); spec.loader.exec_module(mt)
CFG = json.load(open(os.path.join("config", "retention.json")))


def mk(root, name, files, age_days):
    d = root / name; d.mkdir(parents=True)
    for rel, size in files.items():
        p = d / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b"x" * size)
    t = time.time() - age_days * 86400
    os.utime(d, (t, t))
    return d


def test_cleanup_plan_keeps_finals_and_checkpoints_and_removes_only_what_the_policy_names(tmp_path):
    jobs = tmp_path / "jobs"; jobs.mkdir()
    mk(jobs, "old_done", {"reel_x.mp4": 100, "poster.jpg": 10, "writer_checkpoint.json": 5, "premium_checkpoint.json": 5, "speech_raw.wav": 50, "audio_mixed_bgm.wav": 40,
                          "storyboard_frames/a.png": 30, "assets/clip_1/f_0001.jpg": 20, "assets/clips_raw/k.mp4": 200}, age_days=20)
    mk(jobs, "new_done", {"reel_y.mp4": 100, "speech_raw.wav": 50}, age_days=1)
    mk(jobs, "old_failed", {"x.json": 7}, age_days=40); mk(jobs, "recent_failed", {"x.json": 7}, age_days=2); mk(jobs, "stray", {"junk.bin": 9}, age_days=5)
    items = mt.plan(str(jobs), {"old_done": "PUBLISHED", "new_done": "GATE_3_READY", "old_failed": "FAILED", "recent_failed": "FAILED"}, CFG)
    paths = {os.path.relpath(p, jobs) for p, _, _ in items}
    assert paths == {"old_done/speech_raw.wav", "old_done/audio_mixed_bgm.wav", "old_done/storyboard_frames", "old_done/assets/clip_1", "old_failed", "stray"}
    assert not any("reel_x" in p or "checkpoint" in p or "clips_raw" in p or p.startswith("new_done") or p.startswith("recent_failed") for p in paths)


def test_apply_removes_what_was_planned_and_refuses_paths_outside_the_folder(tmp_path):
    jobs = tmp_path / "jobs"; jobs.mkdir(); outside = tmp_path / "keep.txt"; outside.write_text("keep")
    d = mk(jobs, "j", {"speech_raw.wav": 10, "reel.mp4": 10}, age_days=30)
    freed = mt.apply([(str(d / "speech_raw.wav"), 10, "x"), (str(outside), 4, "x")], str(jobs))
    assert freed == 10 and not (d / "speech_raw.wav").exists() and (d / "reel.mp4").exists() and outside.exists()


def test_backup_copies_a_live_database_and_keeps_only_the_newest(tmp_path):
    db = tmp_path / "app.db"; c = sqlite3.connect(db); c.execute("create table t (a)"); c.execute("insert into t values (1)"); c.commit(); c.close()
    import datetime
    for i in range(9):
        mt.backup_db(str(db), str(tmp_path / "bk"), keep=7, now=datetime.datetime(2026, 11, 1 + i, 3, 0, 0))
    files = sorted(os.listdir(tmp_path / "bk"))
    assert len(files) == 7 and files[-1].startswith("conceptly_20261109")
    assert sqlite3.connect(tmp_path / "bk" / files[-1]).execute("select a from t").fetchone() == (1,)
