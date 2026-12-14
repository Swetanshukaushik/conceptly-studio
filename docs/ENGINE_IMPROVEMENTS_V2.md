# Local engine v2: 15 improvements for immersive, correct, dynamic, realistic reels

Written 2026-12-12, after rebuilding all 48 live Class 6 reels. Every item below is grounded in a failure seen during that rebuild or in a gap a viewer notices. All tools are free (CC0, public-domain, MIT/BSD/Apache).

## How "100% better" is measured
`scripts/engine_scorecard.py` renders the same fixed set of benchmark beats before and after each change and scores 10 measurable properties (0 to 10 each, 100 total).

| # | Metric | How it is measured | Today (estimate) |
| --- | --- | --- | --- |
| 1 | Framing correctness | share of frames with no cropped or covered subject (layout check per frame) | ~6 |
| 2 | Narration sync | share of named objects appearing within 0.4 s of the word that names them | ~3 |
| 3 | Motion | mean optical-flow energy and share of beats with camera plus subject motion | ~4 |
| 4 | Depth | depth-of-field and occlusion layers present (depth-buffer spread) | ~2 |
| 5 | Surface realism | share of large surfaces with real PBR textures rather than flat colour | ~2 |
| 6 | Lighting | HDRI plus key, rim and AO on, with no blown or black frames | ~6 |
| 7 | Audio | loudness at -14 LUFS ±1, sound effect on reveals, music ducked under voice | ~3 |
| 8 | Narrator | viseme-accurate mouth, blinks, gaze, gestures (rubric checked on renders) | ~2 |
| 9 | Text readability | caption and card contrast at least 4.5:1, no card over a subject | ~7 |
| 10 | Science correctness | automated checks pass (scale, labels match real part names, molecule geometry) | ~7 |

Target: from about 42/100 today to 84+/100, which is double.

## The 15 improvements

### Correctness (the reel must never be wrong or broken)
1. **Auto-framing camera.**
   - *Evidence:* about 60% of my fix rounds in the rebuild were manual camera distances.
   - *Fix:* a camera `fit` field ("fit": ["cat", "stone"], margin) that measures the subjects' real on-screen bounds (from the loaded models), solves distance and target for the portrait frame, and keeps the bottom fifth free for captions. It is exact for any model, including ones with odd bounding boxes such as the eye.
2. **Self-repairing layout.** When the layout check finds a crop or a card over a subject, the engine nudges the camera back, or moves the card to the free anchor, and re-checks. A beat that still fails after N tries blocks publishing.
3. **Science checks on visuals.**
   - Tag text must match the model's anatomical part name, or a configured synonym. This catches "retina" placed on the choroid.
   - Scenes that claim true scale must have consistent ratios.
   - Planet order and sizes must match NASA data.
   - Molecule bond lengths must be plausible.

   All of these are deterministic and free.

### Dynamic and in sync
4. **Word-synced action.** Every `at` can be a word: `{"at": {"word": "tadpole"}}` resolves to the exact time that word is spoken, from the Kokoro word timings. It applies to reveals, motion starts, camera moves and tags, so what you see is always what you hear.
5. **Camera choreography.**
   - Spring and ease-in-out moves, focus pulls, and a one-continuous-world option where the camera flies between subjects instead of cutting.
   - Subtle "breathing" handheld drift, configurable and off for diagrams.
   - Arcs measured for jerk, so there are no velocity spikes.
6. **Living scenes.** Ambient motion that never stops: wind sway on plants (vertex shader), drifting dust or pollen, flowing water normals, cloud shadows. Every beat has secondary motion, not just the hero.

### Realistic
7. **Depth of field.** Bokeh focus on the hero that follows the camera's target or a named object, with realistic aperture. It is the single biggest "real camera" cue missing today.
8. **Real surfaces.** Poly Haven CC0 PBR textures (grass, soil, wood, concrete, marble, fabric), with colour, normal, roughness and AO maps, on grounds and tables instead of flat-colour boxes. Triplanar mapping so any box or ground gets correct texel density.
9. **Sky and atmosphere.**
   - Physically based sky (three.js `Sky`), sun position from a time of day, volumetric fog, and light shafts.
   - Animated cloud layer.
   - Water surface with waves and reflection (three.js `Water`, MIT) for water-cycle, sea and river scenes.
10. **Organic materials.** Translucency and sheen for leaves, skin and organs (thin-surface transmission plus sheen), fine procedural normal detail on anatomy, wet specular on water drops.
11. **Better particles.**
    - Soft round sprites with size by distance.
    - Curl-noise flow for vapour, smoke and steam.
    - Rain, snow and splash presets.

    Particle size is in real units, the bug seen in the rebuild.

### Avatar narration (best level, all local)
12. **A real 3D narrator with lip-sync.**
    - **Avatar:** a VRM model (open avatar standard) loaded with `@pixiv/three-vrm` (MIT).
    - **Mouth:** driven by **visemes from real phonemes**. Kokoro already converts text to phonemes, and those timings, aligned to the word timings, give aa/ih/ou/ee/oh mouth shapes frame-exactly.
    - **Face and body:** procedural blinks (randomised 2 to 6 s), saccades and gaze towards the subject being explained, breathing, head nods on stressed words, and hand gestures (point, present, count) keyed to cards and tags.
    - **Placement:** a "presenter" layout slot that never covers subjects (auto-framing reserves it).
    - **Licensing:** a CC0 VRM avatar, or one built in VRoid Studio, whose output is free to use. Each licence is recorded in the asset manifest.
13. **Expressive voice.**
    - Sentence-level pacing (pauses at commas and full stops scaled to meaning).
    - Emphasis on the key term of each beat (slight slow-down and pitch lift via Kokoro speed per segment).
    - Choice of an Indian-English-friendly Kokoro voice per reel.

    Existing reels keep their recorded voice.

### Sound and polish
14. **Sound design.**
    - CC0 sound effects (Kenney audio packs, freesound CC0) on reveals, whooshes on camera moves, ambience per look (birds outdoors, hum in the lab, silence in space).
    - Music sidechain-ducked under the voice.
    - Loudness normalised to -14 LUFS with ffmpeg `loudnorm`.
15. **Motion graphics.**
    - Kinetic captions with per-word emphasis colours.
    - Animated callouts (draw-on borders, count-up numbers).
    - 3D labels that stay screen-aligned and never overlap (label relaxation).
    - A colour grade per look via a 3D LUT.

## Plan and order
| Phase | Items | Why first | Done when |
| --- | --- | --- | --- |
| A. Measure | scorecard | so every claim of improvement is a number | baseline score printed for the bench set |
| B. Correctness | 1, 2, 4 | removes most errors and manual work; makes everything after cheaper | bench crops = 0; reveals within 0.4 s of their word |
| C. Realism | 7, 8, 9, 10, 11 | biggest visible jump | bench surface realism and depth scores of 7 or more |
| D. Dynamic | 5, 6 | movement and life | every beat has hero plus secondary motion |
| E. Narrator | 12, 13 | the avatar | lip-sync rubric passes on 3 test sentences |
| F. Sound and polish | 14, 15, 3 | finish | loudness within ±1 LU; science checks wired into publishing |

Work starts with A and B now. Each phase ends with a scorecard run and a before/after video.

## Progress (2026-12-12)
Scorecard: 50.2 → 74.9/100 on the bench, before the sound effects and photographed environments were counted.

**Built:**
- the scorecard;
- auto-framing camera (`camera.fit`);
- word anchors plus autosync for cards and tags;
- autofocus depth of field;
- CC0 PBR surfaces (grass, soil, wood, concrete, rock);
- loudness normalised to -14 LUFS (published reels measured -22);
- synthesised sound effects;
- **real photographed environments:** Poly Haven 4k HDRIs projected onto the ground with a shadow-catcher, in three looks: `field_real`, `garden_real`, `hall_real`.

All tests pass (renderer 44, studio 326).

**Blockers for full photorealism:**
- **Realistic animals:** no CC0 source. Options are Sketchfab CC BY models (account token plus attribution) or hand-checked Smithsonian CC0 scans.
- **Narrator avatar:** pick a style (CC0 VRoid anime-style or a stylised CC0 collection).

## Progress, round 2 (2026-12-12)
**Built:**
- **Shadows fitted to the subjects.** The shadow box was a fixed 20x20 square; shadow maps are now 4096 px.
- **Sun placed behind the subjects** in the real looks, so shadows fall toward the viewer and objects sit on the photographed ground.
- **Smooth shading for low-poly models.** Normals are averaged by position, so facets read as curved surfaces.
- **Shell fur** (`"fur": {"length", "density", "shells"}` on a model), which works on animated skeletons. Before and after: `docs/engine_fur_before_after.png`.
- **Credits page in the Conceptly app** (`src/app/credits.tsx`), generated from the asset manifest by `scripts/export_credits.py`. It gives the required BodyParts3D CC BY credit, with a licence link and a note of the changes made.

**Next candidates, in order:**
1. Republish the outdoor biology reels with the photographed environments, fitted shadows, fur, auto-framing and word sync.
2. A real water surface (three.js `Water`: waves, reflection and refraction) for water-cycle, sea and river scenes.
3. Sky and atmosphere: three.js `Sky` with sun position, light shafts, and a moving cloud shadow layer.
4. Anti-aliasing for thin lines and edges (SMAA after the composer).
5. A colour-grading LUT per look, plus filmic contrast.
6. Camera continuity between beats: fly between subjects instead of crossfading where the world is shared.
7. Wind sway on plants and grass (vertex shader) and drifting pollen or dust, so outdoor scenes are never static.
8. Narrator avatar: needs the owner's choice of avatar style (CC0 only).

## Progress, round 3 (2026-12-12)
**Built:**
- **SMAA anti-aliasing** for shader-made detail (fur strands, thin curves) that multisampling misses.
- **Colour grading per look:** lift, gamma and gain plus split-toning. Outdoor looks get warm highlights and cool shadows; space gets cool shadows.
- **Wind sway** (`"sway"` on a model): the base stays planted and the top moves most.
- **A `water` object:** three.js Water with a procedurally generated ripple map, so no texture licence. Ripples are tuned to pond scale (`rippleScale` 40), with sky and scene reflections and an oval `shape` for ponds.
- **A wider ground projection** (200 m), which pushes the horizon seam out of view.
- The demo is `docs/engine_demo_pond.mp4`.

**Tried and switched off:** a sharp grass texture near the camera fading into the photographed ground. Its colour does not match the photo and depth of field blurs it, so it read as a flat disc. The option exists (`ground.near`) but is off. Better framing (aim down, keep the near ground out of frame) works better for now.

**Known limits:**
- The photographed ground gets blocky very close to the camera (4k HDRI).
- A busy photographed scene (e.g. the garden, with its own pond) must be designed around; simple backdrops (field, hall) are easier.

## Progress, round 4 (2026-12-12)
**Built:**
- **`atmosphere` object** with presets: rain, snow, steam, dust, pollen and bubbles. These are soft particles whose motion is computed from time, so renders are deterministic. Steam rises, spreads, curls and fades.
- **Light shafts** (scene key `shafts`): screen-space sunbeams from the sun's on-screen position, fading as the sun moves behind the camera.
- **Physical haze:** `fog.density` gives exponential fog.
- **See-through materials** (opacity < 0.5) no longer hide what is inside them, e.g. bubbles in a jar.
- **Weather and water volumes** are excluded from the crop and overlap checks.
- Demo: `docs/engine_demo_atmosphere.mp4`.

**Bugs found and fixed:**
- **Black sky when looking up in photographed environments.** The camera far plane (200) was closer than the sky dome, and ambient occlusion blackened the distant dome.
  - Scenes with a grounded sky now extend the far plane to cover the dome.
  - AO is clipped to a box around the subjects (`setSceneClipBox`).
  - Not in any live reel: these looks were added after publishing.

## Republished with the outdoor upgrades (2026-12-12)
- **Live:**
  - Alive Or Not? (`1302c154`, all 7 scenes)
  - Why Shoots Climb And Roots Dive (`2a08b424`, surface scenes 1, 2, 3 and 6; the soil cutaways are unchanged)
  - Both are now `_v3`. Designs are in `content/revisuals/designs_real/`, built by `content/revisuals/outdoor_real.py`. Rollback entries are in `output/republish/rollback.jsonl`.
- **Engine addition:** photographed grounds now have an invisible depth-only "earth" that hides anything below the surface (roots, buried parts).
- **Deliberately not converted:**
  - Where Do Stars Go (`43b64abe`): a sky reel; the photo's trees fill the sky, and its dusk and space scenes would not match.
  - What Wakes A Seed (`fb468926`): every scene is an underground cutaway.
  - The primitive-shape reels in chapters 2, 8, 9 and 11: their box and cone models would look worse in a real photo, so they need a real-asset redesign first.

## Progress, round 5: storytelling, motion and engagement (2026-12-13)
**Built:**
- **Clip sequences** (model `actions`): several animation clips in one beat, e.g. walk then idle, crossfading over `blend` seconds (default 0.35). Each clip runs on its own clock from its `at`, so frames stay deterministic. Clip names are matched loosely ("walk" finds "Walking").
- **Walking paths** (`path` on any object): waypoints with an even speed along the curve, easing, and the object turning to face the way it moves. `start`/`end` or `speed`; `closed` loops.
- **Camera continuity** (`camera.continue`): a beat opens on the previous beat's last camera view and glides into its own, so a cut within one set reads as one continuous shot.
- **Handheld camera** (`camera.handheld`): a slow, smooth drift scaled to the viewing distance and driven by reel time, so it is unbroken across cuts.
- **Quiz moment** (overlay `quiz`): question, 2-4 options, a countdown ring, then the right answer lights up green. Sound: pop on open, a tick each second, a chime on the reveal (`src/services/sfx.py`, `tick_db`).
- **Spotlight** (overlay `spotlight`): dims the picture around one object while the narrator talks about it.
- **Model library:** the 12 animals now have typical real heights (`real_height_m`) and their clip names (`clips`), so they stand at true size in true-scale scenes.
- All are documented in `config/scene_vocabulary.json`. Demo: `docs/engine_demo_story.mp4` (fixture `studio3d/fixtures/story_demo.json`).

**Bug found and fixed:**
- **Animal models went flat-shaded and lost their fur after the first beat of a reel.** three.js geometry clones share `userData`, so the "smoothed" mark on the first beat's copy also marked the cached original, and later beats skipped smoothing; the fur shells then showed nothing. Only the copy is marked now.
  - **This is in the live "Alive Or Not?" (`1302c154_v3`):** its cats are faceted with no fur. A republish would fix it.

## Progress, round 6: timing to the voice, camera craft, captions (2026-12-13)
**Built:**
- **Word cues everywhere:** `end`, `reveal` and the camera and `dof` blocks now accept `{"word": "..."}` too, on top of `at`, `until`, `from` and `start`. A dog can start walking on "walks", stop on "water", and a stat can pop on "sixty".
- **Camera follow** (`camera.follow`): `pan` keeps a moving subject in shot from a fixed camera; `track` travels alongside it (position read as an offset from the subject). `amount` blends with the scene's own aim.
- **Rack focus** (`dof.focus` as a list of `{at, target}`): focus pulls from one subject to the next over `dof.rack` seconds.
- **Count-up stats** (`stat` with `count: true`): the number counts up, keeping its prefix, suffix and decimals. It is opt-in, so years and ratios never animate.
- **Keyword captions** (reel-level `keywords`): key terms are coloured (`captions.keywordColor`, default primary) every time they are said; plurals and simple endings match. `scripts/revisualize_job.py` passes `keywords` through.
- Demo: `docs/engine_demo_cues.mp4` (fixture `studio3d/fixtures/cues_demo.json`, with real word timings).

**Bugs found and fixed:**
- **Animals walked sideways or backwards on paths:** the Quaternius animals face +x in their files. Library models now carry `forward`, and path facing uses it. Hand-set rotations are unchanged.
- **Stat labels rendered at about 7 px:** the label size was relative to a card with no font size of its own. It is now 42% of the stat size. This affects any re-render of a reel that uses `stat` (for the better).

## Roadmap: realism and accuracy (agreed 2026-12-13)
Plan: build every capability first, then regenerate all reels in one pass (no republishing in between). Work through these in order:
1. **Animals** (biggest gap):
   - stride-matched walking, so no foot sliding;
   - real coat colours and patterns per species, a lighter belly, root-to-tip fur shading, visible eyes;
   - search for better CC0 animal models (Poly Haven, Smithsonian Open Access, other CC0).
2. **Grounding:**
   - real 3D grass around objects;
   - sun direction and colour matched to the photographed sky;
   - a proper pond edge (rock models, wet soil).
3. **Camera:** motion blur on moving subjects, adaptive exposure, subtle lens character.
4. **Accuracy checks before publishing:**
   - true relative sizes;
   - plausible speeds and gravity;
   - labels that point at the part they name;
   - astronomy numbers from real data.
5. **Visual review:** an AI model looks at sampled frames and flags wrong or confusing visuals. Needs Claude or Gemini API access; Gemini prepaid credits are currently at $0.
6. **Realism and accuracy scorecard:** run it before the mass regeneration to see which reels are below the bar.
Known live issue to fix at regeneration: "Alive Or Not?" (`1302c154_v3`) has faceted cats with no fur.

## Progress, round 7: roadmap step 1, animals (2026-12-13)
**Built:**
- **Stride-matched walking:** a walk or run clip on an object with a `path` advances by distance travelled, one cycle per stride. The stride is measured from the clip's own foot bones. Feet stay planted whatever the path's speed or easing. A warning fires when a path is more than 4x faster than the clip walks. `stride: false` or a number overrides.
- **Coats:** each species has realistic base colours plus a shader coat in `config/assets/library.json` (`material_colors`, `coat`): darker back, lighter belly (countershading, world-up based), optional `patches`, and natural `mottle`. An object may override with its own `coat`, or `coat: false`.
- **Fur:** per-strand brightness variation and lighter tips (`fur.tip`, default 0.3).
- Animal lineup fixture: `studio3d/fixtures/animal_lineup.json`.

**Bug found and fixed (affects any reel with a photographed environment and a camera standing back):**
- **Black sky and a black horizon line from ambient occlusion.**
  - The photographed backdrop (sky dome, projected ground, depth-only earth) is now kept out of the AO pass. Subjects are grounded by real sun shadows.
  - AO has a reach limit just past the farthest subject.
  - The AO denoiser's lens is synced every frame.
  - A NaN guard was added on the AO blend.

**Model search (CC0 only):**
- No realistic, rigged, CC0 animal set was found. Quaternius (what we use), Kenney, KayKit and Poly Pizza are all stylised. Poly Haven has no rigged animals, only a horse statue.
- Conclusion: keep upgrading our own models (coats, fur, gait).
- Still open:
  - Eyes: the dog and wolf have no eye material, so eyes need per-species placement.
  - Smithsonian Open Access scans: check directly for static hero shots (e.g. skeletons).

## Progress, round 8: roadmap step 2, grounding (2026-12-13)
**Built:**
- **Sun read from the photo** (look `environment.sun: "sky"`; on for field_real, garden_real and outdoor_daylight):
  - The brightest patch of the photographed sky gives the key light's direction and colour.
  - How much it outshines the rest of the sky sets how sunny it is. Overcast photos give weaker, softer shadows and a lighter shadow catcher.
  - Verified: the camera aimed at the computed direction sees the sun in the clear-sky photo.
- **Contact shadows** on photographed grounds (`environment.ground.contactShadow`, default 0.5): a soft dark patch under each grounded subject that follows it and fades as it lifts off. Stronger under overcast skies.
- **3D grass** (`environment.ground.grass`, on in field_real; scene `grass` to tune or turn off; object `noGrass`):
  - instanced blades around the camera's subject, each coloured from the photo at its root;
  - wind sway, random lean, thinning towards the rim;
  - never in water.
- **Natural pond bank** (water `edge`): real scanned rocks around the rim, half sunk, plus a band of dark wet soil. Water `reflectivity` (default 0.6) stops ponds mirroring the sky like a sheet of chrome.
- Demo: `docs/engine_demo_grounding.mp4`.

## Progress, round 9: roadmap step 3, camera (2026-12-13)
**Built:**
- **Adaptive motion blur** (`renderer.motionBlur.adaptive`, `maxSamples` 8, `pxPerSample` 3):
  - Each video frame measures how far subjects and the view move on screen across the shutter, and uses 1 sub-frame when still and up to 8 when fast.
  - Measured on the cue demo: 3.1 sub-frames per frame on average instead of a fixed 4, and a 32 s render instead of 37 s. Fast moments get more blur than before.
  - Bone animation inside a model is not measured; a node's own movement is.
- **Lens character** (look `post.lens` {distortion, softness}; on in the five photographic looks):
  - slight barrel distortion, scaled so the corners stay inside the frame;
  - softness towards the edges.
  - Only the 3D picture is affected, never text. Tags and the spotlight are corrected for the distortion, so they still sit on their objects.
- **Exposure** (`camera.exposure`):
  - stops as a number or expression, deterministic;
  - `{auto: true}` meters the photographed sky in the direction the lens faces, against the median sky brightness: -0.7 stops facing the sun, +0.4 facing darker sky in the clear-sky photo.
- Demo: `docs/engine_demo_camera.mp4`.

## Progress, round 10: roadmap step 4, accuracy checks (2026-12-13)
Run on every beat by lint, so they also gate publishing. "accuracy:" messages block publishing; "accuracy (check):" ones are advisory (`Scene3DDirector.SOFT_MARKERS`).
- **True size:**
  - Animals (species heights) must be within 2x of real size at the scene's `units_per_metre`, or within 2x of each other when no scale is set.
  - Specimens that vary (plants, rocks, fruit) get an advisory check at 3x.
  - Exemptions and overrides: `notToScale` / `stylised` exempt an object; `real_height_m` on an object sets its own real size (e.g. kittens).
- **Speed:** an animal on a path may not exceed 1.3x its real top speed (`max_speed_mps` in the library).
- **Planets:** with `km_per_unit`, the radius must be within 1.5x of NASA's mean radius. Without a scale, bodies that are not to scale relative to each other get an advisory to say "not to scale".
- **Labels:** a tag is flagged (advisory) when its words name some other object or library item and not the thing it points at. "lungs" on a dog is caught; state words like "alive" pass.
- **Verified:** a deliberately wrong scene raises all four errors. The demos and the two published outdoor redesigns are clean; the kittens in 1302c154 now declare `real_height_m: 0.14`.
- **The walk-rate warning** ("faster than its ... clip") is now advisory.
- **Not covered yet:** gravity and other physics constants in `sim` blocks, and distances in astronomy scenes (only radii are checked).

## Progress, round 11: audit fixes, physics checks, scorecard (2026-12-13)
An audit of one still per scene type (anatomy, biology, chemistry, molecules, physics, planets, maths, photoreal lab) found these to fix:
- **Living tissue** for anatomy models (default; `tissue: false` or `{wet, glow, mottle}`):
  - soft organs are moist and glossy (clearcoat), with a gentle sheen, a faint glow of light scattered inside, natural mottling and a deeper muscle colour;
  - pale parts (bone, cartilage) stay matte.
  - This replaces the flat "red plastic" look.
- **Natural water ripples:** 48 random-direction waves with a falling spectrum (tileable, 512 px), and a calmer default distortion (2.5).
- **Physics accuracy checks** for `sim`:
  - gravity must be Earth's, or that of the body named in `sim.world` (moon, mars, ...);
  - restitution above 1 and non-positive mass block publishing;
  - extreme friction and slow or fast playback are advisories ("say slow motion").
- **Automatic "Not to scale" note** on scenes whose planets or stars are drawn at mismatched sizes (`notToScaleNote: false` hides it).
- **Scorecard v2 (roadmap step 6):**
  - `realism` (real assets against primitives, plus photographed environments) replaces `narrator`, which was always 0 because no narrator is built;
  - `science` uses the accuracy checks, counting each issue once;
  - `--real` and `--jobs` options.
  - Bench: 81.5 before the note and dedupe, then 84.8.
  - 1302c154's science score still counts the kittens in the old design. The regeneration source (`designs_real`) has them fixed.

## Studio Tools page (2026-12-13)
`/tools` (linked as "🧰 Tools" in the Studio header). API: `src/api/tools.py` (`/api/tools/*`, signed-in only). Page: `src/web/tools/`.
- **Syllabus:**
  - browse class, subject, chapter and topic from the NCERT index;
  - open a topic to see the fact it must teach, its storyboard and its syllabus grounding (local NCERT text, when indexed);
  - select topics and queue reel jobs on a tier (topics with a job are skipped).
- **Quality:**
  - per live reel, a background check runs the scorecard (realism, accuracy, sync, audio, …) plus the renderer's accuracy and layout lint, and grabs 4 frames;
  - shows blocking problems and advisories.
- **Regenerate:** every live reel with its design (outdoor real, redesign or original), quality and latest local render.
  - **Preview** re-renders and checks without publishing.
  - **Compare** plays the live and new videos side by side.
  - **Publish** and **Rollback** change the live app and need a confirm.
  - Rollback is new in `scripts/publish_revisual.py --rollback`: it points the reel back to the video before its last republish and logs the change.
- **Assets:** every model, photographed environment and texture, with licence, source, real size and animation clips.
  - Thumbnails come from Poly Haven or are rendered locally into `output/thumbs` ("Render missing thumbnails").
- Heavy work runs as background tasks, one at a time, listed under "Background tasks".
- Tests: `tests/test_tools_api.py`.

## New reel form, rebuilt around the current capabilities (2026-12-13)
- **Topic:**
  - "From the syllabus": Class 1–12, subject, chapter and topic cards with the fact each teaches; the reel is created from the NCERT pack (`pack_id`).
  - "Any topic": free text; school topics still get NCERT grounding by retrieval.
- **Visual world:** Auto or any of the 11 looks, with rendered previews (`/api/tools/create-options`, `output/thumbs/look_*.png`). A chosen look is passed to the scene designer and enforced on the plan.
- **Engagement & accuracy:**
  - quiz moment at the end, built from the reel's own quiz;
  - key terms coloured in the captions (the syllabus terms actually spoken);
  - stay within NCERT (the writer gets the NCERT section text; notes limit raised to 3,600 characters);
  - camera: auto, cinematic or steady.
- **Where it is honoured:**
  - choices are stored in `ReelJob.options`;
  - `src/services/reel_options.py` covers grounding for the writer, the look for the designer, and `apply()` on the final render spec (quiz, keywords, camera).
  - Tests: `tests/test_reel_options.py`.
- **Verified on the live "Alive Or Not?" spec:** 4 key terms and a 4-option quiz card on the last beat, rendered correctly.

## Whole chapter / whole book, and Claude as the script engine (2026-12-13)
- **New reel form → From the syllabus → "Make reels for":** One topic, Whole chapter (N) or Whole book (N).
  - A chapter or book is one batch (`/api/tools/syllabus/generate` with `scope`).
  - A dry run counts it first and the creator confirms.
  - Topics already live in the app (`existing_reel` in the pack) or with a job here are skipped.
- **Sequential:** each job carries `options.batch {id, index, size, label, sequential}`. The queue's `claim_next` skips a batch job while an earlier reel of the same batch still has work queued or running, so a book is made chapter by chapter, topic by topic, without blocking other reels.
- **Claude is the default script engine:**
  - `CLAUDE` uses Claude Sonnet 5.5 (`config/llm_models.json` → `claude`) through the Anthropic SDK: streamed, adaptive thinking, effort per profile, server-side refusal fallbacks.
  - AUTO now tries Claude first, then Gemini, then OpenAI.
  - Credentials: `ANTHROPIC_API_KEY` in `.env`, or `ant auth login`.
- Tests: `tests/test_batches_and_claude.py` (in-memory database).

## Voice, step 1: measured word timings (2026-12-14)
- **New `src/services/word_align.py`:**
  - faster-whisper (MIT, local and offline; model `Systran/faster-whisper-small` in `models/whisper/small`) listens to the finished narration, with the script as a hint;
  - script words are matched to the words heard, and words it missed are placed between their neighbours, never past the end of the audio;
  - captions keep the exact script words and only their times change.
- **Used after** the local Kokoro voice and the Gemini voice, which only estimated timings before. Config: `config/local_voice.json` → `align`.
- **Measured on "Order Of Operations"** (147 words, 7 s to align, 90% heard exactly): the old estimates were off by 0.53 s on average and 1.34 s at worst.
- **Hindi check:** Kokoro's Hindi voice `hf_alpha` spoke a test sentence, aligned at 100%. Sample: `docs/voice_samples/hindi_kokoro_hf_alpha.mp3`.
- **Applies to** reels made from now on. Live reels get it when they are regenerated.

## Writer v2 and designer upgrade (2026-12-14)

**Writer v2** (`src/agents/writer_v2.py`, prompts in `config/prompts/writer_v2/`; `pipeline.json` `writer_version: 2`, set 1 to go back):
plan → draft → critique → one revision if any of 8 scores (hook, clarity, reasoning, accuracy, engagement, visual, voice, payoff) is below `writer_v2.min_score`.
The plan fixes the one idea (one unifying principle, not a list of factors), the trap and why it tempts, an everyday Indian anchor, a story frame,
three hooks (best chosen), 5–7 beats each with a showable visual, a checked worked example, the payoff line and the **visual world** for the designer.
The age-calibrated voice replaces the old "Isaac Newton" persona. Same output contract as v1, so maths verification and the quiz are unchanged.
Calls per reel: 3 (plan, draft, critique) plus 1 revision when needed. The plan, scores and fixes are saved as `writer_report.json` in the job folder.
Blind comparison (`scripts/eval_writer.py`, results in `docs/writer_eval.md`): v2 won 3 of 3 topics, 50→62, 50→65, 48→57 out of 80.

**Designer** (`scene3d_director.py`, `config/prompts/scene3d_director.md`):
- Section 2b "Immersion and continuity": one world per reel built in beat 1 and kept, recurring hero objects that change, numbers shown as objects
  (floating text on a starfield is a failed scene), the visual aha staged hardest, trap vs truth side by side, fill the window, anticipation motion.
- Every beat carries the writer's planned visual, and every design and redesign call gets the reel's visual world.
- Prop and model docs are focused on the reel (full docs only for props that match the topic, narration or world, plus `director.core_props`):
  about 19k characters (≈5k tokens) less per designer call.
- Frame review now works without Gemini credits: on a Gemini failure (or `qa.json` `vision_engine: "claude_code"`) the signed-in Claude Code
  looks at ONE contact sheet of all frames (cheaper than one image per frame) and the weak beats are redesigned once. The review also checks
  immersion (text-only frames score 5 or less) and continuity with the reel's world.

## Weakness fixes (2026-12-14, later the same day)

- **Bigger 3D picture**: `maths` and `explainer_window` windows grew from 44% to about 62% of the screen (1080 x 1200 / 1180) with a compact header.
  Storyboards made before this keep the old window through `<layout>_v1.json` (Storyboard `layout_version` < 2), so old reels and their Hindi
  re-renders look exactly as designed. The `_v1` layouts are never offered to the designer.
- **Framing**: any text or number cut off by the window edge (less than `qa.json` `hard_crop_below_pct`, 75%, visible) is now a blocking problem,
  fixed by the auto-fix and the redesign loop. Set pieces may still run off the frame on purpose.
- **Designer rules**: frame the hero objects large (the world is context), long expressions go in a `formula` card, every shown symbol must match the
  narration exactly, and the last beat never invites the viewer to a quiz.
- **Writer rule checks**: the free explain gate (cause links) and a quiz-invitation check run on every draft; any problem becomes a "MUST FIX" for the
  editor and forces the revision. A trailing quiz invitation is dropped as a last resort.
- **Frame review never silently skipped**: a reel whose review could not run carries `NOT VISUALLY REVIEWED` in its QA notes.
  `scripts/review_published.py` reviewed what students actually saw in the published reels (frames from the final videos); results in
  `docs/published_review.md`.
- **Indian everyday props** (built from shapes, no licence issues): sabzi_stall, rupee_coin, rupee_note, railway_track, kitchen_counter,
  cricket_pitch, school_desk, chai_glass, clay_matka, steel_bucket, clothesline, steel_tiffin.
- **Reliability**: a server stop hands running tasks back to the queue without using an attempt (`queue.stop_worker`); spoken numbers parse correctly
  ("one hundred and forty", "two thousand five hundred", "1,250", "two and a half", lakh and crore); the writer report is saved after the job folder exists.
- **No silent failures**: `src/services/errors.swallowed()` prints one line and logs to `output/logs/swallowed.log`; applied to 38 fallbacks that
  used to hide their error.
- **Smaller files**: the studio page script is in `src/web/tools/studio/*.js` (10 files, loaded in order); the reels API is split into
  `reels.py`, `reels_system.py`, `reels_premium.py`, `reels_gates.py` and `reels_common.py`; the three pipeline stages moved from
  `orchestrator.py` (718 → 214 lines) into `stage1_blueprint.py`, `stage2_quiz.py` and `stage3_video.py`.
- **Bigger writer test**: `scripts/eval_writer.py` compares the published script with v2 on 12 topics over every class and subject, caches each topic
  (a usage limit only pauses it) and reports model-free rule checks next to the judge's scores.

## Framing by code (2026-12-14)

The published-reel review showed the designer's typed camera coordinates were the main cause of tiny subjects, cut-off words and floating labels: it never sees its frames.

- **Pinned labels.** A 3D `label` with `"pin": "<object id>"` sits just above that object's real bounds every frame (several stack upwards; `pinOffset`, `pinGap`). Code pins a free label to the object directly below it (`src/services/framing.py`); lone operators and `repeat` copies keep their positions.
- **Fitted cameras by default.** Each scene names its `focus` (1 to 4 ids) and uses `camera.fit`. A hand-typed camera is converted to a fit on the focus (else on what moves, appears, is labelled or is a person), keeping its viewing direction. `fit: false`, `tour`, `follow` and `sim` are left alone. Switch: `pipeline.json` `director.auto_framing`.
- **The fit is tighter.** It frames each mesh's own box (not one box around everything), includes the labels pinned to the subjects, and in window layouts reserves room only for the scene's own cards (captions and the header are outside the window).
- **Labels are checked.** The renderer's frame check now covers 3D labels: cut off at the window edge (feeds the TEXT CUT OFF rule) or under 2.5% of the window height.
- **layout_fix** widens a fitted frame (margin) when a subject, word or person is cut, and ignores set pieces running off the edge.

Measured on proof run 2's own scenes (no new design): renderer problems 113 → 91, no cut-off labels. Subjects only get bigger when the designer picks a tight `focus`; code cannot make a close-up of a beat whose subjects span the whole set.

## Concrete scenes: tags, motions, sounds, templates, a visual test set (2026-12-14)

- **Label tags.** Named 3D labels are drawn as filled tags in their colour (white or dark text by brightness), readable over any background (`render.json` `labelPlate`). Card captions are at least 28 px.
- **Real money.** The designer shows amounts as a few `rupee_note`/`rupee_coin` props of real denominations and counts with the things themselves, never pillars or tall stacks.
- **Teaching motions (`do`).** `move`, `onto` (land on another object), `hop`, `pulse`, `spin`, `shake`, `scaleTo`, timed with `at`/`dur` (expressions allowed for `repeat` copies). Props keep `do` and `path` through prefab expansion.
- **Sounds on events.** Appearing objects pop (money clinks); moves swish and land with a thud or clink; pulses pop; shakes tick. At most 4 object sounds per beat (`audio.json` `sfx`).
- **Teaching templates (`teach`).** `combine`, `groups`, `share`, `compare` expand in code (`src/services/teach.py`) into real items with spacing, ids, pinned labels and motions.
- **Fixes.** A fitted camera's first frame showed the end-of-beat state (the lazy solve left the sampled state in place); vision-retry redesigns now get the same code-side composition (templates, pins, fitted camera).
- **Visual test set.** `scripts/eval_visual.py --label <name>`: 10 fixed topics (`config/visual_eval.json`), scripts cached once, designer + one review per topic, results in `docs/visual_eval.md`.
