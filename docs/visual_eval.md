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

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 | dev2_v1 |
|---|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |  |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |  |
| Types of Angles |  |  |  |  |  |  |  | 3.71 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |  |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |  |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |  |

## Weakest scenes in `dev2_v1`

- Balancing Chemical Equations, beat 5: 3/10: The scene is tiny: the molecules and tallies are very small and hard to read in a dark, empty space.; At START the 2H2 + 2O2 → 2H2O label is tiny, and the atoms are crowded. The 2|4 red tally is small.; At END the molecules are tiny and the atom regrouping is not visible. The small stacked green tags overlap each other.
- Balancing Chemical Equations, beat 6: 3/10: The rocket is tiny and sits at the left edge, with no clear exhaust stream. The vapour is a small white speck cluster off to the side.; The balanced atoms (4 blue + 2 orange each side) are not visible. The tally tags are tiny and overlap in the END frame.; The subject is far too small, and the frame is dark and mostly empty.
- Types of Angles, beat 1: 3/10: The wall clock is a dark flat disc on a table. It has no face, no numbers and no hand at 3, so it doesn't read as a big wall clock.; The pocket watch is tiny and hidden under the disc. It doesn't glow in turn.; The two 3:00 labels overlap each other and float above the clock. Neither is attached to a clock or the watch.
- Types of Angles, beat 2: 3/10: The long and short 90° wedges float high above the clock. They aren't on the clock or beside the watch.; The long wedge is not much bigger than the short one. The slide-onto-each-other fit is barely visible.; The 'Longer = bigger' tag and the 90° labels are small and crowd each other.
- Balancing Chemical Equations, beat 1: 4/10: The START and END frames show only 2 orange and 2 blue atoms clustered in a glass box. There are no atoms on the left of an arrow and no water molecule on the right.; No orange atom glows red. The O: 2 → 1 tally appears only in the END frame and is small, and it sits low in front of the character.; The atoms overlap and the arrow is tiny and cramped, so the scene is hard to read.
- Balancing Chemical Equations, beat 2: 4/10: There is no water molecule labelled 'water' before the second O is added. The START frame shows a 2 blue + 2 orange chain with no label.; The black bar behind the 'NOT water' tag is a rendering artifact, and the tag is cramped at the box edge.; The red cross is small and sits low. The glow is red but the atoms are clustered awkwardly.
- Balancing Chemical Equations, beat 4: 4/10: The big 2 is a yellow coin that overlaps an orange atom at START. At END it sits far from the molecules, with no H2O formula next to it.; The molecules are cropped at the right edge. The atoms are not joined into clear water molecules; they float as separate blobs.; A 'coefficient' label is small and sits over the box edge.
- Types of Angles, beat 3: 4/10: The 12-to-3 hand sweep is not on the clock face. The wedge floats above the disc, which has no dial.; The book is a small blue block that only loosely sits in the wedge corner. The '90° right angle' label covers part of it.; The wedge is small and washed out, with a pale yellow fill on a beige wall.
- Types of Angles, beat 4: 4/10: The 30° wedge, the 90° wedge and the 120° wedge overlap in a confusing stack. The yellow and orange are hard to tell apart, and no orange spill is visible.; The 30° and 90° labels collide and sit in the wrong places. The 'acute' tag appears only in the top card.; The hands at 1 and 4 o'clock are not clearly shown.
- Types of Angles, beat 5: 4/10: The START frame has no 180° label. The hand at 6 doesn't clearly show a straight line with a green wedge.; The 240° wedge is pale yellow, not green.; The wedge is half hidden behind the clock disc.
- Types of Angles, beat 6: 4/10: The big ring is cropped at the top of the frame. The hand is a lone green stick with no clear link to the clock.; The three trays are cluttered. Their wedges overlap the disc and each other, and the sizes aren't clearly 60°, 150° and 240°.; The Acute, Obtuse and Reflex tags are tiny and collide with the wedges.
- Types of Angles, beat 7: 4/10: The big wedge floats above the clock and the small wedge is on the disc. Neither is clearly attached to a clock or the watch.; The pocket watch is hidden behind the table, so the comparison with the wall clock doesn't read.; The green ticks are faint, pale and barely visible.
