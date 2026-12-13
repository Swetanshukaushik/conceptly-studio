# The Cleanest Village

NCERT Class 4 Maths | Math-Mela | Chapter 7: The Cleanest Village
Reel length 40 s | 5 shots | audience age 8 to 11 | id `ncert-c04-maths-ch07-t01-the-cleanest-village`

## What the reel must teach
A village's cleanliness is shown by counting and comparing waste collected.

## Where the book teaches it
The Cleanest Village (demm1, edition printed 2025): demm107#s11 The Missing Digits (pages 19-20); demm107#s1 My School Trip (pages 1-1). Match: high.

Depth: Teach at the level of the Class 4 NCERT book: use its words and examples, and do not bring in ideas from later classes.

Narration: about 80 words. short sentences, simple words, one new term at a time, Indian English, curious tone.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | Bins fill with waste in different parts of a village (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | Bins fill with waste in different parts of a village (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | the weights are compared on a scale (wide establishing view) | slow push-in |
| 4 | 8 | demonstration | the weights are compared on a scale (medium shot on the action) | slow lateral track |
| 5 | 8 | recap | the cleanest street is chosen (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

Style (identical in every shot): bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings

Rule: Video and image models draw numerals and symbols badly. Maths visuals therefore use countable real objects, shapes, motion and colour only; any numeral, equation or label is added afterwards as an overlay by the studio compositor (see overlay_hint in each pack).

## Workflow
1. Flux: render one keyframe per storyboard shot from prompts.flux (9:16). Reject any frame containing writing or a different-looking subject.
2. Pick one video model (omni, kling or seedance). For every shot, give it that shot's keyframe as the first frame and its prompt from prompts.<model>.
3. Request the clip length in clip_request_sec and trim to the shot's seconds. Re-roll a shot that drifts from its keyframe rather than editing the prompt.
4. Write the narration with _spec/master_prompt.md (word budget above), render the voice with the studio voice step, then place the shots on the timeline, add overlays and captions, and export 9:16.

## Flux keyframes (one image per shot)

**Shot 1**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: Bins fill with waste in different parts of a village. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: Bins fill with waste in different parts of a village. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: The weights are compared on a scale. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: The weights are compared on a scale. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: The cleanest street is chosen. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Bins fill with waste in different parts of a village. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Bins fill with waste in different parts of a village. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The weights are compared on a scale. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The weights are compared on a scale. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The cleanest street is chosen. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: Bins fill with waste in different parts of a village. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: Bins fill with waste in different parts of a village. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: The weights are compared on a scale. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: The weights are compared on a scale. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: The cleanest street is chosen. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Bins fill with waste in different parts of a village. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Bins fill with waste in different parts of a village. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The weights are compared on a scale. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The weights are compared on a scale. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The cleanest street is chosen. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
