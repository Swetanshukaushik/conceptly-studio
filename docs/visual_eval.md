# Visual test set

Scene designer on fixed topics (config/visual_eval.json), one frame per beat scored out of 10 by the vision reviewer (pass score 7). Runs in the order they were made; written by scripts/eval_visual.py.

| Run | Topics | Mean | Scenes passing | Accuracy |
|---|---|---|---|---|
| templates_v1 | 10 | 4.11 | 0 of 76 |  |
| engine_v2 | 10 | 4.20 | 0 of 76 |  |
| designer_v3 | 8 | 4.15 | 0 of 61 |  |
| designer_v4 | 8 | 3.82 | 0 of 62 | 4.39 |
| dev_v1 | 1 | 3.25 | 0 of 8 | 3.12 |
| dev_v2 | 4 | 4.47 | 0 of 30 | 5.93 |
| dev_v3 | 4 | 4.57 | 0 of 30 | 5.60 |
| dev2_v1 | 4 | 4.24 | 0 of 29 | 6.21 |
| dev2_v2 | 4 | 4.48 | 0 of 29 | 5.10 |
| dev2_v3 | 4 | 4.66 | 0 of 29 | 6.14 |
| dev2_v4 | 4 | 4.69 | 0 of 29 | 5.62 |
| dev2_v5 | 4 | 4.55 | 0 of 29 | 6.69 |

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 | dev2_v1 | dev2_v2 | dev2_v3 | dev2_v4 | dev2_v5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |  |  |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |  |  |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |  |  |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |  |  |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |  |  |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |  |  |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |  |  |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |  |  |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |  |  |  |  |  |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |  |  |  |  |  |
| Types of Angles |  |  |  |  |  |  |  | 3.71 | 4.71 | 4.43 | 4.43 | 4.29 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |  |  |  |  |  |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |  |  |  |  |  |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |  |  |  |  |  |

## Weakest scenes in `dev2_v5`

- Types of Angles, beat 2: 3/10: The 90° angles are drawn as abstract lines on the wall, not as clock hands. The short arms are never shown sliding onto the long arms.; At the END the two angles are stacked and the overlap is unclear. The labels '90°' and 'same angle' crowd each other.; The wall clock is tiny, and the pocket watch is hidden behind the caption.
- Solving Simple Equations, beat 8: 3/10: There is no scale with a bag against 4 kg, so a required item is missing.; The text overlaps: the 'SAME TO BOTH SIDES' tag collides with the red 'divide both sides by 2' text, and a second 'divide both sides by 2' sits on top of it.; The equation order is jumbled in the START frame, with 2x=8 between two copies of 2x+3=11.
- Phases of the Moon, beat 2: 3/10: The Moon is not a clear white ball. It is a small half-lit shape cropped at the ring and the frame edge.; The light arrow from the lamp is a faint streak at the START frame and gone by the END frame.; The ring is cropped at the right edge.
- Balancing Chemical Equations, beat 1: 4/10: The START frame shows only 1 orange atom floating alone and 1 orange atom in the H2O. The 2 blue H and 2 orange O atoms are not clearly shown on the left.; The oxygen atom doesn't glow red or vanish at the END. The 2→1 tally card is blurry.; The top-left card text is blurred.
- Balancing Chemical Equations, beat 5: 4/10: The START frame is mostly empty. The atoms are missing, and only a red dot and the H and O tags show.; The 'reactants' and 'products' labels collide with the equation card (the text reads 'reaIts' and 'cts' behind it).; The regrouping into two waters is not shown. Only a few atoms appear at the END.
- Types of Angles, beat 1: 4/10: The big wall clock is small, and it is not clearly bigger than the pocket watch. The pocket watch is tiny and sits at the desk edge, half hidden behind the caption.; The 'Bigger angle?' tag floats away from both clocks and doesn't point at either one.; The wall clock's hands are hard to read, so '3 o'clock' isn't obvious.
- Types of Angles, beat 4: 4/10: The START frame shows a 1 o'clock hand with a small green wedge, but the 4 o'clock hand, orange extra past the yellow wedge, and 'acute' label are missing. The END shows only '120° obtuse'.; The two cases are never shown together. There is no '30° acute' label, and the orange spill-over is not visible.; The wedges are faint, and the overlapping '90°' label crowds the hand.
- Types of Angles, beat 6: 4/10: 'complete' is shown but the full-turn sweep is not clear.; The 2, 5 and 8 o'clock sort is not shown as three separate hands. Only one hand at 8 appears, with a stacked 'reflex / obtuse / acute' list that isn't tied to any hand.; The labels are tiny and sit away from their wedges.
- Solving Simple Equations, beat 6: 4/10: The scale is gone. The frame shows only pink cubes on a shelf, so 'level' and 'crash' are not shown on a balance.; The 2(7)+3 = 17 ≠ 11 line shows in red, which is good, but it is crammed onto a dark panel.; The line 2(7)+3 = 17 appears only at the END, and the START shows an empty black box.
- Solving Simple Equations, beat 7: 4/10: The setting changes to a chalkboard and a fruit stall, which is a new scene that doesn't match the balance world.; The equation 2x+3=11 is duplicated in the START frame.; The '-3 on both sides' line is crammed in, and the stacked lines overlap with the tiny x icons.
- Phases of the Moon, beat 1: 4/10: The 'seen from Earth' inset is too small and sits in the sky. The crescent in it is barely visible.; The Moon on the ring is tiny, and its lit half is hard to read.; The Sun label is faint and low-contrast.
- Balancing Chemical Equations, beat 2: 5/10: The molecule is not the 2 blue + 2 orange H2O2. It shows 2 orange atoms stacked over 2 blue.; The H2O formula card does not clearly change into H2O2. The END card still reads H2O with a tiny subscript.; The 'water' to 'NOT water' flip works, but the red cross is small and sits off to the side.
