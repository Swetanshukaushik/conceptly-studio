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
| young_next1 | 10 | 4.05 | 1 of 78 | 4.99 |

| Topic | subjects_v1 | templates_v1 | dev2_v5 | dev2_v2 | dev2_v3 | dev2_v4 | dev_v1 | designer_v3 | designer_v4 | engine_v2 | dev2_v1 | dev2_v6 | dev_v2 | subjects_v1r | dev_v3 | realism_v1 | realism_v1b | realism_v2 | realism_v2b | realism_v2c | realism_v2d | realism_v2e | realism_v3 | subjects_v2 | young_next1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Order Of Operations |  | 4.62 |  |  |  |  |  | 4.38 | 4.12 | 4.5 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Equivalent Fractions |  | 4.14 |  |  |  |  |  | 3.57 | 3.14 | 3.71 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Area of a Triangle |  | 4.5 |  |  |  |  |  |  | 3.62 | 4 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Simple Machines: The Lever |  | 4 |  |  |  |  |  | 4.75 | 4.62 | 4.62 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| The Water Cycle |  | 4.56 |  |  |  |  |  | 4.33 | 4.11 | 4.44 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| How the Heart Pumps Blood |  | 4 |  |  |  |  |  | 4.43 | 3.43 | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Acids and Bases in the Kitchen |  | 3.25 |  |  |  |  |  | 3.88 | 3.38 | 3.75 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Latitudes and Longitudes |  | 4.43 |  |  |  |  |  | 3.86 | 4 | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| The Harappan Cities |  | 3.86 |  |  |  |  |  |  |  | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Separation of Substances |  | 3.57 |  |  |  |  |  | 3.86 |  | 4.43 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| Integers on a Number Line | 5.12 |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |  |  |  |  |  | 4.88 |  |
| Adding Fractions with Unlike Denominators | 4.12 |  |  |  |  |  | 3.25 |  |  |  |  |  | 4.5 | 4.5 | 4.88 | 4.62 | 4.25 | 5.12 | 4.62 | 4.75 | 4.25 | 4.5 | 4.75 | 4.38 |  |
| Types of Angles | 3.57 |  | 4.29 | 4.71 | 4.43 | 4.43 |  |  |  |  | 3.71 | 4 |  | 4 |  |  |  |  |  |  |  |  |  | 4.43 |  |
| Plotting Points on a Graph | 4.12 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 5.12 |  |
| Perimeter and Area of a Rectangle | 4.14 |  |  |  |  |  |  |  |  |  |  |  |  | 4.43 |  |  |  |  |  |  |  |  |  | 4.57 |  |
| Image Formed by a Convex Lens | 3.43 |  |  |  |  |  |  |  |  |  |  |  | 3.86 | 3.43 | 4.71 | 3.71 | 3.43 | 4.43 | 4.71 | 4 | 4.14 | 4.43 | 4.57 | 4.71 |  |
| Reflection in a Plane Mirror | 5.62 |  |  |  |  |  |  |  |  |  |  |  |  | 5.5 |  |  |  |  |  |  |  |  |  | 5.62 |  |
| Electric Circuits and Switches | 4.75 |  |  |  |  |  |  |  |  |  |  |  |  | 5.38 |  |  |  |  |  |  |  |  |  | 3.88 |  |
| Distance-Time Graph of Uniform Motion | 4.62 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 4.12 |  |
| Balanced and Unbalanced Forces |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 3.57 |  |
| Acids, Bases and Indicators | 5.71 |  |  |  |  |  |  |  |  |  |  |  | 4.29 | 5.43 | 3.86 | 4.14 | 4.29 | 5.29 | 4.71 | 5 | 5 | 5.14 | 5 | 5.57 |  |
| States of Matter and the Effect of Heating | 4.75 |  |  |  |  |  |  |  |  |  |  |  |  | 5.38 |  |  |  |  |  |  |  |  |  | 4.5 |  |
| Physical and Chemical Changes | 4.29 |  |  |  |  |  |  |  |  |  |  |  |  | 3.57 |  |  |  |  |  |  |  |  |  | 3.86 |  |
| The pH Scale in Daily Life | 4.12 |  |  |  |  |  |  |  |  |  |  |  |  | 4.5 |  |  |  |  |  |  |  |  |  | 3.62 |  |
| Precipitation Reactions | 4 |  |  |  |  |  |  |  |  |  |  |  |  | 3.5 |  |  |  |  |  |  |  |  |  | 3.12 |  |
| Plant and Animal Cells | 4.88 |  |  |  |  |  |  |  |  |  |  |  | 5.12 | 4.75 | 4.75 | 5.25 | 4.75 | 5 | 4.62 | 5.12 | 5.12 | 5.12 | 4.88 | 5.12 |  |
| Life Cycle of a Frog | 4.71 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 4.14 |  |
| Transport of Water in Plants | 4.22 |  |  |  |  |  |  |  |  |  |  |  |  | 4.67 |  |  |  |  |  |  |  |  |  | 4.44 |  |
| The Human Circulatory System | 4.5 |  |  |  |  |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  | 4.75 |  |
| Photosynthesis | 4.86 |  |  |  |  |  |  |  |  |  |  |  |  | 5 |  |  |  |  |  |  |  |  |  | 4.57 |  |

## Weakest scenes in `young_next1`

- Collecting Data, beat 4: 2/10: The fruit and baskets are tiny and far away, so the scene is hard to read.; There are no visible tally rows, with 3 mango, 7 orange and 5 apple marks.; The counting isn't shown, and there are no counts of 3, 7 or 5.
- Collecting Data, beat 6: 2/10: The frame is a close-up of an orange with a stem, which is mostly empty orange fill.; There are no rows of marks and no row of 7 compared with a row of 3.; The star badge is huge and black on green. The 7 oranges and 3 mangoes labels float over the fruit with no clear meaning.
- Collecting Data, beat 7: 2/10: There is no matching of 3 oranges to 3 mangoes, and no 4 highlighted leftover oranges.; The frame is one giant orange filling the screen.; The '7 - 3 = 4 more' label overlaps the stem.
- Matching Objects To Shadows, beat 2: 2/10: The red ball isn't visible, and neither is the long thin stick shadow. The wall has only a blurry white patch.; The red cross is missing. The 'Not a match' pill is the only sign of a wrong match, and it overlaps the clock.; The sofa is cropped at the left edge, and the frame has no subject. It looks empty.
- Matching Objects To Shadows, beat 3: 2/10: The red ball and yellow pencil aren't shown. Nothing fades to black.; No green outline is drawn.; The 'Outline' label floats over the clock above an empty wall with a blank white patch.
- Matching Objects To Shadows, beat 4: 2/10: The black ball outline isn't shown, and neither is the circle shadow. The wall is empty.; There is no green glow. The 'same shape' label is the only content, and it floats over the clock.; The frame looks nearly identical to beat 3, with the same sofa and blank patch.
- Matching Objects To Shadows, beat 5: 2/10: The pencil, the stick shadow, the tiffin, the rectangle shadow, the bowl and the half-round shadow are all missing.; There are no ticks, and the wall is empty.; The frame is unchanged from beats 3 and 4. It doesn't move on, and the sofa is cropped.
- Collecting Data, beat 1: 3/10: The heap doesn't match. I see one orange and two apples in a row, with no mangoes and no 15-fruit mixed heap.; The ? marker is a small flat badge, not a glowing mark above a heap.; A text card ('Which fruit is most?') overlaps the board and repeats the caption.
- Collecting Data, beat 2: 3/10: I can't see 3 glowing red mangoes. The fruit is the same orange and apples as before, and the apples are red rather than glowing.; The 'mango?' label sits on an apple, which is factually wrong.; The red X floats in the air and isn't on the fruit.
- Collecting Data, beat 3: 3/10: There are no 3 baskets with counts mango 3, orange 7, apple 5. I see only a few fruits and the baskets are mostly empty.; The giant orange and apple overlap the baskets and cover the labels.; The mango and orange labels collide and are mislabeled. The mango label points to an apple-like fruit.
- Collecting Data, beat 5: 3/10: There is no picture chart with rows of 3, 7 and 5. There are only tiny floating dots and labels.; The orange basket isn't glowing green. A giant orange covers the basket.; The labels are tiny and hard to read.
- Making Groups, beat 1: 3/10: The heap is one giant smooth lemon, not a jumbled heap of many lemons.; The stall and its small fruit cups are the wrong scale next to the heap, so the scene looks physically wrong.; The question mark is a small tag on top of the lemon, not a glow over the heap.
