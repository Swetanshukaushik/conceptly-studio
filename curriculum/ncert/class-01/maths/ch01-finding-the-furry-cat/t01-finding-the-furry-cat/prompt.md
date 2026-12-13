# Finding The Furry Cat

NCERT Class 1 Maths | Joyful Mathematics | Chapter 1: Finding the Furry Cat!
Reel length 24 s | 3 shots | audience age 6 to 8 | id `ncert-c01-maths-ch01-t01-finding-the-furry-cat`

## What the reel must teach
Words like near, far, above and below tell us where something is.

## Where the book teaches it
Finding the Furry Cat! (aejm1, edition printed 2026): aejm101#0 Introduction (pages 1-9). Match: high.

Book terms to use: saffron, outside, top, white, green, near.

Depth: Teach at the level of the Class 1 NCERT book: use its words and examples, and do not bring in ideas from later classes.

Narration: about 43 words. very short sentences of 4 to 7 words, Indian English, warm and playful, one question to the child.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | A fluffy cat hides behind a flowerpot in a cosy room (wide establishing view) | slow steady push-in at child eye level |
| 2 | 8 | demonstration | a child points to the cat near the pot and another cat far across the room (wide establishing view) | slow steady push-in at child eye level |
| 3 | 8 | recap | a cat sits above a shelf and another below a table (slow pull-back to the whole scene, the result held in view) | gentle slow pull-back to show the whole scene |

Style (identical in every shot): soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field

Rule: Video and image models draw numerals and symbols badly. Maths visuals therefore use countable real objects, shapes, motion and colour only; any numeral, equation or label is added afterwards as an overlay by the studio compositor (see overlay_hint in each pack).

## Workflow
1. Flux: render one keyframe per storyboard shot from prompts.flux (9:16). Reject any frame containing writing or a different-looking subject.
2. Pick one video model (omni, kling or seedance). For every shot, give it that shot's keyframe as the first frame and its prompt from prompts.<model>.
3. Request the clip length in clip_request_sec and trim to the shot's seconds. Re-roll a shot that drifts from its keyframe rather than editing the prompt.
4. Write the narration with _spec/master_prompt.md (word budget above), render the voice with the studio voice step, then place the shots on the timeline, add overlays and captions, and export 9:16.

## Flux keyframes (one image per shot)

**Shot 1**
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. The first frame of this moment: A fluffy cat hides behind a flowerpot in a cosy room. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. The first frame of this moment: A child points to the cat near the pot and another cat far across the room. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. The first frame of this moment: A cat sits above a shelf and another below a table. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. A fluffy cat hides behind a flowerpot in a cosy room. Framing: wide establishing view. Camera: slow steady push-in at child eye level. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. A child points to the cat near the pot and another cat far across the room. Framing: wide establishing view. Camera: slow steady push-in at child eye level. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. A cat sits above a shelf and another below a table. Framing: slow pull-back to the whole scene, the result held in view. Camera: gentle slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. Scene and action: A fluffy cat hides behind a flowerpot in a cosy room. Framing: wide establishing view. Camera: slow steady push-in at child eye level, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. Scene and action: A child points to the cat near the pot and another cat far across the room. Framing: wide establishing view. Camera: slow steady push-in at child eye level, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. Scene and action: A cat sits above a shelf and another below a table. Framing: slow pull-back to the whole scene, the result held in view. Camera: gentle slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. A fluffy cat hides behind a flowerpot in a cosy room. Framing: wide establishing view. Camera move: slow steady push-in at child eye level. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. A child points to the cat near the pot and another cat far across the room. Framing: wide establishing view. Camera move: slow steady push-in at child eye level. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
soft rounded 3D cartoon in the style of a premium children's picture-book animation: warm pastel colours, chunky simple shapes, friendly smooth surfaces, gentle studio lighting, shallow depth of field. A cat sits above a shelf and another below a table. Framing: slow pull-back to the whole scene, the result held in view. Camera move: gentle slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
