"""Build our cast in Blender: "Professor Albie", the presenter, and the classroom's students (student_boy, student_girl).

Starts from Blender Studio's CC0 Human Base Meshes (stylised male body and
eyes) and shapes an original, friendly, Einstein-inspired professor: a larger
head, round nose, soft belly, a cloud of white hair, a big moustache, bushy
brows, a white shirt under a knitted cardigan, trousers and shoes.

Run (Blender 4.2+):
  BLENDER_USER_RESOURCES=tools/blender/user tools/blender/Blender.app/Contents/MacOS/Blender \
    -b --python scripts/make_professor.py -- <bundle.blend> <out_dir> [professor|student_boy|student_girl] [--turnaround]
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector, kdtree
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BUNDLE, OUT = argv[0], argv[1]
TURN = "--turnaround" in argv
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)

# One build script, a small cast: the presenter and the classroom's students. Same skeleton, face shapes and rules for all.
COMMON = {"sclera": "FAFAF7", "iris": "4A2E16", "pupil": "080808", "mouth": "3A1414", "teeth": "F2EEE4", "socks": "F4F4F0", "tie": "E0483D"}
UNIFORM = {"skin": "C68E6A", "fluff": "1F1A17", "brow": "2B221D", "tash": "2B221D", "shirt": "F4F4F0", "cardigan": "26375E", "trousers": "26375E", "shoes": "151515"}
PRESETS = {
    "professor": {"body": "GEO-body_male_stylized", "out": "professor_albie", "height": 1.72, "head": 1.42, "leg_k": 0.86, "elder": True, "belly": 0.045,
                  "stoop": 1.0, "hair": "einstein", "brows": "bushy", "moustache": True, "outfit": "cardigan",
                  "hex": {"skin": "E8B096", "fluff": "E6E5E1", "brow": "B4AFA8", "tash": "C4C0B8", "shirt": "F4F4F0", "cardigan": "8A857D", "trousers": "57504A", "shoes": "3A2416", "iris": "6B4423"}},
    "student_boy": {"body": "GEO-body_male_stylized", "out": "student_boy", "height": 1.34, "head": 1.6, "leg_k": 0.9, "elder": False, "belly": 0.0,
                    "stoop": 0.0, "hair": "short", "brows": "thin", "moustache": False, "outfit": "shorts", "hex": dict(UNIFORM)},
    "student_girl": {"body": "GEO-body_female_stylized", "out": "student_girl", "height": 1.3, "head": 1.6, "leg_k": 0.9, "elder": False, "belly": 0.0,
                     "stoop": 0.0, "hair": "ponytail", "brows": "thin", "moustache": False, "outfit": "skirt", "hex": {**UNIFORM, "skin": "C98F6C"}},
}
CHAR = next((a for a in argv[2:] if not a.startswith("--")), "professor")
P = PRESETS[CHAR]
BODY = P["body"]
HEX = {**COMMON, **P["hex"]}  # sRGB


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


COL = {k: lin(v) for k, v in HEX.items()}


def mat(name, rough=0.6, sheen=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*COL[name], 1)
    p.inputs["Roughness"].default_value = rough
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
    return m


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- load body
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(BUNDLE) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith(BODY)]
for o in dst.objects:
    bpy.context.scene.collection.objects.link(o)
body = bpy.data.objects[BODY]
eyes = [bpy.data.objects[BODY + ".eye.L"], bpy.data.objects[BODY + ".eye.R"]]
bpy.context.view_layer.update()
for e in eyes:  # unparent, keep world transform
    mw = e.matrix_world.copy()
    e.parent = None
    e.matrix_world = mw
body.data = body.data.copy()
shift = Vector((-body.location.x, 0, 0))
for o in [body] + eyes:
    o.location += shift
    bpy.context.view_layer.update()
    o.data = o.data.copy()
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix()
_ztop = max(v.co.z for v in body.data.vertices)
if abs(_ztop - 1.7942) > 0.01:   # another body (the female one shares the topology): scale it to the male's height, so every landmark below fits
    for o in [body] + eyes:
        o.data.transform(Matrix.Scale(1.7942 / _ztop, 4))

V = body.data.vertices
rest = [v.co.copy() for v in V]  # masks are defined on the untouched mesh
eye_c = [sum((v.co for v in e.data.vertices), Vector()) / len(e.data.vertices) for e in eyes]
eye_r = eyes[0].dimensions.x / 2
EYE_Z = eye_c[0].z
eye_rest, eye_r0, EYE_Z0 = [c.copy() for c in eye_c], eye_r, eye_c[0].z
nose = min((v.co for v in V if abs(v.co.x) < 0.01 and EYE_Z - 0.07 < v.co.z < EYE_Z), key=lambda c: c.y).copy()
NOSE0 = nose.copy()
print("eye", eye_c, "r", round(eye_r, 3), "nose", nose)

# ---------------------------------------------------------------- shaping
HEAD_PIV = Vector((0, -0.01, 1.47))
HEAD_S = P["head"]
HIP, LEG_K = 0.95, P["leg_k"]  # shorter legs


def head_xform(c, w):
    return HEAD_PIV + (c - HEAD_PIV) * (1 + (HEAD_S - 1) * w)


def gauss(p, centre, r):
    return math.exp(-((p - centre).length / r) ** 2)


def rotx(p, piv, a):
    q = p - piv
    return piv + Vector((q.x, q.y * math.cos(a) - q.z * math.sin(a), q.y * math.sin(a) + q.z * math.cos(a)))


def elder(c):
    """The old professor's face, on the rest mesh: big soft nose, heavy lids, bags, jowls, forehead lines."""
    p = c.copy()
    if c.y > -0.02 or c.z < 1.44:
        return p
    d = (p - NOSE0).length  # large, broad, bulbous nose
    if d < 0.05:
        g = (1 - d / 0.05) ** 2
        p += (p - (NOSE0 + Vector((0, 0.022, 0.004)))) * 0.75 * g
        p.x *= 1 + 0.3 * g
    for ec in eye_rest:
        d = (c - ec).length
        w = 1 - smooth(eye_r0 * 1.12, eye_r0 * 1.5, d)
        if w > 0 and c.y < ec.y + 0.01 and c.z >= ec.z - 0.004:
            p = rotx(p, ec, 0.24 * w)  # heavy, kind upper lids
            p.z -= 0.004 * w * smooth(0.0, 0.03, abs(c.x - ec.x) * (1 if (c.x - ec.x) * ec.x > 0 else 0))  # drooping outer corners
        bag = gauss(c, ec + Vector((0.003 * (1 if ec.x > 0 else -1), -eye_r0 * 0.55, -eye_r0 * 0.95)), 0.013)
        p.y -= 0.0035 * bag  # bags under the eyes
    for sd in (1, -1):  # soft jowls beside the mouth
        j = gauss(c, Vector((sd * 0.055, -0.12, 1.515)), 0.03)
        p += Vector((sd * 0.006, -0.003, -0.005)) * j
    fz = c.z - (EYE_Z0 + 0.04)  # three forehead lines
    if 0 < fz < 0.05 and c.y < -0.06:
        ripple = max(0.0, math.cos(2 * math.pi * fz / 0.016)) ** 3
        p.y += 0.0018 * ripple * (1 - smooth(0.035, 0.065, abs(c.x))) * smooth(0, 0.006, fz) * (1 - smooth(0.04, 0.05, fz))
    return p


def shape(c):
    p = elder(c) if P["elder"] else c.copy()
    # soft belly
    if p.y < 0.02 and P["belly"]:
        g = math.exp(-(((p.z - 1.0) / 0.13) ** 2 + (p.x / 0.17) ** 2))
        p.y -= P["belly"] * g
    # slightly rounder shoulders, a gentle stoop: rounded upper back, head forward
    g = math.exp(-(((p.z - 1.43) / 0.05) ** 2)) * smooth(0.08, 0.16, abs(p.x))
    p.z -= 0.015 * g
    if p.y > 0:
        p.y += 0.016 * P["stoop"] * math.exp(-(((p.z - 1.33) / 0.07) ** 2 + (p.x / 0.14) ** 2))
    p.y -= 0.022 * P["stoop"] * smooth(1.36, 1.5, c.z)
    p = head_xform(p, smooth(1.45, 1.53, c.z))
    p.z = p.z * LEG_K if p.z < HIP else p.z - HIP * (1 - LEG_K)
    return p


for v, c in zip(V, rest):
    v.co = shape(c)
for e, c in zip(eyes, eye_c):
    m = Matrix.Translation(shape(c) - c)
    e.data.transform(Matrix.Translation(c) @ Matrix.Scale(HEAD_S, 4) @ Matrix.Translation(-c))
    e.data.transform(m)
eye_c = [shape(c) for c in eye_c]
eye_r *= HEAD_S
nose = shape(nose)
top = max(v.co.z for v in V)
for o in [body] + eyes:
    o.data.materials.clear()
body.data.materials.append(mat("skin", 0.55))
body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))

# eyes: white ball, brown iris cap, black pupil cap
for e, c in zip(eyes, eye_c):
    e.data.materials.append(mat("sclera", 0.15))
    e.data.polygons.foreach_set("use_smooth", [True] * len(e.data.polygons))
    fwd = Vector((0, -1, 0))
    for nm, rr, poke in (("iris", 0.36, 0.03), ("pupil", 0.19, 0.045)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=eye_r * rr, location=c + fwd * eye_r * (1 + poke - rr), segments=32, ring_count=16)
        s = bpy.context.object
        s.name = f"{e.name}.{nm}"
        s.data.materials.append(mat(nm, 0.1))
        bpy.ops.object.shade_smooth()


# ---------------------------------------------------------------- hair (metaballs)
def blobs(name, items, res=0.006, thresh=0.6, smooth_it=0, crumbs=True):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = res
    mb.threshold = thresh
    ob = bpy.data.objects.new(name, mb)
    bpy.context.scene.collection.objects.link(ob)
    for co, rad, scale, rot in items:
        el = mb.elements.new()
        el.co, el.radius = co, rad
        el.type = "ELLIPSOID"
        el.size_x, el.size_y, el.size_z = scale
        el.rotation = rot
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    m = bpy.context.object
    m.name = name
    if not crumbs:
        return m
    bm = bmesh.new()  # drop crumbs: keep the big connected pieces only
    bm.from_mesh(m.data)
    seen, parts = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        stack, part = [v], []
        seen.add(v)
        while stack:
            u = stack.pop()
            part.append(u)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        parts.append(part)
    big = max(len(p) for p in parts)
    bmesh.ops.delete(bm, geom=[v for p in parts if len(p) < big * 0.05 for v in p], context="VERTS")
    bm.to_mesh(m.data)
    bm.free()
    if smooth_it:
        sm = m.modifiers.new("soft", "SMOOTH")
        sm.factor, sm.iterations = 0.8, smooth_it
    return m


def along(n, length, width):
    """Ellipsoid pointing along n: (scale, rotation quaternion)."""
    q = Vector((0, 0, 1)).rotation_difference(n)
    return (width, width, length), q


head_vs = [(v.co.copy(), v.normal.copy()) for v, c in zip(V, rest) if c.z > 1.52]
scalp = [(co, n) for co, n in head_vs
         if (co.z > EYE_Z + 0.13 and co.y > nose.y + 0.10) or (co.y > eye_c[0].y + 0.07 and co.z > EYE_Z - 0.03)]
items = []
for co, n in rng.sample(scalp, min(280, len(scalp))):
    side = smooth(0.03, 0.10, abs(co.x))  # wilder at the sides and back
    back = smooth(-0.02, 0.06, co.y)
    d = (n + Vector((0, 0.35, 0.3)) + Vector((rng.uniform(-.3, .3), rng.uniform(-.2, .2), rng.uniform(-.1, .3)))).normalized()
    out = 0.02 + 0.045 * max(side, back) * rng.uniform(0.6, 1.2)
    sc, q = along(d, rng.uniform(1.1, 1.5), rng.uniform(0.85, 1.0))
    items.append((co + n * out, rng.uniform(0.05, 0.062), sc, q))
for co, n in rng.sample(scalp, min(140, len(scalp))):  # wild tufts: out at the sides, up and back on top
    side = max(smooth(0.06, 0.11, abs(co.x)), smooth(0.03, 0.09, co.y))
    up = co.z > EYE_Z + 0.09
    if side < 0.4 and not up:
        continue
    lift = Vector((0, 0.45, 0.5)) if up else Vector((0, 0.3, 0.05))
    d = (n + lift + Vector((rng.uniform(-.35, .35), rng.uniform(-.3, .3), rng.uniform(-.2, .2)))).normalized()
    sc, q = along(d, rng.uniform(2.2, 3.2), 0.5)
    items.append((co + n * (0.035 if up else 0.06) + d * 0.025, rng.uniform(0.03, 0.04), sc, q))
if P["hair"] != "einstein":   # a neat child's cut: a smooth cap close to the scalp, a fringe, optionally a ponytail
    ez, ey = eye_c[0].z, eye_c[0].y
    short = P["hair"] == "short"   # a boy's short cut stays above the ears; the girl's hair covers them
    cap = [(co, n) for co, n in head_vs if co.z > ez + 0.12 * HEAD_S or (co.z > ez + 0.075 * HEAD_S and co.y > ey - 0.02)
           or (co.y > ey + 0.07 and co.z > ez + (0.02 if short else -0.03 * HEAD_S)) or (co.y > 0.0 and co.z > ez - (0.06 if short else 0.1) * HEAD_S)]
    hx = max(abs(co.x) for co, n in head_vs if abs(co.z - ez) < 0.04)   # the ears stick out furthest: hair must not wrap them
    cap = [(co, n) for co, n in cap if not (abs(co.x) > 0.8 * hx and co.z < ez + 0.08 * HEAD_S)]
    items = [(co + n * (0.002 if short else 0.006), 0.038 if short else 0.045, (1, 1, 0.7), Vector((0, 0, 1)).rotation_difference(n)) for co, n in cap]   # every scalp point: one smooth cap, no bald spots
    for co, n in rng.sample([(co, n) for co, n in cap if co.y < ey + 0.03 and co.z > ez + 0.08 * HEAD_S], 10):   # fringe tufts
        sc, q = along((n + Vector((rng.uniform(-.2, .2), -0.4, -0.5))).normalized(), 1.8, 0.6)
        items.append((co + n * 0.015, 0.024, sc, q))
    if P["hair"] == "ponytail":
        back = max((co for co, n in cap if abs(co.x) < 0.02 and co.z > ez), key=lambda c: c.y)
        for k in range(9):   # starts inside the cap so it stays one piece, then falls behind the neck
            items.append((back + Vector((0, 0.012 + 0.03 * k - 0.0022 * k * k, 0.03 - 0.05 * k)), 0.075 - 0.004 * k, (0.9, 0.9, 1.3), Quaternion((1, 0, 0, 0))))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.011, location=back + Vector((0, 0.05, -0.01)), rotation=(math.radians(60), 0, 0))
        bow = bpy.context.object
        bow.name = "hairtie"
        bow.data.materials.append(mat("tie", 0.5))
hair = blobs("hair", items, smooth_it=8 if P["hair"] == "einstein" else 12)

# brows and moustache sit on the face surface
_front = [v.co.copy() for v in V if v.co.y < -0.02 and v.co.z > 1.3]
_kd = kdtree.KDTree(len(_front))
for i, c in enumerate(_front):
    _kd.insert(Vector((c.x, 0, c.z)), i)
_kd.balance()


def surf(x, z, lift):
    """Point on the front of the face at (x, z), lifted off the skin."""
    hits = _kd.find_n(Vector((x, 0, z)), 4)
    y = min(_front[i].y for _, i, _ in hits)
    return Vector((x, y - lift, z))


bro = []
for s, c in zip((1, -1), eye_c):
    if P["brows"] == "thin":   # a child's neat brows: a gentle arch
        for i in range(9):
            t = i / 8
            x = c.x + s * (-0.25 + 1.15 * t) * eye_r * 1.25
            z = c.z + eye_r * (1.0 + 0.22 * math.sin(t * math.pi))
            sc, q = along(Vector((s, -0.2, 0.3 - 0.6 * t)).normalized(), 1.8, 0.7)
            bro.append((surf(x, z, 0.004), 0.014, sc, q))
        continue
    for i in range(11):
        t = i / 10
        x = c.x + s * (-0.3 + 1.3 * t) * eye_r * 1.3
        z = c.z + eye_r * (1.05 + 0.2 * math.sin(t * math.pi)) - 0.03 * t * t
        sc, q = along(Vector((s * 0.9, -0.25, 0.7 - 1.3 * t)).normalized(), 1.9, 0.85)
        bro.append((surf(x, z, 0.005), 0.026, sc, q))
        if i % 3 == 1:  # wiry strays
            sc, q = along(Vector((s * rng.uniform(-.3, .6), -0.5, rng.uniform(.3, .9))).normalized(), 2.6, 0.45)
            bro.append((surf(x, z + 0.006, 0.008), 0.016, sc, q))
brows = blobs("brows", bro, res=0.004, smooth_it=3, crumbs=False)
mo = []
lip_z = shape(Vector((0, -0.16, 1.540))).z  # the moustache sits on the upper lip, leaving the mouth visible
for i in range(21):
    t = i / 20 * 2 - 1  # -1..1 across the lip
    x = t * 0.088
    z = lip_z + 0.027 - 0.045 * t * t
    sc, q = along(Vector((t * 0.8, -0.35, -1)).normalized(), 1.35, 0.9)
    mo.append((surf(x, z, 0.012), 0.03 - 0.009 * abs(t), sc, q))
    if i % 2 == 0:  # bristly lower edge
        sc, q = along(Vector((t * 0.6 + rng.uniform(-.2, .2), -0.3, -1)).normalized(), 2.2, 0.5)
        mo.append((surf(x, z - 0.012, 0.014), 0.016, sc, q))
moust = blobs("moustache", mo, res=0.004, smooth_it=4) if P["moustache"] else None
for m, mname in [(m, n) for m, n in ((hair, "fluff"), (brows, "brow"), (moust, "tash")) if m]:
    m.data.materials.append(mat(mname, 0.85))
    bpy.ops.object.select_all(action="DESELECT")
    m.select_set(True)
    bpy.context.view_layer.objects.active = m
    bpy.ops.object.shade_smooth()


# ---------------------------------------------------------------- clothes
def garment(name, keep, push, thick, rough, sheen=0.0, soften=0, remesh=0.0):
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    drop = [f for f in bm.faces if not all(keep(rest[v.index]) for v in f.verts)]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * (push(rest[v.index]) if callable(push) else push)
    rim = [v for v in bm.verts if v.is_boundary]
    for _ in range(25):  # relax the jagged cut lines along the boundary
        new = {}
        for v in rim:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2:
                new[v] = v.co * 0.4 + (nb[0].co + nb[1].co) * 0.3
        for v, c in new.items():
            v.co = c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat(name, rough, sheen))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if soften:  # loose cloth: no muscle definition
        sm = ob.modifiers.new("soft", "SMOOTH")
        sm.factor, sm.iterations = 0.9, soften
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness, sol.offset = thick, 1
    if remesh:  # solid volume: no toes, no gaps
        sol.use_rim_only = False
        rm = ob.modifiers.new("solid", "REMESH")
        rm.mode, rm.voxel_size = "VOXEL", remesh
        sm = ob.modifiers.new("round", "SMOOTH")
        sm.factor, sm.iterations = 0.9, 10
    return ob


SHOULDER = 1.40


SH_X = 0.17 * max(abs(c.x) for c in rest) / 0.4396   # shoulder line and arm length follow the body (the male body: 0.17 and 0.72)
ARM_L = max((c - Vector((math.copysign(SH_X, c.x), 0, SHOULDER))).length for c in rest if abs(c.x) >= SH_X and c.z >= 0.6)


def arm_t(c):
    """0 at the shoulder, 1 at the fingertip (A-pose), None for the trunk."""
    if abs(c.x) < SH_X or c.z < 0.6:
        return None
    sh = Vector((math.copysign(SH_X, c.x), 0, SHOULDER))
    return (c - sh).length / ARM_L


def in_hand(c):
    t = arm_t(c)
    return t is not None and t > 0.80


body.data.update()
for v, c in zip(V, rest):
    t = arm_t(c)
    if t is not None and t > 0.80:
        v.co += v.normal * 0.0045 * smooth(0.80, 0.86, t)


def is_torso(c):
    return 0.885 < c.z < 1.49 and not in_hand(c)


def vneck(c):
    return c.y < -0.03 and c.z > 1.22 and abs(c.x) < (c.z - 1.22) * 0.45


if P["outfit"] == "cardigan":
    garment("shirt", lambda c: 0.96 < c.z < (1.452 if c.y < -0.03 else 1.475) and arm_t(c) is None, 0.004, 0.004, 0.5)
    garment("cardigan", lambda c: is_torso(c) and not vneck(c) and c.z < 1.46, 0.024, 0.007, 0.9, soften=12)
    garment("trousers", lambda c: 0.07 < c.z < 1.0 and arm_t(c) is None, lambda c: 0.034 + 0.026 * smooth(0.75, 0.2, c.z), 0.005, 0.8, soften=34)
else:   # school uniform: white half-sleeve shirt, navy shorts or skirt, white socks, black shoes
    garment("shirt", lambda c: 0.84 < c.z < (1.452 if c.y < -0.03 else 1.475) and (arm_t(c) is None or arm_t(c) < 0.32), 0.014, 0.005, 0.6, soften=14)
    garment("socks", lambda c: 0.09 < c.z < 0.3, 0.006, 0.003, 0.8, soften=4)
    if P["outfit"] == "shorts":
        garment("trousers", lambda c: 0.52 < c.z < 0.97 and arm_t(c) is None, lambda c: 0.03 + 0.02 * smooth(0.8, 0.55, c.z), 0.005, 0.8, soften=24)
    else:   # a pleated-looking skirt: a flared cone round the hips, ending at the knee
        hip = [v.co for v, c in zip(V, rest) if 0.88 < c.z < 0.97 and arm_t(c) is None]
        cx = sum((h for h in hip), Vector()) / len(hip); rx = max(abs(h.x - cx.x) for h in hip) + 0.02; ry = max(abs(h.y - cx.y) for h in hip) + 0.02
        z1, z0 = max(h.z for h in hip) + 0.06, 0.56 * LEG_K
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=rx * 1.45, radius2=rx, depth=z1 - z0, end_fill_type="NOTHING", location=(cx.x, cx.y, (z0 + z1) / 2))
        sk = bpy.context.object
        sk.name = "trousers"
        sk.scale.y = ry / rx
        sk.data.materials.append(mat("trousers", 0.8))
        sk.modifiers.new("thick", "SOLIDIFY").thickness = 0.008
        bpy.ops.object.shade_smooth()
garment("shoes", lambda c: c.z < 0.11, 0.02, 0.03, 0.35, soften=10, remesh=0.008)

# buttons down the cardigan front
front = {}
for v, c in zip(V, rest):
    if abs(c.x) < 0.012 and 0.95 < c.z < 1.25 and c.y < 0:
        k = round(c.z, 2)
        if k not in front or v.co.y < front[k].y:
            front[k] = v.co.copy()
for zb in ((1.0, 1.08, 1.16) if P["outfit"] == "cardigan" else ()):
    k = min(front, key=lambda z: abs(z - zb))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.011, location=front[k] + Vector((0, -0.026, 0)), segments=16, ring_count=8)
    b = bpy.context.object
    b.scale.y = 0.5
    b.name = "button"
    b.data.materials.append(mat("shoes", 0.3))
    bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- face shapes
# Deformations are defined on the untouched (rest) face, then carried through
# shape(); the same moves are applied to the moustache and brows.
MOUTH = Vector((0, -0.16, 1.540))   # lip seam on the rest mesh
JAW = Vector((0, -0.01, 1.565))     # hinge, near the ears
CORNER_X = 0.032


def g(d, r):
    return math.exp(-(d / r) ** 2)


def rot_x(p, piv, a):
    q = p - piv
    return piv + Vector((q.x, q.y * math.cos(a) - q.z * math.sin(a), q.y * math.sin(a) + q.z * math.cos(a)))


def _lower_jaw():
    """Rest positions of the lower lip and chin: walk the mesh from the chin, never crossing
    the mouth corners or the back of the mouth bag, so the lip slit separates the two lips."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    R = lambda c: 1.44 < c.z < 1.56 and c.y < -0.115 and abs(c.x) < CORNER_X - 0.004
    seed = min((v for v in bm.verts if R(rest[v.index])), key=lambda v: (rest[v.index] - Vector((0, -0.15, 1.50))).length)
    seen, stack = {seed.index}, [seed]
    while stack:
        v = stack.pop()
        for e in v.link_edges:
            w = e.other_vert(v)
            if w.index not in seen and R(rest[w.index]):
                seen.add(w.index)
                stack.append(w)
    bm.free()
    return {(round(rest[i].x, 5), round(rest[i].y, 5), round(rest[i].z, 5)) for i in seen}


LOWER = _lower_jaw()


def jaw_w(c):
    if c.y > 0.02 or c.z > MOUTH.z + 0.01:
        return 0.0
    fade = smooth(1.445, 1.495, c.z)
    if (round(c.x, 5), round(c.y, 5), round(c.z, 5)) in LOWER:
        return fade
    if abs(c.x) >= CORNER_X - 0.004 and c.z < MOUTH.z - 0.002:  # jaw sides, fading towards the cheeks
        return fade * (1 - smooth(0.035, 0.075, abs(c.x)))
    return 0.0


def deform(c, jaw=0.0, wide=0.0, pucker=0.0, smile=(0.0, 0.0), blink=(0.0, 0.0), lip_in=0.0):
    p = c.copy()
    m = g(Vector((c.x * 0.8, (c.y - MOUTH.y) * 0.5, c.z - MOUTH.z)).length, 0.03)  # lips region
    if wide or pucker:
        k = (wide - 0.55 * pucker) * m
        p.x += c.x * k
        p.y -= 0.014 * pucker * m - 0.004 * wide * m
    for side, amt in zip((1, -1), smile):
        if amt:
            w = g((c - Vector((side * CORNER_X, MOUTH.y + 0.012, MOUTH.z))).length, 0.022) * amt
            p += Vector((side * 0.005, 0.006, 0.009)) * w
    if lip_in and c.z < MOUTH.z:  # lower lip tucks under the upper teeth (F, V)
        p += Vector((0, 0.006, 0.006)) * m * lip_in
    if jaw:
        w = jaw_w(c)
        if w:
            p = p.lerp(rot_x(p, JAW, jaw), w)
    for (ec, amt) in zip(eye_rest, blink):
        if not amt:
            continue
        d = (c - ec).length
        w = 1 - smooth(eye_r0 * 1.12, eye_r0 * 1.5, d)
        if w <= 0 or c.y > ec.y + 0.01:
            continue
        a = 0.95 if c.z >= ec.z - 0.004 else -0.35  # upper lid down, lower lid up
        p = rot_x(p, ec, a * w * amt)
    return p


VIS = {  # Oculus viseme set, as mixes of the moves above (jaw in radians)
    "viseme_sil": {}, "viseme_PP": {"pucker": 0.15}, "viseme_FF": {"jaw": 0.05, "lip_in": 1.0},
    "viseme_TH": {"jaw": 0.10}, "viseme_DD": {"jaw": 0.12, "wide": 0.10}, "viseme_kk": {"jaw": 0.15, "wide": 0.10},
    "viseme_CH": {"jaw": 0.10, "pucker": 0.35}, "viseme_SS": {"jaw": 0.05, "wide": 0.25}, "viseme_nn": {"jaw": 0.09},
    "viseme_RR": {"jaw": 0.10, "pucker": 0.40}, "viseme_aa": {"jaw": 0.24}, "viseme_E": {"jaw": 0.17, "wide": 0.30},
    "viseme_I": {"jaw": 0.10, "wide": 0.40}, "viseme_O": {"jaw": 0.20, "pucker": 0.50}, "viseme_U": {"jaw": 0.10, "pucker": 0.75},
    "eyeBlinkLeft": {"blink": (1.0, 0.0)}, "eyeBlinkRight": {"blink": (0.0, 1.0)},
    "mouthSmileLeft": {"smile": (1.0, 0.0)}, "mouthSmileRight": {"smile": (0.0, 1.0)},
}
JAW_SIGN = 1.0   # rotating about +x by a positive angle swings the chin down (front is -y)


def add_keys(ob, rest_pts, to_world, jaw=True):
    """Shape keys for ob: rest_pts are its points in rest-face space, to_world maps them to ob's mesh space."""
    ob.shape_key_add(name="Basis")
    base = [v.co.copy() for v in ob.data.vertices]
    ref = [to_world(c) for c in rest_pts]
    for name, kw in VIS.items():
        kw = dict(kw)
        if "jaw" in kw:
            kw["jaw"] *= JAW_SIGN if jaw else 0.0
        if "blink" in kw and not jaw:  # hair pieces do not follow the eyelids
            kw = {}
        kb = ob.shape_key_add(name=name, from_mix=False)
        for i, c in enumerate(rest_pts):
            kb.data[i].co = base[i] + (to_world(deform(c, **kw)) - ref[i]) if kw else base[i]
    for name, lift, inner in (("browInnerUp", 0.012, True), ("browOuterUpLeft", 0.010, 1), ("browOuterUpRight", 0.010, -1)):
        kb = ob.shape_key_add(name=name, from_mix=False)
        for i, c in enumerate(rest_pts):
            if inner is True:
                w = g(Vector((abs(c.x) - 0.022, 0, c.z - (EYE_Z0 + 0.035))).length, 0.022)
            else:
                w = g(Vector((c.x - inner * 0.065, 0, c.z - (EYE_Z0 + 0.03))).length, 0.025)
            w *= 1.0 if c.y < -0.05 else 0.0
            kb.data[i].co = base[i] + (to_world(c + Vector((0, 0, lift * w))) - ref[i])


add_keys(body, rest, shape)


def inv_shape_pts(ob):
    """Map points of a mesh built in shaped space back to rest-face space (head region: an affine inverse)."""
    up = Vector((0, 0, HIP * (1 - LEG_K)))
    return [HEAD_PIV + (v.co + up - HEAD_PIV) / HEAD_S for v in ob.data.vertices]


for ob in [o for o in (moust, brows) if o]:
    for mod in list(ob.modifiers):
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=mod.name)
    pts = inv_shape_pts(ob)
    add_keys(ob, pts, lambda c: head_xform(c, 1) - Vector((0, 0, HIP * (1 - LEG_K))), jaw=False)

# dark mouth inside: faces of the mouth bag (hidden behind the lips at rest) get a dark material
_bvh = BVHTree.FromPolygons(rest, [tuple(p.vertices) for p in body.data.polygons])


def _hidden(c):
    if not (abs(c.x) < 0.06 and 1.47 < c.z < 1.60 and c.y < -0.008):  # front half only: not the back of the neck
        return False
    hit = _bvh.ray_cast(c + Vector((0, -0.002, 0)), Vector((0, -1, 0)), 0.2)
    return hit[0] is not None


inside = [_hidden(c) for c in rest]
body.data.materials.append(mat("mouth", 0.8))
for poly in body.data.polygons:
    if all(inside[i] for i in poly.vertices):
        poly.material_index = 1

# upper teeth, just behind the upper lip (they stay with the head)
bpy.ops.mesh.primitive_cube_add(size=1, location=shape(MOUTH + Vector((0, 0.013, 0.006))))
teeth = bpy.context.object
teeth.name = "teeth"
teeth.scale = (0.042 * 1.42, 0.012 * HEAD_S, 0.010 * HEAD_S)   # as wide as the professor's mouth: a child's bigger head has the same mouth
bev = teeth.modifiers.new("round", "BEVEL")
bev.width, bev.segments = 0.004, 3
teeth.data.materials.append(mat("teeth", 0.35))

# ---------------------------------------------------------------- final scale
H = P["height"]
s = H / max(top, max(v.co.z for v in hair.data.vertices))
bpy.context.view_layer.update()  # object scales set above must reach matrix_world
for o in bpy.context.scene.objects:
    if o.type == "MESH":
        o.data.transform(Matrix.Scale(s, 4) @ o.matrix_world, shape_keys=True)
        o.matrix_world = Matrix()
# ---------------------------------------------------------------- skeleton
# Bone names follow the MakeHuman "game_engine" rig, which the engine's HumanNarrator drives.
def W(c):
    return shape(c) * s


def ring(pred):
    pts = [c for c in rest if pred(c)]
    return sum(pts, Vector()) / len(pts)


def trunk(z):
    return ring(lambda c: abs(c.z - z) < 0.012 and arm_t(c) is None and abs(c.x) < 0.2)


def arm_ring(side, t0, t1):
    return ring(lambda c: c.x * side > 0 and arm_t(c) is not None and t0 <= arm_t(c) <= t1)


def leg(side, z):
    return ring(lambda c: c.x * side > 0.01 and abs(c.z - z) < 0.012 and abs(c.x) < 0.25)


J = {"pelvis": trunk(0.93), "spine_01": trunk(1.02), "spine_02": trunk(1.14), "spine_03": trunk(1.27),
     "neck_01": trunk(1.45), "head": trunk(1.505)}
J["head_end"] = Vector((J["head"].x, J["head"].y, 1.79))
for sfx, sd in (("l", 1), ("r", -1)):
    J[f"clavicle_{sfx}"] = Vector((0.03 * sd, J["spine_03"].y, 1.38))
    J[f"upperarm_{sfx}"] = arm_ring(sd, 0.02, 0.08)
    J[f"lowerarm_{sfx}"] = arm_ring(sd, 0.40, 0.45)
    J[f"hand_{sfx}"] = arm_ring(sd, 0.77, 0.80)
    J[f"hand_end_{sfx}"] = arm_ring(sd, 0.96, 1.2)
    J[f"thigh_{sfx}"] = leg(sd, 0.86)
    J[f"calf_{sfx}"] = leg(sd, 0.50)
    J[f"foot_{sfx}"] = leg(sd, 0.10)
    toe = [c for c in rest if c.x * sd > 0.02 and c.z < 0.06]
    tip = min(toe, key=lambda c: c.y)
    J[f"ball_{sfx}"] = Vector((tip.x, tip.y + 0.06, 0.03))
    J[f"ball_end_{sfx}"] = Vector((tip.x, tip.y, 0.03))

CHAIN = [("pelvis", None, "spine_01"), ("spine_01", "pelvis", "spine_02"), ("spine_02", "spine_01", "spine_03"),
         ("spine_03", "spine_02", "neck_01"), ("neck_01", "spine_03", "head"), ("head", "neck_01", "head_end")]
for sfx in "lr":
    CHAIN += [(f"clavicle_{sfx}", "spine_03", f"upperarm_{sfx}"), (f"upperarm_{sfx}", f"clavicle_{sfx}", f"lowerarm_{sfx}"),
              (f"lowerarm_{sfx}", f"upperarm_{sfx}", f"hand_{sfx}"), (f"hand_{sfx}", f"lowerarm_{sfx}", f"hand_end_{sfx}"),
              (f"thigh_{sfx}", "pelvis", f"calf_{sfx}"), (f"calf_{sfx}", f"thigh_{sfx}", f"foot_{sfx}"),
              (f"foot_{sfx}", f"calf_{sfx}", f"ball_{sfx}"), (f"ball_{sfx}", f"foot_{sfx}", f"ball_end_{sfx}")]

arm_data = bpy.data.armatures.new("rig")
rig = bpy.data.objects.new("rig", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones
for name, parent, tail in CHAIN:
    b = eb.new(name)
    b.head, b.tail = W(J[name]), W(J[tail])
    if name == "pelvis":
        b.head, b.tail = W(J["pelvis"]), W(J["spine_01"])
    if parent:
        b.parent = eb[parent]
        b.use_connect = (b.head - eb[parent].tail).length < 1e-4
for b in eb:   # roll: keep every bone's local z facing forward
    b.align_roll(Vector((0, -1, 0)))
for sfx, ec in (("l", eye_c[0]), ("r", eye_c[1])):   # eye bones: the eyes can look around
    b = eb.new(f"eye_{sfx}")
    b.head, b.tail = ec * s, (ec + Vector((0, -0.03, 0))) * s
    b.parent = eb["head"]
    b.align_roll(Vector((0, 0, 1)))
bpy.ops.object.mode_set(mode="OBJECT")

# body: automatic (bone heat) weights; everything else copies them or rides on the head
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")

bkd = kdtree.KDTree(len(V))
for v in V:
    bkd.insert(v.co, v.index)
bkd.balance()
groups = {g.index: g.name for g in body.vertex_groups}
bw = [{groups[x.group]: x.weight for x in v.groups} for v in V]

HEADS = ("hair", "brows", "moustache", "teeth", "hairtie") + tuple(o.name for o in bpy.context.scene.objects if ".eye." in o.name or o.name.endswith((".eye.L", ".eye.R")))
for o in list(bpy.context.scene.objects):
    if o.type != "MESH" or o is body:
        continue
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    if o.modifiers and not o.data.shape_keys:
        bpy.ops.object.convert(target="MESH")
    if o.name in HEADS:
        g = o.vertex_groups.new(name="eye_l" if ".eye.L" in o.name else "eye_r" if ".eye.R" in o.name else "head")
        g.add(range(len(o.data.vertices)), 1.0, "REPLACE")
    else:   # clothes: average the weights of the nearest body points
        vg = {}
        for v in o.data.vertices:
            acc = {}
            hits = bkd.find_n(v.co, 4)
            tot = sum(1 / (d + 1e-4) for _, _, d in hits)
            for _, i, d in hits:
                for n, w in bw[i].items():
                    acc[n] = acc.get(n, 0) + w * (1 / (d + 1e-4)) / tot
            for n, w in acc.items():
                if w > 0.01:
                    if n not in vg:
                        vg[n] = o.vertex_groups.new(name=n)
                    vg[n].add([v.index], w, "REPLACE")
    o.parent = rig
    md = o.modifiers.new("rig", "ARMATURE")
    md.object = rig

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, P["out"] + ".blend"))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, P["out"] + ".glb"), export_format="GLB", use_selection=True,
                          export_apply=True, export_skins=True, export_morph=True, export_morph_normal=False,
                          export_animations=False, export_yup=True)



# ---------------------------------------------------------------- turnaround
def turnaround():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = 420, 760
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.78, 0.82, 0.88, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    sc.world = w
    sc.view_settings.view_transform = "Standard"
    for nm, loc, en, sz in (("key", (-1.6, -2.2, 2.6), 160, 2), ("fill", (2.0, -1.5, 1.4), 50, 3), ("rim", (0.5, 2.5, 2.4), 150, 1.5)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.size = en, sz
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)
    cd = bpy.data.cameras.new("cam")
    cd.lens = 70
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    paths = []
    for i, ang in enumerate((0, 35, 90, 180)):
        a = math.radians(ang)
        tgt = Vector((0, 0, 0.88))
        cam.location = tgt + Vector((math.sin(a) * 6.2, -math.cos(a) * 6.2, 0.15))
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = p = os.path.join(OUT, f"turn_{i}.png")
        bpy.ops.render.render(write_still=True)
        paths.append(p)
    # face close-up
    tgt = Vector((0, 0, max(c.z for c in eye_c) * s - 0.02))
    a = math.radians(20)
    cam.location = tgt + Vector((math.sin(a) * 1.6, -math.cos(a) * 1.6, 0.05))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, "turn_face.png")
    bpy.ops.render.render(write_still=True)


if TURN:
    turnaround()
