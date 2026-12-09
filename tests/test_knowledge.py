from src.services import knowledge as kb


def test_local_texts_are_found_by_bm25_and_unrelated_queries_find_nothing(tmp_path):
    (tmp_path / "orbits.md").write_text("# Orbital motion (approved notes)\n\nA satellite in low Earth orbit travels at about 7.8 kilometres per second, so it keeps falling around the Earth without reaching the ground.\n\n"
                                        "Escape velocity from the surface of the Earth is about 11.2 kilometres per second.")
    (tmp_path / "cells.txt").write_text("Neuron notes\n\nAn action potential begins when the membrane potential rises past the threshold of about minus 55 millivolts and sodium channels open.")
    (tmp_path / "README.md").write_text("ignored")
    hits = kb.search("why satellites do not fall: orbital speed", folder=str(tmp_path))
    assert hits and hits[0]["file"] == "orbits.md" and "7.8" in hits[0]["text"] and hits[0]["title"].startswith("Orbital motion")
    assert kb.search("action potential threshold sodium", folder=str(tmp_path))[0]["file"] == "cells.txt"
    assert kb.search("French revolution Bastille", folder=str(tmp_path)) == []
    assert kb.search("anything", folder=str(tmp_path / "missing")) == []


def test_the_index_follows_file_changes(tmp_path):
    f = tmp_path / "a.md"; f.write_text("Alpha\n\nphotosynthesis happens in chloroplasts using sunlight")
    assert kb.search("photosynthesis chloroplasts", folder=str(tmp_path))
    f.write_text("Alpha\n\nrespiration happens in mitochondria"); import os; os.utime(f, (f.stat().st_atime, f.stat().st_mtime + 5))
    assert not kb.search("photosynthesis chloroplasts", folder=str(tmp_path)) and kb.search("respiration mitochondria", folder=str(tmp_path))


def test_local_sources_come_first_in_the_fact_check(tmp_path, monkeypatch):
    from src.services import knowledge
    from src.services.premium import facts
    monkeypatch.setattr(knowledge, "search", lambda q, k=3, **kw: [{"title": "Orbital notes", "file": "o.md", "text": "7.8 km/s in low Earth orbit", "score": 5.0}])
    def fetch(p):
        if p.get("list") == "search":
            return {"query": {"search": [{"title": "Orbit"}]}}
        if "extracts" not in p.get("prop", ""):
            return {"query": {"pages": {"-1": {"title": "x", "missing": ""}}}}
        return {"query": {"pages": {"1": {"title": p["titles"], "extract": "An orbit is a path."}}}}
    out = facts.retrieve_sources("Why satellites don't fall", "Physics", fetch, "orbit speed")
    assert out[0]["title"] == "Orbital notes (local)" and out[0]["url"] == "local:o.md" and any(o["title"] == "Orbit" for o in out)
