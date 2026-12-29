"""Free-tier visual director.

Splits the approved script into beats (deterministically, so narration alignment stays exact), asks the
LLM to design a 3D scene for each beat using the renderer's documented vocabulary, then validates the
plan by dry-running it in the real renderer and asking the LLM to repair anything that fails.
"""
import json
import os
import re
from typing import Any, Dict, List, Optional

from src.models.schemas import ReelGenerationTier, ReelScript, SceneBeat, Storyboard
from src.models.scene3d import ReelVisualPlan
from src.services.config_loader import load_json, load_looks, load_text
from src.services.image_resolver import resolve_images
from src.services.llm_factory import LLMFactory
from src.services import framing, layout_fix, teach
from src.engines.render.tier_free.studio3d_engine import Studio3DEngine


import contextvars  # noqa: E402
_ROUTE: contextvars.ContextVar = contextvars.ContextVar("scene3d_route", default=None)   # the reel being designed (per thread)
_YOUNG: contextvars.ContextVar = contextvars.ContextVar("scene3d_young", default=False)   # Classes 1-3: a cut-off or tiny hero is sent back, not just noted


class Scene3DPlanError(RuntimeError):
    pass


# The youngest viewers (Classes 1 to 3) read a picture only when it is big, simple and countable: what the Class 1 reviews marked down most.
YOUNG_VIEWERS = (
    "YOUNG VIEWERS (this class is 6 to 8 years old): every beat shows ONE small group of big, familiar things filling the middle of "
    "the frame; at most 10 counted things, each one fully in the picture (none cut off at an edge) and big enough to count from a "
    "phone. Use the teaching templates (combine, take_away, compare, share, groups) for every count, add, take-away and comparison, "
    "with count_along: true whenever the narration counts; compare_size for longer/shorter and taller/shorter, position for "
    "inside/outside/on/under/left/right, day_cycle for morning to night, pay for buying with coins, sort for grouping, tens_ones for tens and ones (bundles of ten sticks), picture_graph for "
    "collecting data and picture graphs, seasons for months and seasons, shadow_match for matching things to their shadows. Never "
    "build these from your own boxes. Every number the narration says (a count, a price, a total) must be shown on screen the moment "
    "it is said: a count-along number, a label or exactly that many things. Few "
    "props: a table or mat and the heroes, nothing large (a stall canopy, shelves, a long table) between the camera and them. "
    "Fit the camera to the counted things only. One short label per group, never a label on every item. Albie, when he is in "
    "the beat, does what is said (points at, counts, gives) beside the heroes, never in front of them. Set every beat inside one "
    "real room (look hall_real with set: home_room, market_room, classroom_room or kitchen_room) or a real outdoor look (farm_real, garden_real), "
    "never a flat coloured backdrop or a painted wall of your own. Everything must look REAL, not cartoon: fruit and vegetables "
    "are the props mango and carrot or the scanned food_* models (food_apple_01, food_lime_01, lemon, bananas, sweet_potato, "
    "yellow_onion); classroom things are the props ice_cream_stick, bead_string (the ginladi), diya, slate, ruler, flag_string, rupee_coin; never kenney_* or quaternius_* low-poly models and never coloured spheres.\n\n"
)


class Scene3DDirector:
    @staticmethod
    def split_beats(script: ReelScript, wps: Optional[float] = None) -> List[Dict[str, Any]]:
        """Group sentences into beats sized by config/pacing.json. Never rewrites the narration.
        `wps` overrides the speaking speed for a tier whose voice is slower or faster than the default."""
        pace = load_json("pacing.json")
        wps = wps or pace["words_per_second"]
        lo, target, hi = (pace["beat_seconds"][k] * wps for k in ("min", "target", "max"))
        beats: List[Dict[str, Any]] = []
        cur: List[str] = []; cur_act = 1; cur_title = ""; cur_acts: List[int] = []
        planned = {x.act_number: (getattr(x, "visual_direction", "") or "").strip() for x in script.acts}

        def flush():
            nonlocal cur, cur_acts
            if cur:
                seen = [planned[a] for a in cur_acts if planned.get(a)]   # a beat that spans two acts shows both planned visuals, in order
                beats.append({"text": " ".join(cur), "act": cur_act, "act_title": cur_title, "acts": list(cur_acts), "visual": " Then: ".join(dict.fromkeys(seen))})
                cur, cur_acts = [], []

        for act in script.acts:
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", act.spoken_text.strip()) if s.strip()]
            for sent in sentences:
                words = len(sent.split())
                have = sum(len(c.split()) for c in cur)
                if cur and have >= lo and (have + words > hi or have >= target):
                    flush()
                if not cur:
                    cur_act, cur_title = act.act_number, act.title
                if words > hi:  # very long sentence: split on clause boundaries
                    for part in re.split(r"(?<=[,;:])\s+", sent):
                        have_now = sum(len(c.split()) for c in cur)
                        if cur and have_now >= lo and have_now + len(part.split()) > hi:   # never cut off a fragment shorter than a beat ("However,")
                            flush(); cur_act, cur_title = act.act_number, act.title
                        cur.append(part)
                        cur_acts.extend([act.act_number] if act.act_number not in cur_acts else [])
                else:
                    cur.append(sent)
                    cur_acts.extend([act.act_number] if act.act_number not in cur_acts else [])
            if sum(len(c.split()) for c in cur) >= lo:
                flush()
        flush()
        # Merge a too-short trailing beat into its predecessor
        if len(beats) > 1 and len(beats[-1]["text"].split()) < lo and len(beats[-2]["text"].split()) + len(beats[-1]["text"].split()) <= hi * 1.3:
            tail = beats.pop(); beats[-1]["text"] += " " + tail["text"]
        for b in beats:   # an act told over several beats: each beat shows the next stage of its planned visual, not the same scene again
            same = [x for x in beats if x["acts"] == b["acts"] and len(b["acts"]) == 1]
            if len(same) > 1:
                b["visual_part"] = f"{same.index(b) + 1} of {len(same)}"
        for i, b in enumerate(beats, 1):
            b["beat"] = i
            b["seconds"] = round(len(b["text"].split()) / wps, 1)
        return beats

    @classmethod
    def _system_prompt(cls, pack_name: Optional[str] = None, focus: str = "") -> str:
        """`focus` (topic, narration, visual world): when given, only props and models that fit it are documented in full; the rest are one line each."""
        from src.services.concept_router import get_pack, pack_prompt
        pack = get_pack(pack_name)
        pack_text = pack_prompt(pack_name)
        if pack.get("layout_hint") or pack.get("look_hint"):
            pack_text += f"\nSuggested layout: {pack.get('layout_hint')}; suggested look: {pack.get('look_hint')}. Change them only when the topic clearly needs another."
            if pack.get("look_note"):
                pack_text += f" {pack['look_note']}"
        if "{{CHEM_RECIPES}}" in pack_text:   # worked particle_lab setups (config/chem_recipes.json)
            recipes = load_json("chem_recipes.json")
            pack_text = pack_text.replace("{{CHEM_RECIPES}}", "\n".join(f"- {n}: {r['about']} Hint: {r['hint']}\n  params = {json.dumps(r['params'], separators=(',', ':'))}" for n, r in recipes.items()))
        looks = load_looks()
        look_lines = "\n".join(f"- {n}: {l['description']} Materials: {', '.join(l['materials'])}. Palette names: {', '.join(l['palette'])}." for n, l in looks.items())
        import os
        from src.services.config_loader import CONFIG_DIR
        examples = []
        for path in [os.path.join(CONFIG_DIR, "prompts", "scene3d_example_kit.json")]:   # the kit-first example; the older scene3d_example*.json files are test fixtures
            examples.append(f"Example {len(examples) + 1}:\n" + open(path, encoding="utf-8").read())
        pack_example = os.path.join(CONFIG_DIR, "prompts", "packs", "examples", f"{pack_name}.json") if pack_name else ""
        if pack_example and os.path.exists(pack_example):
            examples.append(f"Example {len(examples) + 1} (a {pack['label']} reel; follow its style closely):\n" + open(pack_example, encoding="utf-8").read())
        example = "\n\n".join(examples)
        return (
            load_text("prompts", "scene3d_director.md")
            .replace("{{PACK}}", pack_text)
            .replace("{{PACK_LABEL}}", pack["label"])
            .replace("{{VOCABULARY}}", cls._manual_text(focus, pack_name or ""))
            .replace("{{PROPS}}", cls._prop_library(focus, pack_name or ""))
            .replace("{{LAYOUTS}}", cls._layouts_text(bool((pack.get("persona") or {}).get("status") == "ready")))
            .replace("{{SIM_RECIPES}}", cls._sim_recipes())
            .replace("{{LOOKS}}", look_lines)
            .replace("{{EXAMPLES}}", example)
        )

    # Specialist object types and scene fields: documented in full only when the topic needs them (one line otherwise).
    _SPECIALIST = {"molecule", "planet", "water", "atmosphere", "vectorfield", "surface", "image", "light", "sim", "sim_accuracy", "shafts", "grass", "dof", "fog", "notToScaleNote"}

    @staticmethod
    def _manual_text(focus: str = "", pack: str = "") -> str:
        """The renderer manual (config/scene_vocabulary.json) as plain lines. With a `focus`, specialist entries the topic does
        not need shrink to their first sentence (the simulator stays in full for physics)."""
        def flat(v: Any) -> str:
            if isinstance(v, dict):
                return "; ".join(f"{k}: {flat(x)}" for k, x in v.items())
            if isinstance(v, list):
                return ", ".join(flat(x) for x in v)
            return str(v)
        out = []
        for sec, body in load_json("scene_vocabulary.json").items():
            out.append(f"[{sec}]")
            if isinstance(body, dict):
                for k, v in body.items():
                    text = v.get("about", "") if isinstance(v, dict) else str(v)
                    if focus and k in Scene3DDirector._SPECIALIST and not (k.startswith("sim") and pack == "physics") \
                            and not Scene3DDirector._relevant(k, text, focus, pack):
                        out.append(f"- {k}: {text.split('. ')[0].rstrip('.')}. (details on request: use it only if the topic needs it)")
                        continue
                    if k == "teach" and isinstance(v, dict):   # the teaching kit: this subject's pieces in full, the rest by name (in `about`)
                        from src.services.teach_kit import MOVES as _KM, PIECE_PACKS
                        keep = PIECE_PACKS.get(pack)
                        if keep:
                            v = {**v, "fields": {f: x for f, x in v.get("fields", {}).items() if f not in _KM or f in keep}}
                    if isinstance(v, dict) and "about" in v:   # an object or overlay type: what it is, then its fields
                        out.append(f"- {k}: {v['about']}" + (f" Fields: {flat(v.get('fields', {}))}" if v.get("fields") else ""))
                    else:
                        out.append(f"- {k}: {flat(v)}")
            else:
                out.append(flat(body))
        return "\n".join(out)

    @classmethod
    def _layouts_text(cls, narrator: bool = False) -> str:
        """Layout manual with the real visible-frame geometry of each layout's 3D window."""
        import glob, math, os
        from src.services.config_loader import CONFIG_DIR
        lines = []
        for path in sorted(p for p in glob.glob(os.path.join(CONFIG_DIR, "layouts", "*.json")) if not p.endswith("_v1.json")):
            lay = load_json("layouts", os.path.basename(path))
            w = lay["window"]; aspect = w["width"] / w["height"]
            k = 2 * math.tan(math.radians(20))  # visible height per unit distance at fov 40
            lines.append(
                f"- {lay['name']}: {lay['description']} The 3D window is {w['width']}x{w['height']} px (width/height = {aspect:.2f}). "
                f"At fov 40 and camera distance d the window shows {k * aspect:.2f}*d units wide by {k:.2f}*d tall. "
                f"{'Cards and tags are placed inside the window. ' if lay['name'] != 'full' else ''}"
                f"{(lay['header'].get('hint') or 'Provide `header`: 1 to 2 short lines of at most 3 words each (the second line is highlighted).') if lay.get('header') else 'No header.'}"
                f"{cls._narrator_note(lay, w) if narrator and lay.get('narrator') else ''}"
            )
        return "\n".join(lines)

    @staticmethod
    def _narrator_note(lay: Dict[str, Any], w: Dict[str, Any]) -> str:
        """A narrator character occupies a lower corner of the 3D window in this reel: tell the director how much to keep free."""
        slot = lay["narrator"]; width = min(0.5, slot["heightFrac"] * w["height"] / 1.25 / w["width"] + slot["marginFrac"])
        height = max(0.1, slot["heightFrac"] + slot["bottomFrac"])
        return (f" A narrator character stands in the lower {slot['side']} corner of the window, about {round(width * 100)}% of its width and "
                f"{round(height * 100)}% of its height. Keep the hero subject, formulas' targets and tags out of that corner."
                " For a beat where walking up to something or pointing at it teaches better than a corner gesture, the narrator can step"
                " into the 3D world instead: add `presenter` to that scene, {\"at\": [x, z] (where he stands on the floor y = 0; he is"
                " 1.7 units tall, so use it only in scenes built at human scale in metres), \"face\": \"camera\" or an object id,"
                " \"moves\": [{\"at\": seconds or {\"word\": ...}, \"walk_to\": [x, z] or an object id},"
                " {\"at\": ..., \"point_at\": an object id, \"until\": ...}, {\"at\": ..., \"face\": \"camera\"},"
                " {\"at\": ..., \"pick_up\": a small object id within arm's reach, \"hand\": \"right\"|\"left\"} (he holds it up to show it and carries it as he walks),"
                " {\"at\": ..., \"put_down\": that id, \"on\": an object id (its top) or [x, y, z]},"
                " {\"at\": ..., \"sit_on\": a chair or bench id, \"height\": seat height in metres (default 0.46), \"until\": ...}]}."
                " Walk him next to an object before picking it up or sitting on it. A scene with a presenter is built at real size:"
                " library models keep their true sizes."
                " He then leaves the corner, is the object id \"presenter\" for camera.fit, and should stand beside (not in front of)"
                " what he shows. Most beats do not need it.")

    @staticmethod
    def _sim_recipes() -> str:
        """Motion-simulator recipes (config/sim_recipes.json): worked `sim` blocks the director can adapt."""
        recipes = load_json("sim_recipes.json")
        return "\n".join(f"- {name}: {r['about']} Hint: {r['hint']}\n  sim = {json.dumps(r['sim'], separators=(',', ':'))}" for name, r in recipes.items())

    @staticmethod
    def _prop_library(focus: str = "", pack: str = "") -> str:
        """Prefab and pose manual, generated from config/props/*.json and config/poses.json. With a `focus` text, props whose name or
        description shares a word with it (plus the always-useful set in pipeline.json director.core_props) get full docs; others one line."""
        import glob, math, os
        from src.services.config_loader import CONFIG_DIR
        lines = []
        for path in sorted(glob.glob(os.path.join(CONFIG_DIR, "props", "*.json"))):
            name = os.path.basename(path)[:-5]
            pf = load_json("props", os.path.basename(path))
            docs = "; ".join(f"{k}: {v}" for k, v in pf.get("params_doc", {}).items())
            framing = ""
            if pf.get("bounds"):
                bw, bh = pf["bounds"]["size"]; cx, cy = pf["bounds"]["center"]
                k = 2 * math.tan(math.radians(20))
                rec = ", ".join(
                    f"{lay['name']}: distance >= {max(bh / k, bw / (k * lay['window']['width'] / lay['window']['height'])) * 1.15:.1f}"
                    for lay in (load_json("layouts", os.path.basename(lp)) for lp in sorted(glob.glob(os.path.join(CONFIG_DIR, "layouts", "*.json"))) if not lp.endswith("_v1.json"))
                )
                framing = f" Extent about {bw} x {bh} units (frame it with camera.fit)."   # camera.fit solves the distance: per-layout distances only cost tokens
            if focus and not Scene3DDirector._relevant(name, pf["about"], focus, pack):
                lines.append(f"- {name}: {pf['about'].split('. ')[0].rstrip('.')}. (default params)")
                continue
            lines.append(f"- {name}: {pf['about']} Params: {docs}{framing}")
        poses = ", ".join(load_json("poses.json").keys())
        return ("\n".join(lines) + f"\nHumanoid poses: {poses}. A pose is animated automatically; combine it with `position` expressions to make the person walk across the scene."
                + Scene3DDirector._model_library(focus, pack))

    _STOP = set("with that this from have each when where which their there them they into onto over under about above below than then also only just very more most some such what your will would could should other these those being been were does used uses using like make makes made show shows shown scene object objects part parts whole full along around between while after before give gives real small large long high left right front back side four five three seven eight nine thirty forty fifty hundred plus times equals because first second next last".split())

    @staticmethod
    def _relevant(name: str, about: str, focus: str, pack: str = "") -> bool:
        import re as _re
        core = set((load_json("pipeline.json").get("director") or {}).get("core_props", []))
        if name in core:
            return True
        stop = Scene3DDirector._STOP
        words = {w for w in _re.findall(r"[a-z]{4,}", (focus + " " + pack).lower()) if w not in stop}
        stems = {w[:5] for w in words}
        mine = [w for w in _re.findall(r"[a-z]{4,}", (name.replace("_", " ") + " " + about.split(". ")[0]).lower()) if w not in stop]
        return any(w in words or w[:5] in stems for w in mine)

    @staticmethod
    def _model_library(focus: str = "", pack: str = "") -> str:
        """Installed real 3D models (config/assets/library.json, files fetched into studio3d/library). Only installed ones are offered."""
        import os
        from src.services.config_loader import CONFIG_DIR
        try:
            lib = load_json("assets", "library.json")
        except FileNotFoundError:
            return ""
        root = os.path.join(os.path.dirname(CONFIG_DIR), "studio3d", "library")
        rows = [m for m in lib.get("models", []) if os.path.exists(os.path.join(root, m["entry"]))]
        if not rows:
            return ""
        out = ["", "", "Model library (object type `model`, field `asset`; real 3D objects, prefer them to primitives for these things; ones marked stylised are clean low-poly models: in one scene keep the same kind of thing in one style; in a photographed look (lab_photoreal, hall_real, the *_real places, outdoor_daylight) use the photoscanned, unmarked model when there is one):"]
        others = []
        for m in rows:
            if focus and not Scene3DDirector._relevant(m["id"], " ".join(m.get("tags", [])) + " " + m["name"], focus, pack):
                others.append(m["id"]); continue
            size = f" real size about {' x '.join(f'{v:g}' for v in m['real_size_m'])} m;" if m.get("real_size_m") else "" if not m.get("real_height_m") else f" about {m['real_height_m']:g} m tall;"
            style = " stylised;" if "stylised" in (m.get("style") or "") else ""
            out.append(f"- {m['id']}: {m['name']};{style}{size} tags: {', '.join(m.get('tags', [])[:3])}")
        if others:
            out.append("- also installed (use only if the narration needs it): " + ", ".join(others))
        return "\n".join(out)

    # Narration words that name an experiment a teaching piece shows correctly (heat creeping along metal, light through glass).
    PIECE_WORDS = {
        "conduction": r"conduct|heat (?:travels|travel|spreads|spread|moves|passes|pass) |handle (?:stays|keeps|remains) cool|good conductor|poor conductor",
        "light_through": r"transparent|translucent|opaque|lets? (?:the )?light (?:in|through|pass)|frosted glass",
    }

    @staticmethod
    def _hero_line(b: Dict[str, Any]) -> str:
        """A beat whose act names a teaching piece gets a plain order to build it with that piece, not by hand."""
        from src.services.teach import MOVES
        m = re.search(r"Hero piece:\s*([a-z_]+)", b.get("visual") or "")
        move = m.group(1) if m and m.group(1) in MOVES else None
        if not move:   # no piece planned by the writer: the narration's own words can still name an experiment a piece shows correctly
            low = (b.get("text") or "").lower()
            move = next((mv for mv, pat in Scene3DDirector.PIECE_WORDS.items() if mv in MOVES and re.search(pat, low)), None)
            if not move:
                return ""
            from src.services.teach_kit import HERO_HINTS
            hint = HERO_HINTS.get(move)
            return (f"\n   REQUIRED: the narration describes what the `teach` piece \"{move}\" shows; build that part of the scene with it "
                    f"(it times and labels the effect correctly and labels itself: do not add your own labels saying the same). Set the world around it."
                    + (f" Tip: {hint}." if hint else ""))
        m = re.match(r"(.*)", move)
        from src.services.teach_kit import HERO_HINTS
        hint = HERO_HINTS.get(m.group(1))
        return (f"\n   REQUIRED: build the hero as a `teach` object with move \"{m.group(1)}\" and the numbers above in its own fields "
                f"(the kit draws it correctly); do not draw it by hand from boxes, surfaces or groups. Set the world around it."
                + (f" Tip: {hint}." if hint else ""))

    @staticmethod
    def _user_prompt(script: ReelScript, subject: str, class_level: Optional[int], exam_type: str, beats: List[Dict[str, Any]]) -> str:
        lines = "\n".join(f"Beat {b['beat']} | act {b['act']} ({b['act_title']}) | ~{b['seconds']}s | \"{b['text']}\""
                          + (f"\n   The writer planned this visual for the act: {b['visual']}"
                             + (f" (this beat is part {b['visual_part']} of the act: show the next stage of that visual, continuing from the previous beat)" if b.get("visual_part") else "")
                             if b.get("visual") else "") + Scene3DDirector._hero_line(b) for b in beats)
        total = sum(b["seconds"] for b in beats)
        return (
            f"Topic: {script.topic_title}\nSubject: {subject} | Class: {class_level or 'general'} | Exam: {exam_type}\n"
            f"Hook: {script.hook}\nKey takeaway: {script.key_takeaway}\nTotal narration: about {total:.0f} seconds in {len(beats)} beats.\n\n"
            + (f"VISUAL WORLD for the whole reel (build every scene inside it, with these recurring objects):\n{script.visual_world}\n\n" if getattr(script, "visual_world", None) else "")
            + (YOUNG_VIEWERS if class_level and int(class_level) <= 3 else "")
            + Scene3DDirector._examples(class_level)
            + f"Design one 3D scene per beat:\n{lines}\n\nWhere the writer planned a visual, build that scene (its objects, motion and the change the viewer should notice) "
            f"unless it cannot be shown with the vocabulary; it is timed to what the narration says."
        )

    # ---------- validation helpers ----------
    SOFT_MARKERS = ("the subject fills only", "behind the narrator's portrait", "should be a plain number or expression, not a list", "Unknown material preset", "Unknown pose", "pop word", "cropped by the edge", "card", "sits on a bright area", "washed out", "entirely out of shot", "overlap each other", "tiny on screen", "too small to read", "faster than its", "accuracy (check)", "no room beside the other labels", "camera.fit: unknown object id")

    @staticmethod
    def _norm(msg: str) -> str:
        return re.sub(r"\d+%", "N%", msg)

    @classmethod
    def _lint_beats(cls, designs: Dict[int, Dict[str, Any]], beats: List[Dict[str, Any]], look: str, layout: str, header: Optional[List[str]]) -> Dict[int, List[str]]:
        """Runs the real renderer over the designs; returns problems grouped by beat (0 = not attributable)."""
        t = 0.0; scenes = []; lines = []
        for b in beats:
            d = dict(designs[b["beat"]]); d.update({"id": f"beat_{b['beat']}", "start": t, "end": t + b["seconds"]}); lines.append((b.get("text", ""), t, t + b["seconds"])); t += b["seconds"]
            scenes.append(d)
        spec = {"version": 1, "look": look, "layout": layout, "header": header or [], "duration": t, "scenes": scenes, "captions": Studio3DEngine.estimate_captions(lines)}
        narrator = Studio3DEngine.narrator_spec(_ROUTE.get())   # the same character the real render gets, so a presenter who walks in is checked as he will be
        if narrator:
            spec["narrator"] = narrator
        out: Dict[int, List[str]] = {}
        try:
            problems = Studio3DEngine.lint(spec)
        except Exception as e:
            problems = [f"renderer lint could not run: {e}"]
        limit = int(load_json("qa.json").get("hard_crop_below_pct", 75))
        for b in beats:   # the narration names a thing the engine can build, so the picture must show one
            problems += [f"scene (beat {b['beat']}): {m}" for m in cls._named_not_shown(b.get("text", ""), designs.get(b["beat"]) or {})]
            problems += [f"SAYS BUT NOT SHOWN (beat {b['beat']}): {m}" for m in cls._numbers_not_shown(b.get("text", ""), designs.get(b["beat"]) or {})]
            problems += [f"scene (beat {b['beat']}): {m}" for m in cls._blown_up(designs.get(b["beat"]) or {})]
            problems += [f"scene (beat {b['beat']}): {m}" for m in cls._fake_kits(designs.get(b["beat"]) or {})]
        for prev, b in zip(beats, beats[1:]):   # a beat that only repeats the last picture teaches nothing new
            if cls._same_picture(designs.get(prev["beat"]) or {}, designs.get(b["beat"]) or {}):
                problems.append(f"SAYS BUT NOT SHOWN (beat {b['beat']}): this beat looks the same as beat {prev['beat']} (same things, same labels, same camera, nothing new happens); show what changes as the narration moves on: a new thing, a move, a count, a closer view")
        for msg in problems:
            m = re.search(r"\(beat (\d+)\)", msg)
            beat = int(m.group(1)) if m else 0
            o = re.search(r'"([^"]+)" is entirely out of shot', msg)
            if o and beat:   # a thing the narration names, built but outside the picture, is as bad as not built
                said = cls._named_tokens(next((b.get("text", "") for b in beats if b["beat"] == beat), ""))
                hit = next((w for w, toks in said if any(tk in o.group(1).lower() for tk in toks)), None)
                if hit and cls._moves_or_leaves(designs.get(beat) or {}, o.group(1)):
                    hit = None   # birds flying away, a ball rolling off: leaving the picture is the point
                if hit:
                    msg = f'NAMED THING NOT IN THE PICTURE (beat {beat}): the narration names "{hit}" and "{o.group(1)}" is built but the camera does not see it; put it in camera.fit or move it next to the subject'
            c = re.search(r'"([^"]+)" is cropped by the edge of the 3D window \((\d+)% visible\)', msg)
            if c and beat in designs and int(c.group(2)) < limit and cls._is_text_object(designs[beat], c.group(1)):
                msg = f"TEXT CUT OFF (or a person): {msg}"
            if _YOUNG.get() and beat in designs:   # young viewers: a hero cut by the frame edge or too small to count is a failed picture
                foc = {str(x) for x in ([designs[beat].get("focus")] if isinstance(designs[beat].get("focus"), str) else (designs[beat].get("focus") or []))}
                foc |= {str(x) for x in (((designs[beat].get("camera") or {}).get("fit")) or []) if isinstance(x, str)}
                if c and int(c.group(2)) < 90 and (c.group(1) in foc or any(c.group(1).startswith(f + "_") for f in foc)):
                    msg = f"HERO CUT OFF (young viewers need every counted thing whole): {msg}"
                elif "the focus is tiny on screen" in msg:
                    msg = f"HERO TOO SMALL (young viewers): {msg}"
            key = cls._norm(msg)
            if key not in [cls._norm(x) for x in out.get(beat, [])]:
                out.setdefault(beat, []).append(msg)
        return out

    # Concrete things a narration names that the engine can always build (a library model, a prop or a teach piece): animals,
    # small creatures and lab or science apparatus. Abstract or everywhere things (sun, water, light, air) are left out on purpose.
    NAMED_THINGS = {
        "cat": "cat", "cow": "cow", "dog": "dog", "eagle": "eagle", "horse": "horse", "pig": "pig", "sheep": "sheep", "zebra": "zebra", "wolf": "wolf",
        "ant": "ant", "bee": "bee", "butterfly": "butterfly", "grasshopper": "grasshopper", "spider": "spider", "frog": "frog", "tadpole": "tadpole",
        "fish": "fish|piranha", "bird": "bird|eagle|sparrow|crow|parrot", "snail": "snail", "earthworm": "earthworm|worm", "insect": "ant|bee|butterfly|grasshopper|insect",
        "beaker": "beaker|glass|jar|vessel", "test tube": "test_tube|test tube|vessel", "flask": "flask|vessel", "seedling": "plant|seedling|sprout", "funnel": "funnel|filter", "thermometer": "thermometer", "magnet": "magnet", "compass": "compass", "candle": "candle", "lens": "lens", "prism": "prism", "mirror": "mirror",
        "battery": "battery|cell|circuit", "bulb": "bulb|lamp|circuit", "microscope": "microscope", "magnifying glass": "magnif", "filter paper": "filter|paper",
    }

    @staticmethod
    def _as_written(design: Dict[str, Any]) -> Dict[str, Any]:
        """The design as the designer wrote it: each staged teaching piece back to its short `teach` object, so a repair
        edits the piece's fields instead of copying (and losing) dozens of staged parts."""
        if not isinstance(design, dict):
            return design
        out = dict(design)
        out["objects"] = [dict(o["_teach"]) if isinstance(o, dict) and isinstance(o.get("_teach"), dict) else o for o in design.get("objects") or []]
        return {k: v for k, v in out.items() if not str(k).startswith("_")}

    @staticmethod
    def _fake_kits(design: Dict[str, Any]) -> List[str]:
        """A group that names a teaching piece (`kit`) but was written by hand stages nothing of it (a blank board, no things)."""
        return [f'"{o.get("id")}" names the teaching piece "{o.get("kit")}" but was written by hand, so it shows almost nothing: write it as {{"type": "teach", "move": "{str(o.get("kit")).split()[0]}", ...its fields}}'
                for o in design.get("objects") or [] if isinstance(o, dict) and o.get("type") == "group" and o.get("kit") and not o.get("_teach") and len(o.get("children") or []) <= 2]

    @staticmethod
    def _blown_up(design: Dict[str, Any]) -> List[str]:
        """Real things drawn many times their size: counted copies (lemons, sticks) enlarged melt into one giant blob, and a
        4x table dwarfs the room. Things to count stay near real size; the camera comes closer instead."""
        out: List[str] = []

        def k(o: Dict[str, Any]) -> float:
            v = o.get("scale")
            if isinstance(v, (int, float)):
                return float(v)
            if isinstance(v, list) and v and all(isinstance(x, (int, float)) for x in v):
                return float(max(v))
            return 1.0

        def walk(objs: List[Any], counted: bool) -> None:
            for o in objs or []:
                if not isinstance(o, dict):
                    continue
                many = counted or int(o.get("repeat") or 1) >= 3
                if o.get("type") in ("model", "prop"):
                    f = k(o); lim = 1.6 if many else 4.0
                    if f > lim:
                        what = "one of a set to count" if many else "a real thing"
                        out.append(f'"{o.get("id") or o.get("asset") or o.get("prefab")}" is drawn {f:g}x its real size ({what}; at most {lim:g}x): keep it near real size and bring the camera closer, or space the copies apart')
                walk(o.get("children") or [], many)

        walk(design.get("objects") or [], False)
        return out[:3]

    @staticmethod
    def _same_picture(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        """Two consecutive designs that would look alike: nearly the same top-level things and label texts, the same camera
        subjects, and nothing in the second appears, moves or is a teaching piece."""
        def sig(d):
            out = set()
            for o in d.get("objects") or []:
                if isinstance(o, dict):
                    out.add((o.get("type"), o.get("prefab") or o.get("asset") or o.get("move") or o.get("text") or o.get("id")))
            return out
        sa, sb = sig(a), sig(b)
        if not sa or not sb:
            return False
        jac = len(sa & sb) / len(sa | sb)
        cam = lambda d: json.dumps((d.get("camera") or {}).get("fit"), sort_keys=True)
        key = lambda o: (o.get("type"), o.get("prefab") or o.get("asset") or o.get("move") or o.get("text") or o.get("id"))
        acts = any(isinstance(o, dict) and (o.get("do") or o.get("path") or (key(o) not in sa and (o.get("appear") or o.get("type") in ("teach", "label"))))
                   for o in b.get("objects") or [])   # something new comes in, or something moves
        return jac >= 0.8 and cam(a) == cam(b) and not acts

    @staticmethod
    def _moves_or_leaves(design: Dict[str, Any], oid: str) -> bool:
        """True when the object (or the group it belongs to) moves, follows a path or vanishes during the beat."""
        def walk(objs, moving_parent=False):
            for o in objs or []:
                mv = moving_parent or bool(o.get("path") or o.get("do") or o.get("vanish") or o.get("visible") is not None
                                           or any(isinstance(v, str) for v in (o.get("position") or [])))
                if o.get("id") == oid:
                    return mv
                r = walk(o.get("children"), mv)
                if r is not None:
                    return r
            return None
        return bool(walk(design.get("objects")))

    @classmethod
    def _named_tokens(cls, text: str) -> List[tuple]:
        low = " " + re.sub(r"[^a-z ]", " ", (text or "").lower()) + " "
        return [(w, m.split("|")) for w, m in cls.NAMED_THINGS.items() if re.search(rf" {w}(s|es)? ", low)]

    @classmethod
    def _named_not_shown(cls, text: str, design: Dict[str, Any]) -> List[str]:
        """Things the beat's narration names (from NAMED_THINGS) that no object in its design is: ids, models, props, kit pieces and label text are searched."""
        low = " " + re.sub(r"[^a-z ]", " ", (text or "").lower()) + " "
        hay = json.dumps(design.get("objects") or [], ensure_ascii=False).lower()
        out = []
        for word, match in cls.NAMED_THINGS.items():
            if not re.search(rf" {word}(s|es)? ", low):
                continue
            if any(m in hay for m in match.split("|")):
                continue
            out.append(f'MISSING KEY VISUAL "{word}": the narration names \"{word}\" but nothing in the scene shows it; build it (a library model, a prop or a teach piece such as creature, vessel, thermometer or plant)')
        return out

    @classmethod
    def _recipe_system_prompt(cls) -> str:
        from src.services import recipes
        sims = "\n".join(f"- {n}: {r['about']}" for n, r in load_json("sim_recipes.json").items())
        labs = "\n".join(f"- {n}: {r['about']}" for n, r in load_json("chem_recipes.json").items())
        return (load_text("prompts", "scene3d_recipe_director.md").replace("{{RECIPES}}", "\n".join(f"- {n}: {d}" for n, d in recipes.DOCS.items()))
                .replace("{{SIM}}", sims).replace("{{LAB}}", labs))

    @classmethod
    def _recipe_plan(cls, script: ReelScript, subject: str, class_level: Optional[int], exam_type: str, beats: List[Dict[str, Any]], route: Dict[str, Any],
                     tier: ReelGenerationTier, provider: str, extra: str = "") -> Optional[ReelVisualPlan]:
        """Recipe-first design: one small call picks a recipe and parameters per beat, code builds the scenes, and only beats no recipe fits go to the full designer.
        Returns None (so the full designer runs for the whole reel) when the compact answer is unusable. Never raises."""
        from src.models.scene3d import SceneDirection
        from src.services import recipes
        try:
            compact = LLMFactory.generate_json(system_prompt=cls._recipe_system_prompt(), user_prompt=cls._user_prompt(script, subject, class_level, exam_type, beats) + extra,
                                               response_model=recipes.CompactPlan, tier=tier, provider=provider, profile="director_compact")
            by_beat = {c.beat: c for c in compact.scenes}
            built: Dict[int, Dict[str, Any]] = {}
            for b in beats:
                spec = by_beat.get(b["beat"])
                scene = recipes.compile_scene(spec) if spec else None
                if scene is not None:
                    built[b["beat"]] = scene
            mode = load_json("pipeline.json").get("director_mode", "full")
            missing = [b for b in beats if b["beat"] not in built]
            if missing and mode == "recipe":
                return None
            if len(built) * 2 < len(beats):   # the recipes cover under half: the full designer will do better with the whole reel in view
                return None
            header = compact.header or [w.upper() for w in script.topic_title.split()[:2]]
            look = compact.look if compact.look in load_looks() else load_looks().__iter__().__next__()
            if missing:
                jobs = [{"beat": b, "current": {"beat": b["beat"], "intent": "", "staging": "", "camera": {"position": [0, 2, 10], "target": [0, 1, 0]}, "objects": [], "overlays": []},
                         "instruction": "No design exists yet: design this beat from scratch following the rules."} for b in missing]
                built.update(cls._redesign_beats(script.topic_title, jobs, look, compact.layout, header, tier, provider, route["pack"]))
            scenes = [SceneDirection.model_validate({**built[b["beat"]], "beat": b["beat"]}) for b in beats]
            return ReelVisualPlan(look=look, layout=compact.layout, header=header, scenes=scenes)
        except Exception as e:
            print(f"⚠️ recipe designer unusable ({type(e).__name__}); using the full designer")
            return None

    @classmethod
    def _autofix(cls, designs: Dict[int, Dict[str, Any]], beats: List[Dict[str, Any]], plan: Any, report: Dict[int, List[str]]) -> Dict[int, List[str]]:
        """Applies layout_fix to the beats the renderer flagged, keeps a fix only when the re-check shows fewer problems, and returns the new report.
        Free: the check is the same local renderer lint. Controlled by qa.json `autofix_passes` (0 turns it off)."""
        passes = int(load_json("qa.json").get("autofix_passes", 2))
        for _ in range(passes):
            changed = False
            for b, msgs in list(report.items()):
                real = [m for m in msgs if not layout_fix.ignorable(m)]
                if not real or b not in designs:
                    continue
                new, done = layout_fix.apply_fixes(designs[b], real)
                if not done:
                    continue
                trial = dict(designs); trial[b] = new
                after = cls._lint_beats(trial, beats, plan.look, plan.layout, plan.header).get(b, [])
                if len([m for m in after if not layout_fix.ignorable(m)]) < len(real) and not any(not cls._is_soft(m) for m in after):
                    designs[b] = new; changed = True
            report = cls._lint_beats(designs, beats, plan.look, plan.layout, plan.header)
            if not changed:
                break
        return report

    LAB_FIXED = ("a", "b", "c", "d", "nA", "nB", "nC", "nD", "cA", "cB", "cC", "cD", "lA", "lB", "lC", "lD", "rA", "rB", "rC", "rD", "maxN", "rc", "h0")

    @classmethod
    def _prepare(cls, designs: Dict[int, Dict[str, Any]], beats: Optional[List[Dict[str, Any]]] = None) -> None:
        """Code-side composition before any check: one lab per reel, labels pinned to their objects, cameras fitted to the subjects."""
        for b in beats or []:   # effect pieces fit their change into the beat's own length
            if b.get("beat") in designs and b.get("seconds"):
                designs[b["beat"]]["_seconds"] = float(b["seconds"])
        cls._unify_labs(designs)
        for b, d in designs.items():   # teaching templates become real staged objects before anything is checked
            cls._drop_clashing_props(d)
            for p in teach.expand(d):
                print(f"⚠️ beat {b}: {p}")
        if load_json("pipeline.json").get("director", {}).get("auto_framing", True):
            for d in designs.values():
                framing.normalize(d)

    @staticmethod
    def _drop_clashing_props(d: Dict[str, Any]) -> None:
        """An angle piece that draws its own clock replaces any clock model in the beat (a model's hands are fixed at one time,
        so two faces would show two different times); everything that named the model now names the piece."""
        objs = d.get("objects") or []
        clocks = [o for o in objs if isinstance(o, dict) and o.get("type") == "teach" and o.get("move") == "angle"
                  and (o.get("clock") or (o.get("params") or {}).get("clock") or (o.get("angle") or {}).get("clock"))]
        if not clocks:
            return
        gone = {o.get("id") for o in objs if isinstance(o, dict) and o.get("type") in ("model", "prop")
                and "clock" in str(o.get("asset") or o.get("prefab") or o.get("id") or "").lower()} - {None}
        if not gone:
            return
        to = clocks[0]["id"]
        d["objects"] = [o for o in objs if not (isinstance(o, dict) and o.get("id") in gone)
                        and not (isinstance(o, dict) and o.get("type") == "label" and o.get("pin") in gone and not o.get("text"))]
        for o in d["objects"]:
            if isinstance(o, dict) and o.get("pin") in gone:
                o["pin"] = to
        swap = lambda ids: list(dict.fromkeys(to if i in gone else i for i in ids))
        if isinstance(d.get("focus"), list):
            d["focus"] = swap(d["focus"])
        if isinstance((d.get("camera") or {}).get("fit"), list):
            d["camera"]["fit"] = swap(d["camera"]["fit"])
        for m in d.get("must_show") or []:
            if isinstance(m, dict) and isinstance(m.get("ids"), list):
                m["ids"] = swap(m["ids"])

    @classmethod
    def _unify_labs(cls, designs: Dict[int, Dict[str, Any]]) -> None:
        """The same particle_lab across scenes is one experiment: reaction, reference counts, colours and legend are fixed by
        its first appearance; scenes may only change what is being done to it (vol, dA..dD, Kt, spd, gauge)."""
        first: Dict[str, Dict[str, Any]] = {}
        for beat in sorted(designs):
            for o in designs[beat].get("objects", []):
                if o.get("prefab") != "particle_lab":
                    continue
                params = o.setdefault("params", {})
                ref = first.setdefault(o.get("id") or "lab", {k: params[k] for k in cls.LAB_FIXED if k in params})
                for k in cls.LAB_FIXED:
                    if k in ref:
                        params[k] = ref[k]
                    else:
                        params.pop(k, None)

    @staticmethod
    def _is_text_object(design: Dict[str, Any], oid: str) -> bool:
        """True when the object with this id must be fully visible: words or numbers (a label, any object with text) or a person."""
        stack = list(design.get("objects") or [])
        while stack:
            o = stack.pop()
            if not isinstance(o, dict):
                continue
            if o.get("id") == oid:   # words, numbers and people must be fully in frame; set pieces may run off it
                return o.get("type") == "label" or bool(o.get("text")) or (o.get("type") == "prop" and o.get("prefab") in ("humanoid", "narrator", "mascot_m"))
            stack += list(o.get("children") or []) + list(o.get("objects") or [])
        return False

    @staticmethod
    def _is_must_show(msg: str) -> bool:
        return "MISSING KEY VISUAL" in msg or msg.startswith("SAYS BUT NOT SHOWN")

    _UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
    _TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}

    @classmethod
    def _spoken_numbers(cls, text: str) -> List[tuple]:
        """Numbers the narration says, as (words, value): digits, number words to 99, "forty-three", "a hundred". "one" alone is left out (this one, one day)."""
        low = re.sub(r"[^a-z0-9₹ -]", " ", (text or "").lower()).replace("-", " ")
        toks, out, i = low.split(), [], 0
        while i < len(toks):
            w = toks[i].lstrip("₹")
            if w.isdigit():
                out.append((toks[i], int(w))); i += 1; continue
            if w in cls._TENS:
                v, said = cls._TENS[w], w
                if i + 1 < len(toks) and toks[i + 1] in cls._UNITS and 0 < cls._UNITS[toks[i + 1]] < 10:
                    v += cls._UNITS[toks[i + 1]]; said += " " + toks[i + 1]; i += 1
                out.append((said, v)); i += 1; continue
            if w == "hundred":
                out.append((w, 100)); i += 1; continue
            if w in cls._UNITS and w not in ("zero", "one"):
                out.append((w, cls._UNITS[w]))
            i += 1
        return out

    @classmethod
    def _numbers_not_shown(cls, text: str, design: Dict[str, Any]) -> List[str]:
        """A number the narration says (a count, a price, a total) that the picture never shows: no label, card or count-along number
        with it, and no group of exactly that many alike things. Young viewers check the words against the screen."""
        said = cls._spoken_numbers(text)
        if not said:
            return []
        shown, kinds = set(), {}
        def walk(objs):
            for o in objs or []:
                if not isinstance(o, dict):
                    continue
                for k in ("text", "label", "title", "value"):
                    if isinstance(o.get(k), (str, int, float)):
                        shown.update(int(x) for x in re.findall(r"\d+", str(o[k])))
                rep = o.get("repeat")
                n = int(rep.get("count", 0)) if isinstance(rep, dict) and str(rep.get("count", "")).isdigit() else int(rep) if isinstance(rep, int) else 1
                key = o.get("prefab") or o.get("model") or (o.get("type") if o.get("type") not in ("group", "label", "box") else None)
                if key:
                    kinds[key] = kinds.get(key, 0) + max(1, n)
                if n > 1:
                    shown.add(n)
                if o.get("type") == "teach":   # the piece lays out exactly these many things
                    for k, v in o.items():
                        if k in ("count", "per", "take", "plates", "rows", "total", "left", "price", "pay", "n", "a", "b") and isinstance(v, int):
                            shown.add(v)
                    for side in ("left", "right", "groups", "items", "sides"):
                        for g in (o.get(side) if isinstance(o.get(side), list) else [o.get(side)] if isinstance(o.get(side), dict) else []):
                            if isinstance(g, dict) and isinstance(g.get("count"), int):
                                shown.add(g["count"])
                    if o.get("move") == "take_away" and isinstance(o.get("count"), int) and isinstance(o.get("take"), int):
                        shown.add(o["count"] - o["take"])
                walk(o.get("children"))
        walk(design.get("objects"))
        for ov in design.get("overlays") or []:
            if isinstance(ov, dict):
                shown.update(int(x) for x in re.findall(r"\d+", json.dumps({k: v for k, v in ov.items() if k in ("text", "lines", "question", "options", "value", "to")}, ensure_ascii=False)))
        shown.update(kinds.values())
        missing = list(dict.fromkeys(w for w, v in said if v not in shown))
        return [f'the narration says "{", ".join(missing)}" but no label, card, count-along number or group of exactly that many things shows it; show each number the moment it is said'] if missing else []



    @staticmethod
    def _examples(class_level: Any) -> str:
        """Up to two of the best-reviewed beats of this class band (config/knowledge/design_examples.json, built by
        scripts/build_examples.py from beats scoring 8+), shown as worked examples. Empty until such beats exist."""
        try:
            c = int(class_level)
        except (TypeError, ValueError):
            return ""
        band = next((b for b, (lo, hi) in {"1-3": (1, 3), "4-5": (4, 5), "6-8": (6, 8), "9-12": (9, 12)}.items() if lo <= c <= hi), None)
        ex = ((load_json("knowledge/design_examples.json") or {}).get(band) or [])[:2] if band else []
        if not ex:
            return ""
        return ("WORKED EXAMPLES (beats that reviewers scored highest for this age; copy what makes them work, not their topic):\n"
                + "\n".join(f'- "{e["narration"]}" (score {e["score"]}): {json.dumps(e["design"], ensure_ascii=False, separators=(",", ":"))}' for e in ex) + "\n\n")

    YOUNG_ROOMS = (("market_room", r"\b(shop|market|mela|stall|buy|sell|price|rupee|money|coin|spend|cost|vegetable|fruit|mango)"),
                   ("classroom_room", r"\b(school|class|teacher|student|blackboard|chalk)"),
                   ("kitchen_room", r"\b(kitchen|cook|roti|plate|bowl|eat|food|biscuit)"))

    NUMBER_WORDS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")

    @classmethod
    def _counts_aloud(cls, text: str) -> bool:
        """The narration counts things: two or more number words (or digits), or the word count/counting with a number."""
        words = re.findall(r"[a-z]+|\d+", text.lower())
        nums = [w for w in words if w in cls.NUMBER_WORDS or (w.isdigit() and 0 < int(w) <= 20)]
        return len(nums) >= 2 or (bool(nums) and any(w.startswith("count") for w in words))

    @classmethod
    def _young_world(cls, plan: Any, designs: Dict[int, Dict[str, Any]], text: str) -> None:
        """Classes 1-3: a real, photographed-light room for every indoor beat (hall_real with the room kit as its `set`: the designer's
        own room, else one picked from the story: market, classroom, kitchen, else a home), never an empty backdrop. A real outdoor
        look the designer chose (a farm, a park, a lake) is kept as it is."""
        outdoor = str(plan.look).endswith("_real") and plan.look != "hall_real"
        if not outdoor:
            plan.look = "hall_real"
        rooms = [o.get("prefab") for d in designs.values() for o in d.get("objects") or [] if isinstance(o, dict) and str(o.get("prefab", "")).endswith("_room")]
        rooms += [d.get("set") for d in designs.values() if isinstance(d.get("set"), str) and d.get("set").endswith("_room")]
        room = None if outdoor else rooms[0] if rooms else next((r for r, pat in cls.YOUNG_ROOMS if re.search(pat, text.lower())), "home_room")
        counting = {"combine", "take_away", "groups", "share", "compare", "pay", "sort"}
        for d in designs.values():
            if room and not any(isinstance(o, dict) and str(o.get("prefab", "")).endswith("_room") for o in d.get("objects") or []):
                d.setdefault("set", room)
            if any(isinstance(o, dict) and o.get("type") == "teach" and o.get("move") in counting for o in d.get("objects") or []):
                d.setdefault("camera", {}).setdefault("people", False)   # frame the counted things; people may run off the edge

    @classmethod
    def _is_soft(cls, msg: str) -> bool:
        if msg.startswith("TEXT CUT OFF") or msg.startswith("HERO "):   # cut-off words or numbers (the half-hidden "30") must be fixed; set pieces may run off the frame
            return False
        return any(k in msg for k in cls.SOFT_MARKERS)

    @classmethod
    def _redesign_beats(
        cls, topic_title: str, jobs: List[Dict[str, Any]], look: str, layout: str, header: Optional[List[str]],
        tier: ReelGenerationTier, provider: str, pack: Optional[str] = None, profile: str = "director_repair", world: Optional[str] = None,
    ) -> Dict[int, Dict[str, Any]]:
        """ONE LLM call that re-designs several beats. jobs: [{beat: {beat, text, seconds}, current, instruction}]. `profile` picks the model chain:
        the cheap repair chain by default, the full designer's when the cheap one could not fix a hard problem."""
        blocks = "\n\n".join(
            f"Beat {j['beat']['beat']} | ~{j['beat']['seconds']}s | \"{j['beat']['text']}\"\nWhat must change: {j['instruction']}\nThe current design:\n{json.dumps(cls._as_written(j['current']))}"
            for j in jobs
        )
        user = (
            f"Topic: {topic_title}\nUse the look \"{look}\" and the layout \"{layout}\"" + (f" with header {header}" if header else "") + ".\n\n"
            + (f"Keep every scene inside the reel's visual world, with its recurring objects in the same places: {world}\n\n" if world else "") +
            f"Re-design ONLY these {len(jobs)} beat(s). Return `scenes` with exactly one entry per listed beat, and repeat look, layout and header unchanged.\n\n{blocks}"
        )
        plan = LLMFactory.generate_json(system_prompt=cls._system_prompt(pack, focus=topic_title + " " + (world or "") + " " + blocks[:4000]), user_prompt=user, response_model=ReelVisualPlan, tier=tier, provider=provider, profile=profile)   # a fix-these-beats call: the cheaper model first, the full one only if it fails
        got = {sc.beat: sc.model_dump(exclude_none=True) for sc in plan.scenes}
        missing = [j["beat"]["beat"] for j in jobs if j["beat"]["beat"] not in got]
        if missing:
            raise Scene3DPlanError(f"re-design returned no scene for beats {missing}")
        return {j["beat"]["beat"]: got[j["beat"]["beat"]] for j in jobs}

    @classmethod
    def _redesign_beat(
        cls, topic_title: str, beat: Dict[str, Any], current: Dict[str, Any], look: str, layout: str, header: Optional[List[str]],
        instruction: str, tier: ReelGenerationTier, provider: str, pack: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Single-beat wrapper (Gate 1 re-roll)."""
        return cls._redesign_beats(topic_title, [{"beat": beat, "current": current, "instruction": instruction}], look, layout, header, tier, provider, pack)[beat["beat"]]

    @classmethod
    def direct_storyboard(
        cls,
        script: ReelScript,
        subject: str,
        class_level: Optional[int],
        exam_type: str,
        assets_dir: str,
        tier: ReelGenerationTier = ReelGenerationTier.FREE,
        provider: str = "AUTO",
        route: Optional[Dict[str, Any]] = None,
        look: Optional[str] = None,
        beats: Optional[List[Dict[str, Any]]] = None,
    ) -> Storyboard:
        """`beats`: design these beats instead of splitting the script (a live reel's own beats, so new scenes fit its recorded voice)."""
        if route is None:
            from src.services.concept_router import route as route_topic
            route = route_topic(subject, script.topic_title, tier=tier, provider=provider)
        _ROUTE.set(route)
        _YOUNG.set(bool(class_level) and int(class_level) <= 3)
        beats = beats or cls.split_beats(script)
        if not beats:
            raise Scene3DPlanError("Script has no narration to visualise.")
        world = getattr(script, "visual_world", None)
        system = cls._system_prompt(route["pack"], focus=" ".join([script.topic_title, world or "", script.key_takeaway] + [b["text"] + " " + b.get("visual", "") for b in beats]))
        looks_all = load_looks(); look = look if look in looks_all else None   # the creator's chosen visual world, if any
        extra = (f"\n\nThe creator chose the look \"{look}\" for every scene: {looks_all[look].get('description') or looks_all[look].get('about', '')} Design each scene to suit it."
                 if look else "")
        user = cls._user_prompt(script, subject, class_level, exam_type, beats) + extra
        plan = None
        if load_json("pipeline.json").get("director_mode", "full") in ("hybrid", "recipe"):
            plan = cls._recipe_plan(script, subject, class_level, exam_type, beats, route, tier, provider, extra=extra)   # a tenth of the output tokens; None falls back to the full designer
        if plan is None:
            plan = LLMFactory.generate_json(system_prompt=system, user_prompt=user, response_model=ReelVisualPlan, tier=tier, provider=provider, profile="director")
        if look:
            plan.look = look

        # Whole-plan structure check (look exists, every beat covered once); one whole-plan repair if it fails
        looks = load_looks(); want = [b["beat"] for b in beats]
        physics = bool(route.get("requires_sim"))
        physics_prefabs = {"pulley_fixed", "pulley_compound", "graph", "pulley_wheel"}
        def structure(p: ReelVisualPlan) -> List[str]:
            out = []
            if p.look not in looks:
                out.append(f"Unknown look '{p.look}'. Available: {', '.join(looks)}")
            if sorted(s.beat for s in p.scenes) != want:
                out.append(f"scenes must cover beats {want} exactly once each; got {sorted(s.beat for s in p.scenes)}")
            order = sorted(p.scenes, key=lambda s: s.beat)
            whats = lambda s: sorted(str(m.get("what", "")).strip().lower() for m in (s.must_show or []) if isinstance(m, dict))
            same = [b.beat for a, b in zip(order, order[1:]) if whats(a) and whats(a) == whats(b)]
            if same:
                out.append(f"continuity: beats {same} promise exactly the same visuals as the beat before them: every beat must show a new state of the heroes (a new cut, colour, count, position or reading)")
            if len(order) >= 4:
                kinds = lambda s: {str(o.model_extra.get("asset") or o.model_extra.get("prefab") or o.model_extra.get("move") or "") for o in s.objects} - {""}
                if kinds(order[0]) and not (kinds(order[0]) & kinds(order[-1])):
                    out.append(f"continuity: the last beat ({order[-1].beat}) keeps none of the opening's people or objects; bring the opening's heroes back for the payoff")
            from src.services.teach import MOVES as _MOVES
            seen_acts, missing = set(), []
            by_beat = {s.beat: s for s in p.scenes}
            for bt in beats:   # the script's hero piece (writer v2 "Hero piece: <move>: ...") must be built, with the teaching kit, in the act's first beat
                m = re.search(r"Hero piece:\s*([a-z_]+)", bt.get("visual") or "")
                if not m or m.group(1) not in _MOVES or bt["act"] in seen_acts:
                    continue
                seen_acts.add(bt["act"]); sc = by_beat.get(bt["beat"])
                if sc and not any(o.type == "teach" and (o.model_extra or {}).get("move") == m.group(1) for o in sc.objects):
                    from src.services.teach_kit import HERO_HINTS
                    missing.append(f"beat {bt['beat']} needs teach move {m.group(1)}" + (f" ({HERO_HINTS[m.group(1)]})" if m.group(1) in HERO_HINTS else ""))
            if missing:
                out.append("hero piece: the script names a teaching piece these beats are built on, but the design does not use it: " + "; ".join(missing)
                           + ". Build it as a `teach` object with that move and the numbers in the beat's visual (the kit draws it exactly).")
            if _YOUNG.get():   # young viewers: a beat that counts aloud is built on a counting piece, so the count is seen exactly
                counting = {"combine", "take_away", "groups", "share", "compare", "pay", "sort"}
                need = []
                for bt in beats:
                    if not cls._counts_aloud(bt.get("text", "")):
                        continue
                    sc = by_beat.get(bt["beat"])
                    if sc and not any(o.type == "teach" and (o.model_extra or {}).get("move") in counting for o in sc.objects):
                        need.append(bt["beat"])
                if need:
                    out.append(f"hero piece: beats {need} count aloud but build the things by hand: use a counting teach piece (combine, take_away, groups, "
                               "compare, share, pay, sort) with real items (props mango, carrot, rupee_coin or library models) and count_along: true")
            bare = [s.beat for s in p.scenes if not s.must_show]
            if bare:
                out.append(f"must_show is empty for beats {bare}: for every beat list the 1 to 4 things its narration promises the viewer will see, with the ids of the objects that show them, and build them")
            if physics and not any(("sim" in (sc.model_extra or {})) or any(getattr(o, "model_extra", {}).get("prefab") in physics_prefabs for o in sc.objects) for sc in p.scenes):
                out.append("This is a physics reel but no scene uses the motion simulator (`sim`), a mechanism prefab or the graph prefab. Show motion, forces, energy and fields with the simulator and graphs (see the physics section and recipes) instead of decorative shapes, and fill `physics_plan` first.")
            return out
        qa_pre: List[str] = []
        problems = structure(plan)
        if problems:
            repair = user + "\n\nYour previous plan had these problems. Return the corrected full plan.\n- " + "\n- ".join(problems) + "\n\nPrevious plan:\n" + plan.model_dump_json()
            plan = LLMFactory.generate_json(system_prompt=system, user_prompt=repair, response_model=ReelVisualPlan, tier=tier, provider=provider, profile="director")
            problems = structure(plan)
            hero = [m for m in problems if m.startswith("hero piece:")]
            if hero:   # the one problem the designer most often leaves: one more round on it alone
                retry = LLMFactory.generate_json(system_prompt=system, user_prompt=user + "\n\nYour plan is good except for this one problem. Fix only this, keep "
                                                 "everything else, and return the corrected full plan.\n- " + hero[0] + "\n\nPrevious plan:\n" + plan.model_dump_json(),
                                                 response_model=ReelVisualPlan, tier=tier, provider=provider, profile="director")
                again = structure(retry)
                hard = lambda ps: [m for m in ps if not (m.startswith("This is a physics reel") or m.startswith("must_show is empty") or m.startswith("continuity:") or m.startswith("hero piece:"))]
                if len(hard(again)) <= len(hard(problems)):
                    plan, problems = retry, again
            soft = [m for m in problems if m.startswith("This is a physics reel") or m.startswith("must_show is empty") or m.startswith("continuity:") or m.startswith("hero piece:")]
            problems = [m for m in problems if m not in soft]
            if problems:
                raise Scene3DPlanError("3D scene plan failed validation:\n- " + "\n- ".join(problems))
            if soft:
                qa_pre.append("after one repair: " + soft[0][:160])

        designs = {s.beat: s.model_dump(exclude_none=True) for s in plan.scenes}
        if _YOUNG.get() and not look:   # young viewers: a bright real place, never an empty backdrop
            cls._young_world(plan, designs, " ".join([script.topic_title, getattr(script, "visual_world", "") or ""] + [b["text"] for b in beats]))
        cls._prepare(designs, beats)
        qa_notes: List[str] = list(qa_pre)
        # Per-beat renderer checks, one auto-retry per failing beat
        report = cls._lint_beats(designs, beats, plan.look, plan.layout, plan.header)
        report = cls._autofix(designs, beats, plan, report)   # code fixes what code can (camera distance, card position) before the model is asked anything
        retries = int(load_json("qa.json").get("max_retries_per_beat", 1))
        for attempt in range(retries):
            failing = sorted(b for b in report if b != 0 and any(not layout_fix.ignorable(m) for m in report[b]))
            if not failing:
                break
            jobs = [{"beat": next(x for x in beats if x["beat"] == b), "current": designs[b],
                     "instruction": "Fix these problems found by the renderer: " + "; ".join(report[b])} for b in failing]
            designs.update(cls._redesign_beats(script.topic_title, jobs, plan.look, plan.layout, plan.header, tier, provider, route["pack"], world=world))
            cls._prepare(designs, beats)
            report = cls._lint_beats(designs, beats, plan.look, plan.layout, plan.header)
        if load_json("qa.json").get("escalate_hard_repairs", True):   # the cheap model could not fix a hard problem: one more try with the full designer, only for those beats
            hard_beats = sorted(b for b, msgs in report.items() if b != 0 and any(not cls._is_soft(m) for m in msgs))
            if hard_beats:
                jobs = [{"beat": next(x for x in beats if x["beat"] == b), "current": designs[b],
                         "instruction": "Fix these problems found by the renderer: " + "; ".join(m for m in report[b] if not cls._is_soft(m))} for b in hard_beats]
                designs.update(cls._redesign_beats(script.topic_title, jobs, plan.look, plan.layout, plan.header, tier, provider, route["pack"], profile="director", world=world))
                cls._prepare(designs, beats)
                report = cls._lint_beats(designs, beats, plan.look, plan.layout, plan.header)
        hard = [m for b, msgs in report.items() for m in msgs if not cls._is_soft(m) and not cls._is_must_show(m) and not m.startswith("HERO ")]   # a missing key visual drives repairs, then is a review note
        if hard:
            try:   # keep the failing plan for diagnosis
                os.makedirs(os.path.join(os.path.dirname(assets_dir), "debug"), exist_ok=True)
                with open(os.path.join(os.path.dirname(assets_dir), "debug", "failed_plan.json"), "w", encoding="utf-8") as f:
                    json.dump({"look": plan.look, "layout": plan.layout, "header": plan.header, "designs": designs, "problems": hard}, f, indent=1)
            except Exception as _e:
                from src.services.errors import swallowed; swallowed("scene3d_director.direct_storyboard", _e)
                pass
            raise Scene3DPlanError("3D scene plan failed validation:\n- " + "\n- ".join(hard[:15]))
        qa_notes += [m for msgs in report.values() for m in msgs if not layout_fix.ignorable(m)]

        t = 0.0; scenes: List[SceneBeat] = []
        for b in beats:
            direction = designs[b["beat"]]
            scenes.append(SceneBeat(
                scene_number=b["beat"], act_number=b["act"], start_sec=t, end_sec=t + b["seconds"],
                spoken_line=b["text"], visual_prompt=direction.get("intent") or b["text"],
                style_bible=plan.look, scene3d=direction,
            ))
            t += b["seconds"]
        resolve_problems = []
        for sc in scenes:
            resolve_problems += resolve_images(sc.scene3d["objects"], assets_dir, narration=sc.spoken_line)
        if resolve_problems:
            print("⚠️ Image resolution:", "; ".join(resolve_problems))
            qa_notes += resolve_problems
        return Storyboard(topic_title=script.topic_title, total_scenes=len(scenes), style_bible=plan.look, layout=plan.layout, visual_world=world, layout_version=2,
                          header=plan.header, qa=qa_notes or None, route=route, scenes=scenes)

    @classmethod
    def vision_review(
        cls,
        storyboard: Storyboard,
        assets_dir: str,
        frames_dir: str,
        tier: ReelGenerationTier = ReelGenerationTier.FREE,
        provider: str = "AUTO",
        judge=None,
    ) -> List[str]:
        """Renders one frame per beat, has a vision model score ALL frames in one request, re-designs low-scoring beats
        in one request, re-judges only those in one request. Leaves the preview frames in frames_dir (scene_NN.png)
        and returns the findings that remain after the single retry.
        """
        qa = load_json("qa.json")
        _ROUTE.set(storyboard.route)
        if judge is None:
            from src.services.frame_qa import judge_frames as judge
        note = load_json("layouts", f"{storyboard.layout or 'full'}.json").get("qa_note", "")
        remaining: List[str] = []
        look, layout, header = storyboard.style_bible, storyboard.layout or "full", storyboard.header

        def render(scenes: List[SceneBeat]) -> Dict[int, str]:
            sb = storyboard.model_copy(update={"scenes": scenes})
            spec = Studio3DEngine.build_spec(sb, look=look)
            from src.services.frame_qa import render_beat_pairs
            stills = render_beat_pairs(spec, scenes, frames_dir, assets_dir=assets_dir)   # each beat's start beside its end
            out = {}
            for sc, st in zip(scenes, stills):
                target = os.path.join(frames_dir, f"scene_{sc.scene_number:02d}.png")
                os.replace(st, target); out[sc.scene_number] = target
            return out

        def items(scenes: List[SceneBeat], paths: Dict[int, str]) -> List[Dict[str, Any]]:
            return [{"beat": sc.scene_number, "path": paths[sc.scene_number], "narration": sc.spoken_line,
                     "intent": (sc.scene3d or {}).get("intent", ""),
                     "must_show": [str(m.get("what", "")) for m in (sc.scene3d or {}).get("must_show", []) if isinstance(m, dict)]} for sc in scenes]

        paths = render(storyboard.scenes)
        try:
            verdicts = judge(items(storyboard.scenes, paths), note)
        except Exception as e:
            from src.services.errors import swallowed; swallowed("scene3d_director.vision_review", e)
            for sc in storyboard.scenes:
                sc.image_path = paths[sc.scene_number]
            return [f"NOT VISUALLY REVIEWED: vision QA unavailable ({e})"]
        weak = [sc for sc in storyboard.scenes if verdicts[sc.scene_number]["score"] < qa["pass_score"]]
        if weak and qa.get("max_retries_per_beat", 1) > 0:
            beats_by_no = {sc.scene_number: {"beat": sc.scene_number, "text": sc.spoken_line, "seconds": round(max(2.0, sc.end_sec - sc.start_sec), 1)} for sc in weak}
            jobs = [{"beat": beats_by_no[sc.scene_number], "current": sc.scene3d,
                     "instruction": f"A reviewer scored this frame {verdicts[sc.scene_number]['score']}/10. Fix: " + "; ".join(verdicts[sc.scene_number]["issues"])} for sc in weak]
            try:
                new = cls._redesign_beats(storyboard.topic_title, jobs, look, layout, header, tier, provider, (storyboard.route or {}).get("pack"), world=storyboard.visual_world)
                cls._prepare(new)   # the same code-side composition as the first design: templates, pinned labels, fitted cameras
                all_designs = {s.scene_number: s.scene3d for s in storyboard.scenes}; all_designs.update(new)
                lint = cls._lint_beats(all_designs, [{"beat": s.scene_number, "text": s.spoken_line, "seconds": round(s.end_sec - s.start_sec, 1)} for s in storyboard.scenes], look, layout, header)
                changed = []
                for sc in weak:
                    if any(not cls._is_soft(m) and not cls._is_must_show(m) for m in lint.get(sc.scene_number, [])):
                        remaining.append(f"beat {sc.scene_number}: retry rejected (renderer errors), kept original; issues: {'; '.join(verdicts[sc.scene_number]['issues'])}")
                        continue
                    resolve_images(new[sc.scene_number]["objects"], assets_dir, narration=sc.spoken_line)
                    idx = storyboard.scenes.index(sc)
                    storyboard.scenes[idx] = sc.model_copy(update={"scene3d": new[sc.scene_number]})
                    changed.append(storyboard.scenes[idx])
                if changed:
                    paths.update(render(changed))
                    again = judge(items(changed, paths), note)
                    for sc in changed:
                        v2, v1 = again[sc.scene_number], verdicts[sc.scene_number]
                        if v2["score"] < qa["pass_score"]:
                            remaining.append(f"beat {sc.scene_number}: still {v2['score']}/10 after one retry: {'; '.join(v2['issues'])}")
                        elif v2["score"] < v1["score"]:
                            remaining.append(f"beat {sc.scene_number}: retry scored lower ({v2['score']} vs {v1['score']})")
            except Exception as e:
                remaining.append(f"retry failed ({e}); weak beats: {[sc.scene_number for sc in weak]}")
        for sc in storyboard.scenes:
            sc.image_path = paths[sc.scene_number]
        return remaining

    @classmethod
    def redesign_scene(
        cls,
        topic_title: str,
        scene: SceneBeat,
        instruction: str,
        look: str,
        assets_dir: str,
        tier: ReelGenerationTier = ReelGenerationTier.FREE,
        provider: str = "AUTO",
        layout: str = "full",
        header: Optional[List[str]] = None,
        pack: Optional[str] = None,
    ) -> SceneBeat:
        """Re-designs one scene from a creator's instruction (Gate 1 re-roll). Narration and timing stay fixed."""
        beat = {"beat": scene.scene_number, "text": scene.spoken_line, "seconds": round(max(2.0, scene.end_sec - scene.start_sec), 1)}
        design = cls._redesign_beat(topic_title, beat, scene.scene3d, look, layout, header, instruction, tier, provider, pack)
        lint = cls._lint_beats({scene.scene_number: design}, [beat], look, layout, header)
        hard = [m for msgs in lint.values() for m in msgs if not cls._is_soft(m)]
        if hard:
            raise Scene3DPlanError("Re-designed scene failed validation:\n- " + "\n- ".join(hard[:10]))
        resolve_images(design["objects"], assets_dir, narration=scene.spoken_line)
        return scene.model_copy(update={"scene3d": design, "visual_prompt": instruction})
