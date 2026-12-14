# Visual test set

Scene designer on fixed topics (config/visual_eval.json), one frame per beat scored out of 10 by the vision reviewer (pass score 7). Runs in the order they were made; written by scripts/eval_visual.py.

| Run | Topics | Mean | Scenes passing |
|---|---|---|---|
| templates_v1 | 10 | 4.11 | 0 of 76 |
| engine_v2 | 3 | 4.17 | 0 of 23 |

| Topic | templates_v1 | engine_v2 |
|---|---|---|
| Order Of Operations | 4.62 | 5 |
| Equivalent Fractions | 4.14 | 3.57 |
| Area of a Triangle | 4.5 | 3.88 |
| Simple Machines: The Lever | 4 |  |
| The Water Cycle | 4.56 |  |
| How the Heart Pumps Blood | 4 |  |
| Acids and Bases in the Kitchen | 3.25 |  |
| Latitudes and Longitudes | 4.43 |  |
| The Harappan Cities | 3.86 |  |
| Separation of Substances | 3.57 |  |

## Weakest scenes in `engine_v2`

- Equivalent Fractions, beat 3: 3/10: The scene doesn't show quarters sliding onto the half. The two rotis just sit side by side.; A '>' sign still appears, which contradicts the 'equal' message. There should be an '=' or a crossed-out '>'.; A green blob covers the 1/2 roti and the pot is missing.
- Equivalent Fractions, beat 4: 3/10: The roti is cropped by the counter edge and shows only a wedge. You can't see the halves being cut in two.; The tiny '2/4' label is barely legible.; The 1-of-2 to 2-of-4 change isn't visible, and there's no ×2 marker.
- Equivalent Fractions, beat 6: 3/10: The roti is almost fully hidden behind the '1/2 = ?/12' card, so the twelve wedges can't be seen.; The 'bottom ×6' arrow floats unattached, and there is no 'top ×6'.; The twelve pieces and the six shaded wedges aren't shown.
- Area of a Triangle, beat 4: 3/10: The green translucent triangle is a different shape from the tarp and extends past it, so it doesn't show a corner-to-corner cut.; There are no '12' labels and no identical halves are shown.; The green shape overlaps the stall's side and the tarp edge, which makes it messy.
- Area of a Triangle, beat 5: 3/10: The tarp, triangle and stall are tiny, and the subject doesn't fill the frame.; The copied triangle is a faint pale shape with no visible half-turn, so the parallelogram is unclear.; There are no 6, 4 or 24 labels, and no height line.
- Equivalent Fractions, beat 1: 4/10: The scene is tiny in the frame, with a lot of empty space around it, so the rotis are too small to read.; Neither roti shows a cut. You can't see halves or quarters, or any eaten part.; There are no labels for Rohan and Meera, and no 1/2 or 2/4 marks.
- Equivalent Fractions, beat 2: 4/10: The pot hides part of the counter and sits between the two rotis.; The '>' and '2/4' bubbles float in the air and aren't tied to the rotis.; Both characters have disappeared, so the 'his half / her quarters' framing is lost.
- Equivalent Fractions, beat 5: 4/10: The rotis are plain yellow discs. You can't see six slices or three shaded pieces.; The large labels cover the rotis.; There's no ×3 marker to match the narration.
- Equivalent Fractions, beat 7: 4/10: The rotis are tiny and are covered by their labels, so their cuts can't be seen.; The 'glowing half' isn't visible.; The characters' raised arms cut off at the top, and the table is small in a big empty frame.
- Area of a Triangle, beat 1: 4/10: The tarp is shown whole with a triangle outlined on it. No triangular piece is cut out, so the hook about a piece costing more than the whole is lost.; No '30 m²' figure or bill is shown, so the viewer can't see why the piece would cost more.; The 'A piece costing more?' tag sits over the stall roof and clips the stall.
- Area of a Triangle, beat 2: 4/10: The 6 m label sits on the tarp's base edge, but the 5 m slanted rope is not labelled.; There is no 6×5=30 calculation or Ramesh figure.; The stall is cropped at the top and the tarp is cropped at the right edge.
- Area of a Triangle, beat 6: 4/10: The 5 m rope is labelled in red, but there is no 4 m height line or right-angle marker.; '12' and the half-of-parallelogram idea are not shown.; The rope is shown as though it were the height, which risks reinforcing the misconception.
