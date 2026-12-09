# Tiers: what each one does today

Written 2026-11-20 from what was measured on real reels. Prices come from `config/providers.json` and the cost log of each job; the pre-2027 Gemini Flash prices double on 2027-01-01 (the config already carries that date).

| Tier | What you get | Measured cost per reel | Real motion? |
|---|---|---|---|
| **Free** | Animated 3D scenes (three.js engine): physics simulator, maths graphs and tables, chemistry particle lab, molecules, formulas. Free local voice (Kokoro). | about $0.21 (4 text calls on a Class 12 physics reel); rendering is local | Yes, every beat |
| **Premium** | Generated pictures (9:16) with slow camera moves, captions, formula and number cards, Gemini Kore voice, source-checked facts. Every subject. | $0.25 to $0.45 | No: a picture with a camera move per beat |
| **Premium Video** | Premium plus up to 3 short generated video clips (about 8 s each, about $0.80 each) on the beats where motion teaches. Clips are held until you approve their price. | about $1.1 with one clip | A few beats |
| **Ultra** | Premium Video with a clip on every beat that is long enough. Same pipeline and checks, higher cap. | not measured yet; about $0.80 per clip, so $4 to $7 | Most beats |

## How spending is controlled
- Every paid call is reserved against the tier's cap before it is made and recorded after (`src/services/media/ledger.py`); the job's cost report is stored with the job.
- Finished work is saved at each step (script, shot plan, pictures, clips, reviews, facts, voice). A failure or rerun redoes only what is missing; a clip that was paid for is never paid for twice.
- Clips are held for approval when `clips.hold` is true in `config/premium.json`: the pictures are made, the clip plan and its price are shown, and nothing is paid until you approve (API: `GET/POST /api/reels/{job}/clips`, `POST /api/reels/{job}/scenes/{n}/clip`).
- A tier can change settings without a second pipeline: `tier_overrides` in `config/premium.json` is laid over the file while that tier runs (this is how Ultra differs from Premium Video).

## Known limits
- Generated pictures can imply the wrong cause (for example an exhaust trail on a coasting satellite). The picture reviewer now rejects this, but it is only as good as the review.
- Fact checks use encyclopedia articles; coverage varies by topic (1 of 4 claims on one physics reel). A claim with no source is "unverified", not "wrong".
- Omni clips: particles drift without direction; one object moving along one path works best. The reviewer scored the first clips 6/10.
- The cartoon narrator is on only for chemistry. The Einstein narrator is paused in `config/packs/physics.json` (set `persona.status` back to `ready` to bring it back).
- Publishing to Conceptly Core needs `CONCEPTLY_API_KEY` and has not been tested.

## Running it locally
- `scripts/run_local.sh` starts the UI and API on http://localhost:8000 with auto-reload. It listens on this computer only; `LAN=1 scripts/run_local.sh` shares it on your network.
- `scripts/maintain.py cleanup` reports what old output can be removed (dry run by default); `backup-db` copies the database.
- Failures are classified (`src/services/reliability.py`): a credit error pauses the queue until you resume it from the Spend bar; provider errors retry with backoff; validation errors and bugs are parked as failed with their message.
- `scripts/com.conceptly.studio.plist.template` is an optional macOS login item (not installed by anything here).
- Tests: `./venv/bin/python -m pytest tests -q` (no test spends money; live tests are skipped unless `--live`).
