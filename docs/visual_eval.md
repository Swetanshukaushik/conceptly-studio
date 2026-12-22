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
| dev2_v6 | 4 | 4.86 | 0 of 29 | 6.62 |

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 | dev2_v1 | dev2_v2 | dev2_v3 | dev2_v4 | dev2_v5 | dev2_v6 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |  |  |  |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |  |  |  |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |  |  |  |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |  |  |  |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |  |  |  |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |  |  |  |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |  |  |  |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |  |  |  |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |  |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |  |  |  |  |  |  |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |  |  |  |  |  |  |
| Types of Angles |  |  |  |  |  |  |  | 3.71 | 4.71 | 4.43 | 4.43 | 4.29 | 4 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |  |  |  |  |  |  |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |  |  |  |  |  |  |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |  |  |  |  |  |  |

## Weakest scenes in `dev2_v6`

- Types of Angles, beat 1: 3/10: The big wall clock is missing. The wall is a blank white panel and only a tiny dark disc floats at the top left.; The pocket watch on the desk is tiny and its tag is detached. The '3 o'clock' tag near the disc has no clock face.; Neither clock visibly shows three o'clock.
- Types of Angles, beat 2: 3/10: The long 90° angle and the short 90° angle are drawn as thin lines with tiny arcs. They are hard to read.; The short angle does not clearly slide onto the long one. At the END they sit side by side, not overlapping.; The 'Longer = bigger' tag floats mid-air and collides with the angle lines.
- Balancing Chemical Equations, beat 5: 4/10: The END frame is cluttered: the equation text '2H2 + O2 → 2H2O' overlaps the 'products' label and the H2O chips.; 'reactants' and 'products' collide with the equation.; The atoms are not shown regrouping into two waters.
- Types of Angles, beat 4: 4/10: There is no distinct green 30° acute wedge inside the yellow wedge, and no 'acute' label. The START frame shows only a thin green hand.; The 120° hand is shown, but the orange part past the yellow wedge is barely visible.; The 'obtuse 120°' label is far from the hand.
- Types of Angles, beat 6: 4/10: The 60° acute and 150° obtuse wedges are never shown. Only the complete circle and the reflex 240° appear.; The 'COMPLETE' wedge is not clearly a full-circle fill. The clock looks the same as before.; The labels are small, and the clock is cropped at the left edge.
- Types of Angles, beat 7: 4/10: The hand arm shortening is not clear. The hand looks the same length at START and END.; The wall clock is small and not clearly the same big clock as before.; The green ticks are tiny. The one on the wall clock is a disc with a tick, not on a visible clock face.
- Solving Simple Equations, beat 6: 4/10: There is no scale or other physical object. The hero is just text on a green board against an empty pale background.; The 17 ≠ 11 failure is not shown on a tipping scale, though the narration says 'it crashes'.; The frame doesn't continue the stall scene, so it feels unrelated to the other beats.
- Phases of the Moon, beat 6: 4/10: The frame needs both first quarter and full moon. First quarter is shown at the START and full moon at the END, but each is tiny.; The 'first quarter' tag covers the Earth.; The 'full moon' tag overlaps the inset.
- Balancing Chemical Equations, beat 2: 5/10: The formula card is a blank white box. The H2O/H2O2 text is tiny and sits above the card, not on it.; The START frame shows 'H O' with the subscript missing or garbled.; The 'water' and 'NOT water' labels overlap the atoms.
- Balancing Chemical Equations, beat 3: 5/10: The tallies are tiny, and the atoms on the plates are very small and hard to read.; The START frame is mostly empty, with two blank plates.; The 'Atoms regroup, never vanish' banner is small and sits near the top edge.
- Balancing Chemical Equations, beat 4: 5/10: The START frame shows only the tallies, with no atoms visible and no big 2.; At the END, the two water molecules are tiny icons at the right edge in a green glow.; The 'coefficient' label is small, and the 2 is not placed in front of a formula.
- Types of Angles, beat 3: 5/10: The 'QUARTER' title is faint, with low contrast against the background.; The book corner is a blue square sitting on the wedge. It does not read as a book corner fitting the angle.; The clock is small, and the left side is cropped at the frame edge.
