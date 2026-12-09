This video also has real generated video clips. For at most {{MAX}} beats, describe a clip with three fields. Leave all three empty on every other beat. A clip is about {{TARGET}} seconds long and plays only for as long as its beat lasts: prefer beats marked `clip fits well`, which use nearly all of it. {{CHOOSE}} Never the opening hook unless it is truly about movement.

The clip starts from that beat's own picture and the video model is told to keep that picture exactly. So you describe ONLY motion, and only motion of things that are already visible in the picture you described in `prompt`.
- `clip_motion`: ONE continuous action of the main subject(s), present tense, 8 to 30 words: who or what moves, how, and where. Use slow verbs (walks, drifts, sways, ripples, curls, flows, shifts weight, lifts, turns slowly). Example: "the line of riflemen stands firm while smoke curls up from the chained cannons and the cavalry shifts slowly behind them".
- `clip_ambient`: up to three atmospheric movements that are visible in the picture, short, comma-separated. Example: "dust haze drifting across the plain, banners rippling, smoke curling up". Leave empty if nothing fits.
- `clip_camera`: one of static, push_in, pull_out, pan_left, pan_right, tilt_up, drift. Use push_in toward the thing that matters for establishing or wide shots, static for details.

Rules (each one is checked automatically; a clip that breaks them is dropped and its still is used, which wastes the beat):
- One continuous shot. No "then", "after", "suddenly", "meanwhile", cuts, dissolves or time jumps.
- Nothing new enters the frame and nothing transforms into something else. Animate only what is there.
- Slow only. No running, crashing, exploding, bursting or fast action.
- No faces to camera, no talking, smiling or lips, no close-ups. People stay small and seen from a distance in the picture.
- No text, signs, numbers or writing, in the picture or the motion.
- At most three things move in total (the motion plus the ambient items). More makes the model smear.
- Because the picture becomes video, keep that shot's `prompt` free of anything hard to animate (crowded faces, hands in fine detail, readable writing).
