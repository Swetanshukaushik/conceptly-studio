"""Build, check and summarise the NCERT reel-prompt index (curriculum/ncert).

  venv/bin/python scripts/ncert_index.py build      regenerate every folder, topic.json, prompt.md and index.json from _data + _spec
  venv/bin/python scripts/ncert_index.py check      validate all packs (exit 1 on any problem)
  venv/bin/python scripts/ncert_index.py stats      counts per class and subject

Inputs (edit these, never the generated folders):
  curriculum/ncert/_data/books.txt                      books and chapter titles (see its header for the format)
  curriculum/ncert/_data/seeds/class-NN-<subject>.txt   the topics of each chapter (see the seed format below)
  curriculum/ncert/_spec/models.json, bands.json        generator limits and the visual identity of each age band

Seed format, one chapter block per number:
  [3]
  - Topic title | the one fact the reel must teach | beat one > beat two > beat three | d=45 (optional duration in seconds)
Each beat is one visible thing happening, in plain words. Beats become shots. See curriculum/ncert/README.md.

The generator is deterministic: the same inputs always produce byte-identical files, so a git diff shows exactly what changed.
"""
import argparse
import json
import math
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "curriculum", "ncert")
DATA, SPEC = os.path.join(BASE, "_data"), os.path.join(BASE, "_spec")
BUNDLE = os.path.join(ROOT, "output", "class6_app_bundle.json")
GENERATED_MARK = "_generated"
SHOT_MAX_SEC = 8.0

ROLE_BY_POSITION = ["hook", "demonstration", "cause", "example", "result", "recap"]
CAMERAS = {
    "A": ["slow steady push-in at child eye level", "gentle slow pull-back to show the whole scene"],
    "B": ["smooth slow dolly-in", "gentle orbit around the subject", "slow lateral track", "slow pull-back to show the whole scene"],
    "C": ["slow push-in", "slow lateral track", "macro close-up", "gentle orbit", "slow pull-back to show the whole scene"],
    "D": ["slow orbit that reveals structure", "macro push-in", "cutaway reveal of the inside", "slow lateral track", "slow pull-back to show the whole scene"],
}
CAMERAS["E"] = CAMERAS["D"]
GROUNDING = os.path.join(DATA, "grounding.json")
SECTION_INDEX = os.path.join(DATA, "sections")
MANIFEST = os.path.join(DATA, "sources.json")
SUBJECTS = ("science", "maths", "physics", "chemistry")


def slug(text, limit=48):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower().replace("'", "")).strip("-")
    return s[:limit].rstrip("-") or "x"


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_books():
    """-> list of {class, subject, book, code, count, title_source, chapters: [(no, title)]}"""
    books, cur = [], None
    for raw in open(os.path.join(DATA, "books.txt"), encoding="utf-8"):
        line = raw.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("@"):
            parts = [p.strip() for p in line[1:].split("|")]
            cur = {"class": int(parts[0]), "subject": parts[1], "book": parts[2], "code": parts[3], "count": int(parts[4]),
                   "title_source": parts[5], "chapters": []}
            books.append(cur)
        else:
            no, title = line.split(" ", 1)
            cur["chapters"].append((int(no), title.strip()))
    for b in books:
        assert len(b["chapters"]) == b["count"], f"class {b['class']} {b['subject']}: {len(b['chapters'])} chapters listed, header says {b['count']}"
    return books


def parse_seeds(cls, subject):
    """-> {chapter_no: [{title, core, beats, d}]}"""
    path = os.path.join(DATA, "seeds", f"class-{cls:02d}-{subject}.txt")
    if not os.path.exists(path):
        return {}
    out, chap = {}, None
    for n, raw in enumerate(open(path, encoding="utf-8"), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^\[(\d+)\]$", line)
        if m:
            chap = int(m.group(1))
            out.setdefault(chap, [])
            continue
        if line.startswith("- ") and chap is not None:
            parts = [p.strip() for p in line[2:].split(" | ")]
            if len(parts) < 3:
                raise SystemExit(f"{path}:{n}: a topic needs 'title | core fact | beat > beat > beat'")
            d = next((int(p[2:]) for p in parts[3:] if p.startswith("d=")), None)
            out[chap].append({"title": parts[0], "core": parts[1], "beats": [b.strip() for b in parts[2].split(" > ") if b.strip()], "d": d})
            continue
        raise SystemExit(f"{path}:{n}: cannot read line: {line[:60]}")
    return out


def ground_key(cls, subject, chapter_no, title):
    """Stable key of a topic in _data/grounding.json (independent of the topic's order in its chapter)."""
    return f"c{cls:02d}-{subject}-ch{chapter_no:02d}-{slug(title, 40)}"


def load_grounding():
    return load_json(GROUNDING)["topics"] if os.path.exists(GROUNDING) else {}


def band_of(cls, bands):
    return next(k for k, b in bands["bands"].items() if cls in b["classes"])


def plan_shots(total):
    """Equal shots of at most SHOT_MAX_SEC that add up to the reel length."""
    n = max(1, math.ceil(total / SHOT_MAX_SEC - 1e-9))
    return [round(total / n, 2)] * n


def clip_request(models, name, shot_sec):
    m = models["models"][name]
    options = m.get("clip_sec_options") or [m["clip_sec"]]
    return next((o for o in sorted(options) if o >= shot_sec), max(options))


CAMERA_BY_FRAMING = {"wide establishing view": "slow push-in", "medium shot on the action": "slow lateral track",
                     "close-up on the key detail": "slow macro push-in", "close view of the result": "gentle orbit"}
FRAMINGS = ["wide establishing view", "medium shot on the action", "close-up on the key detail", "close view of the result"]


def storyboard(seed, band, bands, total):
    """One shot per 8 s. Every beat gets at least one shot; a beat that needs more shots is shown again in a different framing, never repeated word for word."""
    shots = plan_shots(total)
    n, beats = len(shots), seed["beats"]
    cams = CAMERAS[band]
    per_beat = [0] * len(beats)
    for i in range(n):
        per_beat[min(len(beats) - 1, i * len(beats) // n)] += 1
    out, i = [], 0
    for bi, count in enumerate(per_beat):
        for k in range(count):
            last_shot = i == n - 1
            framing = "slow pull-back to the whole scene, the result held in view" if last_shot and n > 1 else FRAMINGS[min(k, len(FRAMINGS) - 1)]
            cam = cams[-1] if last_shot and n > 1 else (cams[0] if band == "A" else CAMERA_BY_FRAMING[FRAMINGS[min(k, len(FRAMINGS) - 1)]])
            role = "recap" if last_shot and n > 1 else ("hook" if i == 0 else ("result" if bi == len(beats) - 1 else "demonstration"))
            out.append({"shot": i + 1, "seconds": shots[i], "role": role, "beat": beats[bi], "framing": framing, "camera": cam})
            i += 1
    return out


def subject_rule(subject, bands):
    return bands["maths_rule"] if subject == "maths" else bands["science_rule"]


def prompt_for(model_name, shot, ctx, models):
    """One generator-ready prompt for one shot. Exclusions are written the way each model follows them best."""
    style, cam = ctx["style"], shot["camera"]
    beat = f"{shot['beat'][0].upper()}{shot['beat'][1:]}. Framing: {shot['framing']}"
    cont = " Continue directly from the previous shot with the same scene." if shot["shot"] > 1 else ""
    secs = shot["seconds"]
    clean = "Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere."
    keep = "Keep the same characters, objects, colours and set in every shot."
    if model_name == "flux":
        body = f"{style}. The first frame of this moment: {beat}. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind."
    elif model_name == "omni":
        body = (f"{style}. {beat}. Camera: {cam}.{cont} One continuous take of {secs:g} seconds with no cuts, vertical 9:16. {keep} "
                f"Silent clip: no speech, no music. {clean}")
    elif model_name == "kling":
        body = (f"Style: {style}. Scene and action: {beat}. Camera: {cam}, steady and smooth.{cont} Duration {secs:g} seconds, vertical 9:16, one continuous shot. {keep} "
                f"No sound needed.")
    else:  # seedance
        body = (f"{style}. {beat}. Camera move: {cam}.{cont} Single continuous shot, {secs:g} seconds, vertical 9:16. {keep} "
                f"The frame contains no writing, letters, numerals or logos; all surfaces are plain.")
    limit = models["models"][model_name]["prompt_max_chars"]
    if len(body) > limit:
        raise SystemExit(f"prompt for {model_name} is {len(body)} chars, limit {limit}: shorten the beats of '{ctx['title']}'")
    return body


def build_pack(book, chap, seed, order, band, bands, models, existing, grounding=None):
    total = float(seed["d"] or bands["bands"][band]["duration_sec"])
    b = bands["bands"][band]
    sb = storyboard(seed, band, bands, total)
    ctx = {"style": b["style_anchor"], "title": seed["title"]}
    prompts = {name: [{"shot": s["shot"], "prompt": prompt_for(name, s, ctx, models)} for s in sb] for name in ("flux", "omni", "kling", "seedance")}
    for p, s in zip(prompts["omni"], sb):
        p["clip_request_sec"] = clip_request(models, "omni", s["seconds"])
    for p, s in zip(prompts["kling"], sb):
        p["clip_request_sec"] = clip_request(models, "kling", s["seconds"])
        p["negative_prompt"] = models["negative_default"]
    for p, s in zip(prompts["seedance"], sb):
        p["clip_request_sec"] = clip_request(models, "seedance", s["seconds"])
    words = int(round(total * b["words_per_second"]))
    g = (grounding or {}).get(ground_key(book["class"], book["subject"], chap[0], seed["title"]))
    pack = {
        "id": f"ncert-c{book['class']:02d}-{book['subject']}-ch{chap[0]:02d}-t{order:02d}-{slug(seed['title'], 30)}",
        "status": "prompt_ready",
        "ncert": {"class": book["class"], "subject": book["subject"], "book": book["book"], "book_code": book["code"], "chapter_no": chap[0],
                  "chapter_title": chap[1], "chapter_title_source": book["title_source"],
                  "topic_source": "authored from the chapter title and the book's themes; check against the printed chapter before sign-off"},
        "topic": {"title": seed["title"], "order": order},
        "audience": {"band": band, "age": b["age"]},
        "duration_sec": total,
        "learning": {"core_fact": seed["core"], "must_say": seed["core"], "narration_word_budget": words, "narration_style": b["narration"],
                     "pace": b["pace"], "quiz_brief": "Two multiple-choice questions (options a to d, one correct, a one-line explanation each) that test the core fact and one common mistake."},
        "style_anchor": b["style_anchor"],
        "storyboard": sb,
        "rules": {"subject_rule": subject_rule(book["subject"], bands), "negative_prompt": models["negative_default"],
                  "overlay_hint": "Add every label, numeral, equation and caption in post as overlays; do not ask the video model to draw them."},
        "prompts": prompts,
        "workflow": [
            "1. Flux: render one keyframe per storyboard shot from prompts.flux (9:16). Reject any frame containing writing or a different-looking subject.",
            "2. Pick one video model (omni, kling or seedance). For every shot, give it that shot's keyframe as the first frame and its prompt from prompts.<model>.",
            "3. Request the clip length in clip_request_sec and trim to the shot's seconds. Re-roll a shot that drifts from its keyframe rather than editing the prompt.",
            "4. Write the narration with _spec/master_prompt.md (word budget above), render the voice with the studio voice step, then place the shots on the timeline, add overlays and captions, and export 9:16.",
        ],
        "existing_reel": existing,
    }
    if g:
        pack["ncert"]["topic_source"] = ("authored in our own words, then matched to the NCERT book section(s) in syllabus_context; "
                                         "the section text is served locally at generation time (src/services/ncert_packs.py syllabus_text)")
        pack["syllabus_context"] = dict(g, key_fact=seed["core"])
    return pack


def render_md(pack, models):
    n = pack["ncert"]
    lines = [f"# {pack['topic']['title']}", "",
             f"NCERT Class {n['class']} {n['subject'].title()} | {n['book']} | Chapter {n['chapter_no']}: {n['chapter_title']}",
             f"Reel length {pack['duration_sec']:g} s | {len(pack['storyboard'])} shots | audience age {pack['audience']['age']} | id `{pack['id']}`", ""]
    if pack["existing_reel"]:
        e = pack["existing_reel"]
        lines += [f"Already published as an animated reel: `{e['topicId']}` (see docs/LIVE_CATALOG.md).", ""]
    lines += ["## What the reel must teach", pack["learning"]["core_fact"], ""]
    sc = pack.get("syllabus_context")
    if sc:
        secs = "; ".join(f"{s['ref']} {s['heading']} (pages {s['pages'][0]}-{s['pages'][1]})" for s in sc["sections"])
        lines += ["## Where the book teaches it", f"{sc['book']['chapter_title']} ({sc['book']['code']}, edition printed {sc['book']['edition']}): {secs}. Match: {sc['match']['confidence']}.", ""]
        if sc["key_terms"]:
            lines += [f"Book terms to use: {', '.join(sc['key_terms'])}.", ""]
        lines += [f"Depth: {sc['depth']['stay_within']}" + (f" Leave for later classes: {', '.join(t['term'] + ' (class ' + str(t['class']) + ')' for t in sc['depth']['leave_for_later'])}." if sc['depth']['leave_for_later'] else ""), ""]
    lines += [
              f"Narration: about {pack['learning']['narration_word_budget']} words. {pack['learning']['narration_style']}.", "",
              "## Storyboard", "", "| Shot | Seconds | Role | What happens | Camera |", "| --- | --- | --- | --- | --- |"]
    for s in pack["storyboard"]:
        lines.append(f"| {s['shot']} | {s['seconds']:g} | {s['role']} | {s['beat']} ({s['framing']}) | {s['camera']} |")
    lines += ["", f"Style (identical in every shot): {pack['style_anchor']}", "", f"Rule: {pack['rules']['subject_rule']}", "", "## Workflow"] + pack["workflow"] + [""]
    titles = {"flux": "Flux keyframes (one image per shot)", "omni": "Google Omni (first frame = the Flux keyframe)",
              "kling": "Kling (start image = the Flux keyframe)", "seedance": "Seedance (start image = the Flux keyframe)"}
    for name in ("flux", "omni", "kling", "seedance"):
        lines += [f"## {titles[name]}", ""]
        for p in pack["prompts"][name]:
            extra = f" (clip length to request: {p['clip_request_sec']} s)" if "clip_request_sec" in p else ""
            lines += [f"**Shot {p['shot']}**{extra}", "```text", p["prompt"], "```"]
            if "negative_prompt" in p:
                lines += ["Negative prompt:", "```text", p["negative_prompt"], "```"]
        lines.append("")
    lines += ["## Check each clip before keeping it",
              "- The subject, colours and set match the keyframe and the previous shot.",
              "- Exactly the action in the storyboard happens, once, at a calm speed.",
              "- No writing, numerals, logos or watermarks anywhere in the frame.",
              "- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).", ""]
    return "\n".join(lines)


def existing_reels():
    """Class 6 science reels already published from the studio's own animated pipeline, keyed by (chapter, title)."""
    if not os.path.exists(BUNDLE):
        return {}
    out = {}
    for ch in load_json(BUNDLE)["chapters"]:
        for t in ch["topics"]:
            out[(ch["order"], t["title"].lower())] = {"topicId": t["id"], "reelId": t["reel"]["id"], "tier": "free"}
    return out


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text if text.endswith("\n") else text + "\n")


def build():
    models, bands = load_json(os.path.join(SPEC, "models.json")), load_json(os.path.join(SPEC, "bands.json"))
    books, pub, grounding = parse_books(), existing_reels(), load_grounding()
    for entry in sorted(os.listdir(BASE)):   # regenerate from scratch so removed topics do not linger
        if re.match(r"^class-\d\d$", entry):
            shutil.rmtree(os.path.join(BASE, entry))
    index = {"generated_by": "scripts/ncert_index.py", "classes": {}}
    for book in books:
        cls, subj = book["class"], book["subject"]
        cdir = os.path.join(BASE, f"class-{cls:02d}", subj)
        entry = index["classes"].setdefault(f"{cls:02d}", {}).setdefault(subj, {})
        entry.update({"book": book["book"], "book_code": book["code"], "title_source": book["title_source"], "chapters": []})
        if book["count"] == 0:
            write(os.path.join(cdir, "README.md"), f"# Class {cls} {subj.title()}\n\n{book['book']}.\n\nNo reels are planned for this class and subject from NCERT material. "
                  "Early-years science concepts reappear in Class 3 onwards (The World Around Us) and early maths is covered by Joyful Mathematics.\n")
            continue
        seeds = parse_seeds(cls, subj)
        orphans = set(seeds) - {no for no, _ in book["chapters"]}
        if orphans:
            raise SystemExit(f"class {cls} {subj}: seed chapters {sorted(orphans)} are not in books.txt")
        band = band_of(cls, bands)
        write(os.path.join(cdir, "book.json"), json.dumps({k: book[k] for k in ("class", "subject", "book", "code", "count", "title_source")}, indent=1, ensure_ascii=False))
        for no, title in book["chapters"]:
            cdirname = f"ch{no:02d}-{slug(title)}" if title != "?" else f"ch{no:02d}-title-to-confirm"
            chap_seeds = seeds.get(no, [])
            chapter_entry = {"no": no, "title": title, "folder": f"class-{cls:02d}/{subj}/{cdirname}", "topics": []}
            entry["chapters"].append(chapter_entry)
            write(os.path.join(cdir, cdirname, "chapter.json"), json.dumps(
                {"class": cls, "subject": subj, "chapter_no": no, "title": title, "title_confirmed": title != "?",
                 "topics": [s["title"] for s in chap_seeds]}, indent=1, ensure_ascii=False))
            for order, seed in enumerate(chap_seeds, 1):
                existing = pub.get((no, seed["title"].lower())) if (cls, subj) == (6, "science") else None
                pack = build_pack(book, (no, title), seed, order, band, bands, models, existing, grounding)
                tdir = os.path.join(cdir, cdirname, f"t{order:02d}-{slug(seed['title'], 36)}")
                write(os.path.join(tdir, "topic.json"), json.dumps(pack, indent=1, ensure_ascii=False))
                write(os.path.join(tdir, "prompt.md"), render_md(pack, models))
                chapter_entry["topics"].append({"id": pack["id"], "title": seed["title"], "duration_sec": pack["duration_sec"], "shots": len(pack["storyboard"]),
                                                "path": os.path.relpath(tdir, BASE), "published_as": (existing or {}).get("topicId")})
    write(os.path.join(BASE, "index.json"), json.dumps(index, indent=1, ensure_ascii=False))
    write(os.path.join(BASE, "INDEX.md"), render_index(index))
    print(stats(index))


def render_index(index):
    out = ["# NCERT reel index", "", "Generated by `scripts/ncert_index.py build`. Do not edit.", "",
           "| Class | Subject | Book | Chapters | Topics with prompts | Chapters waiting for a confirmed title |", "| --- | --- | --- | --- | --- | --- |"]
    for cls, subs in sorted(index["classes"].items()):
        for subj, e in sorted(subs.items()):
            chs = e["chapters"]
            out.append(f"| {int(cls)} | {subj} | {e['book']} | {len(chs)} | {sum(len(c['topics']) for c in chs)} | {sum(1 for c in chs if c['title'] == '?')} |")
    out.append("")
    for cls, subs in sorted(index["classes"].items()):
        for subj, e in sorted(subs.items()):
            if not e["chapters"]:
                continue
            out += [f"## Class {int(cls)} {subj.title()}: {e['book']} (chapter titles: {e['title_source']})", ""]
            for c in e["chapters"]:
                out.append(f"- Ch {c['no']}. {'(title to confirm)' if c['title'] == '?' else c['title']}: {len(c['topics'])} topics")
                out += [f"  - {t['title']} ({t['duration_sec']:g} s, {t['shots']} shots) [`{t['path']}`]" for t in c["topics"]]
            out.append("")
    return "\n".join(out)


def stats(index=None):
    index = index or load_json(os.path.join(BASE, "index.json"))
    rows, total_t, total_c, secs = [], 0, 0, 0.0
    for cls, subs in sorted(index["classes"].items()):
        for subj, e in sorted(subs.items()):
            t = sum(len(c["topics"]) for c in e["chapters"])
            total_t += t
            total_c += len(e["chapters"])
            secs += sum(x["duration_sec"] for c in e["chapters"] for x in c["topics"])
            rows.append(f"class {int(cls):2d} {subj:8s} {len(e['chapters']):3d} chapters {t:4d} topics")
    return "\n".join(rows + [f"total: {total_c} chapters, {total_t} topics, {secs / 60:.0f} minutes of reels"])


def check():
    models, bands = load_json(os.path.join(SPEC, "models.json")), load_json(os.path.join(SPEC, "bands.json"))
    lo, hi = models["reel_duration_sec"]["min"], models["reel_duration_sec"]["max"]
    problems, ids, n = [], set(), 0
    for dirpath, _, files in os.walk(BASE):
        if "topic.json" not in files:
            continue
        n += 1
        pack = load_json(os.path.join(dirpath, "topic.json"))
        rel = os.path.relpath(dirpath, BASE)
        if pack["id"] in ids:
            problems.append(f"{rel}: duplicate id {pack['id']}")
        ids.add(pack["id"])
        if not (lo <= pack["duration_sec"] <= hi):
            problems.append(f"{rel}: duration {pack['duration_sec']} outside {lo}-{hi} s")
        total = sum(s["seconds"] for s in pack["storyboard"])
        if abs(total - pack["duration_sec"]) > 0.5:
            problems.append(f"{rel}: shots add up to {total:g} s, not {pack['duration_sec']:g}")
        if any(s["seconds"] > SHOT_MAX_SEC + 0.01 for s in pack["storyboard"]):
            problems.append(f"{rel}: a shot is longer than {SHOT_MAX_SEC:g} s")
        if not pack["learning"]["core_fact"].strip() or len(pack["learning"]["core_fact"]) < 20:
            problems.append(f"{rel}: core fact missing or too short")
        for name, plist in pack["prompts"].items():
            if len(plist) != len(pack["storyboard"]):
                problems.append(f"{rel}: {name} has {len(plist)} prompts for {len(pack['storyboard'])} shots")
            for p in plist:
                if len(p["prompt"]) > models["models"][name]["prompt_max_chars"]:
                    problems.append(f"{rel}: {name} shot {p['shot']} prompt too long")
                if re.search(r"\b(caption|subtitle|write the|text reading|saying)\b", p["prompt"], re.I) and "no writing" not in p["prompt"].lower() and "no text" not in p["prompt"].lower():
                    problems.append(f"{rel}: {name} shot {p['shot']} may ask for text in frame")
        if len(pack["storyboard"]) < 3 and pack["duration_sec"] > 20:
            problems.append(f"{rel}: too few shots")
        sc = pack.get("syllabus_context")
        if os.path.exists(GROUNDING) and not sc:
            problems.append(f"{rel}: not grounded in a book section (run scripts/ncert_source.py ground, then build)")
        if sc:
            idx = section_ids()
            for sec in sc["sections"]:
                f, _, sid = sec["ref"].partition("#")
                if idx and sid != "all" and sid not in idx.get(f, set()):
                    problems.append(f"{rel}: section {sec['ref']} is not in _data/sections")
            if any(len(json.dumps(v, ensure_ascii=False)) > 600 for k, v in sc.items() if k != "depth"):
                problems.append(f"{rel}: syllabus_context holds long text (book text must stay in the local corpus)")
        verbatim = verbatim_overlap(pack)
        if verbatim:
            problems.append(f"{rel}: copies book text word for word: '{verbatim}'")
    problems += check_sources(ids_seen=ids)
    print(f"checked {n} packs")
    for p in problems[:40]:
        print("  -", p)
    if len(problems) > 40:
        print(f"  ... and {len(problems) - 40} more")
    return 0 if not problems else 1


_SECTION_IDS = None


def section_ids():
    """{chapter file: {section ids}} from the committed section index."""
    global _SECTION_IDS
    if _SECTION_IDS is None:
        _SECTION_IDS = {}
        if os.path.isdir(SECTION_INDEX):
            for name in os.listdir(SECTION_INDEX):
                for ch in load_json(os.path.join(SECTION_INDEX, name))["chapters"]:
                    _SECTION_IDS[ch["file"]] = {s["id"] for s in ch["sections"]}
    return _SECTION_IDS


_SHINGLES = None
SHINGLE = 15   # this many words in a row shared with the book counts as copying (shorter runs are standard definitions)


def verbatim_overlap(pack):
    """The first run of SHINGLE words that a pack's own text shares with the NCERT book, if the local corpus is present."""
    global _SHINGLES
    corpus = os.path.join(BASE, "_corpus")
    if not os.path.isdir(corpus):
        return None
    if _SHINGLES is None:
        _SHINGLES = set()
        for name in os.listdir(corpus):
            if name.endswith(".json"):
                for sec in load_json(os.path.join(corpus, name))["sections"]:
                    w = re.findall(r"[a-z0-9]+", sec["text"].lower())
                    _SHINGLES.update(hash(" ".join(w[i:i + SHINGLE])) for i in range(len(w) - SHINGLE + 1))
    text = " ".join([pack["learning"]["core_fact"]] + [s["beat"] for s in pack["storyboard"]])
    w = re.findall(r"[a-z0-9]+", text.lower())
    for i in range(len(w) - SHINGLE + 1):
        if hash(" ".join(w[i:i + SHINGLE])) in _SHINGLES:
            return " ".join(w[i:i + SHINGLE])
    return None


def check_sources(ids_seen=()):
    """The manifest covers every book in books.txt; the grounding has no topics that no longer exist."""
    problems = []
    if not os.path.exists(MANIFEST):
        return ["_data/sources.json missing: run scripts/ncert_source.py fetch"]
    files = load_json(MANIFEST)["files"]
    codes = {r["code"] for r in files.values()}
    for b in parse_books():
        for code in b["code"].split("+"):
            if b["count"] and code not in codes:
                problems.append(f"class {b['class']} {b['subject']}: book {code} is not in _data/sources.json")
        if b["count"] and b["code"] != "-":
            parts = [code for code in b["code"].split("+")]
            n = sum(1 for r in files.values() if r["code"] in parts and r["part"] != "prelims")
            if n != b["count"]:
                problems.append(f"class {b['class']} {b['subject']}: books.txt lists {b['count']} chapters, the manifest has {n} chapter files")
    for name, r in files.items():
        if not re.match(r"^[0-9a-f]{64}$", r.get("sha256", "")) or not r.get("url", "").startswith("https://ncert.nic.in/textbook/pdf/"):
            problems.append(f"sources.json {name}: missing checksum or not an official NCERT URL")
    if os.path.exists(GROUNDING):
        keys = {ground_key(b["class"], b["subject"], no, t["title"]) for b in parse_books() for no, ts in parse_seeds(b["class"], b["subject"]).items() for t in ts}
        stale = set(load_grounding()) - keys
        if stale:
            problems.append(f"_data/grounding.json has {len(stale)} topics that are no longer in the seeds (re-run ground): {sorted(stale)[:3]}")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["build", "check", "stats"])
    a = ap.parse_args()
    if a.command == "build":
        build()
    elif a.command == "stats":
        print(stats())
    else:
        sys.exit(check())


if __name__ == "__main__":
    main()
