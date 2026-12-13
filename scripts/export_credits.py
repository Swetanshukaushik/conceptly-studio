"""Export the credits shown on the Conceptly app's Credits page, straight from the asset manifest, so they never drift.

  venv/bin/python scripts/export_credits.py          writes ../Conceptly/apps/frontend/src/data/credits.json

Required credits (CC BY assets) come first; then courtesy credits for the CC0 / public-domain sources and the open-source
software the reels are made with. Re-run whenever config/assets/library.json changes.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("CREDITS_OUT", os.path.join(os.path.dirname(ROOT), "Conceptly", "apps", "frontend", "src", "data", "credits.json"))

SOURCES = {   # how each manifest source is described to viewers
    "BodyParts3D": {"name": "BodyParts3D", "by": "The Database Center for Life Science (DBCLS)", "url": "https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html", "used_for": "3D human anatomy: heart, lungs, brain, skeleton, digestive system, eye and more",
                    "licence_url": "https://creativecommons.org/licenses/by/4.0/", "changes": "Meshes were simplified, recoloured by tissue type and combined into organ and system models."},
    "Poly Haven": {"name": "Poly Haven", "by": "Poly Haven artists", "url": "https://polyhaven.com", "used_for": "3D models of lab equipment, plants and everyday objects, photographed environments and surface textures"},
    "Quaternius": {"name": "Animated animals", "by": "Quaternius", "url": "https://quaternius.com", "used_for": "animated animal models"},
    "wwPDB / RCSB PDB": {"name": "Protein Data Bank", "by": "wwPDB / RCSB PDB", "url": "https://www.rcsb.org", "used_for": "real 3D structures of DNA, proteins and molecules"},
    "NASA": {"name": "NASA", "by": "NASA, NASA Goddard Space Flight Center and Scientific Visualization Studio", "url": "https://github.com/nasa/NASA-3D-Resources", "used_for": "maps of Earth, the Moon, planets and the star map"},
}
SOFTWARE = [
    {"name": "three.js", "licence": "MIT", "url": "https://threejs.org", "used_for": "3D rendering"},
    {"name": "Kokoro", "licence": "Apache 2.0", "url": "https://huggingface.co/hexgrad/Kokoro-82M", "used_for": "narration voice"},
    {"name": "KaTeX", "licence": "MIT", "url": "https://katex.org", "used_for": "formulas"},
    {"name": "FFmpeg", "licence": "LGPL 2.1+", "url": "https://ffmpeg.org", "used_for": "video encoding"},
    {"name": "Inter typeface", "licence": "SIL Open Font License 1.1", "url": "https://rsms.me/inter/", "used_for": "on-screen text"},
]


def source_key(licence: str) -> str:
    for k in SOURCES:
        if k.split(" ")[0] in licence or k in licence:
            return k
    return "NASA" if "NASA" in licence else licence


def build():
    lib = json.load(open(os.path.join(ROOT, "config", "assets", "library.json"), encoding="utf-8"))
    groups = {}
    for kind, items in lib.items():
        if kind.startswith("_"):
            continue
        for e in items:
            lic = e.get("licence", "")
            key = source_key(lic)
            g = groups.setdefault(key, {**SOURCES.get(key, {"name": key, "by": key, "url": e.get("source", ""), "used_for": kind}), "licence": lic.split(" (")[0], "items": 0,
                                        "attribution": e.get("attribution")})
            g["items"] += 1
            if e.get("attribution"):
                g["attribution"] = e["attribution"]
    required = [g for g in groups.values() if not g["licence"].startswith(("CC0", "Public domain"))]
    courtesy = [g for g in groups.values() if g["licence"].startswith(("CC0", "Public domain"))]
    order = lambda g: -g["items"]
    return {"title": "Credits", "intro": "Conceptly reels are made with these freely licensed resources. Thank you to everyone who shares their work.",
            "required": sorted(required, key=order), "sources": sorted(courtesy, key=order), "software": SOFTWARE}


def main():
    data = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(data, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"wrote {OUT}: {len(data['required'])} required credits, {len(data['sources'])} courtesy credits, {len(data['software'])} software")
    return 0


if __name__ == "__main__":
    sys.exit(main())
