from src.services import metadata as md


def script():
    return {"storyboard": {"scenes": [{"spoken_line": "Why do satellites not fall?"}, {"spoken_line": "They fall around the Earth."}]}}


def test_posting_copy_is_cleaned_and_limited():
    out = md.generate(script(), "Orbits", 12, ask=lambda p: md.PublishMeta(title="Why Satellites Never Fall Down" + "!" * 80, caption=" Because they are falling sideways. Watch to see how. ",
                                                                           hashtags=["#Physics", "orbits", "Orbits", "class 12", "x y", "", "a", "b", "c", "d", "e", "f"]))
    assert len(out["title"]) <= 60 and out["caption"].startswith("Because") and out["hashtags"][:4] == ["physics", "orbits", "class12", "xy"] and len(out["hashtags"]) == 10 and "orbits" == out["hashtags"][1]


def test_the_prompt_carries_the_narration_and_a_failed_call_returns_none():
    seen = []
    md.generate(script(), "Orbits", 12, ask=lambda p: seen.append(p) or md.PublishMeta(title="t"))
    assert "Why do satellites not fall?" in seen[0] and "Orbits" in seen[0]
    assert md.generate(script(), "Orbits", 12, ask=lambda p: 1 / 0) is None
    assert md.generate(script(), "Orbits", 12, ask=lambda p: md.PublishMeta(title="")) is None
