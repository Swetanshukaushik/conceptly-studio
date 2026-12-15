"""Builds presenter characters with MakeHuman (MPFB2 in Blender) and exports each as a GLB for the studio renderer.

Run: BLENDER_USER_RESOURCES=tools/blender/user tools/blender/Blender.app/Contents/MacOS/Blender -b --factory-startup \
       --python scripts/make_characters.py -- <out_dir> [character ...]

Every asset comes from CC0 MakeHuman packs. Each character gets the game-engine rig (pelvis, spine_01..03, neck_01, head,
upperarm_l/r, lowerarm_l/r, hand_l/r), the 15 Oculus visemes (viseme_aa, viseme_O, ...) and the 52 ARKit face units
(eyeBlinkLeft, mouthSmileLeft, ...) as shape keys, so the renderer can lip-sync, blink and smile.
"""
import json
import os
import sys

import bpy

CHARACTERS = {
    "teacher_f": {"about": "Indian woman teacher, about 32", "gender": 0.0, "age": 0.56, "weight": 0.5, "muscle": 0.45, "height": 0.45,
                  "race": {"asian": 0.35, "african": 0.15, "caucasian": 0.5}, "skin": "cutoff3d_indian_female_enhanced",
                  "hair": "rehmanpolanski_hair_bun_brown", "eyebrows": "eyebrow010", "eyelashes": "eyelashes02",
                  "clothes": ["toigo_female_suit"]},
    "teacher_m": {"about": "Indian man teacher, about 38", "gender": 1.0, "age": 0.62, "weight": 0.55, "muscle": 0.5, "height": 0.55,
                  "race": {"asian": 0.35, "african": 0.15, "caucasian": 0.5}, "skin": "middleage_asian_male",
                  "hair": "short02", "eyebrows": "eyebrow001", "eyelashes": "eyelashes01",
                  "clothes": ["namuhekam_male_polo_shirt", "toigo_wool_pants"]},
    "student_girl": {"about": "Indian schoolgirl, about 15", "gender": 0.0, "age": 0.28, "weight": 0.45, "muscle": 0.4, "height": 0.45,
                     "race": {"asian": 0.35, "african": 0.15, "caucasian": 0.5}, "skin": "cutoff3d_indian_female_skin",
                     "hair": "braid01", "eyebrows": "eyebrow010", "eyelashes": "eyelashes02",
                     "clothes": ["toigo_basic_tucked_t-shirt", "cortu_cargo_pants"]},
    "student_boy": {"about": "Indian schoolboy, about 15", "gender": 1.0, "age": 0.28, "weight": 0.45, "muscle": 0.45, "height": 0.5,
                    "race": {"asian": 0.35, "african": 0.15, "caucasian": 0.5}, "skin": "young_asian_male",
                    "hair": "cortu_short_messy_hair", "eyebrows": "eyebrow001", "eyelashes": "eyelashes01",
                    "clothes": ["elvs_crude_t-shirt_male", "toigo_wool_pants"]},
    "professor": {"about": "older professor with white hair, about 70 (Einstein-style)", "gender": 1.0, "age": 0.86, "weight": 0.5, "muscle": 0.35, "height": 0.45,
                  "race": {"asian": 0.0, "african": 0.0, "caucasian": 1.0}, "skin": "old_caucasian_male",
                  "hair": "cortu_strawberry_cloud_hair", "hair_color": [0.88, 0.87, 0.84], "eyebrows": "eyebrow004", "eyelashes": "eyelashes01",
                  "clothes": ["toigo_fisherman_sweater", "toigo_wool_pants"]},
    "shopkeeper": {"about": "Indian shopkeeper, about 50", "gender": 1.0, "age": 0.74, "weight": 0.65, "muscle": 0.45, "height": 0.5,
                   "race": {"asian": 0.35, "african": 0.2, "caucasian": 0.45}, "skin": "middleage_asian_male",
                   "hair": "short01", "eyebrows": "eyebrow002", "eyelashes": "eyelashes01",
                   "clothes": ["male_casualsuit06"]},
}


def mpfb():
    import importlib
    for name in ("bl_ext.user_default.mpfb",):
        try:
            return importlib.import_module(name)
        except ImportError:
            continue
    raise RuntimeError("MPFB is not installed in this Blender profile")


def build(cid, c, out_dir):
    m = mpfb()
    from importlib import import_module
    HumanService = import_module(m.__name__ + ".services.humanservice").HumanService
    FaceService = import_module(m.__name__ + ".services.faceservice").FaceService
    ObjectService = import_module(m.__name__ + ".services.objectservice").ObjectService

    bpy.ops.wm.read_factory_settings(use_empty=True)
    info = HumanService._create_default_human_info_dict()
    ph = info["phenotype"]
    for k in ("gender", "age", "weight", "muscle", "height"):
        ph[k] = c[k]
    ph["race"] = c["race"]
    info.update({"name": cid, "rig": "game_engine", "skin_mhmat": f"{c['skin']}/{c['skin']}.mhmat", "skin_material_type": "MAKESKIN",
                 "eyes": "high-poly/high-poly.mhclo", "eyes_material_type": "MAKESKIN",
                 "eyebrows": f"{c['eyebrows']}/{c['eyebrows']}.mhclo", "eyelashes": f"{c['eyelashes']}/{c['eyelashes']}.mhclo",
                 "hair": f"{c['hair']}/{c['hair']}.mhclo", "teeth": "teeth_base/teeth_base.mhclo", "tongue": "tongue01/tongue01.mhclo",
                 "clothes": [f"{x}/{x}.mhclo" for x in c["clothes"]], "clothes_material_type": "MAKESKIN"})
    settings = HumanService.get_default_deserialization_settings()
    settings.update({"subdiv_levels": 0, "override_skin_model": "MAKESKIN", "scale": 0.1})
    basemesh = HumanService.deserialize_from_dict(info, settings)
    FaceService.load_targets(basemesh, load_microsoft_visemes=False, load_meta_visemes=True, load_arkit_faceunits=True)

    if c.get("hair_color"):   # recolour the hair (e.g. white for the professor)
        for o in bpy.data.objects:
            if o.type == "MESH" and "hair" in o.name.lower():
                for mat in o.data.materials:
                    if mat and mat.use_nodes:
                        for n in mat.node_tree.nodes:
                            if n.type == "BSDF_PRINCIPLED":
                                n.inputs["Base Color"].default_value = (*c["hair_color"], 1.0)
                                for l in list(n.inputs["Base Color"].links):
                                    mat.node_tree.links.remove(l)

    # Clothes hide the body under them with mask modifiers, which a GLB cannot carry: delete those vertices instead
    # (deleting keeps the shape keys; applying a modifier would drop them)
    import bmesh
    for mod in [m for m in basemesh.modifiers if m.type == "MASK" and m.vertex_group]:
        vg = basemesh.vertex_groups.get(mod.vertex_group)
        if vg is None:
            basemesh.modifiers.remove(mod); continue
        hide = set()
        for v in basemesh.data.vertices:
            inside = any(g.group == vg.index and g.weight > 0.5 for g in v.groups)
            if inside == bool(mod.invert_vertex_group):   # a mask keeps its group (or, inverted, everything else)
                hide.add(v.index)
        basemesh.modifiers.remove(mod)
        if hide and len(hide) < len(basemesh.data.vertices):
            bm = bmesh.new(); bm.from_mesh(basemesh.data); bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[i] for i in hide], context="VERTS"); bm.to_mesh(basemesh.data); bm.free()
    # helpers (MakeHuman's fitting geometry) must not be exported
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name.lower().endswith(("helper", "helpers")):
            bpy.data.objects.remove(o, do_unlink=True)
    path = os.path.join(out_dir, f"{cid}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=False, export_morph=True, export_skins=True,
                              export_morph_normal=False, export_image_format="AUTO", export_animations=False,
                              export_yup=True)
    names = [k.name for k in (basemesh.data.shape_keys.key_blocks if basemesh.data.shape_keys else [])]
    print("CHARACTER", cid, path, os.path.getsize(path), "shapekeys", len(names), json.dumps(names[:6]))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = os.path.abspath(argv[0] if argv else "characters"); os.makedirs(out_dir, exist_ok=True)
    pick = argv[1:] or list(CHARACTERS)
    for cid in pick:
        try:
            build(cid, CHARACTERS[cid], out_dir)
        except Exception as e:
            import traceback; traceback.print_exc()
            print("FAILED", cid, type(e).__name__, e)


main()
