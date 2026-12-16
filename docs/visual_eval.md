# Visual test set

Scene designer on fixed topics (config/visual_eval.json), one frame per beat scored out of 10 by the vision reviewer (pass score 7). Runs in the order they were made; written by scripts/eval_visual.py.

| Run | Topics | Mean | Scenes passing | Accuracy |
|---|---|---|---|---|
| templates_v1 | 10 | 4.11 | 0 of 76 |  |
| engine_v2 | 10 | 4.20 | 0 of 76 |  |
| designer_v3 | 8 | 4.15 | 0 of 61 |  |

| Topic | templates_v1 | engine_v2 | designer_v3 |
|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 |
| Area of a Triangle | 4.5 | 4 |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 |
| The Water Cycle | 4.56 | 4.44 | 4.33 |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 |
| The Harappan Cities | 3.86 | 4.14 |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |

## Weakest scenes in `designer_v3`

- Acids and Bases in the Kitchen, beat 4: 2/10: There are no three glasses, so the beat's main idea is missing.; A large red prohibition sign is cropped at the left edge and dominates the frame, but nothing is shown being tasted.; There is no indicator and no kitchen set. The scene is empty apart from the character.
- Equivalent Fractions, beat 4: 3/10: The roti isn't visibly cut into quarters, and there is no before/after showing 1 of 2 becoming 2 of 4.; The 2/4 tag covers the roti's center.; There is no '×2' cue for the top and bottom numbers.
- Equivalent Fractions, beat 5: 3/10: The roti shows no sixths or cut lines, so '3 of 6' isn't visible.; There is no 3/6 label and no '×3' cue.; It looks almost the same as the beat 4 frame.
- Equivalent Fractions, beat 6: 3/10: The roti has no twelve wedges, so six of twelve can't be seen.; The 'bottom ×6' tag overlaps the '1/2' tag and the pot, so the text collides and is hard to read.; The tag says 'bottom ×6', but the narration is about finding the top number. There is no 2×6=12 or 1×6=6 shown.
- Latitudes and Longitudes, beat 1: 3/10: Only one student is fully visible, and he is a stick figure with his arm stretched out. The narration describes eight students standing in row three.; A second student is cropped at the right edge. There is no row or classroom, and the background is a brick wall with a black void below.; The label 'Row three: eight students' is small and doesn't show the scene. The viewer can't tell which student is 'you'.
- Latitudes and Longitudes, beat 7: 3/10: The globe is bare, with no rings, meridians or marker. Nothing shows 'one number draws a ring, two pin a place'.; The students and the row and seat from beat 1 are missing, so the payoff doesn't connect back to the opening.; The globe is small and sits in the upper-middle of the frame. The caption overlaps the table and the dark floor.
- Separation of Substances, beat 6: 3/10: The 'salt stays' label is a green blob overlapping the plate and vapour. It is illegible and covers the subject.; The white ring of salt is hard to tell apart from the vapour balls.; The plate fills the frame but is blurry and washed out.
- Separation of Substances, beat 7: 3/10: The three mixtures are tiny and sit in a distant strip. The 'dissolving' label is faded and barely legible.; The labels are small and float above the objects. They are not clearly tied to each mixture.; Most of the frame is empty. Amma is large with arms raised, but she is the wrong focus.
- The Water Cycle, beat 7: 3/10: Only a thin row of tiny blue dots is visible, with no cloud and no growing drops.; No rain falls onto the road.; The scene is almost empty and the subject is too small.
- Acids and Bases in the Kitchen, beat 5: 3/10: The turmeric strip is not shown dipping into soap water, and nothing turns red.; The 'Soap water' and 'Lemon water' labels overlap each other and sit on the counter edge, so they are hard to read.; The glasses are cropped at the bottom and left, and the counter is cut off.
- Equivalent Fractions, beat 1: 4/10: Rohan's half and Meera's two quarters don't read as two equal rotis. The left roti is mostly hidden behind the 1/2 tag, and the right roti is plain with no quarter lines.; The 1/2 tag covers Rohan's roti.; The pot sits on the counter and clutters the subject.
- Equivalent Fractions, beat 2: 4/10: The 2/4 tag and the red '<' badge overlap the roti and the pot, so the subject is crowded.; The rotis are tiny, and Rohan's half doesn't look big while Meera's quarters look small.; The '<' badge is confusing, because it appears to say 1/2 is less than 2/4. That reinforces the wrong idea without showing the trap.
