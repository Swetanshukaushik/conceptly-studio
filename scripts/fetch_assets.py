"""Download the renderer's free asset library (config/assets/library.json) into studio3d/library/ and verify every file.

  venv/bin/python scripts/fetch_assets.py          fetch what is missing or corrupt
  venv/bin/python scripts/fetch_assets.py --check  only report (exit 1 if anything is missing)
  venv/bin/python scripts/fetch_assets.py --add-polyhaven bunsen_burner fern_02 --tags lab,chemistry --about "..."
                                                   add CC0 Poly Haven models to the manifest (glTF, 1k textures), then fetch

Only CC0 / public-domain assets belong in the manifest; each entry records its source and licence.
The library folder is not committed (it is large and re-creatable from the manifest).
"""
import argparse
import hashlib
import json
import os
import sys
import subprocess
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "config", "assets", "library.json")
LIBRARY = os.path.join(ROOT, "studio3d", "library")


def entries():
    """Every downloadable file: single-file entries (HDRIs) and each file of multi-file entries (models)."""
    data = json.load(open(MANIFEST, encoding="utf-8"))
    out = []
    for k, v in data.items():
        if k.startswith("_"):
            continue
        for e in v:
            if "maps" in e:   # a PBR surface: colour, normal and roughness maps
                out += [{"id": f"{e['id']}:{role}", "licence": e["licence"], **f} for role, f in e["maps"].items()]
            elif "files" in e:
                out += [{"id": f"{e['id']}:{os.path.basename(f['file'])}", "licence": e["licence"], **f} for f in e["files"]]
            else:
                out.append(e)
    return out


def _api(path):
    req = urllib.request.Request(f"https://api.polyhaven.com/{path}", headers={"User-Agent": "studio-asset-fetch/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def add_polyhaven(ids, tags, about, res="1k"):
    data = json.load(open(MANIFEST, encoding="utf-8"))
    models = data.setdefault("models", [])
    known = {m["id"] for m in models}
    for pid in ids:
        if pid in known:
            print(f"{pid}: already in the manifest"); continue
        info, files = _api(f"info/{pid}"), _api(f"files/{pid}")
        g = ((files.get("gltf") or {}).get(res) or {}).get("gltf")
        if not g:   # some models come only as .blend or .fbx: skipped, never a crash
            print(f"{pid}: no {res} glTF on Poly Haven, skipped"); continue
        base = f"models/{pid}/"
        flist = [{"file": base + os.path.basename(g["url"]), "url": g["url"], "md5": g["md5"], "bytes": g["size"]}]
        flist += [{"file": base + rel, "url": f["url"], "md5": f["md5"], "bytes": f["size"]} for rel, f in g["include"].items()]
        dims = info.get("dimensions")   # millimetres [x, y, z] on Poly Haven
        models.append({"id": pid, "name": info.get("name", pid), "entry": flist[0]["file"], "files": flist,
                       "about": about or info.get("name", pid), "tags": sorted(set(tags + info.get("tags", [])[:6])),
                       "real_size_m": [round(d / 1000, 3) for d in dims] if dims else None,
                       "source": f"https://polyhaven.com/a/{pid}", "licence": "CC0 1.0 (Poly Haven)"})
        print(f"added {pid} ({sum(f['bytes'] for f in flist) / 1e6:.1f} MB)")
    json.dump(data, open(MANIFEST, "w", encoding="utf-8"), indent=1)


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ok(e):
    p = os.path.join(LIBRARY, e["file"])
    return os.path.exists(p) and (not e.get("md5") or md5(p) == e["md5"])


def fetch_member(e):
    """A file that ships inside a zip: download the zip once (kept in library/_archives), check it, extract the member, check that."""
    import zipfile
    a = e["archive"]; zpath = os.path.join(LIBRARY, "_archives", a["md5"] + ".zip"); os.makedirs(os.path.dirname(zpath), exist_ok=True)
    if not (os.path.exists(zpath) and md5(zpath) == a["md5"]):
        if not a.get("url"):   # hosts that only give signed, expiring links (e.g. Kenney): download by hand from the pack page
            raise RuntimeError(f"{e['id']}: download the pack from {a.get('page')} and save it as {zpath} (md5 {a['md5']})")
        fetch({"id": e["id"] + " (archive)", "file": os.path.relpath(zpath, LIBRARY), "url": a["url"], "md5": a["md5"]})
    p = os.path.join(LIBRARY, e["file"]); os.makedirs(os.path.dirname(p), exist_ok=True)
    with zipfile.ZipFile(zpath) as z, open(p, "wb") as out:
        out.write(z.read(e["member"]))
    if e.get("md5") and md5(p) != e["md5"]:
        os.remove(p); raise RuntimeError(f"{e['id']}: extracted file does not match its checksum")


def fetch(e):
    if "build" in e:   # made locally from a verified source archive by a build script (e.g. anatomy from BodyParts3D)
        script, *args = e["build"].split()
        subprocess.run([sys.executable, os.path.join(ROOT, script), *args], check=True); return
    if "archive" in e:
        return fetch_member(e)
    p = os.path.join(LIBRARY, e["file"]); os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".part"
    for attempt in range(1, 4):   # some hosts drop connections mid-file; the checksum catches it and we try again
        req = urllib.request.Request(e["url"], headers={"User-Agent": "studio-asset-fetch/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
        except OSError as err:
            print(f"  attempt {attempt}: {err}")
        if os.path.exists(tmp) and (not e.get("md5") or md5(tmp) == e["md5"]):
            os.replace(tmp, p); return
        print(f"  attempt {attempt}: incomplete or changed download of {e['id']}")
    if os.path.exists(tmp):
        os.remove(tmp)
    raise RuntimeError(f"{e['id']}: checksum mismatch after 3 attempts, file discarded")


def licence_problems():
    """Assets whose licence is not on the allowed list (CC0 / public domain) and that have no recorded exception."""
    import fnmatch
    data = json.load(open(MANIFEST, encoding="utf-8")); pol = data.get("_policy") or {}
    allowed, exc = tuple(pol.get("allowed_licences", ["CC0", "Public domain"])), pol.get("exceptions", {})
    bad = []
    for k, v in data.items():
        if k.startswith("_"):
            continue
        for e in v:
            if not str(e.get("licence", "")).startswith(allowed) and not any(fnmatch.fnmatch(e["id"], pat) for pat in exc):
                bad.append(f"{k}/{e['id']}: {e.get('licence')}")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true")
    ap.add_argument("--add-polyhaven", nargs="+"); ap.add_argument("--tags", default=""); ap.add_argument("--about", default="")
    a = ap.parse_args(argv)
    bad = licence_problems()
    if bad:   # the library is CC0 / public domain only: refuse anything with conditions
        print("refused: assets with licence conditions and no recorded exception:\n  " + "\n  ".join(bad)); return 2
    if a.add_polyhaven:
        add_polyhaven(a.add_polyhaven, [t for t in a.tags.split(",") if t], a.about)
    missing = [e for e in entries() if not ok(e)]
    for e in entries():
        print(f"{'ok     ' if e not in missing else 'missing'} {e['file']}  ({e['licence']})")
    if a.check or not missing:
        return 1 if (a.check and missing) else 0
    for e in missing:
        print(f"fetching {e['id']} from {e.get('url') or ((e['archive']['url'] or e['archive'].get('page')) + ' -> ' + e['member'] if 'archive' in e else 'build: ' + e['build'])}")
        fetch(e)
    print("all assets present and verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
