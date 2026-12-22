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

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 | dev2_v1 | dev2_v2 |
|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |  |  |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |  |  |
| Types of Angles |  |  |  |  |  |  |  | 3.71 | 4.71 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |  |  |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |  |  |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |  |  |

## Weakest scenes in `dev2_v2`

- Balancing Chemical Equations, beat 1: 4/10: The frame doesn't show 2 blue H atoms and 2 orange O atoms on the left of an arrow with one H2O on the right. Only a small cluster of atoms and a tiny arrow appear.; The atoms are tiny and sit in the middle of the frame, so the subject is too small to read.; The tally tag 'O 2 → 1' is small and sits right on top of the atoms at the END.
- Balancing Chemical Equations, beat 3: 4/10: The hydrogen compare shows 2 H2 labels with tiny blue atoms on plates, and the green glow is faint. The right side count is unclear.; The oxygen compare shows O2 and O1 tags, but the atoms are tiny and the red glow is weak.; The START frame has empty plates and no atoms in the lower row.
- Balancing Chemical Equations, beat 5: 4/10: The frame doesn't show atoms regrouping into two water molecules clearly. The START frame shows a cluster of atoms with a red glow, and the END shows scattered atoms.; The equation text '2H2 + O2 → 2H2O' is tiny and hard to read.; The green tally 'H:4=4 O:2=2' is very small and its text is nearly illegible.
- Balancing Chemical Equations, beat 6: 4/10: The rocket is small and partly hidden behind the vapour, so it doesn't read clearly as built from a cylinder and cone.; The exhaust particles are faint and sparse.; The tallies 'H4' and 'O2' appear as tiny tags on plates, and the required 'H 4|4' and 'O 2|2' balanced tallies are not clear.
- Types of Angles, beat 2: 4/10: The scene changes to a pale, unrelated room, so it doesn't continue the reel's world.; The two 90° angles are tiny and cluttered, and the 6-length and 2-length arms are not clearly shown.; The short angle does not clearly slide onto the long one and fit.
- Types of Angles, beat 4: 4/10: There is no separate 1 o'clock hand at 30° labelled acute.; The 'acute' label is missing at the END.; The 4 o'clock hand at 120° does not clearly show an orange part past the yellow wedge.
- Types of Angles, beat 6: 4/10: The wedges are tiny and low on the desk, and the 60°, 150° and 240° labels are crowded.; The wedges do not clearly land in the matching trays.; The trays are small and overlap the desk.
- Solving Simple Equations, beat 2: 4/10: The scene shrank to a tiny balance floating in empty space. The table is missing and the scene looks unrelated to beat 1.; The pans are too small to show that the 3 kg block was removed from the left pan only.; The beam barely tilts, and the right pan does not clearly drop. The red mark is just a red glow.
- Solving Simple Equations, beat 3: 4/10: The balance is cropped at the left edge.; The wrong line '2x = 11 + 3 = 14' is on a tiny board, unreadable, and not clearly crossed out.; The tags are wrong for this beat: 'take 3 from both sides' and 'x = 4' contradict the trap message.
- Solving Simple Equations, beat 5: 4/10: The balance is cropped at the left edge, and the beam is tilted or clipped.; The frame shows 8 kg and x x (two bags) at START. At END it shows one bag against '4 kg' with the blocks hard to count.; The END frame shows an equation card, 'x = 8/2 = 4', that covers the scene.
- Solving Simple Equations, beat 6: 4/10: The check is shown only as tiny text on a small board: 2(4)+3=11 ✓ and 2(7)+3=17 ✗. It is hard to read.; The balance scene is small, and the beam is not shown level for 4 or crashing for 7.; Stray tags remain, such as 'take 3 from both sides' and 'x = 4'.
- Solving Simple Equations, beat 7: 4/10: The working (2x + 3 = 11, -3 on both sides, 2x = 8) is tiny on a small chalkboard. It is only legible at END.; The stray tag 'take 0 from both sides' is wrong.; The scene is mostly text with a tiny balance.
