"""Local knowledge base for the fact check: approved texts in config/knowledge/*.md|txt, split into passages and searched with BM25.
Coverage becomes something you control (add a source, the claim becomes checkable) instead of depending on what an encyclopedia search returns."""
import math
import os
import re
from typing import Any, Dict, List, Optional

from src.services.config_loader import CONFIG_DIR

_STOP = set("the a an of to and or in on is are was were it its this that with for as by at from be been into than then which who what when where how why not no yes do does did can could would should".split())
_cache: Dict[str, Any] = {"stamp": None, "chunks": [], "df": {}, "avg": 1.0}


def _stem(w: str) -> str:
    """A light suffix stripper so "satellites", "satellite" and "orbital", "orbit" meet; numbers are left alone."""
    if w.isdigit():
        return w
    for suf in ("ing", "ed", "es", "al", "ly", "s", "e"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            break
    return w[:-1] if w.endswith("e") and len(w) > 3 else w


def _words(text: str) -> List[str]:
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if w not in _STOP and (len(w) > 2 or w.isdigit())]


def _dir() -> str:
    return os.path.join(CONFIG_DIR, "knowledge")


def _chunks(text: str, size: int = 900) -> List[str]:
    out, cur = [], ""
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        if cur and len(cur) + len(para) > size:
            out.append(cur); cur = ""
        cur = (cur + "\n\n" + para).strip()
    if cur:
        out.append(cur)
    return out


def _index(folder: Optional[str] = None) -> Dict[str, Any]:
    folder = folder or _dir()
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith((".md", ".txt")) and not f.lower().startswith("readme")) if os.path.isdir(folder) else []
    stamp = tuple((f, os.path.getmtime(os.path.join(folder, f))) for f in files) + (folder,)
    if _cache["stamp"] == stamp:
        return _cache
    chunks = []
    for f in files:
        try:
            text = open(os.path.join(folder, f), encoding="utf-8").read()
        except OSError:
            continue
        title = (text.strip().splitlines() or [f])[0].lstrip("# ").strip() or f
        for c in _chunks(text):
            chunks.append({"title": title, "file": f, "text": c, "words": _words(c)})
    df: Dict[str, int] = {}
    for c in chunks:
        for w in set(c["words"]):
            df[w] = df.get(w, 0) + 1
    _cache.update({"stamp": stamp, "chunks": chunks, "df": df, "avg": (sum(len(c["words"]) for c in chunks) / len(chunks)) if chunks else 1.0})
    return _cache


def search(query: str, k: int = 3, folder: Optional[str] = None, min_terms: int = 2) -> List[Dict[str, Any]]:
    """The best passages for a query ({title, file, text, score}). A passage must contain at least `min_terms` different words of the query (one when the query has one),
    so a single shared common word does not count as a source."""
    idx = _index(folder); n = len(idx["chunks"])
    if not n:
        return []
    q = set(_words(query)); k1, b = 1.5, 0.75; scored = []
    for c in idx["chunks"]:
        tf: Dict[str, int] = {}
        for w in c["words"]:
            if w in q:
                tf[w] = tf.get(w, 0) + 1
        if len(tf) < min(min_terms, len(q)):
            continue
        s = 0.0
        for w, f in tf.items():
            idf = math.log(1 + (n - idx["df"][w] + 0.5) / (idx["df"][w] + 0.5))
            s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(c["words"]) / max(idx["avg"], 1.0)))
        scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    return [{"title": c["title"], "file": c["file"], "text": c["text"], "score": round(s, 3)} for s, c in scored[:k]]
