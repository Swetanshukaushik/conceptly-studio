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
| subjects_v1 | 19 | 4.51 | 1 of 146 | 5.90 |
| subjects_v1r | 19 | 4.49 | 0 of 146 | 5.77 |

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 | dev2_v1 | dev2_v2 | dev2_v3 | dev2_v4 | dev2_v5 | dev2_v6 | subjects_v1 | subjects_v1r |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |  |  |  |  |  |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |  |  |  |  |  |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |  |  |  |  |  |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |  |  |  |  |  |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |  |  |  |  |  |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |  |  |  |  |  |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |  |  |  |  |  |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |  |  |  |  |  |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |  |  |  |  |  |  |  |  |
| Integers on a Number Line |  |  |  |  |  |  |  |  |  |  |  |  |  | 5.12 | 5 |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |  |  |  |  |  |  | 4.12 | 4.5 |
| Types of Angles |  |  |  |  |  |  |  | 3.71 | 4.71 | 4.43 | 4.43 | 4.29 | 4 | 3.57 | 4 |
| Plotting Points on a Graph |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.12 | 4 |
| Perimeter and Area of a Rectangle |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.14 | 4.43 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |  |  |  |  |  |  | 3.43 | 3.43 |
| Reflection in a Plane Mirror |  |  |  |  |  |  |  |  |  |  |  |  |  | 5.62 | 5.5 |
| Electric Circuits and Switches |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.75 | 5.38 |
| Distance-Time Graph of Uniform Motion |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.62 | 4 |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |  |  |  |  |  |  | 5.71 | 5.43 |
| States of Matter and the Effect of Heating |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.75 | 5.38 |
| Physical and Chemical Changes |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.29 | 3.57 |
| The pH Scale in Daily Life |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.12 | 4.5 |
| Precipitation Reactions |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 | 3.5 |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |  |  |  |  |  |  | 4.88 | 4.75 |
| Life Cycle of a Frog |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.71 | 4 |
| Transport of Water in Plants |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.22 | 4.67 |
| The Human Circulatory System |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.5 | 4 |
| Photosynthesis |  |  |  |  |  |  |  |  |  |  |  |  |  | 4.86 | 5 |

## Weakest scenes in `subjects_v1r`

- Image Formed by a Convex Lens, beat 7: 2/10: The frame is mostly black with only a character, so the hero is empty space.; The worked lens formula is missing, including v=+15 cm and v=-10 cm.; The u=-30 and u=-5 values are missing.
- Image Formed by a Convex Lens, beat 1: 3/10: The tree is not clearly a tiny inverted tree on a white screen. It is upright and sits at the side.; The tree is not shown through the lens, and there is no white screen.; The newspaper and lens are missing. A small ball with a floating 'ABC' tag stands in for them.
- Image Formed by a Convex Lens, beat 4: 3/10: Only one state is shown at a time. The 30/15/0.5x, 20/20/1x and 15/30/2x sequence is not visible.; The object and image distances (30, 15, 20 and so on) are not labelled.; The candle does not visibly slide closer.
- Precipitation Reactions, beat 2: 3/10: The sugar water and salt water glasses are tiny, and no pouring is shown.; The beaker is a tiny brown jar, and nothing shows it staying clear.; There is no red glow marking the belief. The 'clear + clear = clear' tag only appears at the end.
- Precipitation Reactions, beat 5: 3/10: The 'DISSOLVE' headline is faded and wrong for this beat. It should say the solid doesn't dissolve.; The beaker never turns milky. No white specks sink and no white BaSO4 layer forms at the bottom.; There is no green glow on the new solid, only a small BaSO4 tag.
- Precipitation Reactions, beat 7: 3/10: Both jars are opaque dark brown. No white BaSO4 layer sits at the bottom and no clear liquid sits above it.; The 'Sugar + salt' jar is not clearly set apart as a clear comparison.; The 'NaCl dissolved' tag floats over the jar without pointing at any liquid.
- Precipitation Reactions, beat 8: 3/10: The equation card is cropped on the right ('BaS...'). The arrow and products are cut off, and the equation never shows in full.; The beaker is a dark jar with no visible white layer at the bottom.; The small figure points but isn't Albie as shown earlier. It is a different character from the foreground professor.
- Types of Angles, beat 2: 3/10: The two 90° angles are faint and pale.; The long and short arms (6 and 2 units) are not clearly shown, and I can't see the short angle sliding onto the long one.; The 90° arc labels are tiny and bunched together at the bottom left.
- Types of Angles, beat 7: 3/10: The long-arm and short-arm angles are tiny and faint, and the two 90° angles don't visibly match.; The labels 'long arms' and 'short arms' are faded and overlap the wall clock.; The 'same 90°' label overlaps the wall clock.
- Distance-Time Graph of Uniform Motion, beat 2: 3/10: The red hill outline is a few tangled red strokes. It doesn't read as a hill, and the 'Hill?' label is unreadable.; There is no clear red cross over the hill.; The green level line on the road is thin and faint.
- Physical and Chemical Changes, beat 3: 3/10: Fizzing bubbles are not visible. The glass looks like a small jar of powder.; The baking soda is not clearly being added to the vinegar.; The CO2 molecule is tiny, and it floats far from the glass instead of above it.
- Physical and Chemical Changes, beat 5: 3/10: The soot is not clearly building on the underside of the saucer. A brown blob hangs below a small saucer beside the candle.; In the first half the saucer is off to the side and not over the flame.; The saucer is not clearly sitting over the ice. The ice bowl is plain white with no visible ice.
