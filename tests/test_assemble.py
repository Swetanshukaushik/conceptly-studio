from src.services.ultra import assemble


def test_beat_lengths_follow_the_speech_and_stretch_every_shot_equally():
    beats = [{"text": "a", "segments": [{"start": 0, "len": 4}, {"start": 4, "len": 4}]}, {"text": "b", "segments": [{"start": 8, "len": 3}]}]
    plan = assemble.plan_beats(beats, [8.0, 3.0])
    pad = assemble.cfg()["pad_seconds"]
    assert plan[0]["start"] == 0 and abs(plan[1]["start"] - (8.0 + pad)) < 1e-9
    assert abs(plan[0]["factor"] - (8.0 + pad) / 8) < 1e-9 and plan[0]["warning"] is None


def test_footage_that_cannot_cover_the_narration_is_reported():
    plan = assemble.plan_beats([{"text": "a", "segments": [{"start": 0, "len": 3}]}], [9.0])
    assert "stretched" in plan[0]["warning"]


def test_captions_are_short_cards_that_end_where_the_next_begins():
    words = [{"word": w, "start_sec": i * 0.4, "end_sec": i * 0.4 + 0.3} for i, w in enumerate("one two three four five six".split())]
    cards = assemble.caption_chunks(words, 10.0, 13.0, per=4)
    assert [c["text"] for c in cards] == ["one two three four", "five six"]
    assert cards[0]["end"] == cards[1]["start"] and cards[1]["end"] == 13.0


def test_caption_size_comes_from_config_and_is_smaller_than_the_old_hardcoded_one():
    assert assemble.cfg()["captions"]["font_size"] < 54


def test_every_script_request_carries_the_narration_depth_rules():
    from src.agents.writer_agent import WriterAgent
    rules = WriterAgent.depth_rules()
    assert "tensions rose" in rules and "last line" in rules
