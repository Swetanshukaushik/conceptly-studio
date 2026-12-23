# Visual test set

Scene designer on fixed topics (config/visual_eval.json), one frame per beat scored out of 10 by the vision reviewer (pass score 7). Runs in the order they were made; written by scripts/eval_visual.py.

| Run | Topics | Mean | Scenes passing | Accuracy |
|---|---|---|---|---|
| subjects_v1 | 19 | 4.51 | 1 of 146 | 5.90 |
| templates_v1 | 10 | 4.11 | 0 of 76 |  |
| dev2_v5 | 4 | 4.55 | 0 of 29 | 6.69 |
| dev2_v2 | 4 | 4.48 | 0 of 29 | 5.10 |
| dev2_v3 | 4 | 4.66 | 0 of 29 | 6.14 |
| dev2_v4 | 4 | 4.69 | 0 of 29 | 5.62 |
| dev_v1 | 1 | 3.25 | 0 of 8 | 3.12 |
| designer_v3 | 8 | 4.15 | 0 of 61 |  |
| designer_v4 | 8 | 3.82 | 0 of 62 | 4.39 |
| engine_v2 | 10 | 4.20 | 0 of 76 |  |
| dev2_v1 | 4 | 4.24 | 0 of 29 | 6.21 |
| dev2_v6 | 4 | 4.86 | 0 of 29 | 6.62 |
| dev_v2 | 4 | 4.47 | 0 of 30 | 5.93 |
| subjects_v1r | 19 | 4.49 | 0 of 146 | 5.77 |
| dev_v3 | 4 | 4.57 | 0 of 30 | 5.60 |
| realism_v1 | 4 | 4.47 | 1 of 30 | 5.37 |
| realism_v1b | 4 | 4.20 | 0 of 30 | 5.13 |
| realism_v2 | 4 | 4.97 | 2 of 30 | 6.07 |
| realism_v2b | 4 | 4.67 | 0 of 30 | 6.43 |
| realism_v2c | 4 | 4.73 | 0 of 30 | 6.40 |
| realism_v2d | 4 | 4.63 | 2 of 30 | 6.23 |
| realism_v2e | 4 | 4.80 | 2 of 30 | 6.50 |
| realism_v3 | 4 | 4.80 | 0 of 30 | 6.87 |
| subjects_v2 | 20 | 4.45 | 3 of 153 | 5.64 |

| Topic | subjects_v1 | templates_v1 | dev2_v5 | dev2_v2 | dev2_v3 | dev2_v4 | dev_v1 | designer_v3 | designer_v4 | engine_v2 | dev2_v1 | dev2_v6 | dev_v2 | subjects_v1r | dev_v3 | realism_v1 | realism_v1b | realism_v2 | realism_v2b | realism_v2c | realism_v2d | realism_v2e | realism_v3 | subjects_v2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations |  | 4.62 |  |  |  |  |  | 4.38 | 4.12 | 4.5 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Equivalent Fractions |  | 4.14 |  |  |  |  |  | 3.57 | 3.14 | 3.71 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Area of a Triangle |  | 4.5 |  |  |  |  |  |  | 3.62 | 4 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Simple Machines: The Lever |  | 4 |  |  |  |  |  | 4.75 | 4.62 | 4.62 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| The Water Cycle |  | 4.56 |  |  |  |  |  | 4.33 | 4.11 | 4.44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| How the Heart Pumps Blood |  | 4 |  |  |  |  |  | 4.43 | 3.43 | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Acids and Bases in the Kitchen |  | 3.25 |  |  |  |  |  | 3.88 | 3.38 | 3.75 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Latitudes and Longitudes |  | 4.43 |  |  |  |  |  | 3.86 | 4 | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| The Harappan Cities |  | 3.86 |  |  |  |  |  |  |  | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Separation of Substances |  | 3.57 |  |  |  |  |  | 3.86 |  | 4.43 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Integers on a Number Line | 5.12 |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |  |  |  |  |  | 4.88 |
| Adding Fractions with Unlike Denominators | 4.12 |  |  |  |  |  | 3.25 |  |  |  |  |  | 4.5 | 4.5 | 4.88 | 4.62 | 4.25 | 5.12 | 4.62 | 4.75 | 4.25 | 4.5 | 4.75 | 4.38 |
| Types of Angles | 3.57 |  | 4.29 | 4.71 | 4.43 | 4.43 |  |  |  |  | 3.71 | 4 |  | 4 |  |  |  |  |  |  |  |  |  | 4.43 |
| Plotting Points on a Graph | 4.12 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 5.12 |
| Perimeter and Area of a Rectangle | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  | 4.43 |  |  |  |  |  |  |  |  |  | 4.57 |
| Image Formed by a Convex Lens | 3.43 |  |  |  |  |  |  |  |  |  |  |  | 3.86 | 3.43 | 4.71 | 3.71 | 3.43 | 4.43 | 4.71 | 4 | 4.14 | 4.43 | 4.57 | 4.71 |
| Reflection in a Plane Mirror | 5.62 |  |  |  |  |  |  |  |  |  |  |  |  | 5.5 |  |  |  |  |  |  |  |  |  | 5.62 |
| Electric Circuits and Switches | 4.75 |  |  |  |  |  |  |  |  |  |  |  |  | 5.38 |  |  |  |  |  |  |  |  |  | 3.88 |
| Distance-Time Graph of Uniform Motion | 4.62 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 4.12 |
| Balanced and Unbalanced Forces |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3.57 |
| Acids, Bases and Indicators | 5.71 |  |  |  |  |  |  |  |  |  |  |  | 4.29 | 5.43 | 3.86 | 4.14 | 4.29 | 5.29 | 4.71 | 5 | 5 | 5.14 | 5 | 5.57 |
| States of Matter and the Effect of Heating | 4.75 |  |  |  |  |  |  |  |  |  |  |  |  | 5.38 |  |  |  |  |  |  |  |  |  | 4.5 |
| Physical and Chemical Changes | 4.29 |  |  |  |  |  |  |  |  |  |  |  |  | 3.57 |  |  |  |  |  |  |  |  |  | 3.86 |
| The pH Scale in Daily Life | 4.12 |  |  |  |  |  |  |  |  |  |  |  |  | 4.5 |  |  |  |  |  |  |  |  |  | 3.62 |
| Precipitation Reactions | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 3.5 |  |  |  |  |  |  |  |  |  | 3.12 |
| Plant and Animal Cells | 4.88 |  |  |  |  |  |  |  |  |  |  |  | 5.12 | 4.75 | 4.75 | 5.25 | 4.75 | 5 | 4.62 | 5.12 | 5.12 | 5.12 | 4.88 | 5.12 |
| Life Cycle of a Frog | 4.71 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 4.14 |
| Transport of Water in Plants | 4.22 |  |  |  |  |  |  |  |  |  |  |  |  | 4.67 |  |  |  |  |  |  |  |  |  | 4.44 |
| The Human Circulatory System | 4.5 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 4.75 |
| Photosynthesis | 4.86 |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |  |  |  |  |  | 4.57 |

## Weakest scenes in `subjects_v2`

- Precipitation Reactions, beat 1: 3/10: The frame shows no beaker. A brown jar stands in its place.; The two glasses are small, white and opaque, so they don't read as clear liquids.; The Na2SO4 and BaCl2 labels float away from the glasses and don't point to them.
- Precipitation Reactions, beat 2: 3/10: There is no mixed beaker showing clear liquid. A dark brown jar stands in its place.; The glasses are opaque white, so the liquids don't read as clear.; The Sugar water and Salt water labels are misplaced and crowd each other.
- Precipitation Reactions, beat 4: 3/10: The equation card covers the atoms, so the regrouping is hidden.; The atoms are a tiny clump behind the text.; No visible swap of Ba with SO4 and Na with Cl.
- Precipitation Reactions, beat 5: 3/10: The beaker is an opaque brown jar, so a milky liquid and settling solid can't be seen.; The label BaSO4 sits above the jar, joined by a thin line, and nothing is visibly white.; The START and END frames look the same, so there is no change.
- Precipitation Reactions, beat 6: 3/10: No white solid shows at the bottom of the jar, because the jar is opaque.; The BaSO4(s) label sits on the jar body and hides it.; The frame looks almost the same as beat 5.
- Precipitation Reactions, beat 7: 3/10: There is no visible white layer and no clear liquid above it, because the jars are opaque.; The BaSO4 and NaCl dissolved labels overlap each other, and 'NaCl dissolved' overlaps the jar.; The labels are crowded and the leader lines are thin.
- Precipitation Reactions, beat 8: 3/10: The equation is cropped on the right, so BaSO4(s) + 2NaCl(aq) can't be read.; No white layer shows at the bottom of the jar, because the jar is opaque.; The BaSO4(s) label sits on the jar and is thin.
- The pH Scale in Daily Life, beat 2: 3/10: The scale is broken. The numbers are scattered randomly and only a tiny rainbow bar is visible.; 7 is not shown glowing green.; 'best everywhere? 7' is a pill label, not a clear question on the scale.
- The pH Scale in Daily Life, beat 3: 3/10: Lemon juice, pure water and milk of magnesia labels overlap each other ('lemon jui' is cut off by 'pure water 7').; The numbers are scattered and the scale is not usable.; The H+ and OH- particles are tiny, so dense versus sparse is not visible.
- The pH Scale in Daily Life, beat 4: 3/10: The stomach is tiny.; '7 not here' is a floating label that is not attached to 7 on the scale.; The 'stomach 2' marker is not on the scale, and the numbers are scattered.
- Electric Circuits and Switches, beat 8: 3/10: The torch is shown only in part, cropped at the left edge. The pointers to cell, bulb and switch strip are unclear.; The closed loop is not traced in green.; The 'Cell', 'Switch strip' and 'Bulb' labels point at the wrong objects, and 'Switch strip' covers the plant.
- Types of Angles, beat 4: 3/10: No yellow 90° wedge is visible.; The hand at 1 o'clock has no wedge and no 'acute' label.; The 4 o'clock hand has no orange extra part, and the 90° reference is missing.
