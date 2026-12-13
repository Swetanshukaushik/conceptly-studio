"""Local search over the NCERT textbook text (curriculum/ncert/_corpus), for grounding reel prompts at generation time.

The corpus is made by `scripts/ncert_source.py fetch` + `extract` and is git-ignored (the books are (c) NCERT), so every
function here degrades to an empty result when it is absent. Ranking is plain BM25 over section text plus heading, written
here so it needs no extra package, no network and no API key.
"""
import json
import math
import os
import re
from collections import Counter
from functools import lru_cache
from typing import Any, Dict, List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(ROOT, "curriculum", "ncert", "_corpus")
K1, B = 1.4, 0.75
HEADING_WEIGHT = 3   # a heading word counts as this many body words
STOP = set("""a an the and or of to in on at by for with from into onto as is are was were be been being it its this that these those there here
which who whom whose what when where why how can could may might shall should will would do does did done have has had not no nor so than
then too very also just only such each every all any some more most other own same both few many much one two three our your their his her
we you they he she i me us them my let lets us see find look shown show given give using use used make made like get got about above below
between after before during through over under again further once up down out off if but because while until per ie eg etc""".split())
SUBJECT_GROUP = {"science": ("science", "physics", "chemistry"), "physics": ("physics",), "chemistry": ("chemistry",), "maths": ("maths",)}


TERM_JUNK = re.compile(r"^(look|fill|guess|name|steps?|find|write|draw|count|match|colou?r|circle|tick|read|say|tell|try|think|let|how|what|why|when|where|which|"
                       r"who|can|do|does|is|are|for|the|this|that|with|and|of|in|on|to|from|by|at|as|it|its|an?|or|if|your|my|our|we|you|i|"
                       r"page|picture|questions?|answers?|blanks?|table|figure|examples?|solution|activity|note|hint|students?|teachers?|class|grade|notice|"
                       r"notic\w*|investigat\w*|wonder\w*|ponder\w*|imagine|identify|observe|explore|reflect|discuss|predict|recall|remember|consider|suppose|important|interesting)\b", re.I)


def norm_term(t: str) -> str:
    """Undo PDF ligatures ('inﬁ ltration') and drop unbalanced brackets."""
    t = re.sub(r"ﬁ\s?", "fi", t)
    t = re.sub(r"ﬂ\s?", "fl", t).strip()
    if t.count("(") != t.count(")"):
        t = t.replace("(", "").replace(")", "").strip()
    return t


def good_term(t: str) -> bool:
    """A real subject term rather than an instruction, a name or a fragment of a sentence set in bold."""
    w = t.split()
    return (1 <= len(w) <= 3 and len(t) <= 40 and not TERM_JUNK.match(t) and w[-1].lower() not in STOP and w[0].lower() not in STOP
            and not re.search(r"[?!:;,_\u2019']|\d", t) and all(len(x) >= 2 for x in w))


def tokens(text: str) -> List[str]:
    out = []
    for w in re.findall(r"[a-z][a-z0-9]+", text.lower()):
        if w in STOP or len(w) < 3:
            continue
        for suf in ("ations", "ation", "ings", "ing", "ies", "es", "s"):   # light stemming: enough to match plural and verb forms
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                w = w[: -len(suf)] + ("y" if suf == "ies" else "")
                break
        out.append(w)
    return out


class Index:
    def __init__(self, docs: List[Dict[str, Any]]):
        self.docs = docs
        self.tf = []
        df: Counter = Counter()
        for d in docs:
            c = Counter(tokens(d["text"]))
            for w in tokens(d["heading"] + " " + d["chapter_title"]):
                c[w] += HEADING_WEIGHT
            self.tf.append(c)
            df.update(c.keys())
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 1.0
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def search(self, query: str, k: int = 5, where=None) -> List[Dict[str, Any]]:
        q = Counter(tokens(query))
        scored = []
        for i, d in enumerate(self.docs):
            if where and not where(d):
                continue
            tf, s = self.tf[i], 0.0
            for w, qn in q.items():
                f = tf.get(w)
                if f:
                    s += qn * self.idf[w] * f * (K1 + 1) / (f + K1 * (1 - B + B * self.len[i] / self.avg))
            if s > 0:
                scored.append((s, i))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [dict(self.docs[i], score=round(s, 3)) for s, i in scored[:k]]


@lru_cache(maxsize=2)
def load(corpus: str = CORPUS) -> Optional[Index]:
    """All sections of all chapters, one document each. None when the local corpus is missing."""
    if not os.path.isdir(corpus):
        return None
    docs = []
    for name in sorted(os.listdir(corpus)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(corpus, name), encoding="utf-8") as f:
            ch = json.load(f)
        for s in ch["sections"]:
            if s.get("end_matter") or len(s["text"]) < 60:
                continue
            docs.append({"ref": f"{ch['code']}{ch['file_part']:02d}#{s['id']}", "file": f"{ch['code']}{ch['file_part']:02d}", "code": ch["code"],
                         "class": ch["class"], "subject": ch["subject"], "book": ch["book"], "book_status": ch["book_status"],
                         "chapter_title": ch["title"], "section": s["id"], "heading": s["heading"], "pages": [s["page_start"], s["page_end"]],
                         "terms": [t for t in map(norm_term, s["terms"]) if good_term(t)], "text": s["text"]})
    return Index(docs) if docs else None


def search(query: str, cls: Optional[int] = None, subject: Optional[str] = None, k: int = 5, files: Optional[List[str]] = None,
           current_only: bool = True, max_class: Optional[int] = None, min_class: Optional[int] = None) -> List[Dict[str, Any]]:
    """Best-matching book sections for a query, narrowed by class, subject (science also covers physics and chemistry), chapter files."""
    idx = load()
    if idx is None:
        return []
    group = SUBJECT_GROUP.get(subject, (subject,)) if subject else None

    def where(d):
        return ((cls is None or d["class"] == cls) and (group is None or d["subject"] in group) and (files is None or d["file"] in files)
                and (not current_only or d["book_status"] == "current") and (max_class is None or d["class"] <= max_class)
                and (min_class is None or d["class"] >= min_class))
    return idx.search(query, k, where)


def section(ref: str) -> Optional[Dict[str, Any]]:
    """One section by its ref, e.g. 'fecu108#8.2'."""
    idx = load()
    return next((d for d in idx.docs if d["ref"] == ref), None) if idx else None


def excerpt(text: str, query: str, limit: int) -> str:
    """The sentences of a section that best match the query, in book order, up to `limit` characters."""
    if len(text) <= limit:
        return text
    sents = re.split(r"(?<=[.?!])\s+", text)
    q = set(tokens(query))
    ranked = sorted(range(len(sents)), key=lambda i: (-len(q & set(tokens(sents[i]))), i))
    keep, size = set(), 0
    for i in ranked:
        if size + len(sents[i]) + 1 > limit:
            continue
        keep.add(i)
        size += len(sents[i]) + 1
    return " ".join(sents[i] for i in sorted(keep))
