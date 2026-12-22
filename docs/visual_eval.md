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

| Topic | templates_v1 | engine_v2 | designer_v3 | designer_v4 | dev_v1 | dev_v2 | dev_v3 |
|---|---|---|---|---|---|---|---|
| Order Of Operations | 4.62 | 4.5 | 4.38 | 4.12 |  |  |  |
| Equivalent Fractions | 4.14 | 3.71 | 3.57 | 3.14 |  |  |  |
| Area of a Triangle | 4.5 | 4 |  | 3.62 |  |  |  |
| Simple Machines: The Lever | 4 | 4.62 | 4.75 | 4.62 |  |  |  |
| The Water Cycle | 4.56 | 4.44 | 4.33 | 4.11 |  |  |  |
| How the Heart Pumps Blood | 4 | 4.14 | 4.43 | 3.43 |  |  |  |
| Acids and Bases in the Kitchen | 3.25 | 3.75 | 3.88 | 3.38 |  |  |  |
| Latitudes and Longitudes | 4.43 | 4.14 | 3.86 | 4 |  |  |  |
| The Harappan Cities | 3.86 | 4.14 |  |  |  |  |  |
| Separation of Substances | 3.57 | 4.43 | 3.86 |  |  |  |  |
| Adding Fractions with Unlike Denominators |  |  |  |  | 3.25 | 4.5 | 4.88 |
| Image Formed by a Convex Lens |  |  |  |  |  | 3.86 | 4.71 |
| Acids, Bases and Indicators |  |  |  |  |  | 4.29 | 3.86 |
| Plant and Animal Cells |  |  |  |  |  | 5.12 | 4.75 |

## Weakest scenes in `dev_v3`

- Acids, Bases and Indicators, beat 7: 3/10: Glass B is not highlighted green or pointed at.; The strips show no clear A red, B blue, C unchanged, D red pattern. They all look alike and float above the glasses.; The scene is tiny, and the name tags overlap each other and the glasses.
- Image Formed by a Convex Lens, beat 1: 4/10: The tiny inverted tree on the white screen isn't recognisable. It shows only a glowing white rectangle.; The newspaper is a small, unreadable 'NEWS' block, and no upright letters are visibly swelling.; The big 'SHRINK' text is the hero of the START frame. It reads as text on a dark scene.
- Image Formed by a Convex Lens, beat 7: 4/10: The formula card is garbled at START (stray symbols), and the equation is tiny.; The real-small image and the virtual-upright image are tiny and hard to read side by side.; The 'real, smaller' and 'virtual, upright' tags collide with the bottom edge of the formula card.
- Acids, Bases and Indicators, beat 1: 4/10: Meera is not visible in the START or END frame, so the 'puzzled' requirement is missing.; Glass D is cut off or hidden in the START frame, and the glasses are cropped at the left edge.; The professor fills the bottom right and takes attention from the glasses.
- Acids, Bases and Indicators, beat 2: 4/10: The red cross is faint, pale yellow and small. It needs to be a bold red cross with a red glow over glass A.; The NO TASTE label is tiny and pale, and it sits far from the glass. Make it large, red and legible.; The cross and label float above the shelf, not over glass A.
- Acids, Bases and Indicators, beat 3: 4/10: The giant INDICATOR text is the hero at the start, which makes it a text card.; The scene shrinks, and the glasses and strips are tiny.; The blue strip does not clearly hover over glass A. It is placed off to the left in the END frame.
- Acids, Bases and Indicators, beat 4: 4/10: The blue strip is never dipped in glass A. It floats above the shelf, and only a sliver of it looks red.; Glass A is hidden behind Meera and its yellow tint barely shows.; The ACID label is small and sits above the strip, not on glass A.
- Acids, Bases and Indicators, beat 5: 4/10: The red strip does not clearly dip in B or turn blue. Only a faint part of the strip looks blue.; The BASE label floats high above the shelf and is tiny.; The red strip in A is not clearly shown still in the glass, and it sits apart from the A ACID tag.
- Acids, Bases and Indicators, beat 6: 4/10: No strip is dipped in C, and the NEUTRAL label floats at the top, not on C.; The blue strip over D is only partly red, and the ACID label is tiny and not near D.; The labels are far from their glasses.
- Adding Fractions with Unlike Denominators, beat 2: 4/10: The 2/5 roti shows a red wedge with no visible 5-part cut. It does not show 2 of 5 parts shaded.; The 2/5 roti is not visibly smaller than the 1/2 roti, so the comparison does not make the point.; The red cross sits above the roti rather than on it.
- Adding Fractions with Unlike Denominators, beat 6: 4/10: The START frame shows shapeless saffron and blue fragments, not clean sixth pieces. They are not clearly sliding onto a single roti.; The final roti is small and green, not saffron and blue. It has 5/6 shaded, but its parts are hard to count.; The working lines are not all visible at the START. The 'more than 1/2' tag crowds the board.
- Adding Fractions with Unlike Denominators, beat 7: 4/10: The strips are faint and low-contrast. At the START the 4-part and 6-part strips are almost washed out.; At the END the strips are hidden behind the equation card, and the ×3 and ×2 tags are partly covered.; The 12-part strips are tiny and hard to read, and the shaded counts of 3 and 2 are unclear. The result strip is green and the 5/12 label overlaps the table and glass.
