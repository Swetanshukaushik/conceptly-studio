# Local reel engine: the 2027 plan

Written 2026-12-12 after looking at real output (Class 6 "Alive or Not?") and the code of `studio3d/`.

## Where we are

**Solid foundations:**
- three.js r186 in headless Chrome, driven by declarative JSON scenes.
- Lighting and image: ACES tone mapping, image-based lighting, PCF soft shadows, 4x multisampling and bloom.
- A real physics simulator (34 passing tests), KaTeX formulas and an expression language.
- Free checks: a layout check, lint, frame statistics and a quality gate.
- About 43 ms per frame.

**What a viewer actually sees (one frame studied):**

| Problem | Root cause |
| --- | --- |
| A "cat" made of two spheres, a plant drawn as one line | No asset library. Every object is built from primitives inside each reel's JSON. |
| Half the screen is black bars | The `explainer_window` layout gives the 3D picture only 850 of 1920 px. |
| Soft, blocky video | 720x1280 output at 0.33 Mbit/s: JPEG screenshot, then MJPEG, then x264 with `crf 22`. |
| Abrupt beat changes, steppy motion | Beats changed with a 0.2 s dip through the background colour. One sample per frame, so there is no motion blur. |
| A glowing sun covering a text label | The layout check skips `glow` and `label` objects, so this collision is never seen. |
| Big empty areas, flat studio look | No ambient occlusion, depth of field or HDR environments. Compositions depend on hand-placed coordinates. |

So the engine is not short of rendering power. It is short of **assets, image pipeline quality, motion craft and error detection.**

## Principles

1. **Measure first.** Every step is judged on the same golden reels with the same automatic metrics, before and after.
2. **Free and local.** Only CC0, public-domain or MIT/BSD libraries and assets. Each asset's licence is recorded beside it. Nothing paid at render time.
3. **No hardcoding.** New abilities are vocabulary (object types, recipes, looks) in `config/`, so the scene director and hand-authored content both use them.
4. **Errors are blocked, not hoped away.** If a check can see a problem, the reel does not pass.

## The steps

Each step lists what it changes, the free tools it uses, and when it counts as done.

### Step 0 — Golden reels and metrics
Six benchmark reels (biology, physics, chemistry, maths, astronomy, a story beat) render the same way every time. An automatic report gives:
- sharpness;
- bitrate;
- empty-frame share;
- overlap or crop events;
- flicker (frame-difference spikes);
- scene-cut smoothness;
- loudness;
- a contact sheet per reel.

*Done when:* `scripts/engine_bench.py` produces the report and a before/after sheet.

### Step 1 — Image pipeline: sharp, smooth, real 1080p  ✅ done 2026-12-12
Result on the real Class 6 reel "Alive or Not?":
- Video is now 1080x1920 (was 720x1280).
- Each frame averages 4 sub-frames over a 180° shutter, giving motion blur.
- Beat changes are 0.45 s crossfades of both scenes (`dip` and `none` still work).
- The 37 s reel renders in 55 s.

`scripts/rerender_job.py` re-renders any finished job for before/after checks.

The original plan for this step:
- Render natively at 1080x1920.
- Capture frames lossless (PNG) or at JPEG 100.
- Encode with x264 at `crf 17`, `-preset slow`, `-tune animation` and a higher rate cap.
- **Motion blur by temporal supersampling.** Each output frame averages N sub-frame renders over a 180° shutter (configurable, 1 to 8).
- **Real transitions between beats.** Crossfade, push or dip, rendered from both scenes, instead of hard cuts.

*Done when:* the bench shows 1080p, at least 3 Mbit/s and no visible steps or hard cuts, and render time per 40 s reel is under about 6 minutes.

### Step 2 — The look: cinematic light, depth and materials  🟡 started 2026-12-12
**Done:**
- A new `lab_photoreal` look lit by real photographed studio light. Three CC0 Poly Haven HDRIs are listed in `config/assets/library.json`, fetched and checked by `scripts/fetch_assets.py`, and kept out of git.
- Ground-truth ambient occlusion (GTAO), switched on per look.
- Physical materials: glass with dispersion, water and liquid, brushed steel, copper, gold, ceramic, clearcoat plastic, organic sheen, CPK atoms.
- The demo is `docs/engine_demo_photoreal.mp4`: a chemistry bench, a water molecule at its true 104.5° angle, and the surface y = sin x · cos z.

**Still to do:** depth of field, a colour-grade LUT, a curved backdrop (the floor still meets the backdrop at a visible line), the full-bleed layout, and moving the existing props (the flask fakes glass with transparency) onto the real materials.

The original plan for this step:
- HDRI environments from **Poly Haven** (CC0) per look.
- Ground-truth ambient occlusion (three.js `GTAOPass`) and contact shadows.
- Depth of field focused on the hero (`BokehPass`).
- A colour grade through a 3D LUT.
- Physical materials: transmission for glass and water, clearcoat, sheen for fabric and leaves.
- **Full-bleed layout:** the 3D scene runs behind the header and captions, with soft gradient scrims instead of black bars.

*Done when:* the golden reels pass a side-by-side review and the bench shows no lost legibility (caption contrast check).

### Step 3 — Asset library: real things instead of spheres  🟡 started 2026-12-12
**Done:**
- A `model` object type: glTF loading cached per asset, skeleton-safe cloning, base on the ground, animation clips played from scene time, shadows on every mesh.
- **True scale:** a scene's `units_per_metre` keeps every model at its real-world size.
- **34 CC0 photo-scanned Poly Haven models:**
  - lab: Bunsen burner, chemistry set, two microscopes, magnifying glass, multimeter, circuit board, light bulb, compass, clocks, chalkboard, lamp, torch;
  - biology: potted plant, fern, dandelion, seeding tray, fruit, onion, sweet potato, shell;
  - earth: rocks and moon rocks;
  - home: kettle, jug, pot, bowl, watering can.
- All are in `config/assets/library.json` with licence and md5, fetched by `scripts/fetch_assets.py` (`--add-polyhaven <id>` adds more). The scene director sees only the installed models.
- The demo is `docs/engine_demo_models.mp4`.

**Added 2026-12-12: planets and animals.**
- **Planets** (a `planet` type):
  - NASA maps (public domain) for Earth (Blue Marble), the Moon (LRO), Mars, Jupiter, Saturn, Neptune and Pluto;
  - real radius, axial tilt and spin direction from NASA fact sheets (`config/assets/bodies.json`);
  - Earth and Mars atmospheres, and Saturn's rings banded by real radius with the Cassini division;
  - `longitude` to face a region (78 = India), and `km_per_unit` for true relative sizes;
  - the NASA Tycho star map as `sky: "stars"`, and a `deep_space` look.
  - Venus, Mercury, Uranus and the Sun use their real average colour, because NASA's repository has no map for them.
- **Animals:** 12 rigged, animated CC0 Quaternius animals (cat, dog, wolf, eagle, piranha, cow, horse, llama, pig, pug, sheep, zebra).
  - They load from FBX, are converted to physically based materials, and play clips by name ("walk", "run", "idle").
  - True scale comes from typical adult heights, which are approximate.
  - One pack had lost its colours, so they're restored by material name from the author's preview.
  - The fetcher rebuilds them from the verified original zips, with retries.
  - **They are low-poly, stylised animals, not photoreal.** Photoreal CC0 animal scans exist in the Smithsonian collection, but each item's licence has to be checked by hand.
- **Outdoors:** an `outdoor_daylight` look with a real sky HDRI (CC0).
- The demo is `docs/engine_demo_planets_animals.mp4`.

**Still to do:**
- The human body (BodyParts3D is CC-BY-SA, so it needs attribution).
- Photoreal animal scans (per-item licence check needed).
- Move the Class 3 to 10 themes onto models.
- Re-author an existing reel (for example "Alive or Not?") with real models.

The original plan for this step:
- A `model` object type that loads glTF/GLB, plays its built-in animation clips (`clip`, `speed`), and is normalised for size and orientation by a manifest.
- Free sources, all CC0 unless noted:
  - **Quaternius**: animals, plants, nature, rigged characters with walk and idle clips;
  - **Kenney**: objects, food, tools;
  - **Poly Haven**: models and textures;
  - **NASA 3D Resources**: planets, spacecraft (public domain);
  - **Smithsonian Open Access 3D**: CC0 items.
- `scripts/fetch_assets.py` downloads, compresses (meshopt), records licence and checksum, and writes `config/assets/*.json`. The director sees the catalogue the same way it sees props today.

*Done when:* 150+ checked models cover the NCERT Class 3 to 10 themes (animals, plants, body, kitchen, lab, sky), and "Alive or Not?" re-rendered with a real cat, plant and stone looks right.

### Step 4 — Scientific modules that look like 2027
- **Text:** crisp 3D text and labels with `troika-three-text` (MIT, SDF), replacing canvas textures.
- **Particles and flows:** GPU particles with curl noise and streamlines, for air, water vapour, blood and charge.
- **Water and air:** an animated water surface, steam and clouds (shader-based, free).
- **Astronomy:** correct planet textures (NASA, public domain), true relative sizes on request, orbits from Kepler's laws.
- **Chemistry:** CPK ball-and-stick and space-filling molecules with bond orders, built from data (extends today's molecule props).
- **Maths:** animated constructions (compass arcs, angle sweeps), function plots that draw, number lines and grids. All exact, from the expression engine.
- **Biology:** cell, leaf cross-section and organ models (CC0 where available; BodyParts3D is CC-BY-SA, attribution recorded).

*Done when:* each module has a golden scene and a unit test of its maths (orbits, molecule geometry, plot values).

### Step 5 — Motion and shot grammar
- Spring easing and follow-through for reveals.
- Camera rigs: dolly, orbit, focus pull, push-in, all with smoothed paths and jerk limits.
- Staggered reveals timed to words.
- **Shot recipes:** "reveal the mechanism", "compare two quantities", "cause → effect", "tour the parts". The director picks a recipe and fills its slots instead of writing raw coordinates, which removes most framing errors at the source.

*Done when:* a bench reel built only from recipes has zero layout-check problems and smooth camera curves (no velocity spikes).

### Step 6 — Zero-error checks
- Extend the layout check to glow, labels and images (catches the sun-over-label bug).
- Add per-frame checks:
  - text contrast against its local background;
  - caption and voice sync drift;
  - an expression that evaluated to NaN or 0 by mistake;
  - flicker;
  - black or blown-out frames;
  - a hero leaving the frame.
- Audio: EBU R128 loudness at -14 LUFS, true-peak and clipping.
- Every problem names its beat and a fix, and the reel does not pass until it is clean.

*Done when:* the bench reels are all clean, and deliberately broken fixtures are each caught.

### Step 7 — Sound
- A CC0 music bed with sidechain ducking under the voice.
- Light sound effects on reveals (Kenney audio, CC0).
- Loudness normalised.

*Done when:* the bench loudness and ducking checks pass.

### Step 8 — Speed
- Try three.js's `WebGPURenderer` in headless Chrome (Metal).
- Render beats in parallel workers where memory allows, using the render guard's slots.
- Cache static backgrounds.

*Done when:* a 40 s reel with motion blur renders in under 3 minutes on this Mac.

## Order and why
Steps 0 and 1 first, because every later improvement must be visible in sharp, smooth video and measured. Then 2 (look) and 3 (assets), which give the biggest visible jump. Then 6 (checks), so new power cannot create new errors. Steps 4, 5, 7 and 8 follow.
