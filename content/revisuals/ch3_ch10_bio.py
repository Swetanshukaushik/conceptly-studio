"""Chapters 3 and 10: food and plant-growth reels redesigned with real anatomy, real molecules and growing seedlings."""
from kit import *  # noqa: F401,F403

# ---------- shared pieces ----------
SOIL_TOP = 0.0
soil = {"id": "soil", "type": "box", "size": [3.2, 1.4, 1.6], "bevel": 0, "position": [0, -0.7, 0], "material": {"texture": "soil_cut", "tile": 1.2, "color": "#a58a74", "opacity": 0.72}}
soil_far = {"id": "soilbed", "type": "box", "size": [40, 0.1, 40], "bevel": 0, "position": [0, -1.45, 0], "material": {"texture": "soil", "tile": 2.0, "color": "#8a7360"}}
grass_top = {"id": "grass", "type": "box", "size": [40, 0.04, 40], "bevel": 0, "position": [0, -0.02, -21], "material": {"texture": "grass", "tile": 2.2, "color": "#c9e0a8"}}
seed = lambda r="0.09": {"id": "seed", "type": "sphere", "radius": r, "scale": [1.35, 0.85, 0.9], "position": [0, -0.35, 0.2], "material": {"color": "#8a5a2b", "roughness": 0.7}}
cut = lambda d=4.4: push([0, 0.15, d], [0, 0.1, d * 0.92], [0, -0.15, 0])
sun = lambda pos=(2.4, 2.6, -2): glow("sun", list(pos), "#fff1c8", 2.2)

# ---------- What Wakes A Seed (fb468926) ----------
drops = {"id": "water", "type": "particles", "count": 60, "x": "-0.9+1.8*hash(i)", "y": "1.4-mod(t*1.2+hash(i*3.3)*2.0,1.9)", "z": "0.2+0.2*(hash(i*5.1)-0.5)", "radius": 0.04, "color": "#7cc4ff", "opacity": 0.9}
bubbles = {"id": "air", "type": "particles", "count": 40, "x": "-0.6+1.2*hash(i)", "y": "-1.2+mod(t*0.35+hash(i*2.1),1.1)", "z": "0.25", "radius": 0.006, "color": "#e8f4ff", "opacity": 0.5}
grow_root = lambda g: root_system("", 0, 0.2, -0.4, g, 0.95)
grow_shoot = lambda g: seedling(0, "0", 0.2, 1.0, "0", base_y=-0.32, grow=g)
seed_scenes = [
    scene(cut(), [soil, soil_far, grass_top, seed()], [title("What Wakes A Seed?", until=4.8)], look="outdoor_daylight"),
    scene(cut(), [soil, soil_far, grass_top, seed("0.09+0.035*smooth(1.5,6.5,t)"), drops], [callout("Water softens the seed coat", until=7.8), tag("seed", "seed swells", 2.0, 7.6, "right")], look="outdoor_daylight"),
    scene(cut(), [soil, soil_far, grass_top, seed("0.125"), bubbles, sun()], [callout("It needs air and warmth", until=4.4)], look="outdoor_daylight"),
    scene(cut(), [soil, soil_far, {**grass_top, "material": {"color": "#dfe9f2", "roughness": 0.4}}, seed("0.125"),
                  {"id": "frost", "type": "particles", "count": 80, "x": "-1.6+3.2*hash(i)", "y": "1.6-mod(t*0.5+hash(i*3.3)*2.0,1.9)", "z": "0.6*(hash(i*5.1)-0.5)", "radius": 0.03, "color": "#ffffff", "opacity": 0.9}],
          [callout("In freezing cold it stays asleep", until=2.6)], look="lab_photoreal", background={"top": "#8fb1d6", "bottom": "#dfe9f2"}),
    scene(cut(), [soil, soil_far, grass_top, seed("0.125")] + grow_root("smooth(0.2,4.0,t)"), [callout("The root grows down", until=4.3)], look="outdoor_daylight"),
    scene(cut(), [soil, soil_far, grass_top, seed("0.125")] + grow_root("1") + grow_shoot("smooth(0.2,3.0,t)") + [sun()], [callout("The shoot grows up", until=3.2)], look="outdoor_daylight"),
    scene(cut(4.8), [soil, soil_far, grass_top, seed("0.125")] + grow_root("1") + grow_shoot("1") + [sun()],
          [callout("Water, air and warmth", until=4.6), sticker("Try the quiz!", 4.8)], look="outdoor_daylight"),
]
save("fb468926", "What Wakes A Seed", seed_scenes, "outdoor_daylight")

# ---------- Why Shoots Climb And Roots Dive (2a08b424) ----------
def sideways(g_up, g_down):
    """A seedling laid on its side: the shoot starts out sideways (+x) and curls upward, the root starts sideways (-x) and turns downward."""
    shoot = [[f"0.95*{k / 8:.3f}", f"0.06+({g_up})*0.85*{(k / 8) ** 2:.4f}", 0.2] for k in range(9)]
    rt = [[f"-0.85*{k / 8:.3f}", f"-0.02-({g_down})*0.7*{(k / 8) ** 2:.4f}", 0.2] for k in range(9)]
    tipx, tipy = "0.95", f"0.06+({g_up})*0.85"
    return [{"id": "pot", "type": "cylinder", "radius": 0.32, "height": 0.6, "rotation": [0, 0, 90], "position": [-0.1, 0.02, 0.2], "material": {"color": "#b8643c", "roughness": 0.8, "opacity": 0.4}},
            {"id": "shoot", "type": "rope", "points": shoot, "radius": 0.035, "material": {"preset": "organic", "color": "#8fcf63"}},
            {"id": "leafA", "type": "sphere", "radius": 0.08, "scale": [1.25, 0.18, 0.6], "position": [tipx, tipy, 0.25], "rotation": [0, 0, f"-60*({g_up})"], "material": {"preset": "organic", "color": "#67b34f"}},
            {"id": "root", "type": "rope", "points": rt, "radius": 0.025, "material": {"preset": "matte", "color": "#d9c7a3"}}]
side_cam = push([0, 0.3, dist_for(2.6, 1.7)], [0, 0.25, dist_for(2.6, 1.7) * 0.94], [0.1, 0.1, 0])
tray_lean = [model("tray", "seeding_tray_01", (-0.2, 0, 0.4), real_scale=6)] + sum((seedling(k, f"{-0.2 + dx:.2f}", round(0.4 + dz, 2), h, "0.85*smooth(0.4,4.5,t)", base_y=0.08)
                                                                                 for k, (dx, dz, h) in enumerate([(-0.27, -0.27, 0.8), (0.27, -0.27, 0.9), (-0.27, 0.27, 0.72), (0.27, 0.27, 0.85)])), []) + [sun((3.0, 2.6, -2))]
shoot_scenes = [
    scene(side_cam, [ground()] + sideways("smooth(0.3,4.6,t)", "smooth(0.3,4.6,t)"), [title("Shoots Up, Roots Down", until=4.6)], look="outdoor_daylight"),
    scene(side_cam, [ground()] + sideways("1", "1"), [callout("How does it know the way?", until=2.3)], look="outdoor_daylight"),
    scene(push([-0.1, 1.6, dist_for(2.2, 1.6)], [0.1, 1.5, dist_for(2.2, 1.6) * 0.94], [-0.1, 0.5, 0.4]), [ground()] + tray_lean, [callout("Shoots grow towards light", until=6.7)], look="outdoor_daylight"),
    scene(cut(), [soil, soil_far, grass_top, seed("0.11")] + root_system("g", 0, 0.2, -0.4, "smooth(0.2,5.0,t)", 1.0)
          + [{"id": "gravity", "type": "arrow", "from": [0.5, -0.3, 0.3], "to": [0.5, -0.95, 0.3], "color": "#ffd166", "thickness": 0.05}],
          [callout("Gravity pulls the root down", until=5.9), tag("gravity", "gravity", 0.8, 5.8, "right")], look="outdoor_daylight"),
    scene(cut(4.8), [soil, soil_far, grass_top, seed("0.12")] + grow_root("1") + grow_shoot("1") + [sun()],
          [tag("leaf0b", "light above", 0.5, 4.8, "right"), tag("root0", "water below", 1.2, 4.8, "right")], look="outdoor_daylight"),
    scene(push([0, 1.4, 6.0], [0, 1.3, 5.4], [0, 0.9, 0]), [ground(), {"id": "plantgrp", "type": "group", "position": [-0.4, 0, 0], "rotation": [0, 0, "-9*smooth(0.3,4,t)"],
                                                         "children": [model("plant", "potted_plant_01", (0, 0, 0), real_scale=1.4)]}, sun((3.2, 3.2, -2))],
          [callout("Shoots seek light, roots go down", until=4.6), sticker("Try the quiz!", 4.8)], look="outdoor_daylight"),
]
save("2a08b424", "Why Shoots Climb And Roots Dive", shoot_scenes, "outdoor_daylight")

# ---------- When A Nutrient Goes Missing (93ccafee) ----------
food = [model("bowl", "wooden_bowl_01", (-0.55, 0, 0.5), real_scale=4), model("apple", "food_apple_01", (-0.55, 0.17, 0.5), real_scale=4),
        model("lemon", "lemon", (0.25, 0, 0.7), 30, real_scale=4), model("jug", "jug_01", (0.55, 0, -0.45), real_scale=4), model("onion", "yellow_onion", (-0.1, 0, -0.15), real_scale=4)]
table = {"id": "table", "type": "box", "size": [20, 0.1, 20], "bevel": 0, "position": [0, -0.05, 0], "material": {"texture": "wood", "tile": 1.6, "color": "#9a8a7a"}}
foodcam = push([0, 2.6, dist_for(2.8, 1.5)], [0, 2.4, dist_for(2.8, 1.5) * 0.94], [0, 0.3, 0.1])
eyecam = push([2.2, 0.6, 2.7], [2.0, 0.55, 2.45], [0.45, 0.25, 0.2])   # aim below the eye so it sits in the upper middle, clear of the captions
eye = [model("eye", "anatomy_eye", (0.55, 0, 0.2), size=1.5)]   # its stray geometry pulls the auto-centre left; this puts the eyeball itself in the middle
nutrient = [
    scene(eyecam, eye, [title("When A Nutrient Goes Missing", until=6.2)], look="lab_photoreal"),
    scene(foodcam, [table] + food, [callout("Each nutrient in the right amount", until=2.9)], look="lab_photoreal"),
    scene(foodcam, [table] + food, [callout("Missing for long: a deficiency disease", until=4.1)], look="lab_photoreal"),
    scene(eyecam, eye, [callout("Too little vitamin A: night blindness", until=2.8), tag("eye/right choroid", "back of the eye", 0.4, 2.8, "left")], look="lab_photoreal"),
    scene(push([0, 1.2, dist_for(2.5, 2.5)], [0, 1.15, dist_for(2.5, 2.5) * 0.94], [0, 1.1, 0]), [model("skeleton", "anatomy_skeleton", (-0.5, 0, 0), height=2.2), molecule("hb", "haemoglobin_4hhb", (0.62, 1.4, 0), 0.8, 20)],
          [tag("skeleton", "bones: calcium, vitamin D", 0.4, 5.9, "left"), tag("hb", "blood: iron", 1.4, 5.9, "right")], look="lab_photoreal"),
    scene(foodcam, [table] + food, [callout("Carrots, milk, eggs, greens and pulses", until=6.7)], look="lab_photoreal"),
    scene(foodcam, [table] + food, [callout("Variety keeps nutrients balanced", until=2.7)], look="lab_photoreal"),
    scene(foodcam, [table] + food, [sticker("Try the quiz!", 2.0)], look="lab_photoreal"),
]
save("93ccafee", "When A Nutrient Goes Missing", nutrient, "lab_photoreal")

# ---------- What Your Food Gives You (68dd6e88) ----------
molcam = lambda d=dist_for(2.0, 2.0): push([0, 1.35, d], [0, 1.3, d * 0.94], [0, 1.2, 0])
gives = [
    scene(foodcam, [table] + food, [title("What Your Food Gives You", until=6.0)], look="lab_photoreal"),
    scene(molcam(), [molecule("glucose", "glucose", (0, 1.2, 0), 1.8)], [callout("Carbohydrates and fats give energy", until=4.1), tag("glucose", "glucose: a carbohydrate", 0.8, 4.1, "right")], look="lab_photoreal"),
    scene(molcam(dist_for(2.1, 2.1)), [molecule("insulin", "insulin_4ins", (0, 1.2, 0), 1.9)], [callout("Proteins help you grow and repair", until=4.1)], look="lab_photoreal"),
    scene(push([0, 1.1, 4.4], [0, 1.05, 4.0], [0, 0.9, 0]), [model("gut", "anatomy_digestive_system", (0, 0, 0), height=1.8)],
          [callout("Vitamins and minerals protect; fibre helps the gut", until=7.6)], look="lab_photoreal"),
    scene(molcam(dist_for(1.5, 1.5)), [molecule("water", "water", (0, 1.2, 0), 1.3)], [callout("Water carries nutrients and removes waste", until=5.4)], look="lab_photoreal"),
    scene(molcam(dist_for(2.4, 2.4)), [molecule("glucose", "glucose", (-0.45, 1.6, 0), 1.0), molecule("water", "water", (0.65, 0.9, 0), 0.8), molecule("insulin", "insulin_4ins", (-0.3, 0.6, 0), 0.9, 15)],
          [callout("Seven parts in all", until=3.6)], look="lab_photoreal"),
    scene(foodcam, [table] + food, [sticker("Try the quiz!", 3.0)], look="lab_photoreal"),
]
save("68dd6e88", "What Your Food Gives You", gives, "lab_photoreal")
print("chapters 3 and 10 designs written")
