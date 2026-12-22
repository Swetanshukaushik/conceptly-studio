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

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 | dev2_v1 | dev2_v2 | dev2_v3 | dev2_v4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |  |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |  |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |  |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |  |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |  |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |  |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |  |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |  |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |  |  |  |  |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |  |  |  |  |
| Types of Angles |  |  |  |  |  |  |  | 3.71 | 4.71 | 4.43 | 4.43 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |  |  |  |  |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |  |  |  |  |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |  |  |  |  |

## Weakest scenes in `dev2_v4`

- Balancing Chemical Equations, beat 1: 4/10: The END frame has no water molecule. It shows a single orange atom, so the required H2O on the right is missing.; The blue H atoms are not visible. The START shows only 2 orange atoms and the END shows only 1.; The orange atom doesn't glow red. The tally 'O 2 → 1' is small and sits beside the equation, not clearly as a tally.
- Balancing Chemical Equations, beat 5: 4/10: The START frame shows a tiny, blurry atom scene with unreadable tags, and the 'H 2 | 4' tag is red.; The END frame's 2H2 + O2 → 2H2O is correct, but the atoms regrouping into two water molecules is not visible. Only a few tiny dots are shown.; The tallies H 4|4 and O 2|2 are green, but they are small, and the row of tiny text beneath them is illegible.
- Balancing Chemical Equations, beat 6: 4/10: There is no rocket with vapour streaming from its base. Only a small grey cone is visible at the left edge of the START frame.; The END frame shows only floating atom rows with 'in: 4 H, 2 O' and 'out: 4 H, 2 O' text. It is mostly text and dots.; The 'BIG NUMBER, NEVER SMALL' card is the hero, so the frame reads as text on a blank background.
- Types of Angles, beat 2: 4/10: The 90° arcs and labels are tiny and cluttered, and the long and short angles are hard to tell apart.; The short angle never visibly slides onto the long one. The two stay side by side.; The 'Same turn, same angle' label is green, but it overlaps the wall clock at the top.
- Types of Angles, beat 4: 4/10: Two clock faces overlap, and the wall clock is cropped and ghosted behind the overlay dial.; The 1 o'clock hand and 30° label are not shown. The end frame shows only the 4 o'clock turn.; The orange part past the wedge is not visible. The wedge is all yellow, so the obtuse spill is unclear.
- Types of Angles, beat 6: 4/10: The dial is cluttered with doubled numerals and overlapping labels (360° over 8, 60°/150°/240° over numbers).; The trays are small and their labels collide. 'reflex' sits above the tray and 'obtuse' overlaps the tray edge.; The wedges only appear at the end and are small, so their movement into the trays is not clear.
- Types of Angles, beat 7: 4/10: The scene is tiny and far from the camera, with a big empty area in the middle.; The wall clock and pocket watch are small. The pocket watch is a tiny icon with a tick, and its 3:00 isn't clear.; The trays and wedges are tiny and crowded at the bottom.
- Solving Simple Equations, beat 1: 4/10: At the END the right pan holds 11 kg, but the beam is drawn level while the scale is tiny and the START frame shows an empty right pan.; The 2x + 3 = 11 label is small and sits floating above the scale.; The bags are tiny 'x' dots next to pink blocks, so they don't read as sealed bags.
- Phases of the Moon, beat 4: 4/10: The scene is tiny in the frame and almost unreadable. The labels are microscopic.; The 8 marks on the ring are barely visible.; There is no clear inset showing the phase changing.
- Balancing Chemical Equations, beat 2: 5/10: The 'water' label overlaps the H atoms, so the water molecule is cluttered.; The H2O and H2O2 text card is the hero of the frame. The molecules are small and sit in a mostly empty scene.; The second orange atom has no red glow.
- Balancing Chemical Equations, beat 3: 5/10: The START frame shows the platforms empty, so the comparison only builds by the END.; The END frame shows the hydrogen comparison as 2 vs 2 with green labels, but the atoms are tiny.; Oxygen shows 2 vs 1 in red, but the right-hand side is just a lone atom with no water molecule.
- Balancing Chemical Equations, beat 4: 5/10: The END frame shows only one water molecule, but 2 H2O needs two waters.; The big '2' badge overlaps the left H atom of the water molecule.; The 'coefficient' label is tiny and low-contrast, and it sits under the tally.
