"""Build Professor Albie (studio3d/library/avatars/professor_albie.glb) from source.

Downloads Blender Studio's Human Base Meshes bundle (CC0, checked by md5, kept in
studio3d/library/_archives), then runs scripts/make_professor.py in Blender.
Blender 4.2+ is needed: set BLENDER, or keep it in tools/blender/Blender.app.
Used by scripts/fetch_assets.py through the avatar's "build" entry.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from fetch_assets import LIBRARY, fetch, md5  # noqa: E402

BUNDLE = {"url": "https://mirror.freedif.org/blender/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip",
          "md5": "19e7538cdc176a2a02795f282a3cecf0",
          "member": "human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"}
OUT = os.path.join(LIBRARY, "avatars", "professor_albie.glb")


def blender():
    exe = os.environ.get("BLENDER") or os.path.join(ROOT, "tools", "blender", "Blender.app", "Contents", "MacOS", "Blender")
    if not os.path.exists(exe) and not shutil.which(exe):
        raise RuntimeError("Blender 4.2+ not found: set BLENDER to its executable")
    return exe


def main():
    zpath = os.path.join(LIBRARY, "_archives", BUNDLE["md5"] + ".zip")
    os.makedirs(os.path.dirname(zpath), exist_ok=True)
    if not (os.path.exists(zpath) and md5(zpath) == BUNDLE["md5"]):
        fetch({"id": "human base meshes", "file": os.path.relpath(zpath, LIBRARY), "url": BUNDLE["url"], "md5": BUNDLE["md5"]})
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(zpath) as z:
            z.extract(BUNDLE["member"], tmp)
        env = dict(os.environ)
        prof = os.path.join(ROOT, "tools", "blender", "user")
        if os.path.isdir(prof):
            env.setdefault("BLENDER_USER_RESOURCES", prof)
        subprocess.run([blender(), "-b", "--python", os.path.join(ROOT, "scripts", "make_professor.py"), "--",
                        os.path.join(tmp, BUNDLE["member"]), tmp], check=True, env=env)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        shutil.copy(os.path.join(tmp, "professor_albie.glb"), OUT)
    print("built", OUT)


if __name__ == "__main__":
    main()
