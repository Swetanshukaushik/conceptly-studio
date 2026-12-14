# Visual test set

Scene designer on fixed topics (config/visual_eval.json), one frame per beat scored out of 10 by the vision reviewer (pass score 7). Runs in the order they were made; written by scripts/eval_visual.py.

| Run | Topics | Mean | Scenes passing |
|---|---|---|---|
| templates_v1 | 10 | 4.11 | 0 of 76 |

| Topic | templates_v1 |
|---|---|
| Order Of Operations | 4.62 |
| Equivalent Fractions | 4.14 |
| Area of a Triangle | 4.5 |
| Simple Machines: The Lever | 4 |
| The Water Cycle | 4.56 |
| How the Heart Pumps Blood | 4 |
| Acids and Bases in the Kitchen | 3.25 |
| Latitudes and Longitudes | 4.43 |
| The Harappan Cities | 3.86 |
| Separation of Substances | 3.57 |

## Weakest scenes in `templates_v1`

- Equivalent Fractions, beat 3: 2/10: The whole scene is shrunk to a tiny strip at the top, leaving about 80% of the frame empty white; The sliding of two quarters onto the half is not visible; Labels are unreadable at this size
- Separation of Substances, beat 2: 3/10: The pour of salt water through the sieve or cloth isn't visible. The sieve is tiny and covered by a red X, which contradicts 'passes straight through'.; No cloth is visible. The glass and pot are minuscule.; Amma tasting the water isn't shown. The green figure is an unrelated, stiff character.
- Separation of Substances, beat 4: 3/10: Winnowing is hard to read: there is a yellow column, scattered dots and a small blue arrow, with no clear winnow tray or husk.; The salt-water glass is tiny at the edge, and nothing shows that no hole can catch the salt.; The heavy dal and light husk separation is unclear.
- Separation of Substances, beat 6: 3/10: No white salt ring is visible on the plate, which is the main point of the beat.; The plate and vapour are tiny and nearly identical to frame 5, so nothing visibly changes.; The scene is washed out and the character is faded and unrelated to the action.
- Separation of Substances, beat 7: 3/10: The tags 'size', 'weight' and 'dissolves' are tiny and float without linking to three clear mixtures (dal, husk, salt water).; The 'dissolves' tag floats on the floor, away from any object. The tags crowd the counter objects.; The three mixtures aren't shown as large props, so the summary is mostly small text.
- Simple Machines: The Lever, beat 5: 3/10: The chart in the background has tiny, illegible text and axes, and it looks like decoration.; The 'Before' and 'Now' tags sit on top of the scale and stand and clutter it.; There is no visible '4x smaller' push comparison.
- Simple Machines: The Lever, beat 6: 3/10: The giant 'EASIER' text covers the rod, the pivot and the 'Short' and 'Long' tags, so those tags can't be read.; The text is the hero of the frame, which caps the score.; The faint chart in the background is illegible.
- The Harappan Cities, beat 1: 3/10: The frame doesn't show the flooded modern school street against the dry ancient street. It shows a tiny figure on a blue disc beside a cropped slab.; There is no rain, no water and no flooding, so the monsoon contrast is missing.; The slab on the right is cropped by the frame edge.
- Acids and Bases in the Kitchen, beat 1: 3/10: The cloth shows a tiny red/white ring, not a yellow turmeric patch blooming red under rubbing soap.; No soap or rubbing action is visible, and the shirt is not shown.; The question card is clipped at the top and cut off at the left and right edges.
- Acids and Bases in the Kitchen, beat 2: 3/10: A big pink circle on a white cloth is unexplained and has nothing to do with acids or bases.; The tiny 'LAB STUFF' tag and flask are too small to read.; The kitchen items (lemon, pot) are tiny and nothing clearly says 'kitchen has them too'.
- Acids and Bases in the Kitchen, beat 3: 3/10: There are no distinct acid and base trays. Lemon and curd are not sorted, and the soap is hard to find.; The big pink circle in a frame dominates and has no meaning here.; The 'ACID' tag is small and sits on top of the lemon and counter clutter.
- Acids and Bases in the Kitchen, beat 5: 3/10: The 'SOAP WATER' and 'LEMON...?' labels are cut off and collide with the glasses and the character.; The turmeric strip is not clearly visible; a big pink circle floats above instead.; The yellow column above the glass is ambiguous.
