"""Chapter 12 (Beyond Earth): new scenes with real NASA planets, the NASA star map and real models."""
import math
from kit import *  # noqa: F401,F403

# ---------- A Tour Of The Solar System (2edb20a2) ----------
ORDER = [("mercury", 0.55, 0.06, 1.6), ("venus", 0.78, 0.095, 1.2), ("earth", 1.02, 0.1, 1.0), ("mars", 1.25, 0.075, 0.8),
         ("jupiter", 1.62, 0.21, 0.45), ("saturn", 1.98, 0.18, 0.35), ("uranus", 2.28, 0.13, 0.25), ("neptune", 2.55, 0.13, 0.2)]


def orbits(highlight=None):
    objs = [planet("sun", "sun", radius=0.3, spin=4), glow("sunglow", [0, 0, 0], "#ffd27a", 2.2),
            {"id": "sunlight", "type": "light", "kind": "point", "intensity": 9, "position": [0, 0, 0]}]
    for k, (b, r, size, w) in enumerate(ORDER):
        objs.append({"id": f"orb_{b}", "type": "ring", "inner": r - 0.006, "outer": r + 0.006, "rotation": [0, 0, 0],
                     "material": {"color": "#8fb8ff" if highlight in (None, b) else "#3a4b6b", "emissive": "#5b7fc4", "emissiveIntensity": 0.6, "opacity": 0.55}})
        ph = 0.9 * k
        objs.append(planet(b, b, [f"{r}*cos({ph}+{0.25 * w}*t)", f"{r}*sin({ph}+{0.25 * w}*t)", 0], radius=size, spin=20))
    return objs


top = lambda d: {"position": [f"{d}*sin(1.05+0.03*t)", 0.4, f"{d}*cos(1.05+0.03*t)"], "target": [0, 0, 0], "fov": FOV}
belt = {"id": "belt", "type": "particles", "count": 260, "x": "(1.4+0.08*hash(i*3.1))*cos(6.2832*hash(i)+0.06*t)", "z": "0.03*(hash(i*7.7)-0.5)",
        "y": "(1.4+0.08*hash(i*3.1))*sin(6.2832*hash(i)+0.06*t)", "size": 0.011, "color": "#7d6e5c", "opacity": 0.55}
km = 30000   # true relative sizes for the side-by-side rows
row = lambda bodies, gap: [planet(b, b, [0, round(y, 2), 0], spin=12) for b, y in zip(bodies, gap)]
tour = [
    scene(top(12.0), orbits(), [title("A Tour Of The Solar System", until=6.4)], sky="stars", skyIntensity=0.35),
    scene(top(12.0), orbits(), [callout("Each planet moves in its own orbit", until=4.2)], sky="stars", skyIntensity=0.35),
    scene(top(12.0), orbits(), [tag("mercury", "Mercury: closest", 0.4, 3.8, "left"), tag("neptune", "Neptune: farthest", 1.6, 3.8, "left")], sky="stars", skyIntensity=0.35),
    scene(push([0, 0.1, dist_for(1.0, 3.1)], [0, 0.1, dist_for(1.0, 3.1) * 0.95], [0, -0.25, 0]), row(["mercury", "venus", "earth", "mars"], [0.7, 0.1, -0.55, -1.12]),
          [tag("mercury", "Mercury", 0.3, side="right"), tag("venus", "Venus", 0.8, side="right"), tag("earth", "Earth", 1.3, side="right"), tag("mars", "Mars", 1.8, side="right"),
           title("Small and rocky", until=4.4)], km_per_unit=20000, sky="stars", skyIntensity=0.35),
    scene(push([0, -0.2, dist_for(9.6, 14.4)], [0, -0.2, dist_for(9.6, 14.4) * 0.96], [0, 0.4, 0]), row(["jupiter", "saturn", "uranus", "neptune"], [4.25, 0.35, -2.75, -4.55]),
          [tag("jupiter", "Jupiter", 0.3, side="right"), tag("saturn", "Saturn", 0.8, side="right"), tag("uranus", "Uranus", 1.3, side="right"), tag("neptune", "Neptune", 1.8, side="right"),
           title("The giants", until=4.1)], km_per_unit=km, sky="stars", skyIntensity=0.35),
    scene(top(12.0), orbits()[:3] + [{**o} for o in orbits()[3:11]] + [belt, planet("pluto", "pluto", [2.75 * math.cos(2.2), 2.75 * math.sin(2.2), 0.25], radius=0.05, spin=10)],
          [tag("pluto", "Pluto: dwarf planet", 0.6, 4.4, "right"), callout("Asteroids and comets too", 4.6, 7.4)], sky="stars", skyIntensity=0.35),
    scene(top(12.0), orbits(), [callout("Eight planets, one Sun", until=4.4), sticker("Try the quiz!", 4.6)], sky="stars", skyIntensity=0.35),
]
save("2edb20a2", "A Tour Of The Solar System", tour, "deep_space")

# ---------- Finding North By Night (8d874ed1) ----------
DIPPER = {"alkaid": (-2.6, 0.2), "mizar": (-1.75, 0.55), "alioth": (-0.95, 0.5), "megrez": (-0.05, 0.32), "phecda": (0.12, -0.45), "merak": (1.2, -0.55), "dubhe": (1.15, 0.35)}
gap = (DIPPER["dubhe"][0] - DIPPER["merak"][0], DIPPER["dubhe"][1] - DIPPER["merak"][1])
POLARIS = (DIPPER["dubhe"][0] + 5 * gap[0], DIPPER["dubhe"][1] + 5 * gap[1])   # about five pointer gaps beyond Dubhe
Z = -6
star = lambda n, xy, s=0.5, c="#eaf2ff": [glow(n, [xy[0], xy[1], Z], c, s), {"id": n + "_c", "type": "sphere", "radius": 0.05, "position": [xy[0], xy[1], Z], "material": {"color": "#ffffff", "emissive": "#ffffff", "emissiveIntensity": 3}}]
def dipper(big=(), lines=False, draw="1"):
    objs = sum((star(n, xy, 0.85 if n in big else 0.5, "#ffe6a8" if n in big else "#eaf2ff") for n, xy in DIPPER.items()), [])
    if lines:
        seq = ["alkaid", "mizar", "alioth", "megrez", "phecda", "merak", "dubhe", "megrez"]
        objs.append({"id": "lines", "type": "curve", "points": [[DIPPER[n][0], DIPPER[n][1], Z] for n in seq], "color": "#7fb0ff", "width": 3, "draw": draw})
    return objs
hills = {"id": "hills", "type": "box", "size": [40, 3, 2], "bevel": 0, "material": {"color": "#05070c", "roughness": 1}, "position": [0, -2.9, -3]}
person = {"id": "person", "type": "prop", "prefab": "humanoid", "pose": "point", "position": [-0.6, -1.4, -1.2], "params": {"top": "#1d2533"}}
cy = (POLARIS[1] + DIPPER["phecda"][1]) / 2
skycam = lambda d=dist_for(6.5, 6.6): push([0.0, cy, d], [0.0, cy, d * 0.94], [0.0, cy, Z])
pole = star("polaris", POLARIS, 1.0, "#fff7d6")
pointer_line = lambda draw: {"id": "pointer", "type": "curve", "points": [[DIPPER["merak"][0], DIPPER["merak"][1], Z], [POLARIS[0], POLARIS[1], Z]], "color": "#ffd166", "width": 3, "draw": draw}
north = [
    scene(skycam(), [hills, person] + dipper(), [title("Finding North By Night", until=5.0)], sky="stars", skyIntensity=0.7),
    scene(skycam(), dipper(lines=True, draw="clamp(t/2.5,0,1)"), [callout("The Big Dipper: seven stars", until=4.0)], sky="stars", skyIntensity=0.6),
    scene(skycam(), dipper(big=("merak", "dubhe"), lines=True) + [pointer_line("clamp((t-1.0)/3.0,0,0.2)")], [tag("dubhe", "pointer stars", 0.5, 4.4, "right")], sky="stars", skyIntensity=0.6),
    scene(skycam(), dipper(big=("merak", "dubhe"), lines=True) + [pointer_line("clamp(t/2.6,0,1)")] + pole, [callout("About five gaps up", until=3.6)], sky="stars", skyIntensity=0.6),
    scene(skycam(), dipper(lines=True) + [pointer_line("1")] + pole, [tag("polaris", "Pole Star: north", 0.4, 4.2, "left")], sky="stars", skyIntensity=0.6),
    scene(skycam(), [{"id": "sky", "type": "group", "position": [POLARIS[0], POLARIS[1], 0], "rotation": [0, 0, "t*14"],
                      "children": [{**o, "position": [o["position"][0] - POLARIS[0], o["position"][1] - POLARIS[1], o["position"][2]]} if "position" in o and isinstance(o["position"][0], (int, float)) else o for o in dipper(lines=False)]}] + pole,
          [callout("The other stars circle it", until=3.6)], sky="stars", skyIntensity=0.6),
    scene(skycam(), dipper(lines=True), [callout("A star pattern is a constellation", until=3.8)], sky="stars", skyIntensity=0.6),
    scene(skycam(), [hills, person] + dipper(lines=True) + [pointer_line("1")] + pole, [sticker("Try the quiz!", 2.8)], sky="stars", skyIntensity=0.7),
]
save("8d874ed1", "Finding North By Night", north, "deep_space")

# ---------- Where Do Stars Go In The Day? (43b64abe) ----------
field = lambda op="1": {"id": "stars", "type": "particles", "count": 140, "x": "-5+10*hash(i*1.3)", "y": "1+8*hash(i*2.7)", "z": "-8", "size": 0.05, "color": "#ffffff", "opacity": op}
house = model("house", "standing_chalkboard_01", (9, 0, -9))   # far prop, mostly hidden: keeps the ground from looking empty
tree = model("plant", "potted_plant_01", (-0.9, 0, -1.5), real_scale=1.4)
dusk_bg = {"top": "#0b1630", "bottom": "#e7895b"}
daystars = [
    scene(push([0, 1.6, 7.5], [0, 1.6, 7.0], [0, 2.4, -4]), [ground("#1c2a1a"), tree, field()], [title("Where Do Stars Go?", until=4.6)], sky="stars", skyIntensity=0.6, look="deep_space"),
    scene(push([0, 1.6, 7.5], [0, 1.6, 7.0], [0, 2.4, -4]), [ground(), tree, field("0.12")], [callout("The stars are still there all day", until=5.2)], look="outdoor_daylight"),
    scene(push([0, 1.8, 8], [0, 1.8, 7.5], [0, 3.2, -4]), [ground(), {"id": "sun", "type": "sphere", "radius": 0.45, "position": [2.2, 5.2, -6], "material": {"color": "#fff6d8", "emissive": "#fff2c4", "emissiveIntensity": 2.2}},
          {"id": "air", "type": "particles", "count": 220, "x": "-4+8*hash(i)", "y": "0.5+6*hash(i*1.9)", "z": "-3-2*hash(i*4.1)", "size": 0.04, "color": "#9cc8ff", "opacity": "0.6+0.4*sin(3*t+6.28*hash(i))"}],
          [callout("Sunlight spreads through the air", until=4.4)], look="outdoor_daylight"),
    scene(push([0, 1.2, 4.2], [0, 1.1, 3.6], [0, 0.6, 0]), [ground("#7a6a58", "matte"), {"id": "candle", "type": "cylinder", "radius": 0.12, "height": 0.6, "position": [0, 0.3, 0], "material": {"color": "#f3ead8", "roughness": 0.6}},
          {"id": "flame", "type": "sphere", "radius": 0.05, "scale": [0.7, 1.4, 0.7], "position": [0, 0.68, 0], "material": {"color": "#ffd08a", "emissive": "#ffb347", "emissiveIntensity": 1.6}}], [callout("A candle looks dim in a sunlit room", until=4.6)], look="outdoor_daylight"),
    scene(push([0, 1.6, 7.5], [0, 1.6, 7.0], [0, 2.4, -4]), [ground("#24331f"), tree, field("smooth(0.3,3.0,t)")], [callout("At sunset the stars appear", until=3.4)], look="lab_photoreal", background=dusk_bg),
    scene(push([0, 1.8, 8], [0, 1.8, 7.6], [0, 3.2, -4]), [ground(), {"id": "sun", "type": "sphere", "radius": 0.5, "position": [0, 5.0, -6], "material": {"color": "#fff6d8", "emissive": "#fff2c4", "emissiveIntensity": 2.2}}], [callout("Never look straight at the Sun", until=4.7)], look="outdoor_daylight"),
    scene(push([0, 1.6, 7.5], [0, 1.6, 6.8], [0, 2.4, -4]), [ground("#24331f"), tree, field("smooth(0.2,2.5,t)")], [callout("Daylight hides the stars", until=4.4), sticker("Try the quiz!", 4.6)], look="lab_photoreal", background=dusk_bg),
]
save("43b64abe", "Where Do Stars Go In The Day?", daystars, "outdoor_daylight")

# ---------- Who Makes Light, Who Borrows It? (a148e986) ----------
lightcam = lambda d: push([0, 0.2, d], [0, 0.2, d * 0.92], [0, 0, 0])
borrow = [
    scene(lightcam(dist_for(1.6, 1.6)), [planet("moon", "moon", [0, 0.2, 0], radius=0.75, spin=4)], [title("Who Makes Light?", until=4.4)], sky="stars", skyIntensity=0.5),
    scene(lightcam(dist_for(1.4, 3.4)), [planet("sun", "sun", [0, 1.15, 0], radius=0.5, spin=3), glow("sunglow", [0, 1.15, 0], "#ffd27a", 1.5),
                          planet("moon", "moon", [0, -1.15, 0], radius=0.4, spin=4)],
          [tag("sun", "makes light", 0.4, 3.1, "right"), tag("moon", "borrows light", 1.2, 3.1, "right")], sky="stars", skyIntensity=0.4),
    scene(lightcam(dist_for(2.2, 2.2)), [planet("sun", "sun", [0, 0.1, 0], radius=0.95, spin=3), glow("sunglow", [0, 0.1, 0], "#ffd27a", 2.0)], [callout("Stars are hot glowing gas", until=5.1)], sky="stars", skyIntensity=0.4),
    scene(lightcam(dist_for(1.5, 2.6)), [planet("earth", "earth", [0, 0.5, 0], radius=0.6, longitude=78, spin=6), planet("moon", "moon", [-0.35, -0.95, 0.3], radius=0.2, spin=4),
                          glow("sunglow", [-9, 0.5, 4], "#ffd27a", 6)], [callout("Planets and moons reflect sunlight", until=8.2)], sky="stars", skyIntensity=0.4),
    scene(lightcam(dist_for(1.8, 1.8)), [planet("moon", "moon", [0, 0.15, 0], radius=0.85, spin=0)], [callout("The sunlit half shines, the rest is dark", until=6.4)], sky="stars", skyIntensity=0.4),
    scene(lightcam(dist_for(1.4, 3.4)), [planet("sun", "sun", [0, 1.15, 0], radius=0.5, spin=3), glow("sunglow", [0, 1.15, 0], "#ffd27a", 1.5), planet("moon", "moon", [0, -1.15, 0], radius=0.45, spin=4)],
          [callout("Stars make light; planets and moons reflect it", until=2.9)], sky="stars", skyIntensity=0.4),
    scene(push([0, 1.3, dist_for(2.4, 1.2)], [0, 1.2, dist_for(2.4, 1.2) * 0.92], [0, 0.35, 0]), [ground("#1a1f27", "matte"), model("torch", "pastic_torch_6v", (-0.7, 0, 0.1), -80, real_scale=3.2),
          {"id": "ball", "type": "sphere", "radius": 0.24, "position": [0.7, 0.26, 0], "material": {"color": "#e8e4dc", "roughness": 0.6}},
          {"id": "beam", "type": "light", "kind": "spot", "intensity": 30, "position": [-0.5, 0.35, 0.1]}],
          [callout("Shine a torch on a ball", until=4.0), sticker("Try the quiz!", 4.2)], look="lab_photoreal"),
]
save("a148e986", "Who Makes Light, Who Borrows It?", borrow, "deep_space")
print("chapter 12 designs written")
