from src.services import layout_fix as lf


def design(pos=(0, 2, 8), target=(0, 1, 0), overlays=None, sim=False):
    d = {"camera": {"position": list(pos), "target": list(target), "fov": 40}, "objects": [], "overlays": overlays or []}
    if sim:
        d["sim"] = {}
    return d


def test_a_cropped_object_moves_the_camera_back_and_a_small_subject_moves_it_in():
    d, done = lf.apply_fixes(design(), ['scene 1 (beat 1): "wire" is cropped by the edge of the 3D window (60% visible): move the camera back'])
    assert done and d["camera"]["position"][2] > 8 and d["camera"]["target"] == [0, 1, 0]
    d, done = lf.apply_fixes(design(), ["scene 1 (beat 1): the subject fills only 1% of the picture: move the camera closer"])
    assert done and d["camera"]["position"][2] < 8


def test_expression_cameras_are_wrapped_not_broken():
    d, done = lf.apply_fixes(design(pos=("mix(0,3,smooth(0,1,p))", 2, "mix(12,9,smooth(0,1,p))")), ['"x" is cropped by the edge of the 3D window (50% visible)'])
    assert done and "mix(12,9,smooth(0,1,p))" in d["camera"]["position"][2] and d["camera"]["position"][2].startswith("(0)+((")


def test_simulator_scenes_and_tours_are_left_alone_and_far_cameras_are_not_pushed_out():
    assert lf.apply_fixes(design(sim=True), ['"x" is cropped by the edge of the 3D window (50% visible)'])[1] == []
    far = design(pos=(0, 2, 35)); assert lf.apply_fixes(far, ['"x" is cropped by the edge of the 3D window (40% visible)'])[1] == []


def test_a_card_on_the_subject_moves_to_a_zone_no_other_card_uses():
    d = design(overlays=[{"kind": "formula", "latex": "F=ma", "anchor": "lower"}, {"kind": "title", "text": "t", "anchor": "top"}])
    new, done = lf.apply_fixes(d, ['the formula card "F=ma" covers 80% of "ball": use another anchor'])
    assert done and new["overlays"][0]["anchor"] not in ("lower", "top")
    assert d["overlays"][0]["anchor"] == "lower"   # the original is not edited


def test_overlaps_are_ignorable_and_not_fixed():
    assert lf.ignorable('"a" and "b" overlap each other on screen')
    assert lf.apply_fixes(design(), ['"a" and "b" overlap each other on screen'])[1] == []
