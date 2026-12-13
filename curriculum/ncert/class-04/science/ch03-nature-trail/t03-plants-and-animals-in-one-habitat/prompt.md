# Plants And Animals In One Habitat

NCERT Class 4 Science | Our Wondrous World (The World Around Us) | Chapter 3: Nature Trail
Reel length 40 s | 5 shots | audience age 8 to 11 | id `ncert-c04-science-ch03-t03-plants-and-animals-in-one-habi`

## What the reel must teach
Many plants and animals live together in one place and depend on each other.

## Where the book teaches it
Nature Trail (deev1, edition printed 2026): deev103#s5 Appearance Interesting Facts (pages 15-17); deev103#s8 Let us Play the Game ‘Web of Life’ (pages 20-24). Match: high.

Book terms to use: movements.

Depth: Teach at the level of the Class 4 NCERT book: use its words and examples, and do not bring in ideas from later classes. Leave for later classes: rhododendrons (class 6), adaptations (class 6), terrestrial (class 6), aquatic (class 6), amphibians (class 6), gills (class 7).

Narration: about 80 words. short sentences, simple words, one new term at a time, Indian English, curious tone.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | A pond with fish, a frog and water plants (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | A pond with fish, a frog and water plants (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | a heron stands at the edge (wide establishing view) | slow push-in |
| 4 | 8 | demonstration | a heron stands at the edge (medium shot on the action) | slow lateral track |
| 5 | 8 | recap | a dragonfly rests on a reed (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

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
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A pond with fish, a frog and water plants. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A pond with fish, a frog and water plants. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A heron stands at the edge. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A heron stands at the edge. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A dragonfly rests on a reed. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A pond with fish, a frog and water plants. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A pond with fish, a frog and water plants. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A heron stands at the edge. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A heron stands at the edge. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A dragonfly rests on a reed. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A pond with fish, a frog and water plants. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A pond with fish, a frog and water plants. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A heron stands at the edge. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A heron stands at the edge. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A dragonfly rests on a reed. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A pond with fish, a frog and water plants. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A pond with fish, a frog and water plants. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A heron stands at the edge. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A heron stands at the edge. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A dragonfly rests on a reed. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
