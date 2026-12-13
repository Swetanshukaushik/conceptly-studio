"""Chapter 8 (states of water): real water molecules for ice, liquid and steam; a real glass for condensation."""
from kit import *  # noqa: F401,F403

S = 0.42   # one water molecule's drawn size
def h(k, a):   # cheap per-molecule pseudo random in [0, 1)
    return ((k * 37 + a * 101) % 97) / 97.0


def ice(jiggle=0.025):
    out = []
    for i in range(3):
        for j in range(4):
            for k in range(3):
                n = len(out); x, y, z = (i - 1) * 0.55, 0.45 + j * 0.55, (k - 1) * 0.55
                out.append({"id": f"w{n}", "type": "molecule", "molecule": "water", "size": S, "rotation": [round(90 * h(n, 1)), round(90 * h(n, 2)), 0],
                            "position": [f"{x}+{jiggle}*sin({11 + n % 5}*t+{n})", f"{y}+{jiggle}*sin({9 + n % 4}*t+{2 * n})", f"{z}+{jiggle}*sin({10 + n % 3}*t+{3 * n})"]})
    return out


def liquid():
    out = []
    for n in range(30):
        x0, y0, z0 = (h(n, 3) - 0.5) * 1.3, 0.35 + h(n, 4) * 1.4, (h(n, 5) - 0.5) * 1.0
        out.append({"id": f"w{n}", "type": "molecule", "molecule": "water", "size": S, "rotation": [0, f"t*{40 + 30 * h(n, 6):.0f}", f"t*{25 + 20 * h(n, 7):.0f}"],
                    "position": [f"{x0:.2f}+0.18*sin({0.9 + h(n, 8):.2f}*t+{n})", f"{y0:.2f}+0.12*sin({0.7 + h(n, 9):.2f}*t+{2 * n})", f"{z0:.2f}+0.15*cos({0.8 + h(n, 1):.2f}*t+{n})"]})
    return out


def steam():
    out = []
    for n in range(10):
        x0, y0, z0 = (h(n, 3) - 0.5) * 2.6, 0.4 + h(n, 4) * 2.6, (h(n, 5) - 0.5) * 1.6
        out.append({"id": f"w{n}", "type": "molecule", "molecule": "water", "size": S, "rotation": [0, f"t*{120 + 60 * h(n, 6):.0f}", f"t*{90:.0f}"],
                    "position": [f"{x0:.2f}+1.0*sin({1.8 + h(n, 8):.2f}*t+{n})", f"{y0:.2f}+0.8*sin({1.5 + h(n, 9):.2f}*t+{2 * n})", f"{z0:.2f}+0.6*cos({1.6 + h(n, 1):.2f}*t+{n})"]})
    return out


glass_cup = lambda r=0.9, hgt=2.0, y=0: [{"id": "glass", "type": "cylinder", "radius": r, "height": hgt, "openEnded": True, "position": [0, y + hgt / 2, 0], "material": {"preset": "glass", "doubleSided": True}},
                                         {"id": "glassbase", "type": "cylinder", "radius": r, "height": 0.05, "position": [0, y + 0.025, 0], "material": {"preset": "glass"}}]
table = {"id": "table", "type": "box", "size": [20, 0.1, 20], "bevel": 0, "position": [0, -0.05, 0], "material": {"texture": "concrete", "tile": 2.0, "color": "#7d8590"}}
molcam = lambda d=dist_for(2.2, 2.6): push([0.4, 1.6, d], [0.2, 1.5, d * 0.92], [0, 1.2, 0])
ice_cube = lambda melt="1": {"id": "ice", "type": "box", "size": [0.8, f"0.8*({melt})", 0.8], "position": [-1.05, f"0.4*({melt})", 0], "material": {"preset": "glass", "color": "#d6efff", "roughness": 0.15}}
beaker = [{"id": "beaker", "type": "cylinder", "radius": 0.38, "height": 0.9, "openEnded": True, "position": [0, 0.45, 0], "material": {"preset": "glass", "doubleSided": True}},
          {"id": "wl", "type": "cylinder", "radius": 0.36, "height": 0.55, "position": [0, 0.28, 0], "material": "water"}]
vapour = {"id": "vapour", "type": "particles", "count": 120, "x": "1.05+0.35*(hash(i)-0.5)+0.12*sin(2*t+i)", "y": "0.4+mod(t*0.6+hash(i*3.1)*2.0,2.0)", "z": "0.35*(hash(i*5.3)-0.5)", "radius": 0.05, "color": "#e8f2ff", "opacity": "0.7-0.3*mod(t*0.6+hash(i*3.1)*2.0,2.0)"}
three = [table, ice_cube(), *beaker, vapour]
threecam = push([0, 1.4, dist_for(3.4, 1.8)], [0, 1.3, dist_for(3.4, 1.8) * 0.92], [0, 0.6, 0])
faces = [
    scene(threecam, three, [title("Three Faces Of Water", until=5.5), tag("ice", "ice", 1.0, 5.5), tag("beaker", "water", 1.6, 5.5), tag("vapour", "steam", 2.2, 5.5)], look="lab_photoreal"),
    scene(molcam(), ice(), [callout("Ice: packed tight, wiggling in place", until=5.9)], look="lab_photoreal"),
    scene(molcam(), liquid() + glass_cup(1.0, 2.1), [callout("Water: particles slide past each other", until=6.3)], look="lab_photoreal"),
    scene(molcam(dist_for(3.2, 3.4)), steam(), [callout("Steam: far apart and very fast", until=5.5)], look="lab_photoreal"),
    scene(threecam, three + [{"id": "a1", "type": "arrow", "from": [-0.55, 1.2, 0], "to": [-0.4, 1.2, 0], "color": "#ff9f40", "thickness": 0.04},
                             {"id": "a2", "type": "arrow", "from": [0.45, 1.2, 0], "to": [0.6, 1.2, 0], "color": "#ff9f40", "thickness": 0.04}],
          [callout("Heating melts and boils; cooling reverses it", until=4.8)], look="lab_photoreal"),
    scene(push([0, 1.4, dist_for(1.6, 1.0)], [0, 1.3, dist_for(1.6, 1.0) * 0.94], [0, 0.35, 0]), [table, {**ice_cube("1-0.55*smooth(0.3,5.6,t)"), "position": [0, "0.4*(1-0.55*smooth(0.3,5.6,t))", 0]},
                                                           {"id": "puddle", "type": "cylinder", "radius": "0.15+0.5*smooth(0.3,5.6,t)", "height": 0.02, "position": [0, 0.01, 0], "material": "water"}],
          [sticker("Try the quiz!", 3.6)], look="lab_photoreal"),
]
save("6404aeca", "Three Faces Of Water", faces, "lab_photoreal")

# ---------- Why A Cold Glass Gets Wet (05387c47) ----------
def drops(appear="1", grow="1", run="0", n=46):
    out = []
    for k in range(n):
        a = 6.2832 * ((k * 0.618034) % 1.0); yy = 0.25 + 1.5 * ((k * 0.754877 + 0.31) % 1.0)   # golden-ratio spread: even, not in a line
        out.append({"id": f"d{k}", "type": "sphere", "radius": f"(0.02+0.03*{(k * 0.4142) % 1.0:.2f})*({grow})*smooth({((k * 0.5698) % 1.0) * 0.9:.2f},{((k * 0.5698) % 1.0) * 0.9 + 0.08:.2f},{appear})",
                    "position": [f"{0.92 * __import__('math').cos(a):.3f}", f"{yy:.2f}-({run})*{0.6 * ((k * 0.3247) % 1.0):.2f}", f"{0.92 * __import__('math').sin(a):.3f}"], "material": "water"})
    return out
cold = glass_cup(0.9, 2.0) + [{"id": "water", "type": "cylinder", "radius": 0.86, "height": 1.5, "position": [0, 0.8, 0], "material": "water"},
                              {"id": "cube1", "type": "box", "size": [0.35, 0.35, 0.35], "position": [0.2, 1.45, 0.1], "rotation": [20, 30, 0], "material": {"preset": "glass", "color": "#e3f4ff"}},
                              {"id": "cube2", "type": "box", "size": [0.3, 0.3, 0.3], "position": [-0.25, 1.4, -0.15], "rotation": [10, 60, 20], "material": {"preset": "glass", "color": "#e3f4ff"}}]
air = lambda toward="0": [{"id": f"v{n}", "type": "molecule", "molecule": "water", "size": 0.3, "rotation": [0, f"t*{60 + 20 * (n % 3)}", 0],
                           "position": [f"({(1.4 + 0.6 * h(n, 1)) * (1 if n % 2 else -1):.2f})*(1-0.58*({toward}))", f"{0.5 + 1.4 * h(n, 2):.2f}+0.08*sin(2*t+{n})", f"{0.8 * (h(n, 3) - 0.5):.2f}"]} for n in range(10)]
glasscam = push([0.3, 1.5, dist_for(3.0, 2.4)], [0.2, 1.4, dist_for(3.0, 2.4) * 0.9], [0, 1.0, 0])
coldwet = [
    scene(glasscam, [table] + cold + drops("smooth(0.5,5.5,t)"), [title("Why A Cold Glass Gets Wet", until=5.8)], look="lab_photoreal"),
    scene(glasscam, [table] + cold + air(), [callout("Air holds invisible water vapour", until=4.4)], look="lab_photoreal"),
    scene(glasscam, [table] + cold + air("smooth(0.3,4.5,t)") + drops("smooth(3.5,6.6,t)"), [callout("On the cold glass it cools into drops", until=6.6)], look="lab_photoreal"),
    scene(glasscam, [table] + cold + drops("1", "1+0.8*smooth(0.5,4,t)", "smooth(3.5,7.4,t)"), [callout("This is condensation", until=7.4)], look="lab_photoreal"),
    scene(glasscam, [table] + cold + drops("1", "1.6"), [callout("Vapour cools and condenses into drops", until=3.5)], look="lab_photoreal"),
    scene(glasscam, [table] + cold + drops("1", "1.6"), [sticker("Try the quiz!", 3.8)], look="lab_photoreal"),
]
save("05387c47", "Why A Cold Glass Gets Wet", coldwet, "lab_photoreal")
print("chapter 8 designs written")
