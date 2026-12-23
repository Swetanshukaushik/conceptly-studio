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

| Topic | subjects_v1 | templates_v1 | dev2_v5 | dev2_v2 | dev2_v3 | dev2_v4 | dev_v1 | designer_v3 | designer_v4 | engine_v2 | dev2_v1 | dev2_v6 | dev_v2 | subjects_v1r | dev_v3 | realism_v1 | realism_v1b | realism_v2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations |  | 4.62 |  |  |  |  |  | 4.38 | 4.12 | 4.5 |  |  |  |  |  |  |  |  |
| Equivalent Fractions |  | 4.14 |  |  |  |  |  | 3.57 | 3.14 | 3.71 |  |  |  |  |  |  |  |  |
| Area of a Triangle |  | 4.5 |  |  |  |  |  |  | 3.62 | 4 |  |  |  |  |  |  |  |  |
| Simple Machines: The Lever |  | 4 |  |  |  |  |  | 4.75 | 4.62 | 4.62 |  |  |  |  |  |  |  |  |
| The Water Cycle |  | 4.56 |  |  |  |  |  | 4.33 | 4.11 | 4.44 |  |  |  |  |  |  |  |  |
| How the Heart Pumps Blood |  | 4 |  |  |  |  |  | 4.43 | 3.43 | 4.14 |  |  |  |  |  |  |  |  |
| Acids and Bases in the Kitchen |  | 3.25 |  |  |  |  |  | 3.88 | 3.38 | 3.75 |  |  |  |  |  |  |  |  |
| Latitudes and Longitudes |  | 4.43 |  |  |  |  |  | 3.86 | 4 | 4.14 |  |  |  |  |  |  |  |  |
| The Harappan Cities |  | 3.86 |  |  |  |  |  |  |  | 4.14 |  |  |  |  |  |  |  |  |
| Separation of Substances |  | 3.57 |  |  |  |  |  | 3.86 |  | 4.43 |  |  |  |  |  |  |  |  |
| Integers on a Number Line | 5.12 |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |
| Adding Fractions with Unlike Denominators | 4.12 |  |  |  |  |  | 3.25 |  |  |  |  |  | 4.5 | 4.5 | 4.88 | 4.62 | 4.25 | 5.12 |
| Types of Angles | 3.57 |  | 4.29 | 4.71 | 4.43 | 4.43 |  |  |  |  | 3.71 | 4 |  | 4 |  |  |  |  |
| Plotting Points on a Graph | 4.12 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |
| Perimeter and Area of a Rectangle | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  | 4.43 |  |  |  |  |
| Image Formed by a Convex Lens | 3.43 |  |  |  |  |  |  |  |  |  |  |  | 3.86 | 3.43 | 4.71 | 3.71 | 3.43 | 4.43 |
| Reflection in a Plane Mirror | 5.62 |  |  |  |  |  |  |  |  |  |  |  |  | 5.5 |  |  |  |  |
| Electric Circuits and Switches | 4.75 |  |  |  |  |  |  |  |  |  |  |  |  | 5.38 |  |  |  |  |
| Distance-Time Graph of Uniform Motion | 4.62 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |
| Acids, Bases and Indicators | 5.71 |  |  |  |  |  |  |  |  |  |  |  | 4.29 | 5.43 | 3.86 | 4.14 | 4.29 | 5.29 |
| States of Matter and the Effect of Heating | 4.75 |  |  |  |  |  |  |  |  |  |  |  |  | 5.38 |  |  |  |  |
| Physical and Chemical Changes | 4.29 |  |  |  |  |  |  |  |  |  |  |  |  | 3.57 |  |  |  |  |
| The pH Scale in Daily Life | 4.12 |  |  |  |  |  |  |  |  |  |  |  |  | 4.5 |  |  |  |  |
| Precipitation Reactions | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 3.5 |  |  |  |  |
| Plant and Animal Cells | 4.88 |  |  |  |  |  |  |  |  |  |  |  | 5.12 | 4.75 | 4.75 | 5.25 | 4.75 | 5 |
| Life Cycle of a Frog | 4.71 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |
| Transport of Water in Plants | 4.22 |  |  |  |  |  |  |  |  |  |  |  |  | 4.67 |  |  |  |  |
| The Human Circulatory System | 4.5 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |
| Photosynthesis | 4.86 |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |

## Weakest scenes in `realism_v2`

- Acids, Bases and Indicators, beat 7: 3/10: The tags overlap badly: NEUTRAL covers 'vinegar', and ACID and BASE collide with other tags.; The summary banner covers the tags and parts of the scene.; Glass B is not clearly highlighted as the soap water.
- Image Formed by a Convex Lens, beat 1: 4/10: The label 'SHRINK' overlaps the 'magnifying glass' label.; The screen shows no clear tiny upside-down tree, only a small green speck.; The newspaper with enlarged letters is missing. There is only a small 'ABC' tag and a red strip.
- Image Formed by a Convex Lens, beat 3: 4/10: The 'f = 10 cm' label is faded and unreadable, and it sits on the lens.; The parallel rays meet at a glow point, but F is not labelled there.; The flame-tip rays are in a separate state in the END frame, and the candle is not shown with them in the START frame.
- Image Formed by a Convex Lens, beat 6: 4/10: The 'virtual, upright, 2x' tag collides with the large 'VIRTUAL' text and the '5 cm' label.; The ghost image is a small dark blue cone, not clearly upright and 2x, and it is not clearly at 10 cm.; The dotted yellow rays are tiny and hard to see.
- Image Formed by a Convex Lens, beat 7: 4/10: The 'ONLY INSIDE F: MAGNIFIER' tag covers the formula line '1/v - 1/u = 1/f'.; The formula text is the hero, and the lens scene is tiny and cramped at the bottom.; The real flipped image on the screen is barely visible in the END frame.
- Acids, Bases and Indicators, beat 6: 4/10: In the end frame, the NEUTRAL tag and the ACID tag overlap, so the text collides.; Glass C looks teal and glass D looks pale, which makes the colours confusing.; The strips are unclear, so it is hard to see that C's strips are unchanged and D's blue strip has turned red.
- Adding Fractions with Unlike Denominators, beat 2: 4/10: The working lines overlap and are garbled at the END: '= (1+1)/(2+3)' is hidden behind '1/2 + 1/3'.; The 5-part roti showing 2/5 is not readable. It overlaps the 1/2 roti and the label.; The 2/5 and 1/2 labels collide.
- Adding Fractions with Unlike Denominators, beat 3: 4/10: There is no clearly recognisable rupee coin or note. Only a blue slab and a stick sit on the bench.; The '1+1=2 notes?' label covers the bench.; The small red cross on the bench is ambiguous.
- Adding Fractions with Unlike Denominators, beat 6: 4/10: The roti is tiny and far away at the START.; The sliding of 3 saffron and 2 blue pieces onto one roti is not readable.; The '6 equal parts' tag covers the pieces.
- Plant and Animal Cells, beat 2: 4/10: The cell is a green box with a pink oval inside, not a round animal cell with a plant box behind it as the brief asks.; The cell is small and its detail is unreadable.; Labels (membrane, cell membrane, nucleus) are duplicated and stacked on each other.
- Plant and Animal Cells, beat 4: 4/10: At the start, 'WALL' collides with 'soft cell', and both overlap the shelf and jar.; No press hand is visible. A small brick presses on the animal cell, so the dent is barely shown.; The wall is a green border, not clear green bricks labelled as a wall.
- Plant and Animal Cells, beat 6: 4/10: The tick table is a dark slab with tiny, unreadable text, so the wall, chloroplast and big vacuole rows can't be seen.; The roots and water are only a faint blue dotted trail.; The vacuole is a blue square, and the animal cell's small vacuoles are tiny dots.
