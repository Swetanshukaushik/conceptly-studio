"""Python side of the studio3d renderer (studio3d/render.mjs): assembles a timeline spec from the
storyboard + speech timestamps and runs the headless 3D renderer."""
import json
import os
import shutil
import subprocess
import tempfile
from typing import Any, Dict, List, Optional

from src.services import render_guard
from src.services.config_loader import load_json

STUDIO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))), "studio3d")


class Studio3DError(RuntimeError):
    pass


class Studio3DEngine:
    @staticmethod
    def _node() -> str:
        node = os.environ.get("NODE_BIN") or shutil.which("node")
        if not node:
            raise Studio3DError("Node.js not found. Install Node 20+ or set NODE_BIN.")
        if not os.path.isdir(os.path.join(STUDIO_DIR, "node_modules")):
            raise Studio3DError("studio3d dependencies missing. Run: cd studio3d && npm install")
        return node

    @staticmethod
    def estimate_captions(lines: List[Any]) -> List[Dict[str, Any]]:
        """lines: (text, start, end) per scene. Evenly timed words, so pop words and captions can be checked before TTS runs."""
        out: List[Dict[str, Any]] = []
        for text, t0, t1 in lines:
            words = str(text or "").split()
            step = (t1 - t0) / max(1, len(words))
            out += [{"w": w, "t0": t0 + i * step, "t1": t0 + (i + 1) * step} for i, w in enumerate(words)]
        return out

    @classmethod
    def build_spec(
        cls,
        storyboard: Any,
        look: str,
        word_timestamps: Optional[List[Any]] = None,
        fps: Optional[int] = None,
    ) -> Dict[str, Any]:
        cfg = load_json("render.json")
        scenes: List[Dict[str, Any]] = []
        for sc in storyboard.scenes:
            plan = getattr(sc, "scene3d", None)
            if not plan:
                raise Studio3DError(f"Scene {sc.scene_number} has no 3D plan; the Free tier cannot render it.")
            d = dict(plan)
            d.pop("beat", None)
            d.pop("intent", None)
            d.update({"id": f"beat_{sc.scene_number}", "beat": sc.scene_number, "start": float(sc.start_sec), "end": float(sc.end_sec)})
            scenes.append(d)
        captions = [{"w": w.word, "t0": float(w.start_sec), "t1": float(w.end_sec)} for w in (word_timestamps or [])]
        if not captions:   # before narration exists (storyboard stills, lint): spread each scene's words evenly over its time
            captions = cls.estimate_captions([(getattr(sc, "spoken_line", ""), float(sc.start_sec), float(sc.end_sec)) for sc in storyboard.scenes])
        spec = {
            "version": 1, "look": look, "fps": fps or cfg["canvas"]["fps"],
            "duration": scenes[-1]["end"], "scenes": scenes, "captions": captions,
        }
        narrator = cls.narrator_spec(getattr(storyboard, "route", None))
        if narrator:
            spec["narrator"] = narrator
        if getattr(storyboard, "layout", None):
            spec["layout"] = storyboard.layout
            from src.services.config_loader import CONFIG_DIR as _cd
            legacy = f"{storyboard.layout}_v1"
            if (getattr(storyboard, "layout_version", None) or 1) < 2 and os.path.exists(os.path.join(_cd, "layouts", legacy + ".json")):
                spec["layout"] = legacy   # designed for the old window size: render it in that window
        if getattr(storyboard, "header", None):
            spec["header"] = storyboard.header
        return spec

    @staticmethod
    def narrator_spec(route: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Settings for the on-screen narrator character, from the routed pack's persona (config/characters, config/narrator.json)."""
        cfg = load_json("narrator.json")
        persona = (route or {}).get("persona") or {}
        if (route or {}).get("pack"):   # a stored job follows today's pack setting, so pausing a persona in config also pauses it on reels made earlier
            from src.services.concept_router import load_packs
            pack = load_packs().get(route["pack"])
            if pack is not None:
                persona = pack.get("persona") or {}
        if not cfg.get("enabled") or persona.get("status") != "ready" or not persona.get("archetype"):
            return None
        from src.services.config_loader import CONFIG_DIR
        for name in [persona["archetype"], persona.get("fallback")]:
            if not name:
                continue
            try:
                char = load_json("characters", f"{name}.json")
            except FileNotFoundError:
                continue
            base = {k: v for k, v in cfg.items() if k != "enabled"}
            if char.get("kind") == "photo":
                if not os.path.exists(os.path.join(CONFIG_DIR, char["image"].replace("/config/", "", 1))):
                    continue   # photo missing on this machine: fall back to the rig character
                return {**base, "name": char["name"], "kind": "photo", "photo": char}
            if char.get("kind") == "vrm":   # a VRM character from the avatar library (config/assets/library.json "avatars")
                lib = {a["id"]: a for a in load_json("assets", "library.json").get("avatars", [])}
                a = lib.get(char.get("asset"))
                if not a or not os.path.exists(os.path.join(STUDIO_DIR, "library", a["file"])):
                    continue   # not installed here (scripts/fetch_assets.py): fall back
                return {**base, **char.get("narrator", {}), "name": char["name"], "kind": "vrm", "file": a["file"]}
            return {**base, "name": char["name"], "kind": "rig", "params": char["params"]}
        return None

    @classmethod
    def _run(cls, args: List[str], timeout: int) -> Dict[str, Any]:
        cmd = [cls._node(), os.path.join(STUDIO_DIR, "render.mjs")] + args
        env = dict(os.environ)
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout, env=env)
        lines = [l for l in res.stdout.strip().splitlines() if l.startswith("{")]
        if not lines:
            raise Studio3DError(f"studio3d produced no result (exit {res.returncode}): {res.stderr[-1500:]}")
        result = json.loads(lines[-1])
        if not result.get("ok") and "problems" not in result:
            raise Studio3DError(f"studio3d failed: {(lambda e: e if len(e) <= 1500 else e[:700] + ' ... ' + e[-700:])(result.get('error', ''))}\n{res.stderr[-800:]}")
        return result

    @classmethod
    def _with_spec(cls, spec: Dict[str, Any], fn):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "spec.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(spec, f)
            return fn(path)

    @classmethod
    def lint(cls, spec: Dict[str, Any], assets_dir: Optional[str] = None) -> List[str]:
        def run(path):
            args = ["--spec", path, "--lint"]
            if assets_dir:
                args += ["--assets", assets_dir]
            return cls._run(args, timeout=180)
        return render_guard.run_guarded(lambda: cls._with_spec(spec, run), "lint").get("problems", [])   # each check starts its own Chrome too

    @classmethod
    def render_stills(cls, spec: Dict[str, Any], times: List[float], out_dir: str, assets_dir: Optional[str] = None) -> List[str]:
        def run(path):
            args = ["--spec", path, "--stills", ",".join(f"{t:.3f}" for t in times), "--outdir", out_dir]
            if assets_dir:
                args += ["--assets", assets_dir]
            return cls._run(args, timeout=300)
        return render_guard.run_guarded(lambda: cls._with_spec(spec, run), "stills")["files"]

    @classmethod
    def render_reel(cls, spec: Dict[str, Any], output_mp4: str, audio_path: Optional[str] = None, assets_dir: Optional[str] = None) -> Dict[str, Any]:
        os.makedirs(os.path.dirname(os.path.abspath(output_mp4)), exist_ok=True)

        if audio_path:   # sound design: whooshes on beat changes, pops on cards, a chime on the closing sticker (config/audio.json "sfx")
            from src.services import sfx
            audio_path = sfx.mix_into(audio_path, spec, os.path.splitext(output_mp4)[0] + "_sfx.wav")

        def run(path):
            args = ["--spec", path, "--out", output_mp4]
            if audio_path:
                args += ["--audio", audio_path]
            if assets_dir:
                args += ["--assets", assets_dir]
            return cls._run(args, timeout=int(max(600, spec["duration"] * 20)))
        result = render_guard.run_guarded(lambda: cls._with_spec(spec, run), "reel")
        if not os.path.exists(output_mp4) or os.path.getsize(output_mp4) < 10_000:
            raise Studio3DError("studio3d reported success but produced no video")
        return result
