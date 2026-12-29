# Taking the engine to the next level (research, 2026-12-29)

What holds reels at about 5.2/10 today, measured on 48 Class 1-2 reels: the main things are too small, cropped or crowded (about 40%
of reviewer notes), they float or pass into each other, they look built from boxes, and the idea isn't shown at the moment it is said.
Most of these are **geometry and layout** problems. Current research agrees that language models are good at deciding *what* belongs
in a scene and bad at deciding *where* it goes. The ideas below are ranked by expected effect on those numbers, then by cost.
Every tool listed is free to run on this Mac (Apple M5, 16 GB); licences are noted.

## 1. Relations in, coordinates out: a physics-checked layout solver (biggest effect)

**Now:** the designer writes x/y/z numbers for every object; code then repairs (settle, separate, spread, fit). Repairs fix symptoms,
and more than half the designs need an extra Claude Code round.

**Next:** the designer writes *relations*: "6 mangoes in rows on the tray", "basket left of tray", "Albie beside, pointing at
mango 3", "camera: the tray fills the frame". A solver places everything: it checks supports (nothing floats), checks collisions
(nothing intersects), keeps things in the safe frame and at the size a child can count. Teaching pieces already work this way, and
they are the best-scoring scenes. This extends the idea to every object.

- The pattern from 2026 papers: PhyScensis (LLM agent, then a physics solver, then a feedback loop), Scenethesis (a layout draft, then
  vision-guided refinement, with fewer collisions and stability failures), PhyScene3D (says LLM scene graphs produce floating stacks
  unless physics corrects them), LayoutVLM (differentiable optimisation of the layout).
- Free tools: our own JS solver (supports and collisions from three-mesh-bvh, already a dependency), or Rapier physics (Apache-2.0,
  runs in the same page) to let things fall and rest for a second before frame 0.
- Effect: removes the floating, overlap and most cropped or tiny cases at the source, and cuts repair rounds, which are the real speed limit.

## 2. A local vision model in the loop: free, unlimited reviews

**Now:** every review and repair uses Claude Code, and its 5-hour limit is what stops batches. Gemini has no credit.

**Next:** run **Qwen3-VL** (Apache-2.0; 4B or 8B fit in 16 GB) on the Mac through **mlx-vlm**, which also accepts video. It can look
at every rendered beat during design, say what's wrong ("mango cut off at the left", "number 4 not visible") and drive the cheap
repairs. Claude Code stays for writing and the hard redesigns. This is the "vision-guided refinement" step of Scenethesis, with no
cost and no usage limit.

- Do first: measure how often its verdicts agree with Claude Code's on the 218 Class 2 beats we already scored.

## 3. Measure learning, not just looks (TeachQuiz)

Code2Video's TeachQuiz has a model watch the generated video and then answer the topic's quiz; whether it can answer measures
whether the video taught the idea. Our reviewer scores looks and per-frame accuracy, which is not the same thing. Add a TeachQuiz score
to `review_published.py` and the young test set: the local VLM watches the reel at 2 fps and answers the reel's own quiz plus the
pack's core fact. EduVideoBench (May 2026) and PhyEduVideo report the same gap we see: visual quality and conceptual correctness move
separately.

## 4. Real things instead of boxes

- **Poly Haven** models (CC0, "hyperreal") have a public API: script a downloader for everyday objects (fruit, utensils, toys,
  furniture) into `studio3d/assets`, with licence notes. **BlenderKit** has a CC0 filter.
- **Image-to-3D** for what no library has, such as a Diwali diya, a ginladi or a specific Indian vegetable. Generate a reference picture,
  then turn it into a 3D model once and keep it:
  - TRELLIS.2 (MIT code; check the bundled DINOv3 encoder's licence) is the best quality, but needs a 24 GB NVIDIA GPU, so it isn't
    practical here.
  - TripoSR (MIT) is lighter and runs on small GPUs.
  - Hunyuan3D-2.1 runs on Macs, but its community licence excludes the EU, UK and South Korea and caps use at 1M monthly users. Avoid
    it for an app.
- Rule: every generated model gets a human look before it enters the library (the same CC0 discipline as now).

## 5. Light that looks real

- We are on three.js **r186** with the WebGL renderer. r186 adds a **progressive LightProbeGrid** (indirect light from spherical
  harmonics), which gives rooms the soft bounce light they lack today. **SSGI** (screen-space global illumination, r184) needs the
  WebGPU renderer with TSL. Moving the engine to WebGPU is a large port, so try probes first.
- **Bake once, render fast:** path-trace each room kit once with **three-gpu-pathtracer** (WebGL2) into light maps and probes. Every
  reel in that room then gets path-traced lighting at normal render speed.
- **Photoreal rooms from Gaussian splats:** **Spark** (MIT, World Labs; three.js r180+, PLY/SPZ/SOG) draws splats and our meshes in
  one scene. A real classroom or kitchen captured once on a phone (with a free splat trainer) becomes a background that looks like
  video, with our objects and Albie inside it. This is the biggest jump in realism available, but it needs capture work and checks
  that shadows and occlusion combine correctly.

## 6. Albie moves like a person

Text-to-motion models now produce good body motion:
- **Kimodo** (NVIDIA, March 2026): Apache-2.0 code; weights under the NVIDIA Open Model License; SMPL-X skeletons.
- **HY-Motion 1.0** (Tencent).
- **MoMask**, which outputs a 22-joint skeleton (no hand twist).

Generate a clip library offline (point, count on fingers, give, walk in, crouch to the table, clap) and retarget it to Albie's VRM.
We need to write that retarget step: SMPL-X to VRM humanoid bones is a known mapping. Albie then gets natural motion instead of
hand-set poses.

## 7. Sound

- **Hindi:** the free Microsoft edge-tts voice failed in today's test ("No audio was received") and the code fell back to a
  synthetic placeholder voice. Commercial use of that voice also needs Azure anyway. Replace it with a local model:
  **IndicF5** (MIT per the government AIKosh catalogue) or **Indic Parler-TTS** (Apache-2.0, gated). Check each model card's licence
  and run a listening test. Also make a TTS failure fail the reel, never fall back silently.
- **English:** keep Kokoro. One 2026 test scored it above the Indic models even on Hinglish, and our check finds 91-100% of words
  heard as written. **Chatterbox** (MIT) adds emotion control, but its README marks it retired research (August 2026).
- **Music:** **ACE-Step 1.5** (MIT per the model card mirror; check the official repo) runs on consumer hardware. Use it to make our
  own library of calm learning beds, one per mood, once. Stable Audio Open's terms forbid commercial use.
- **Timing:** Whisper small serves word alignment well (94-99% matched); no change needed.

## 8. How the work is organised

- Exemplars feed back automatically (built today: beats scoring 8+ become worked examples).
- Planner, then layout solver, then local-VLM critic, then Claude Code redesign only for what the critic can't fix: Claude Code calls
  drop to the creative parts.
- Every change is measured on the fixed young test set (`eval_visual.py --set young`) before it ships.

## Suggested order

| Step | Work | Expected effect | Size |
|---|---|---|---|
| 1 | Local Qwen3-VL critic (mlx-vlm), agreement test against Claude Code | Free, unlimited reviews; batches stop hitting the 5-hour limit | 1-2 days |
| 2 | Relation-based layout solver for all objects | Floating, overlap, tiny and cropped down sharply; fewer repairs | 1 week |
| 3 | TeachQuiz score in the reviewer and the test set | Measures whether reels teach | 1 day |
| 4 | Poly Haven downloader plus image-to-3D for missing props | Fewer box-built things | 2-3 days |
| 5 | Local Hindi TTS (IndicF5 or Indic Parler) | Hindi works, free and licensable | 1-2 days |
| 6 | LightProbeGrid, then baked room lighting | Real bounce light in rooms | 2-4 days |
| 7 | Motion clip library (Kimodo or HY-Motion), retargeted to Albie | Natural body motion | 1 week |
| 8 | ACE-Step music library | Our own licence-clean music | 1 day |
| 9 | Gaussian-splat rooms (Spark) | Video-like backgrounds | 1-2 weeks, needs capture |

## Results so far (2026-12-29)

| Step | Outcome |
|---|---|
| 1. Local vision critic | **Not adopted as a reviewer.** Qwen3-VL 8B (4-bit, mlx-vlm, its own venv `models/vlm`) scored 60 Class 2 frames: Pearson 0.07 against Claude Code, about 2 points kinder on average (7.1 against 5.1). As a yes/no checklist it is near coin-flip on "cut off" and "small" (it never called anything small). The engine's own geometry checks stay in charge of those. Kept for multiple-choice understanding (TeachQuiz) and descriptions. Tool: `scripts/vlm_agreement.py`. |
| 2. Layout by relation | **Done.** Any object may say `place: {on \| in \| beside}`; the engine measures both real shapes and puts it there before settle and spread. Test: a tray onto a table, mangoes onto the tray, a basket beside it, an apple into the basket, all from wrong starting numbers. The designer prompt and vocabulary teach it. |
| 3. TeachQuiz | **Done:** `scripts/teachquiz.py` (picture sheet in order, no sound, the reel's own quiz, minus a no-picture control). Class 2: the quiz is too easy to measure the pictures (40 of 44 answered with no pictures; mean +0.07; only Collecting Data +1.0). So `--visual` asks counting questions only the pictures can answer, from the design's counting pieces: 11 of 13 counted right, but only 5 reels had counting pieces at all, which confirms most counting scenes were hand-built. |
| 4. Real assets | **19 Poly Haven CC0 models added** (brass and wooden kitchenware, a football, a bucket, a basket, stools, tables, an oil lamp, crates, flowers, a wall clock, a carved elephant). Image-to-3D (TripoSR) not downloaded: it needs a reference picture of each object and we have no free image source, while the procedural props already cover the Indian gaps (diya, ginladi, flags). |
| 5. Hindi voice | **Done, without a gated download.** Kokoro's own Hindi voices (Apache-2.0, already installed; male `hm_omega`) replace edge-tts, which returned no audio and needs an Azure licence for commercial use. Each beat is voiced and timed on its own: 90-100% of words matched, against 24% when the whole narration was timed at once. Known accent: त sometimes sounds like ट. IndicF5 and Indic Parler-TTS need your Hugging Face account to accept their terms; they are worth a listening test later. A failed voice now fails the reel instead of shipping a placeholder. |
| 6. Light | **Tried, rejected for now.** three.js r186's LightProbeGridWebGL (one bounce) removed the sun's shadows and flattened rooms, whatever the environment scale. The code is kept behind `renderer.probeGI` (off). |
| 7. Motion | **Blocked here.** HY-Motion: Tencent community licence plus a 24 GB NVIDIA GPU. Kimodo: built for NVIDIA GPUs plus an 8 GB Llama text encoder. Free alternative to try next: CMU motion capture (free to use) retargeted onto Albie with three.js's own SkeletonUtils. |
| 8. Music | **Done.** Five instrumental beds (curious, calm, bright, wonder, Indian) made locally with ACE-Step 1.5 turbo (MIT) on the Mac, about a minute each. One per reel replaces the synthesised loop at the same level under the voice. Rebuild: `models/music/venv/bin/python -P scripts/music_beds.py`. |
| 9. Splat rooms | **Feasible but needs capture:** Spark (MIT) runs on our three.js r186. It needs real rooms filmed on a phone and trained with a free splat trainer (for example Brush or OpenSplat on a Mac). Not started. |

## Sources

- Image-to-3D licences and Mac tests: [AssetFurnace test](https://assetfurnace.com/blog/open-source-image-to-3d-tested), [2026 tool guide](https://builderai.tools/blog/single-image-to-3d-model-pipeline-2026), [licence comparison](https://2dto3d.app/open-source-image-to-3d), [agency licence guide](https://www.itechguides.com/which-ai-3d-model-generator-can-an-agency-use/)
- Path tracing and WebGPU: [three-gpu-pathtracer](https://github.com/gkjohnson/three-gpu-pathtracer), [Rayzee](https://cdn.jsdelivr.net/npm/rayzee@6.2.0/README.md), [three.js r184 SSGI note](https://buttondown.com/wawasensei/archive/sensei-notes-09-a-racing-game-an-infinite-world), [three.js r186](https://cgworld.jp/flashnews/01-202610-Threejs-r186.html), [WebGPURenderer manual](https://threejs.org/manual/en/webgpurenderer.html)
- Gaussian splats: [Spark](https://github.com/sparkjsdev/spark), [Spark 2.0](https://www.worldlabs.ai/blog/spark-2.0?hl=en-US)
- Layout research: [PhyScensis](https://arxiv.org/html/2602.14968v1), [PhyScene3D](https://arxiv.org/pdf/2606.01649), [HOG-Layout](https://arxiv.org/html/2604.10772v1), [Scenethesis](https://iclr.cc/virtual/2026/poster/10009362), [LayoutVLM](https://arxiv.org/html/2412.02193v3)
- Motion: [Kimodo](https://rits.shanghai.nyu.edu/ai/nvidia-releases-kimodo-controllable-text-to-motion-for-characters-and-humanoid-robots/), [MoMask port](https://huggingface.co/ZeyuLing/Motius-MoMask-HumanML3D), [ARDY](https://github.com/liylo/ardy)
- Vision models: [Qwen3-VL](https://github.com/qwenlm/qwen3-vl), [mlx-vlm](https://pypi.org/project/mlx-vlm), [Qwen3-VL in LM Studio](https://lmstudio.ai/models/qwen3-vl)
- Evaluation: [EduVideoBench](https://arxiv.org/abs/2605.26918), [Code2Video / TeachQuiz](https://arxiv.org/pdf/2510.01174), [PhyEduVideo](https://arxiv.org/html/2601.00943), [EduAIGV-1k](https://arxiv.org/html/2603.03066)
- Hindi TTS: [Indic Parler-TTS](https://huggingface.co/ai4bharat/indic-parler-tts), [IndicF5](https://huggingface.co/ai4bharat/IndicF5), [AIKosh IndicF5 entry](https://aikosh.indiaai.gov.in/home/models/details/aibharat_indicf5.html), [Hinglish TTS comparison](https://harrrshall.github.io/hinglish-tts/)
- edge-tts failure: [edge-tts issue 443](https://github.com/rany2/edge-tts/issues/443)
- English TTS: [Modal open-source TTS](https://modal.com/blog/open-source-tts), [Cekura TTS guide](https://www.cekura.ai/blogs/open-source-tts)
- Music: [ACE-Step 1.5](https://github.com/ACE-Step/ACE-Step-1.5), [ACE-Step 1.5 paper](https://arxiv.org/abs/2602.00744), [Stable Audio Open terms](https://techcrunch.com/2024/06/05/stability-ai-releases-a-sound-generator/)
- Assets: [Poly Haven](https://polyhaven.com), [free 3D model sites](https://app.cinevva.com/guides/free-3d-model-sites)

## Young test set after the next-level steps (2026-12-29)

Fresh designs each run, so a topic moves about ±1 between runs on its own (the reviewer and the designer both vary).

| Topic | Published | young_next1 | young_next2 (after fixes) |
|---|---|---|---|
| Numbers On A Number Line | 4.5 | 3.88 | 5.38 |
| Ten Frame Fun | 4.9 | 5.12 | 4.75 |
| Shapes In Everyday Things | 4.9 | 4.43 | 4.14 |
| Collecting Data | 4.3 | 2.88 | 3.88 |
| Tens And Ones | 5.5 | 4.12 | 3.88 |
| How Much Can We Spend? | 4.2 | 4.57 | 3.86 |
| Sharing Equally | 4.4 | 4.67 | 3.67 |
| Making Groups | 4.8 | 3.0 | 3.25 |
| Seasons And Months | 4.6 | 5.0 | 3.0 |
| Matching Objects To Shadows | 4.6 | 2.71 | 2.14 |
| Mean | 4.67 | 4.04 | 3.80 |

Fixed from these runs: a series of labels (a number line's numbers) keeps its spacing; camera.fit finds parts inside framed groups and
frames what a lone label names; counted copies over 1.6x (single things over 4x) go back to the designer; repairs see each teaching
piece's short `teach` form (a copied empty kit group is flagged); the reviewer retries a bad JSON reply; teaching pieces read their
things from `objects`/`things` and `{name}` too, and everyday names (ball, pencil, bowl, tiffin) get real shapes, so shadow_match
draws real shadows instead of an empty board (found after young_next2; not yet re-measured).

Still weak: tiny counted things (laddus) and enlarged look-alikes (Sharing Equally); Seasons month tiles crowded with labels; teaching
pieces floating at the designer's height instead of resting on a table.
