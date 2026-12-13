# How Plants Help Animals

NCERT Class 3 Science | Our Wondrous World (The World Around Us) | Chapter 5: Plants and Animals Live Together
Reel length 40 s | 5 shots | audience age 8 to 11 | id `ncert-c03-science-ch05-t02-how-plants-help-animals`

## What the reel must teach
Plants give animals food and shelter.

## Where the book teaches it
Plants and Animals Live Together (ceev1, edition printed 2026): ceev105#0 Introduction (pages 1-3); ceev105#s1 Life in the Soil (pages 3-10). Match: high.

Book terms to use: sounds of birds, b. write, c. draw.

Depth: Teach at the level of the Class 3 NCERT book: use its words and examples, and do not bring in ideas from later classes. Leave for later classes: create (class 6), record (class 6), biodiversity (class 6), rhododendrons (class 6), adaptations (class 6), habitat (class 6).

Narration: about 80 words. short sentences, simple words, one new term at a time, Indian English, curious tone.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | A monkey eats a ripe fruit in a tree (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | A monkey eats a ripe fruit in a tree (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | a squirrel scampers up a trunk to a hollow (wide establishing view) | slow push-in |
| 4 | 8 | demonstration | a squirrel scampers up a trunk to a hollow (medium shot on the action) | slow lateral track |
| 5 | 8 | recap | a deer grazes in a meadow (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

Style (identical in every shot): bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings

Rule: No text, labels or captions inside generated frames. Labels, arrows and names are added afterwards as overlays.

## Workflow
1. Flux: render one keyframe per storyboard shot from prompts.flux (9:16). Reject any frame containing writing or a different-looking subject.
2. Pick one video model (omni, kling or seedance). For every shot, give it that shot's keyframe as the first frame and its prompt from prompts.<model>.
3. Request the clip length in clip_request_sec and trim to the shot's seconds. Re-roll a shot that drifts from its keyframe rather than editing the prompt.
4. Write the narration with _spec/master_prompt.md (word budget above), render the voice with the studio voice step, then place the shots on the timeline, add overlays and captions, and export 9:16.

## Flux keyframes (one image per shot)

**Shot 1**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A monkey eats a ripe fruit in a tree. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A monkey eats a ripe fruit in a tree. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A squirrel scampers up a trunk to a hollow. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A squirrel scampers up a trunk to a hollow. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A deer grazes in a meadow. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A monkey eats a ripe fruit in a tree. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A monkey eats a ripe fruit in a tree. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A squirrel scampers up a trunk to a hollow. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A squirrel scampers up a trunk to a hollow. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A deer grazes in a meadow. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A monkey eats a ripe fruit in a tree. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A monkey eats a ripe fruit in a tree. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A squirrel scampers up a trunk to a hollow. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A squirrel scampers up a trunk to a hollow. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A deer grazes in a meadow. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A monkey eats a ripe fruit in a tree. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A monkey eats a ripe fruit in a tree. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A squirrel scampers up a trunk to a hollow. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A squirrel scampers up a trunk to a hollow. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A deer grazes in a meadow. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
