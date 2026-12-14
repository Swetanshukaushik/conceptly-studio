# What to build next

Written 2026-12-10. State today: the app's live mode shows 48 real reels (all Class 6 science). The catalog index is built and tested but not deployed. 555 NCERT prompt packs exist (Class 1 to 10, science and maths) but nothing consumes them yet.

## The gap
The product's limit is content, not code: one class, one subject is live. The packs describe 555 reels; the pipeline that turns a pack into a published reel does not exist yet.

## Order of work

1. **Ship what is built (half a day).** Commit both repos, deploy the backend to Render so `GET /v1/catalog` exists, optionally set `CATALOG_ADMIN_TOKEN` on Render and in the studio `.env`. Until then the app uses its legacy fallback, which works but is slower. *Done when:* the app shows the same 48 topics from one `/v1/catalog` request.
2. **Pack to reel runner. Built 2026-12-12.** `scripts/ncert_run.py` turns packs into jobs on the local engine: dry run by default, `--apply` to create and queue, `--work` to process them in place, `--max-spend` to refuse an over-budget batch, and reruns skip packs that already have a job. The writer gets the pack's core fact, beats and audience through the job's `custom_prompt`. *Still to do:* a real pilot run (step 3), and writing the result back to the pack.
3. **Pilot of 10 (1 day, about $2 on Free).** Class 6 maths and Class 7 science, because the Free engine handles graphs, geometry and physics well. Review each reel for correctness. This tells us the real failure rate before any spend.
4. **Check packs against the printed chapters.** Needs the NCERT PDFs; the fetch tool failed their TLS, so download them yourself (or approve me to) and I will reconcile titles and topics, including the 3 unconfirmed chapters.
5. **Video-model pilot, only after 3.** Add Flux, Kling and Seedance adapters behind one interface, run the same three topics through each, and keep what scores best. Budget about $40 for 10 Classes 3 to 5 reels.
6. **Housekeeping.** Add `scratch/` to `.gitignore` (700 MB untracked, but `config/syllabus/science_6.json` points at `scratch/free6_reels`, so move those reels into a tracked or backed-up place first), and run `scripts/maintain.py cleanup --apply` after reviewing its list (about 4 GB).

## Not now
- Classes 1 to 2 science (no NCERT book).
- More app features: nothing is blocking users except missing content.

## Paused: Class 7 Mathematics whole-book batch (2026-12-14, 09:10 IST)
- **Batch** `f122e0512f0e`: 30 topics of Ganita Prakash (Part I and Part II), Free tier, developer-mode engine (Claude Code, Sonnet), default options.
- **Live in the app: 13 of 30** (chapters 1–7 partly). They are also in `For Youtube/Class 7 Mathematics/`.
- **Finishing on its own:** "Multiplying Fractions" was running at pause time; it finishes and publishes.
- **Held: 17 reels** ("Multiplying Fractions" failed at pause time on a wrong-shaped design reply; fixed with one retry, and re-added).** Their queue tasks are in state `held`, so the worker never picks them up. This includes "Properties Of Triangles", re-added after Studio restarts stopped it mid-run.
- **To resume:**
  - set the batch's `held` tasks back to `queued`, with `run_after` = now;
  - restart the publisher: `venv/bin/python scripts/publish_ready.py --class 7 --subject Mathematics --apply --watch`;
  - it publishes each reel and adds it to `For Youtube`.
- **Expect** the claude.ai plan's 5-hour limit to pause the queue roughly every 3 hours. Resume with the Studio's Resume button (breaker reset).
- **Fixed during the run:** the maths checker now reads hyphenated numbers ("thirty-one" = 31).
