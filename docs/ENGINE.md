# Conceptly Studio: how it works and what comes next

This is the one current description of the studio. It replaces the older plan and blueprint documents (ENGINE_PLAN, ENGINE_2027_PLAN, ENGINE_IMPROVEMENTS_V2, SYSTEM_BLUEPRINT, ARCHITECTURE_FLOW and others), which are in git history up to commit `b006316`. Generated reports stay separate: `visual_eval.md`, `writer_eval.md`, `published_review.md`, `LIVE_CATALOG.md`, `tracker/`. Tier prices and limits: `TIERS.md`. The backend contract: `../STUDIO_INTEGRATION_CONTRACT.md`.

## 1. The pipeline

A reel is a job in `conceptly_studio.db` (`reel_jobs`), worked by the queue (`src/services/queue.py`) in three stages with two creator gates.

| Stage | File | What happens |
|---|---|---|
| 1 Blueprint | `src/pipeline/stage1_blueprint.py` | curriculum and fact dossier, script (`writer_v2`), fact check, then the visual plan by `Scene3DDirector`, one still per beat for Gate 1 |
| 2 Quiz | `src/pipeline/stage2_quiz.py` | checkpoint questions, checked against the narration (`quality_gate`) |
| 3 Video | `src/pipeline/stage3_video.py` | voice (Kokoro, local), word timings (Whisper), mix with music and effects, lip sync, render with `Studio3DEngine`, publish |

Every tier renders with the in-house 3D engine (`config/tiers.json`, renderer `studio3d`). The older 2.5D clip engines were removed on 2026-12-23. The text-card renderer remains only as the fallback for a script without a storyboard.

Language models: `src/services/llm_factory.py`. The Studio's default script engine is the signed-in Claude Code (`CLAUDE_CODE`, no cost on the claude.ai plan); the Claude API (`CLAUDE`) and Auto (Claude API, then Gemini, then OpenAI) are the paid options. `ENGINE=CLAUDE_CODE` forces Claude Code for scripts run from the command line.

Web pages (`src/web/`): the Studio (`/`, reels, create form, gates, setup status, tiers), Tools (`/tools`: syllabus batches, quality checks, previews, assets), How it works (`/how-it-works`: the ten steps and the capabilities) and Architecture (`/architecture`, live status from `GET /api/reels/system/live-architecture`). Professor Albie is the only presenter; the old presenter roster was removed on 2026-12-25.

## 2. The visual plan (designer)

`src/agents/scene3d_director.py` asks the model for one 3D scene per narration beat.
- Prompt: `config/prompts/scene3d_director.md`, filled with the renderer manual (`config/scene_vocabulary.json`), layouts, the subject pack (`config/packs/*.json`, with a suggested look and a `look_note`), the prop library (`config/props/*.json`) and the looks (`config/looks/*.json`).
- Teaching kit: a `teach` object (`src/services/teach_kit.py` plus `teach_geometry`, `teach_numbers`, `teach_science`, `teach_nature`, `teach_lab`) expands into a correctly staged, labelled and timed arrangement in code (combine, groups, share, compare, number line, separation, creature, vessel, thermometer, plant and more). Import `teach_kit` before the submodules.
- Youngest viewers (Classes 1 to 3): counting pieces (combine, take_away, groups, share, compare) lay things in rows of five with back rows raised, never one long row; `count_along: true` makes each thing hop as its number is spoken (word times, `chain` keeps the order, `fallback` when unsaid). `teach_young` adds compare_size, position, day_cycle, pay and sort. Counting pieces add `narrator_cues` so Albie points while they act. The designer gets the YOUNG_VIEWERS brief; beats without a room get a real one (`_young_world`: look `hall_real` with `set` market_room, classroom_room, kitchen_room or home_room), unless a real outdoor look was chosen; a counted hero cut by the frame or tiny is sent back (`HERO CUT OFF`, `HERO TOO SMALL`).
- Framing for teaching: in full-screen reels the top band is kept only while a card is up there, and Albie stands smaller in his corner (`renderer.narratorTeachScale`) whenever a teaching piece is on screen, so the taught things get the frame.
- Narration against the screen: every number the narration says (a count, a price, a total) must appear as a label, count-along number or that many things, else `SAYS BUT NOT SHOWN` drives a repair.
- Young pieces added: `tens_ones` (tied bundles of ten and loose sticks on a Tens/Ones board), `picture_graph` (real things in rows), `seasons` (the book's five seasons as month tiles), `shadow_match` (things slide to their shadow shapes; any object can be drawn as a `silhouette`).
- Sound: the final mix goes through a gentle compressor and limiter, then a two-pass loudnorm, so reels really reach -14 LUFS.
- The writer's NCERT fact check reads the topic pack's own book pages first, checks that the pack's core fact is taught, and checks the quiz answers too.
- Label placement (`fitLabels`): a label keeps off every standing thing, item by item inside a teaching piece (its own counted mangoes, bundles, plates), except the thing it is pinned to. Flat surfaces (a board, tray, mat, table top) are not in the way. When no spot is fully clear it takes the spot that hides the least, and a crowded label is left out instead of failing the reel. Quiz questions are never cut mid-word on screen.
- Object spreading (`spreadApart`) never moves a thing resting on another (a duck on a palm); words that belong to an object (a price on a sign) are never slid or grown by the label passes.
- After planning: repair, `teach.expand`, `framing.normalize` (cameras become `camera.fit`), then `_lint_beats` renders each beat headless and collects problems. Hard problems are redesigned once; messages in `SOFT_MARKERS` are advice only.
- Rules that matter for how reels look: real things are library models, props or teach pieces, never blobs; real things name their material ("wood", "steel", "cardboard"...); real things are shown in a photographed look (`lab_photoreal`, `hall_real`, `field_real`, `garden_real`, `outdoor_daylight`); diagram looks (`maths_navy`, `obsidian_lab`, `daylight_studio`) are for graphs, fields and atoms.

## 3. The renderer (`studio3d/`)

three.js 0.186 in headless Chrome, driven by `studio3d/render.mjs` (stills or a full reel, one renderer at a time: two crash a 16 GB Mac).
- `web/engine.js`: scenes, objects, materials, cameras, physics hookup, post-processing (bloom, depth of field with a sharp pass for labels, ambient occlusion), and the checks (`layoutReport`, `accuracyReport`, `mustShowReport`, `frameStats`) that `web/index.html` runs per frame.
- `web/overlay.js`: labels, tags, cards and captions. `web/physics.js`: the 2D rigid-body simulator. `web/vrm_narrator.js`: Professor Albie (the only character). `web/photo_narrator.js`: kept for the paused photo persona.
- Materials: a look's presets (`config/looks/*.json`) plus real photographed surfaces. A material word (config `render.json` `surfaceWords`, for example "wooden" to `wood` or "steel" to `brushed_steel`) gives an object that surface. A colour given with it tints the photo to that colour. Flat models whose parts are named `wood` or `metal` get the surfaces too, with box-projected UVs. All other materials get subtle wear (uneven colour, smudged shine, fine bumps).
- Grass: real blades around grounded subjects, mown near small subjects, calmed by distance and defocus so it never glitters.
- Faint subjects get a soft rim light, not a drawn outline.

## 4. Assets (`config/assets/library.json`, files in `studio3d/library/`)

CC0 or public domain only (BodyParts3D, CC BY 4.0, is the recorded exception). The library folder is not committed: `venv/bin/python scripts/fetch_assets.py` downloads and verifies everything, `--check` only reports. Contents: HDRI environments (Poly Haven), models (Poly Haven photoscans, Kenney, Quaternius; 282 in all), molecules, planet maps (NASA), 23 photographed surfaces (Poly Haven and ambientCG, 2K), room set kits (`config/props/*_room.json`) and the Albie avatar.

## 5. Checking quality

| Tool | What it measures |
|---|---|
| `scripts/realism_scorecard.py --label X --against Y` | 8 fixed scenes scored 0 to 10 for photographic realism by the reviewer; sheets in `output/realism/` |
| `scripts/eval_visual.py --set core --label L` | full designer runs on fixed topics, scored for teaching and look; summary in `docs/visual_eval.md` |
| `scripts/eval_writer.py` | the script writer; `docs/writer_eval.md` |
| `scripts/run_book.py --class N --subject maths` | a whole book unattended: smoke test, queue, run, publish as ready, retry failed packs; `output/classN/report.md` and `audio.md` |
| `scripts/smoke_test.py` | before a batch: every teaching piece builds, and real stills of recent reels and the young pieces render without engine errors |
| `scripts/audio_report.py --class N` | loudness, music under the voice and the words a listener hears (blind Whisper) for every published reel of a class |
| `scripts/build_examples.py` | beats reviewed 8+ become worked examples for the designer (`config/knowledge/design_examples.json`) |
| `scripts/review_published.py` | reviews live reels; `docs/published_review.md` |
| `venv/bin/python -m pytest -q tests` | about 430 tests, 7 minutes (run on `tests/`, not the repo root, which also holds Blender's bundled files) |

Realism scorecard history: see section 6.

## 6. Realism roadmap

Agreed order, with status (2026-12-23):
1. Realism scorecard: done.
2. Real photographed surfaces: done (23 sets, material words, tinting, flat-model parts).
3. Surface imperfections: done (wear shader).
4. Designer uses all of it: done in the prompt and packs (material words, photographed looks, photoscans preferred, room sets); first measured run `realism_v1` of `eval_visual`.
5. Photoscanned models: done, 118 Poly Haven models added (classroom, kitchen, food, tools, electronics, sport, plants, safety); big tree scans left out (up to 958 MB each).
6. Objects settle onto what is under them: done (`settle`, rays from each still object; real things in photographed looks drop up to 0.6 m).
7. Room set kits: done (`lab_room`, `kitchen_room`, `classroom_room`, `workshop_room`; lab_photoreal and hall_real use one by default; scene field `set`).
8. Lighting: photographed looks bloom only real light sources (threshold 1.5); grass ignores photo glints; tone mapping per look (ACES default; AgX scored the same, so it stays opt-in).
9. Flames and smoke: done (`flame` candle / burner / fire with flickering light, `smoke` atmosphere; vessel heating uses them).
10. Water: ponds in photographed looks are stone-edged ovals.
11. Places: six more photographed looks (forest_real, river_real, lake_real, beach_real, farm_real, mountain_real), turned so the water or landscape is behind the subjects.
12. Night sky: deep_space shows the real NASA star map; constellation stars are sharp points over a dark horizon.
13. Animals: furry animals get fur by default in photographed places. Grass: blades thinner than a few pixels take the ground's tone, so lawns no longer speckle.
14. Camera: a gentle hand-held drift by default in photographed looks. The archive look has a stone floor instead of a grid.
15. Next: realistic animal models (no good CC0 source yet), plants and nature scatter, designers using photoscans instead of the stylised kitchen set, camera framing that keeps real objects in shot beside diagrams.

Realism scorecard: 2.88 baseline, 3.12 wear, 3.75 surfaces, 4.00 rooms, 4.25 places, sky, fur and grass. The reviewer varies by about 1 point per scene between runs, so judge changes by the images as well as the numbers.

All reels are regenerated once the engine work is complete; until then, check changes with a few targeted stills, not re-renders.

## 7. Operations

- Class 6 science (48 reels) is live through Supabase. The Class 7 maths batch is paused at 13 of 30 (held queue tasks; resume by setting them back to `queued` and restarting `scripts/publish_ready.py --class 7 --subject Mathematics --apply --watch`).
- `scripts/ncert_run.py` turns the 555 NCERT prompt packs (`curriculum/ncert/`) into jobs: dry run by default, `--apply`, `--work`, `--max-spend`.
- Commit directly on `main`. Secrets stay in `.env`; NCERT PDFs and text stay local and git-ignored.
