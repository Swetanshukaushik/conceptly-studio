"""Build real human-anatomy models for the renderer from BodyParts3D (CC BY 4.0).

  venv/bin/python scripts/build_anatomy.py               build every organ in config/assets/anatomy.json
  venv/bin/python scripts/build_anatomy.py heart lungs   only these

Downloads the BodyParts3D mesh archive once (checksum-verified, kept in studio3d/library/_archives), then for each organ:
every part file is named after its most specific anatomical concept (e.g. "right coronary artery", "aortic valve"),
coloured by config rules, converted from millimetres / Z-up to metres / Y-up, merged per part name into one GLB, and
simplified with gltf-transform (meshoptimizer, MIT) so it renders in real time. Writes studio3d/library/models/anatomy/<organ>.glb
and its part list. Needs: trimesh (pip), Node (npx fetches @gltf-transform/cli on first use).
"""
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
import zipfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(ROOT, "config", "assets", "anatomy.json")
LIB = os.path.join(ROOT, "studio3d", "library")
OUT = os.path.join(LIB, "models", "anatomy")


def _get(url, path, md5=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and (not md5 or hashlib.md5(open(path, "rb").read()).hexdigest() == md5):
        return path
    for attempt in range(3):
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "studio-asset-fetch/1.0"}), timeout=600).read()
        if not md5 or hashlib.md5(data).hexdigest() == md5:
            open(path, "wb").write(data); return path
        print(f"  download of {url} incomplete (attempt {attempt + 1}), retrying")
    raise SystemExit(f"could not download {url} intact")


def specific_names(parts_txt):
    """FJ file id -> its most specific concept name (the concept with the fewest part files that contains it)."""
    by_file, size = collections.defaultdict(set), collections.Counter()
    for line in open(parts_txt, encoding="utf-8").read().splitlines()[1:]:
        cid, name, fj = line.split("\t")
        by_file[fj].add(name); size[name] += 1
    return {fj: min(names, key=lambda n: (size[n], n)) for fj, names in by_file.items()}, by_file


def colour_for(name, rules):
    for pat, col in rules:
        if re.search(pat, name, re.I):
            return col
    return "#b5524b"


def build(organ, spec, cfg, zf, files_of, names):
    import trimesh
    fjs = sorted({fj for c in spec["concepts"] for fj in files_of[c]})
    groups = collections.defaultdict(list)
    for fj in fjs:
        member = f"partof_BP3D_4.0_obj_99/{fj}.obj"
        mesh = trimesh.load(trimesh.util.wrap_as_stream(zf.read(member)), file_type="obj", process=False, force="mesh")
        v = np.asarray(mesh.vertices) * 0.001                      # millimetres -> metres
        mesh.vertices = np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])   # Z-up -> Y-up
        if spec.get("exclude") and re.search(spec["exclude"], names[fj], re.I):
            continue   # not this organ's tissue (e.g. eyes listed under the skeleton)
        groups[names[fj]].append(mesh)
    # drop stray parts: a piece whose centre lies far outside the organ's main body (e.g. a distant vessel stub) is not part of the picture
    centres = {n: np.mean([m.centroid for m in ms], axis=0) for n, ms in groups.items()}
    med = np.median(np.array(list(centres.values())), axis=0)
    dist = {n: float(np.linalg.norm(c - med)) for n, c in centres.items()}
    cut = float(np.median(list(dist.values()))) * spec.get("outlier_factor", 4.0)
    for n in [n for n, d in dist.items() if d > cut]:
        print(f"  {organ}: dropping stray part '{n}' ({dist[n] * 1000:.0f} mm from the organ centre)"); groups.pop(n)
    scene = trimesh.Scene()
    parts = []
    for name, meshes in sorted(groups.items()):
        m = trimesh.util.concatenate(meshes)
        col = colour_for(name, spec.get("colors", []) + cfg["colors"])   # organ rules first (e.g. pulmonary arteries are blue)
        lin = lambda c: (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)   # glTF colour factors are linear light, config colours are sRGB
        alpha = next((float(a) for pat, a in spec.get("opacity", []) if re.search(pat, name, re.I)), 1.0)
        rgba = [lin(int(col[i:i + 2], 16) / 255) for i in (1, 3, 5)] + [alpha]
        m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=name, baseColorFactor=rgba, metallicFactor=0.0, roughnessFactor=0.5, alphaMode="BLEND" if alpha < 1 else "OPAQUE", doubleSided=alpha < 1))   # one physically based material per part
        scene.add_geometry(m, node_name=name, geom_name=name)
        parts.append({"name": name, "color": col, "opacity": alpha, "files": len(meshes), "triangles": int(len(m.faces))})
    raw = os.path.join(OUT, f"{organ}.raw.glb"); final = os.path.join(OUT, f"{organ}.glb")
    os.makedirs(OUT, exist_ok=True)
    scene.export(raw, include_normals=True)
    ratio = str(spec.get("simplify", 0.35))
    run = lambda *a: subprocess.run(["npx", "--yes", "@gltf-transform/cli@4", *a], check=True, capture_output=True, text=True)
    run("weld", raw, final)
    run("simplify", final, final, "--ratio", ratio, "--error", "0.0005")
    os.remove(raw)
    tri_before = sum(p["triangles"] for p in parts)
    json.dump({"organ": organ, "about": spec["about"], "parts": parts, "attribution": cfg["source"]["attribution"]},
              open(os.path.join(OUT, f"{organ}.parts.json"), "w"), indent=1)
    print(f"{organ}: {len(fjs)} part files -> {len(parts)} named parts, {tri_before} triangles before simplify, {os.path.getsize(final) / 1e6:.1f} MB")


def main(argv):
    cfg = json.load(open(CFG, encoding="utf-8"))
    src = cfg["source"]
    zpath = _get(src["url"], os.path.join(LIB, "_archives", src["md5"] + ".zip"), src["md5"])
    ptxt = _get(src["parts_url"], os.path.join(LIB, "_archives", "bp3d_partof_element_parts.txt"))
    names, _ = specific_names(ptxt)
    files_of = collections.defaultdict(list)
    for line in open(ptxt, encoding="utf-8").read().splitlines()[1:]:
        cid, _, fj = line.split("\t"); files_of[cid].append(fj)
    with zipfile.ZipFile(zpath) as zf:
        for organ, spec in cfg["organs"].items():
            if argv and organ not in argv:
                continue
            build(organ, spec, cfg, zf, files_of, names)


if __name__ == "__main__":
    main(sys.argv[1:])
