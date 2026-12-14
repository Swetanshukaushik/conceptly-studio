# Visual test set

Scene designer on fixed topics (config/visual_eval.json), one frame per beat scored out of 10 by the vision reviewer (pass score 7). Runs in the order they were made; written by scripts/eval_visual.py.

| Run | Topics | Mean | Scenes passing |
|---|---|---|---|
| templates_v1 | 10 | 4.11 | 0 of 76 |
| engine_v2 | 10 | 4.20 | 0 of 76 |

| Topic | templates_v1 | engine_v2 |
|---|---|---|
| Order Of Operations | 4.62 | 4.5 |
| Equivalent Fractions | 4.14 | 3.71 |
| Area of a Triangle | 4.5 | 4 |
| Simple Machines: The Lever | 4 | 4.62 |
| The Water Cycle | 4.56 | 4.44 |
| How the Heart Pumps Blood | 4 | 4.14 |
| Acids and Bases in the Kitchen | 3.25 | 3.75 |
| Latitudes and Longitudes | 4.43 | 4.14 |
| The Harappan Cities | 3.86 | 4.14 |
| Separation of Substances | 3.57 | 4.43 |

## Weakest scenes in `engine_v2`

- Equivalent Fractions, beat 3: 3/10: The frame shows '1/2 > 2/4' with a red '>' badge, which contradicts the narration about equal amounts. There is no '=' sign.; Nothing slides: the quarters aren't overlaid on the half, so 'no gap, no overhang' isn't shown.; The rotis are cropped by the counter and the labels cover them. A green blob hides part of the scene.
- Equivalent Fractions, beat 4: 3/10: Only one roti is visible, and it is cropped and sits half off the counter. The '2/4' label on it is tiny and unreadable.; The cutting of each half in two isn't shown, and there are no '1/2' or '×2' cues for top and bottom.; The camera is low and shows an odd angle with the counter in the way. The pot dominates the frame.
- Equivalent Fractions, beat 6: 3/10: The roti is covered by the '1/2 = ?/12' label, so the twelve wedges can't be seen.; The 'bottom ×6' tag is small, floats in empty space and is not tied to anything. There is no 'top ×6' tag.; Six wedges for the half are not shown.
- Latitudes and Longitudes, beat 1: 3/10: Only one student is visible, but the beat should show eight students standing in Row 3.; The 'Find yourself in Row 3' heading is dark text on a dark background and is nearly unreadable.; The student is a stiff, odd figure with an arm stuck out, and there is no row and no classroom.
- The Harappan Cities, beat 1: 3/10: The frame doesn't show the modern flooded school street against the dry ancient street. There is no rain and no flooding, and the water is only a small blue disc.; The scene is tiny and sits in the lower half, with a large empty black area above it.; The person, desk and gate are too small to read.
- The Harappan Cities, beat 7: 3/10: Nothing contrasts the dry Harappan street with the flooded modern one. There is no rain, and no water running away is visible.; The person with raised arms stands in front of the drain and covers it. The pose doesn't match the narration.; The blue dotted drain line is thin and barely readable.
- Acids and Bases in the Kitchen, beat 1: 3/10: The cloth patch is a tiny white rectangle in a yellow ring. It doesn't show a yellow turmeric stain blooming red under rubbing soap.; No soap or rubbing action is visible, and the character isn't interacting with the cloth.; The question text sits on a pale blue strip at the top and is cramped against the banner.
- Acids and Bases in the Kitchen, beat 5: 3/10: The 'SOAP WATER' and 'LEMON WATER?' labels overlap each other and are partly hidden by the glass and counter.; The turmeric strip is a tall yellow bar that isn't clearly dipped in a glass, and no strip is turning red.; The pink circle on the cloth doesn't show a strip changing colour.
- Area of a Triangle, beat 4: 3/10: The green triangle is a translucent overlay that spills off the tarp's right edge and does not show a corner-to-corner cut.; There is no diagonal cut line and no two-halves split. The '12 m²' labels are missing.; Ramesh's pointy triangle is hidden under the green overlay, so the question 'does it fit?' is not visible.
- Area of a Triangle, beat 5: 3/10: The faint parallelogram is washed out and nearly invisible against the background.; The half-turn rotation is not clear, and there are no base 6 or height 4 labels and no '24' count.; The scene is small, with a lot of empty space around it.
- How the Heart Pumps Blood, beat 1: 3/10: The caption 'What is tapping back?' sits on top of the man and the faint heart, so the text collides with the subject and is hard to read.; The heart is a faint, blurry smudge that is barely recognizable. Make it clearly visible but dimly lit.; A stray yellow '2' badge floats at the top with no meaning for this beat. Remove it.
- Equivalent Fractions, beat 1: 4/10: The scene is tiny and far away. The rotis are small flat yellow discs, and the halves and quarters cuts can't be seen.; Nothing shows one half eaten or two quarters eaten, so the question isn't visible.; There are no fraction labels or any other cue about which roti is whose.
