from src.services import teach


def _labels(o):
    out = []
    for c in o.get("children", []):
        if c.get("type") == "label":
            out.append(c.get("text"))
        out += _labels(c)
    return out


def _one(move, **kw):
    d = {"objects": [{"type": "teach", "id": "T", "move": move, **kw}]}
    assert teach.expand(d) == []
    return d["objects"][0]


def test_balance_stages_show_only_their_step():
    assert _labels(_one("balance", x=2, units=3, total=11, stage="start")) == ["x", "x", "2x + 3 = 11"]
    share = _labels(_one("balance", x=2, units=3, total=11, stage="share"))
    assert "2x = 8" in share and "x = 4" in share and not any("take" in s for s in share)
    assert not any("take 0" in s for s in _labels(_one("balance", x=2, units=0, total=8)))


def test_balance_wrong_move_tips_the_beam():
    g = _one("balance", x=2, units=3, total=11, wrong="left_only")
    assert "not balanced!" in _labels(g) and "2x = 11" in _labels(g)
    tilt = [c for c in g["children"] if c["id"] == "T_tilt"][0]
    assert "smooth" in str(tilt["rotation"][2])


def test_orbit_positions_shows_only_named_places():
    g = _one("orbit", kind="phases", positions=["waxing crescent", 4])
    ids = {c["id"] for c in g["children"]}
    assert {"T_m1", "T_m4"} <= ids and "T_m0" not in ids
    assert {"waxing crescent", "full moon"} <= set(_labels(g))


def test_angle_on_clock():
    g = _one("angle", clock=True, hours=3, name="right angle")
    assert "90°" in _labels(g) and "12" in _labels(g)


def test_clock_model_gives_way_to_angle_clock():
    from src.agents.scene3d_director import Scene3DDirector as D
    d = {"objects": [{"type": "model", "asset": "wall_clock", "id": "wclock"}, {"type": "teach", "move": "angle", "id": "ang", "clock": True, "hours": 3}],
         "camera": {"fit": ["wclock"]}, "must_show": [{"what": "clock at 3", "ids": ["wclock"]}]}
    D._drop_clashing_props(d)
    assert [o["id"] for o in d["objects"]] == ["ang"] and d["camera"]["fit"] == ["ang"] and d["must_show"][0]["ids"] == ["ang"]


def test_angles_side_by_side_and_slide():
    g = _one("angle", angles=[{"degrees": 90, "arm": 1.4}, {"degrees": 90, "arm": 0.6}], slide_at=2.0)
    kids = {c["id"]: c for c in g["children"]}
    assert "T_g0" in kids and kids["T_g1"]["do"][0]["move"][:2] == kids["T_g0"]["position"][:2]
    assert "same angle: they fit exactly" in _labels(g)


def test_reaction_names_its_molecules():
    labs = _labels(_one("reaction", equation="2H2 + O2 -> 2H2O"))
    assert labs.count("H₂") == 2 and "O₂" in labs and labs.count("H₂O") == 2 and "2H₂ + O₂ → 2H₂O" in labs
