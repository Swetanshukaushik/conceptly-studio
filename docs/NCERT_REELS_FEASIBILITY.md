# Can Claude make production-level Class 1 to 6 NCERT science reels end to end?

Written 2026-12-10, after indexing. Short answer: **Claude can run everything except the pixels and the final human sign-off. With the studio pipeline and this index, a first batch is feasible; "production level" is reachable for Classes 3 to 6 and doubtful for Classes 1 and 2.** Costs and limits below come from `docs/TIERS.md` and the 2026-10-30 Omni measurement; anything marked "recalled" is not measured here.

## Scope reality check

| Class | NCERT science book | Topics in the index | Note |
| --- | --- | --- | --- |
| 1, 2 | None. Early science sits in the environmental-studies idea, not a separate book. | 0 | Nothing to index. Use the maths packs only, or write a new, clearly non-NCERT syllabus. |
| 3, 4, 5 | "The World Around Us" (Our Wondrous World), 12 / 10 / 10 chapters | 36 / 30 / 27 | Mix of science, social science and environment. Chapter 1 of Class 5 and chapter 3 of Class 9 have no confirmed title. |
| 6 | Curiosity, 12 chapters | 48 | 48 reels are already published through the Free tier. |

So "Class 1 to 6 science" is really Classes 3 to 6: **141 topics**, of which 48 already exist.

## What Claude does well, per stage

| Stage | Who does it | Production quality? |
| --- | --- | --- |
| Pick topics, core fact, beats | Claude (done in the seeds) | Good, but written from chapter titles, not the printed chapters. A person must check each against the book. |
| Narration and quiz | Claude with `_spec/master_prompt.md` | Good. Needs a fact check; the studio's source-checker marks claims "unverified", not wrong. |
| Animated explainer reels (Free tier) | The studio's three.js engine, Kokoro voice | Proven on Class 6. Strong for physics and maths, weaker for biology and anything that needs organic shapes. About $0.21 a reel. |
| Picture reels (Premium) | Gemini images with camera moves | $0.25 to $0.45. No true motion. Can imply a wrong cause; the reviewer catches some. |
| Real video clips (Premium Video / Ultra) | Omni, or Kling / Seedance via the prompt packs | About $0.80 per 8 s clip measured for Omni. A 40 s reel is 5 clips, so about $4. Particles and crowds drift; one subject on one path works. Reviewer scored first clips 6 out of 10. |
| Assembly, captions, overlays, voice | Studio | Works. |
| Final accuracy and taste review | A person | Required. |

## What Claude cannot do alone

1. **Call Flux, Kling or Seedance.** The studio has Gemini (Omni) wired in. The other three need API keys, adapters and a measured test; their limits in `_spec/models.json` are recalled, not verified.
2. **Guarantee visual correctness.** A fluent-looking clip can show a magnet pole wrong or a leaf with the wrong veins. Every clip needs a human or a strict reviewer pass for science correctness.
3. **Guarantee consistency across shots.** Keyframe chaining helps but characters and colours still drift between clips; expect to re-roll about a third of shots.
4. **Replace the NCERT text.** The index holds titles and original descriptions only. Reading the printed chapters (needs the PDFs, which failed TLS through the fetch tool) is the right way to make topics exact.

## Recommended plan

1. **Pilot, 10 reels** across Classes 3, 4 and 5, Premium Video tier, one video model (Omni, already measured). Budget about $40. Judge quality on: science correct, no text artefacts, shots consistent, a child would follow it.
2. If the pilot clears the bar, scale in chapter batches with a spend cap per batch (the studio already reserves spend before each call).
3. For Classes 3 to 5, prefer **Premium** pictures plus Free-tier animation for processes (water cycle, magnets) and use video clips only where motion is the lesson. This is cheaper and more reliable than clips everywhere.
4. Add Kling and Seedance only after a measured side-by-side on three topics.
5. Keep a person in the loop for the final accuracy check on every reel. This is the real cost of "production level".

## Cost sketch (141 topics, 40 s reels)

| Approach | Per reel | Total for 141 | Confidence |
| --- | --- | --- | --- |
| Free-tier animation | about $0.21 | about $30 | measured on Class 6 |
| Premium pictures | $0.25 to $0.45 | $35 to $65 | measured |
| Premium Video, one clip | about $1.1 | about $155 | measured |
| Ultra, a clip on every beat | $4 to $7 | $560 to $990 | estimated, not measured |

Gemini Flash prices double on 2027-01-01 (per `docs/TIERS.md`), so batches run before then are cheaper.

## Risks

- **Copyright.** NCERT text and figures are copyrighted. Packs use titles and short original descriptions only; keep it that way.
- **Wrong science that looks right.** The single biggest risk. Mitigated by the core fact in every pack, the reviewer and a human check.
- **Credits.** A zero prepaid Gemini balance blocks every call; the queue pauses rather than failing.
- **Unverified chapter titles**: three books were recalled, not confirmed, and three chapters have no title.
