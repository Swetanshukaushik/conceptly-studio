# NCERT Class 6 Science ("Curiosity"): index and video plan

Written 2026-11-26. The machine-readable index is `config/syllabus/science_6.json` (same shape as the Class 11 and 12 physics files). Chapter titles were confirmed from a public study-site index; the topics were summarised from its chapter pages and question lists, not from the printed book. Check them against your copy before you sign off on a chapter. Costs are estimates built from the measured Free ($0.12 to $0.35, average about $0.21) and Premium ($0.25 to $0.45) reels, not measurements on this syllabus.

## 1. Index

| Ch | Title | Main ideas | Pack |
|---|---|---|---|
| 1 | The Wonderful World of Science | observation, questions, fair test, evidence, surprise results | generic |
| 2 | Diversity in the Living World | herb/shrub/tree/climber, leaf veins, roots, habitats, adaptations, biodiversity | biology |
| 3 | Mindful Eating: A Path to a Healthy Body | nutrients, iodine test for starch, deficiency diseases, balanced diet, millets, food waste | biology |
| 4 | Exploring Magnets | magnetic materials, poles, compass, temporary magnets, broken magnet | physics |
| 5 | Measurement of Length and Motion | standard units, reading a scale, parallax, curves, four kinds of motion | physics |
| 6 | Materials Around Us | properties, transparent/translucent/opaque, choosing materials, waste | chemistry |
| 7 | Temperature and its Measurement | touch is unreliable, thermometers, 37 C, heat vs temperature | physics |
| 8 | A Journey through States of Water | three states, evaporation, condensation, water cycle | chemistry |
| 9 | Methods of Separation in Everyday Life | winnowing, sieving, sedimentation, filtration, evaporation | chemistry |
| 10 | Living Creatures: Exploring their Characteristics | signs of life, germination, shoot and root response, life cycles | biology |
| 11 | Nature's Treasures | natural resources, renewable or not, fossil fuels, reduce/reuse/recycle | generic |
| 12 | Beyond Earth | stars vs planets, constellations, Pole Star, Solar System, Pluto | physics |

## 2. The plan: 48 reels, four per chapter

Four reels per chapter, each teaching one idea in 25 to 45 seconds. Class 6 students are 11 to 12 years old, so the rules differ from the Class 11 and 12 reels:

- One idea per beat, plain words, no equations beyond a unit conversion.
- Open on something the student has touched or seen (a spilled pot, a wet shirt, a cold glass), not on a definition.
- Every reel ends with a thing to try at home, then the quiz.
- Hook rule stays: a question, a surprise or a number in the first beat.

**Which tier for what** (this follows what each tier is good at today):

- **Free, 27 reels:** chapters 4, 5, 7, 8 (three of four), 9 (three of four), 6 (three of four), 12 (all four) and the iodine test, fair test. The Free engine does magnets and field pictures, rulers and motion, thermometers, particles, lab benches and orbits well, and costs the least.
- **Premium, 21 reels:** chapters 1, 2, 10, 11 and most of 3. These are about plants, animals, food, people and landscapes. A 3D engine cannot draw a leaf or a frog, and generated pictures can.
- **Premium Video, optional, 3 hero clips:** winnowing (chapter 9), the water cycle (chapter 8), egg to frog (chapter 10). These need real motion that neither engine draws. Decide after the pilot.

### Pilot first: 12 reels, one per chapter (marked `pilot` in the JSON)

Pilot reels: 8 Free and 4 Premium. Estimated cost about $3.1 ($1.7 Free + $1.4 Premium). The pilot has to prove three things before we spend on the other 36:

1. The biology and generic packs hold up on Class 6 topics. They are the least tested packs.
2. The narration is pitched at age 11 to 12. The gate's "explains why" check was tuned on Class 12 text.
3. The facts step finds good sources for school-level topics. The knowledge base (`config/knowledge/`) is empty, so this uses Wikipedia titles today.

You review the 12, we fix the engine on what you flag, then we run the other 36.

### Full run

| Step | Reels | Estimated cost |
|---|---|---|
| Pilot | 12 (8 Free, 4 Premium) | about $3.1 |
| Remaining | 36 (19 Free, 17 Premium) | about $10 |
| Retries and repairs (allow 30%) | | about $4 |
| Optional hero clips | 3 | about $2.4 |
| **Total** | **48** | **about $17 to $19.5** |

The daily cap in `config/budget.json` is $10, so a full run spreads over two days. The queue pauses by itself at the cap and on credit errors.

## 3. How to run it

1. Top up Gemini credits (they are at zero; every live call fails with 402).
2. Pilot batch through the app or the queue, using exam type `NCERT`, class level 6, with each reel title from the JSON as the topic. I submit them in chapter order, 12 at a time.
3. Review at Gate 1 (script) and Gate 3 (video), as with the other tiers. Held clips stay on hold until you approve.
4. After each batch I record the status in `science_6.json` (`todo`, `plan`, `reel`, `approved`) so the index shows progress.
5. Run the eval harness on a few Class 6 topics before the full run so a regression shows up before it costs money.

## 4. Work to do on the engine before or during the pilot

- Add `exam_type: NCERT` and `class_level: 6` as a selectable level in the app, if the form does not offer it.
- Seed `config/knowledge/` with the 12 chapter summaries so facts come from a fixed source first. This is the part I can do now without spending anything.
- Add a "try it at home" closing line to the narration prompt for Class 6 and below (a prompt change, tested with the gate).
- Check that the biology pack's style templates suit children (bright, flat, friendly), not the Class 12 look.
- Decide the language. Everything today is English. Class 6 students often learn in Hindi; a Hindi narration voice is a separate piece of work (voice, captions font, and fact checks).

## 5. Risks

- Topics came from a third-party summary, not the printed book; a chapter could differ in detail. Mitigation: you check each chapter's list before its batch.
- Generated pictures of animals and plants can have anatomy errors (the picture judge only catches some). Mitigation: Gate 3 review on every Premium reel in the pilot.
- Credits: if they run out mid-batch the breaker pauses the queue; nothing is lost, but the batch finishes later.
- The 48-title list is a first cut. Some chapters (1 and 11) are thin on visuals and may merge to three reels.
