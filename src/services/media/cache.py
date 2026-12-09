"""Content-addressed cache for generated images: the same model and full prompt returns the saved image for free.
Only images the reviewer accepted are stored, so a cache hit never brings back a known-bad picture."""
import hashlib
import json
import os
import re
from typing import Any, Dict, Optional, Tuple


class ImageCache:
    def __init__(self, root: str):
        self.root = root

    @staticmethod
    def key(model: str, prompt: str) -> str:
        return hashlib.sha256(f"{model}\n{prompt}".encode("utf-8")).hexdigest()[:32]

    def _paths(self, key: str) -> Tuple[str, str]:
        return os.path.join(self.root, key + ".img"), os.path.join(self.root, key + ".json")

    def get(self, model: str, prompt: str) -> Optional[Dict[str, Any]]:
        img, meta = self._paths(self.key(model, prompt))
        if not (os.path.exists(img) and os.path.exists(meta)):
            return None
        try:
            with open(img, "rb") as f, open(meta, encoding="utf-8") as m:
                info = json.load(m)
                return {"data": f.read(), "mime": info.get("mime", "image/png"), "score": info.get("score")}
        except Exception:
            return None

    @staticmethod
    def tokens(text: str) -> list:
        """The content words of a picture description, for telling near-identical requests apart from different ones."""
        stop = {"the", "and", "with", "from", "that", "this", "into", "over", "under", "its", "are", "for", "ahead", "slightly"}
        return sorted({w for w in re.findall(r"[a-z]+", (text or "").lower()) if len(w) > 2 and w not in stop})

    @staticmethod
    def style_sig(prompt: str, shot_prompt: str) -> str:
        """Identifies the shared style block around a shot (the full prompt without the shot text): pictures only match within one look."""
        return hashlib.sha1((prompt or "").replace(shot_prompt or "", "").encode("utf-8")).hexdigest()[:12]

    def get_similar(self, model: str, prompt: str, shot_prompt: str, threshold: float, exclude: Optional[set] = None) -> Optional[Dict[str, Any]]:
        """An accepted picture made for a near-identical description in the same style (word overlap >= threshold), or None. threshold <= 0 turns this off.
        `exclude` holds the keys of pictures made for the reel being built, so two beats of one reel never collapse into the same picture."""
        if threshold <= 0 or not os.path.isdir(self.root):
            return None
        want, sig = set(self.tokens(shot_prompt)), self.style_sig(prompt, shot_prompt)
        if not want:
            return None
        best, best_score = None, 0.0
        for name in os.listdir(self.root):
            if not name.endswith(".json") or name[:-5] in (exclude or ()):
                continue
            try:
                with open(os.path.join(self.root, name), encoding="utf-8") as m:
                    info = json.load(m)
            except Exception:
                continue
            if info.get("model") != model or info.get("sig") != sig or not info.get("tokens"):
                continue
            have = set(info["tokens"]); j = len(want & have) / len(want | have)
            if j >= threshold and j > best_score:
                best, best_score = name[:-5], j
        if best is None:
            return None
        img, meta = self._paths(best)
        try:
            with open(img, "rb") as f, open(meta, encoding="utf-8") as m:
                info = json.load(m)
                return {"data": f.read(), "mime": info.get("mime", "image/png"), "score": info.get("score"), "similarity": round(best_score, 3)}
        except Exception:
            return None

    def put(self, model: str, prompt: str, data: bytes, mime: str, score: Optional[float], shot_prompt: str = "") -> None:
        try:
            os.makedirs(self.root, exist_ok=True)
            img, meta = self._paths(self.key(model, prompt))
            with open(img, "wb") as f:
                f.write(data)
            with open(meta, "w", encoding="utf-8") as m:
                json.dump({"mime": mime, "score": score, "model": model, "tokens": self.tokens(shot_prompt), "sig": self.style_sig(prompt, shot_prompt)}, m)
        except Exception:
            pass   # a cache that cannot be written only costs a later regeneration


def default_cache() -> Optional[ImageCache]:
    from src.core.config import settings
    from src.services.config_loader import load_json
    cfg = load_json("premium.json")["cache"]
    return ImageCache(os.path.join(settings.LOCAL_STORAGE_DIR, cfg["dir"])) if cfg.get("enabled") else None
