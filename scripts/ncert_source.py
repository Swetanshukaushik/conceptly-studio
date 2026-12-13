"""Download the official NCERT textbooks, extract their text per chapter and section, and build the compact section index.

  venv/bin/python scripts/ncert_source.py catalog     read ncert.nic.in/textbook.php and print the current English books we use
  venv/bin/python scripts/ncert_source.py fetch       download every chapter PDF (and the prelims, for the edition) into _source/
  venv/bin/python scripts/ncert_source.py extract     split each chapter into sections -> _corpus/<code><NN>.json
  venv/bin/python scripts/ncert_source.py index       write the committed index _data/sections/<code>.json and _data/terms.json
  venv/bin/python scripts/ncert_source.py ground      map every topic in _data/seeds to its book section(s) -> _data/grounding.json
  then: venv/bin/python scripts/ncert_index.py build  (embeds the grounding in every topic.json as syllabus_context)

The PDFs and the extracted text are (c) NCERT. They stay local: _source/ and _corpus/ are git-ignored. Only
_data/sources.json (URL, checksum, edition per file) and the section index (headings, page numbers, key terms) are committed.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "curriculum", "ncert")
SOURCE, CORPUS = os.path.join(BASE, "_source"), os.path.join(BASE, "_corpus")
DATA = os.path.join(BASE, "_data")
MANIFEST = os.path.join(DATA, "sources.json")
SECTIONS = os.path.join(DATA, "sections")
SITE = "https://ncert.nic.in/"
sys.path.insert(0, ROOT)
UA = {"User-Agent": "Mozilla/5.0 (conceptly-studio curriculum indexer)"}

# The books we index, in the English medium, as listed on ncert.nic.in/textbook.php on 2026-12-13.
# (class, subject, code, book title, status). status "current" = the book NCERT lists for the 2026-27 session; "previous" = the
# pre-2025 book NCERT still lists. Our class 8 packs were written for the previous books, so both are indexed.
BOOKS = [
    (1, "maths", "aejm1", "Joyful Mathematics", "current"),
    (2, "maths", "bejm1", "Joyful Mathematics", "current"),
    (3, "maths", "cemm1", "Maths Mela", "current"),
    (3, "science", "ceev1", "Our Wondrous World", "current"),
    (4, "maths", "demm1", "Math-Mela", "current"),
    (4, "science", "deev1", "Our Wondrous World", "current"),
    (5, "maths", "eemm1", "Math-Mela", "current"),
    (5, "science", "eeev1", "Our Wondrous World", "current"),
    (6, "maths", "fegp1", "Ganita Prakash", "current"),
    (6, "science", "fecu1", "Curiosity", "current"),
    (7, "maths", "gegp1", "Ganita Prakash Part I", "current"),
    (7, "maths", "gegp2", "Ganita Prakash Part II", "current"),
    (7, "science", "gecu1", "Curiosity", "current"),
    (8, "maths", "hegp1", "Ganita Prakash Part I", "current"),
    (8, "maths", "hegp2", "Ganita Prakash Part II", "current"),
    (8, "science", "hecu1", "Curiosity", "current"),
    (8, "maths", "hemh1", "Mathematics", "previous"),
    (8, "science", "hesc1", "Science", "previous"),
    (9, "maths", "iemh1", "Ganita Manjari Part I", "current"),
    (9, "maths", "iemh2", "Ganita Manjari Part II", "current"),
    (9, "science", "iesc1", "Exploration", "current"),
    (10, "maths", "jemh1", "Mathematics", "current"),
    (10, "science", "jesc1", "Science", "current"),
    (11, "maths", "kemh1", "Mathematics", "current"),
    (11, "physics", "keph1", "Physics Part I", "current"),
    (11, "physics", "keph2", "Physics Part II", "current"),
    (11, "chemistry", "kech1", "Chemistry Part I", "current"),
    (11, "chemistry", "kech2", "Chemistry Part II", "current"),
    (12, "maths", "lemh1", "Mathematics Part I", "current"),
    (12, "maths", "lemh2", "Mathematics Part II", "current"),
    (12, "physics", "leph1", "Physics Part I", "current"),
    (12, "physics", "leph2", "Physics Part II", "current"),
    (12, "chemistry", "lech1", "Chemistry Part I", "current"),
    (12, "chemistry", "lech2", "Chemistry Part II", "current"),
]


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_json(path, obj, compact=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=None if compact else 1, separators=(",", ":") if compact else None)
        f.write("\n")


def http_get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:  # network hiccup: back off and retry
            err = e
        time.sleep(2 * (k + 1))
    raise RuntimeError(f"{url}: {err}")


def catalog():
    """Chapter range of every book code on the live NCERT textbook page: {code: (title, last_chapter)}."""
    html = http_get(SITE + "textbook.php").decode("utf-8", "replace")
    html = "\n".join(l for l in html.split("\n") if not l.strip().startswith("//"))
    out = {}
    for title, code, rng in re.findall(r'options\[\d+\]\.text="([^"]+)";?\s*document\.test\.tbook\.options\[\d+\]\.value="textbook\.php\?([a-z0-9]+)=0-(\d+)"', html):
        out.setdefault(code, (title.strip(), int(rng)))
    return out


def cmd_catalog(_):
    live = catalog()
    for cls, subj, code, title, status in BOOKS:
        t, n = live.get(code, ("MISSING FROM SITE", 0))
        print(f"class {cls:2d} {subj:9s} {code:6s} {n:2d} chapters  {t}  [{status}]")


def edition_of(pdf_path):
    """First-edition year and latest reprint year printed in the prelims (front matter)."""
    import fitz
    with fitz.open(pdf_path) as doc:
        text = "\n".join(doc[i].get_text() for i in range(min(4, len(doc))))
    years = [int(y) for y in re.findall(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d\d|19\d\d)\b", text)]
    m = re.search(r"First Edition\s*\n?\s*\w+\s+(\d{4})", text)
    return {"first": int(m.group(1)) if m else (min(years) if years else None), "latest_print": max(years) if years else None}


def cmd_fetch(a):
    live = catalog()
    manifest = load_json(MANIFEST, {"files": {}})
    files = manifest["files"]
    jobs = []
    for cls, subj, code, title, status in BOOKS:
        if code not in live:
            print(f"warning: {code} ({title}) is not on the NCERT site any more")
            continue
        n = live[code][1]
        for part in ["ps"] + [f"{i:02d}" for i in range(1, n + 1)]:
            jobs.append((cls, subj, code, title, status, part))

    def one(job):
        cls, subj, code, title, status, part = job
        name = f"{code}{part}.pdf"
        path = os.path.join(SOURCE, code, name)
        if os.path.exists(path) and name in files and not a.force:
            return name, files[name], "kept"
        data = http_get(f"{SITE}textbook/pdf/{name}")
        if data is None:
            return name, None, "missing"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        rec = {"class": cls, "subject": subj, "code": code, "book": title, "book_status": status, "part": "prelims" if part == "ps" else int(part),
               "url": f"{SITE}textbook/pdf/{name}", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
               "downloaded": dt.date.today().isoformat()}
        return name, rec, "new"

    got = Counter()
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for name, rec, how in ex.map(one, jobs):
            got[how] += 1
            if rec:
                files[name] = rec
            elif how == "missing":
                print(f"  not found: {name}")
    for code in {j[2] for j in jobs}:   # edition from the prelims, stamped on every file of the book
        ps = os.path.join(SOURCE, code, f"{code}ps.pdf")
        if os.path.exists(ps):
            ed = edition_of(ps)
            for rec in files.values():
                if rec["code"] == code:
                    rec["edition"] = ed
    manifest = {"note": "Official NCERT textbook PDFs (c) NCERT. Downloaded to curriculum/ncert/_source/ (git-ignored); this manifest records what was used.",
                "site": SITE + "textbook.php", "files": dict(sorted(files.items()))}
    dump_json(MANIFEST, manifest)
    print(dict(got), "files in manifest:", len(files))


# ---------- extraction ----------

NUMBERED = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){1,2})\.?\s+(\S.{1,90})$")
SKIP_LINE = re.compile(r"^(reprint\s*20\d\d-\d\d|\d{1,3}|[ivxl]+|chapter\s*\d*|unit\s*\d*)$", re.I)
END_BOX = re.compile(r"^(keywords?|key ?words|summary|what (have )?you (have )?learnt|points to ponder|exercises?|let us recapitulate|"
                     r"snapshot|keep the curiosity alive|let us enhance our learning|takeaways?|in a nutshell)\b", re.I)


def page_lines(page):
    """[(text, size, bold)] per visual line, in reading order."""
    out = []
    d = page.get_text("dict")
    for block in d["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            text = re.sub(r"\s+", " ", "".join(s["text"] for s in spans)).strip()
            size = max(s["size"] for s in spans)
            bold = sum(len(s["text"]) for s in spans if (s["flags"] & 16) or re.search(r"bold|black|heavy|semibold", s["font"], re.I)) >= 0.6 * len(text)
            out.append((text, round(size, 1), bold, [(s["text"].strip(), (s["flags"] & 16) or bool(re.search(r"bold|black|heavy|semibold", s["font"], re.I)), round(s["size"], 1)) for s in spans]))
    return out


def clean(text):
    text = text.replace("­", "").replace("ﬁ", "fi").replace("ﬂ", "fl")
    return re.sub(r"[ \t]+", " ", text)


TERM_STOP = re.compile(r"^(activity|figure|fig|table|example|solution|note|step|think|let us|answer|question|definition|theorem|proof|remark|hint|"
                       r"explore|reflect|infer|observe|estimate|discuss|predict|analyse|analyze|conclude|do you know|did you know|i observe|i wonder|"
                       r"it is because of|material|procedure|try|figure it out|math talk|corollary|lemma|case|given|to prove|construction|summary|"
                       r"keywords?|exercise|important|caution|warning|aim|result|observation|inference|precaution|how to facilitate|teacher|"
                       r"page|chapter|unit|part|section|box|point to ponder|interesting|fun fact|beaker|test tube|class|month|cases)\b", re.I)


def is_upper(text):
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 4 and sum(c.isupper() for c in letters) >= 0.85 * len(letters)


def extract_chapter(pdf_path, chapter_no):
    import fitz
    with fitz.open(pdf_path) as doc:
        pages = [page_lines(p) for p in doc]
    sizes = Counter()
    for lines in pages:
        for text, size, _, _ in lines:
            sizes[size] += len(text)
    body = sizes.most_common(1)[0][0] if sizes else 10.0
    # chapter title: the largest non-trivial text on the first two pages
    start = 0   # unit-opener pages ("Unit 2 ... About the unit") come before the chapter's own title page
    while start < min(3, len(pages) - 1) and any(re.match(r"(?i)^(unit\s*\d+|about the unit)", t) for t, _, _, _ in pages[start]):
        start += 1
        while start < min(3, len(pages) - 1) and not any(s >= body * 1.4 for _, s, _, _ in pages[start]):
            start += 1
    first = [(s, t) for lines in pages[start:start + 2] for t, s, _, _ in lines if len(t) > 2 and not SKIP_LINE.match(t)
             and not re.match(r"(?i)^(unit\s*\d+|about the unit|chapter)$", t)]
    top = max((s for s, _ in first), default=body)
    parts = []
    for s, t in first:
        if s >= top - 0.6 and t not in parts:
            parts.append(t)
    title = " ".join(parts)[:120]
    half = len(title) // 2   # some books print the title twice (a decorative copy)
    if len(title) % 2 == 1 and title[:half] == title[half + 1:]:
        title = title[:half]
    for k, lines in enumerate(pages):   # decorative headings are drawn several times as overlapping fragments: keep the longest copy
        big = [j for j, ln in enumerate(lines) if ln[1] > body * 1.05]
        drop = set()
        for j in big:
            for j2 in big:
                if j2 != j and abs(j2 - j) <= 14 and lines[j][0] in lines[j2][0] and (len(lines[j][0]) < len(lines[j2][0]) or (lines[j][0] == lines[j2][0] and j > j2)):
                    drop.add(j)
                    break
        pages[k] = [ln for j, ln in enumerate(lines) if j not in drop]
    flat = [(pno, ln) for pno, lines in enumerate(pages, 1) for ln in lines if not SKIP_LINE.match(ln[0])]
    NUM_ONLY = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){1,2})\.?$")

    def styled(ln):   # looks like a heading: bold, bigger, or set in capitals, and no span smaller than body text
        text, size, bold, spans = ln
        return (bold or size > body * 1.05 or is_upper(text)) and min(sp[2] for sp in spans) >= body - 0.3

    def numbered_head(i):
        """(number, heading, lines used) if flat[i] starts a numbered section of this chapter."""
        text, size, bold, spans = flat[i][1]
        m, used = NUMBERED.match(text), 1
        if not m:
            m2 = NUM_ONLY.match(text)
            if not m2 or i + 1 >= len(flat) or NUM_ONLY.match(flat[i + 1][1][0]) or not styled(flat[i + 1][1]):
                return None
            no, head, ln = m2.group(1), flat[i + 1][1][0], flat[i + 1][1]
            used = 2
        else:
            no, head, ln = m.group(1), m.group(2), flat[i][1]
            if not styled(ln):
                return None
        nums = [int(x) for x in no.split(".")]
        if nums[0] != chapter_no or 0 in nums[1:] or re.search(r"[.,;:=]$", head) or len(head) > 90 or not re.search(r"[A-Za-z]{2}", head):
            return None
        return no, head, used

    # Part II books continue the numbering (Physics Part II starts at chapter 8): take the chapter number the headings use
    firsts = Counter()
    for _, ln in flat:
        m = NUMBERED.match(ln[0]) or NUM_ONLY.match(ln[0])
        if m and styled(ln):
            firsts[int(m.group(1).split(".")[0])] += 1
    if firsts and firsts.most_common(1)[0][1] >= 3:
        chapter_no = firsts.most_common(1)[0][0]
    numbered = len({numbered_head(i)[0] for i in range(len(flat)) if numbered_head(i)})
    sections, cur = [], {"id": "0", "heading": "Introduction", "level": 1, "page_start": 1, "lines": [], "terms": Counter()}
    seen, i, open_head = set(), 0, None
    while i < len(flat):
        pno, (text, size, bold, spans) = flat[i]
        head = None
        if numbered >= 2:
            nh = numbered_head(i)
            if nh and nh[0] not in seen:
                head = nh
        elif not re.match(r"^[^\w(]", text) and 3 <= len(text) <= 80 and re.search(r"[A-Za-z]{3}", text) and not re.search(r"[.?!:,;]$", text) \
                and (size >= body * 1.18 or (bold and size >= body * 1.05)) and size < top - 0.6:
            head = (None, text, 1)
        if head is None and END_BOX.match(text) and (bold or size > body) and len(text) < 50:
            head = ("end", text, 1)
        if head:
            no, heading, used = head
            if sections and not cur["lines"] and cur["id"] not in ("0",) and no is None:
                sections.pop()   # an unnumbered heading wrapped over two lines: merge
                heading = cur["heading"] + " " + heading
            if cur["lines"] or cur["id"] == "0":
                sections.append(cur)
            sid = no if no and no != "end" else f"s{len(sections)}"
            seen.add(sid)
            cur = {"id": sid, "heading": clean(heading).strip(), "level": sid.count(".") if "." in sid else 1, "page_start": pno, "lines": [],
                   "terms": Counter(), "end": no == "end"}
            open_head = flat[i + used - 1][1]
            i += used
            continue
        if open_head is not None and not cur["lines"] and len(text) < 60 and not re.search(r"[.:]$", text) and not NUMBERED.match(text) and (
                (is_upper(open_head[0]) and is_upper(text)) or (open_head[2] and bold and abs(size - open_head[1]) < 0.3 and (text[:1].islower() or len(cur["heading"]) > 28))):
            h, last = cur["heading"], cur["heading"].split(" ")[-1]
            k = next((k for k in range(len(text), 3, -1) if h.endswith(text[:k])), 0)
            if text in h or text.strip() in h:   # another copy of a decorative heading
                pass
            elif k:
                cur["heading"] = h + text[k:]
            elif text.startswith(last):
                cur["heading"] = clean(h[: len(h) - len(last)] + text).strip()
            else:
                cur["heading"] = clean(h + ("" if h.endswith("-") else " ") + text).strip()   # heading wrapped onto a second line
                open_head = None
            i += 1
            continue
        open_head = None
        cur["lines"].append(clean(text))
        cur["page_end"] = pno
        for st, sb, ss in spans:   # key terms: short bold runs inside body text
            w = re.sub(r"^[^\w]+|[^\w)]+$", "", st)
            if sb and abs(ss - body) <= 0.8 and 3 <= len(w) <= 40 and len(w.split()) <= 4 and re.search(r"[a-z]{3}", w) and not TERM_STOP.match(w) and not re.search(r"\d", w):
                cur["terms"][w] += 1
        i += 1
    sections.append(cur)
    alltext = " ".join(" ".join(s["lines"]) for s in sections)
    out = []
    for s in sections:
        text = " ".join(s["lines"])
        text = re.sub(r"(\w)-\s(?=[a-z])", r"\1", text)  # rejoin hyphenated line breaks
        if s["id"] == "0" and len(text) < 40:
            continue
        terms, keep = Counter(), []
        for t, n in s["terms"].items():
            terms[t.lower()] += n
        for t, _ in terms.most_common():
            if " " not in t and not re.search(r"\b" + re.escape(t) + r"\b", alltext):   # only ever written capitalised: a name, not a term
                continue
            keep.append(t)
        out.append({"id": s["id"], "heading": s["heading"], "level": s["level"], "page_start": s["page_start"], "page_end": s.get("page_end", s["page_start"]),
                    "end_matter": bool(s.get("end")) or bool(END_BOX.match(s["heading"])), "terms": keep[:25], "text": text})
    return {"title": clean(title).strip(), "chapter_no_in_book": chapter_no, "pages": len(pages), "body_size": body, "numbered": numbered >= 2, "sections": out}


def cmd_extract(a):
    manifest = load_json(MANIFEST)
    todo = [(n, r) for n, r in manifest["files"].items() if r["part"] != "prelims" and (not a.code or r["code"] in a.code)]
    for name, rec in todo:
        out = os.path.join(CORPUS, name.replace(".pdf", ".json"))
        if os.path.exists(out) and not a.force:
            continue
        ch = extract_chapter(os.path.join(SOURCE, rec["code"], name), rec["part"])
        ch.update({k: rec[k] for k in ("class", "subject", "code", "book", "book_status")})
        ch["file_part"] = rec["part"]
        dump_json(out, ch, compact=True)
    print("extracted", len(todo), "chapters into", os.path.relpath(CORPUS, ROOT))


def cmd_index(_):
    """Committed index: headings, page ranges and key terms only (no book text)."""
    from collections import defaultdict
    from src.services.ncert_corpus import good_term, norm_term
    by_code = defaultdict(list)
    for name in sorted(os.listdir(CORPUS)):
        if name.endswith(".json"):
            ch = load_json(os.path.join(CORPUS, name))
            by_code[ch["code"]].append(ch)
    manifest = load_json(MANIFEST)["files"]
    checked = {}   # file -> chapter title from books.txt, checked against the PDF (some PDFs set titles as images or decorative type)
    ni = _ni()
    for b in ni.parse_books():
        if b["count"]:
            for (no, t), f in zip(b["chapters"], book_files(b["code"])):
                checked[f] = (no, t)
    first_seen = {}   # term -> lowest class whose book introduces it (as a bold key term)
    for code, chs in sorted(by_code.items()):
        meta = manifest[f"{code}01.pdf"]
        entry = {"code": code, "class": meta["class"], "subject": meta["subject"], "book": meta["book"], "book_status": meta["book_status"],
                 "edition": meta.get("edition"), "chapters": []}
        for ch in sorted(chs, key=lambda c: c["file_part"]):
            f = f"{code}{ch['file_part']:02d}"
            no, title = checked.get(f, (ch.get("chapter_no_in_book"), ch["title"]))
            if ch["title"] != title or ch.get("chapter_no") != no:   # keep the local corpus on the checked title too
                ch["extracted_title"], ch["title"], ch["chapter_no"] = ch.get("extracted_title", ch["title"]), title, no
                dump_json(os.path.join(CORPUS, f + ".json"), ch, compact=True)
            entry["chapters"].append({"file": f, "part_no": ch["file_part"], "chapter_no": no, "title": title, "pages": ch["pages"],
                                      "sections": [{"id": s["id"], "heading": s["heading"], "pages": [s["page_start"], s["page_end"]],
                                                    "terms": [t for t in map(norm_term, s["terms"]) if good_term(t)][:12], **({"end_matter": True} if s["end_matter"] else {})}
                                                   for s in ch["sections"]]})
            if meta["book_status"] == "current":
                for s in ch["sections"]:
                    for t in filter(good_term, map(norm_term, s["terms"])):
                        key = (meta["subject"] if meta["subject"] in ("maths",) else "science", t)
                        first_seen[key] = min(first_seen.get(key, 99), meta["class"])
        dump_json(os.path.join(SECTIONS, f"{code}.json"), entry)
    terms = {"note": "Key terms (bold in the book) and the lowest class whose current NCERT book introduces each. Science covers EVS, science, physics and chemistry.",
             "maths": {t: c for (s, t), c in sorted(first_seen.items()) if s == "maths"},
             "science": {t: c for (s, t), c in sorted(first_seen.items()) if s == "science"}}
    dump_json(os.path.join(DATA, "terms.json"), terms)
    print("indexed", sum(len(v) for v in by_code.values()), "chapters of", len(by_code), "books;", len(first_seen), "terms")


# ---------- grounding: map every topic pack to the book section(s) that teach it ----------

def _ni():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ncert_index", os.path.join(ROOT, "scripts", "ncert_index.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def book_files(code_field):
    """The corpus chapter files of a books.txt entry, in chapter order ('gegp1+gegp2' -> gegp101..gegp108, gegp201..)."""
    out = []
    for code in code_field.split("+"):
        out += sorted(n[:-5] for n in os.listdir(CORPUS) if n.startswith(code) and n.endswith(".json") and re.match(r"^\d\d$", n[len(code):-5]))
    return out


def title_similarity(a, b):
    from src.services.ncert_corpus import tokens
    ta, tb = set(tokens(a)), set(tokens(b))
    return len(ta & tb) / max(1, len(ta | tb))


def cmd_ground(a):
    from src.services import ncert_corpus as nc
    ni = _ni()
    bands = ni.load_json(os.path.join(ni.SPEC, "bands.json"))
    terms = load_json(os.path.join(DATA, "terms.json"))
    manifest = load_json(MANIFEST)["files"]
    out, report = {}, []
    for book in ni.parse_books():
        if book["count"] == 0:
            continue
        cls, subj = book["class"], book["subject"]
        files = book_files(book["code"])
        if len(files) != book["count"]:
            report.append(f"class {cls} {subj}: books.txt has {book['count']} chapters, the downloaded book has {len(files)}")
            continue
        seeds = ni.parse_seeds(cls, subj)
        group = "maths" if subj == "maths" else "science"
        for (no, title), f in zip(book["chapters"], files):
            ch = load_json(os.path.join(CORPUS, f + ".json"))
            sim = title_similarity(title, ch["title"])
            if sim < 0.34 and title.lower() != ch["title"].lower():
                report.append(f"class {cls} {subj} ch {no}: books.txt title '{title}' vs book '{ch['title']}' (similarity {sim:.2f})")
            for seed in seeds.get(no, []):
                q = " ".join([seed["title"], seed["title"], seed["core"], " ".join(seed["beats"])])
                hits = nc.search(q, files=[f], k=3, current_only=False)
                if not hits:   # very short picture-book chapters: the chapter itself is the section
                    hits = [{"ref": f"{f}#all", "heading": ch["title"], "pages": [1, ch["pages"]], "terms": [], "score": 0.0}]
                best = hits[0]["score"]
                chosen = [h for h in hits if h["score"] >= 0.6 * best][:2] if best else hits[:1]
                kt = []
                for h in chosen:
                    for t in h["terms"]:
                        if t not in kt and len(kt) < 8 and (t in q.lower() or len(kt) < 5):
                            kt.append(t)
                later = []
                if cls < 12:   # depth limit: terms the next classes' books introduce for this same idea
                    for h in nc.search(q, subject=subj if cls >= 11 else None, k=6, min_class=cls + 1, max_class=min(12, cls + 3)):
                        same_idea = set(nc.tokens(h["heading"])) & set(nc.tokens(seed["title"] + " " + seed["core"]))
                        if (group == "maths") != (h["subject"] == "maths") or h["score"] < 0.5 * max(best, 1) or not same_idea:   # only where a later book teaches this same idea
                            continue
                        for t in h["terms"]:
                            first = terms[group].get(t)
                            if first and first > cls and t not in [x["term"] for x in later] and t not in q.lower() and len(later) < 6:
                                later.append({"term": t, "class": first})
                conf = "high" if best >= 12 else "medium" if best >= 5 else "low"
                band = bands["bands"][ni.band_of(cls, bands)]
                out[ni.ground_key(cls, subj, no, seed["title"])] = {
                    "book": {"code": f[:-2], "file": f, "chapter_title": ch["title"], "edition": (manifest.get(f + ".pdf", {}).get("edition") or {}).get("latest_print")},
                    "sections": [{"ref": h["ref"], "heading": h["heading"], "pages": h["pages"]} for h in chosen],
                    "key_terms": kt,
                    "depth": {"class": cls, "age": band["age"],
                              "stay_within": f"Teach at the level of the Class {cls} NCERT book: use its words and examples, and do not bring in ideas from later classes.",
                              "leave_for_later": later},
                    "match": {"score": round(best, 2), "confidence": conf},
                }
    dump_json(os.path.join(DATA, "grounding.json"), {"note": "Made by scripts/ncert_source.py ground from the local NCERT corpus. Each topic: the book section(s) "
                                                     "that teach it, the book's own key terms, and depth limits. No book text.", "topics": dict(sorted(out.items()))})
    conf = Counter(v["match"]["confidence"] for v in out.values())
    print("grounded", len(out), "topics", dict(conf))
    for r in report:
        print("  -", r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["catalog", "fetch", "extract", "index", "ground"])
    ap.add_argument("--code", nargs="*", help="only these book codes (extract)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    {"catalog": cmd_catalog, "fetch": cmd_fetch, "extract": cmd_extract, "index": cmd_index, "ground": cmd_ground}[a.command](a)


if __name__ == "__main__":
    main()
