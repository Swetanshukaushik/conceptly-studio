# Engine plan: the most affordable reel platform that still looks good

Written 2026-11-20. Every number marked *measured* comes from a real job's cost log in this repo; every number marked *target* is a goal to be proven, not a result.

## 1. Where the money and the failures actually are

| Fact | Evidence |
|---|---|
| A Free reel cost $0.206: four Gemini text calls, 35k output tokens (63% of cost), 102k input tokens (37%). Three of the four calls were scene-design calls. | measured, job `ed499ca5` |
| A Premium reel costs $0.25 to $0.45; nine pictures were $0.37 of it. | measured, neuron and satellites jobs |
| One Omni clip is $0.80 (8.04 s at $0.10/s). A clip on every beat of a 36 s reel is about $4. | measured |
| Gemini Flash prices double on 2027-01-01. | `config/providers.json` |
| 62 of 418 jobs failed: missing scene plan 10, credits exhausted 8, scene validation 5, code bugs 2, short renders 4. | measured, DB |
| Jobs run inside the web process (FastAPI BackgroundTasks); a restart loses them. | `src/api/reels.py` |
| `output/` is 6.5 GB; SQLite single file; Python 3.9; deprecated `google.generativeai`. | measured |

Design rule that follows: **pay a model only for what only a model can do, and never pay twice for the same thing.** The engine already saves checkpoints and a spend ledger; the plan builds on both.

## 2. Target unit economics (to be proven by the eval in Phase 0)

| Tier | Today | Target | How |
|---|---|---|---|
| Free | $0.21, 5 min | $0.05 to $0.08, 2 min | recipe-first scene design, cached manual, cheap repairs, batch mode |
| Premium | $0.25 to $0.45 | $0.15 to $0.25 | fewer unique pictures, reuse library, parallax motion instead of flat pictures |
| Premium Video | $1.1 (1 clip) | $0.8 to $1.3 with 2 hero clips | hero clips only; parallax everywhere else |
| Ultra | about $4 to $7, unmeasured | keep optional | a clip per beat is the only way to full AI video today |

## 3. Cost architecture (the "most affordable" half)

1. **Recipe-first scene design (Free).** Output tokens are the bill. Today the model writes 8k to 14k tokens of raw 3D JSON. Change it to write a compact spec (recipe name, parameters, overlay text, camera intent: roughly 1.5k to 3k tokens) that a deterministic compiler expands into the scene JSON using the existing validated recipes (sim recipes, graph and table prefabs, molecule prefabs). Fewer tokens, and far fewer lint failures because the compiler only emits valid objects. Free-form JSON stays as the fallback for topics no recipe covers. *Target: -60% output tokens.*
2. **Smaller manual per call.** The director prompt is 74 KB for every subject. Send only the sections the routed pack needs (a maths reel does not need the simulator manual). Use Gemini context caching for the static part. *Target: -40% input cost.*
3. **Repair ladder, cheapest first.** (a) deterministic auto-fix (below), (b) cheap-model repair of only the failing beats (already added), (c) full model only if (b) fails. Never resend the whole plan.
4. **Batch mode for non-urgent reels.** Batch APIs are cheaper than live calls; production runs queued overnight go through batch, interactive "make this now" stays live. *Needs a measured discount before it is counted in the targets.*
5. **Asset library.** Hash every generated picture and clip by prompt and style; reuse across reels (an axon, a satellite, a Newton's-cradle). The cache exists per prompt; make it a searchable library with a similarity lookup so a new reel starts from existing assets.
6. **Motion without paying per second.** Premium looks like a slideshow because nothing moves inside a picture. Add local, free 2.5D motion: estimate depth for each still with an open model (Depth Anything V2 class, runs on the Mac), split into layers and render real parallax camera moves plus procedural FX (drifting particles, glow pulses) in the existing three.js engine. AI clips are then reserved for one or two hero beats. This is the main lever for "high quality, affordable video". *Risk: depth artefacts on some pictures; needs a visual eval before it ships.*
7. **Model routing by task.** Lite model for hooks, repairs, title/hashtag copy, picture-cause checks; mid model for script; best model only for the first scene plan. Route by measured pass rate, not by guess.
8. **Hard budgets everywhere.** The ledger already caps per reel. Add a per-day and per-month cap, an alert at 80%, and a circuit breaker that stops new jobs on the first 402/429 so credits running out fails one job, not eight.

## 4. Quality architecture (the "high quality" half)

1. **Deterministic auto-fix before any model.** The renderer already reports "cropped", "overlap", "subject too small", "card covers subject". Write a fixer that acts on those: compute scene bounds, set camera distance and target to fit, move the card anchor, shrink the card. Most of the 17 to 31 layout notes per reel should disappear for free. This is the hand-fixing I did on the nine reels, turned into code.
2. **Frame review loop.** Render three frames per beat to one contact sheet, one cheap vision call, fix only flagged beats, one retry. Cap at one loop so cost stays bounded.
3. **Narration rewrite step.** The "explains why" check, the hook check and the number check run on the script; if one fails, one cheap rewrite call with the failure text, then re-check. A script that still fails is flagged for the human gate instead of rendering.
4. **Facts from a curated base.** Replace "search Wikipedia" with a local, per-syllabus knowledge base (the repo already has `config/syllabus/`): chunk the syllabus topics and approved sources, retrieve by embedding, cite the chunk. Wikipedia stays as a second source. Coverage becomes predictable per topic instead of swinging.
5. **Clip quality.** For Omni: prompt for one object on one path; reject drift automatically (already done); regenerate a failed clip once with the reviewer's note. Do not try to fix particle direction in the prompt; use the Free engine for particle motion instead.
6. **Eval harness (the safety net).** A fixed set of 30 topics across physics, chemistry, maths, biology, history. One command runs them and reports, per reel: gate score, vision-judge score, cost, time, failures. Every change above must beat or match the baseline before it merges. Without this, "optimised" is an opinion.

## 5. Backend architecture (the "reliable" half)

1. **Durable job queue.** Replace BackgroundTasks with a jobs table plus worker processes: lease and heartbeat, idempotent stages (the existing checkpoints already make stages resumable), retry with backoff, dead-letter state, and a failed-jobs screen with "retry from the failed stage". A restart resumes instead of losing work. SQLite in WAL mode is enough for one machine; move to Postgres when there is more than one worker host.
2. **Error taxonomy.** Classify failures (quota, provider outage, validation, bug, timeout). Quota and outage: pause the queue and alert; validation: auto-repair path; bug: dead-letter with the trace. The 62 failures above map directly onto this.
3. **Provider layer.** One interface for text, image, voice and video with fallback chain and per-provider health (the media gateway already does this for images and clips; bring text under it). Make the SDK swap (`google.generativeai` to `google-genai`) one adapter change, and move to Python 3.12.
4. **Observability.** Structured logs with a job id on every line, a per-job timeline (stage, seconds, cost), a spend page (today, 7 days, by tier, by model), and the alert rules from section 3.
5. **Storage lifecycle.** Keep finals and checkpoints; delete intermediates (frame folders, raw renders) after 14 days; tests and scratch renders go to a temp area that is purged. Daily DB backup. Move finals to S3-compatible storage when serving beyond localhost.
6. **Security and exposure.** Bind to 127.0.0.1 by default (it listens on all interfaces today), rate-limit login, no default admin password in production.
7. **Concurrency.** Cap concurrent renders to CPU cores and concurrent paid calls to the provider's rate limit, so a batch of 50 does not stampede.

## 6. Phases (order matters: measure, then fix, then optimise)

**Phase 0, week 1: measurement and safety (no new features).**
- Eval harness with 30 topics; record baseline cost, pass rate and quality per tier.
- Spend dashboard and daily cap; circuit breaker on 402/429.
- Fix the two code bugs from the failed-job list; add the failed-jobs screen.
- Exit: one command prints the baseline table; credits running out stops the queue cleanly.

**Phase 1, weeks 2 to 3: reliability.**
- Durable queue with leases and retries; resume from any stage; error taxonomy.
- Storage lifecycle and backups; bind to localhost.
- Exit: kill the server mid-batch of 20 reels; on restart all 20 finish with no repeated paid calls.

**Phase 2, weeks 3 to 5: Free tier cost and quality.**
- Deterministic layout auto-fixer, then recipe-first compiler, then per-pack manuals with caching.
- Frame review loop; narration rewrite step.
- Exit (target): Free reel at or under $0.08, layout notes under 5, "explains why" pass rate above 80%, on the 30-topic set.

**Phase 3, weeks 5 to 8: Premium and Premium Video.**
- Parallax-and-FX motion for stills; asset library with reuse.
- Curated fact base for the syllabus; hero-clip selection.
- Exit (target): Premium at or under $0.25 with visible motion on every beat; Premium Video at or under $1.3.

**Phase 4, weeks 8 to 10: platform.**
- Python 3.12 and SDK migration; Postgres if multi-worker; publish adapters (Conceptly Core first) and metadata copy (title, caption, hashtags).
- Exit: a reel goes from topic to published with no manual file handling.

## 7. What I need from you
- The revenue model and a target price per reel; it decides which tier to push and how much unit cost is acceptable.
- A real `CONCEPTLY_API_KEY` (the current value is empty) to test publishing.
- A yes on a small paid budget for Phase 0 and 2 evals (about $15 for the 30-topic baseline on current code, then about $5 per re-run; these are estimates).
- A decision on the legal checks (music, Einstein photo licence, Omni and Kokoro output terms) before anything is sold.

## 8. Risks
- Recipe-first design limits variety; mitigated by the free-form fallback and the eval's variety check.
- Parallax from estimated depth can tear on thin objects; ship per-tier only after the visual eval.
- Batch discounts and Omni pricing may change; none of the targets assume a discount that has not been measured.
- Hand-written content proved the renderer can look good; it did not prove the model can direct it. The eval must run on model-written plans, not mine.
