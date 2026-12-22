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

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 | dev2_v1 | dev2_v2 | dev2_v3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |  |  |  |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |  |  |  |
| Types of Angles |  |  |  |  |  |  |  | 3.71 | 4.71 | 4.43 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |  |  |  |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |  |  |  |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |  |  |  |

## Weakest scenes in `dev2_v3`

- Phases of the Moon, beat 2: 3/10: The scene is tiny and far away. The Moon is a speck, so no 'lamp on a ball' reads.; There is no large ball lit on one half. The lit half can't be seen.; The labels are tiny and illegible (Sunlight, new moon, first quarter).
- Balancing Chemical Equations, beat 6: 4/10: The rocket is tiny and the exhaust is a gray smoke puff, not clear water vapour. It does not look like a rocket's exhaust made of water.; The rocket's cone and cylinder are hard to read. The 'Rocket' and 'H O' labels are cramped.; Tallies, equation and molecule labels are small, and the 'BIG NUMBER CHANGES, SMALL NEVER' banner overlaps the tally at the END.
- Types of Angles, beat 1: 4/10: The pocket watch is a tiny, dim object on the desk. It isn't clearly at 3:00 and isn't readable as a second clock.; The wall clock hands look like about 10 and 3, not a clean 3:00. The START frame doesn't read as 3:00.; The 'Bigger angle?' label floats away from the clocks.
- Types of Angles, beat 2: 4/10: The long-armed and short-armed angles are not shown side by side on the two clocks.; The short angle is never visibly slid onto the long one. The pocket watch is tiny, so the fit isn't demonstrated.; The 'They fit' label is green, but the overlay wedges are small and hard to read.
- Types of Angles, beat 4: 4/10: The 'Acute' label is missing. At START the one o'clock hand is faint and the '90° wedge' label is nearly invisible.; At END the wedge is wrong: it spans 12 to about 4, with no orange part past the quarter wedge.; Only 'Obtuse' is shown, so the acute and obtuse comparison isn't visible together.
- Types of Angles, beat 6: 4/10: The full green circle is faint, and the START frame has no 'Complete' label.; In the END frame the clock hands show about 2:00 and the circle is gone.; The trays 'Acute', 'Obtuse', 'Reflex' are tiny, cramped and overlap the desk objects.
- Solving Simple Equations, beat 3: 4/10: The red wrong line '2x = 11 + 3 = 14' is not visible. Only a tiny '+3 x' tag shows on the right pan.; The balance is cropped at the left edge and is small.; The red glow is faint.
- Phases of the Moon, beat 1: 4/10: The lamp is tiny and dim, and the Moon is a tiny speck, so the lit half can't be read.; The 'seen from Earth' inset is small and the sliver is barely visible.; The 'Half lit, always' text is at the top of the START frame and gone by the END frame.
- Phases of the Moon, beat 4: 4/10: The lamp is missing or off-screen, so 'lit half toward the lamp' can't be judged.; The Moon is tiny with a barely visible lit half.; The green line of sight appears only at the END.
- Phases of the Moon, beat 5: 4/10: The lamp is dim and small. The Moon is a speck between the lamp and Earth.; The dark disc inset is barely visible against the dark background.; The 'New moon' label covers the Moon.
- Phases of the Moon, beat 6: 4/10: Only one Moon position is shown per frame, and the first quarter and full moon are not shown together.; The Earth and ring are cropped at the left edge.; The lamp is not visible.
- Phases of the Moon, beat 7: 4/10: The eight phase circles are a tiny row at the top left and are partly cropped. They can't be told apart.; The Moon on the ring is a speck.; The up and down arrows and the Growing/Shrinking labels are tiny.
