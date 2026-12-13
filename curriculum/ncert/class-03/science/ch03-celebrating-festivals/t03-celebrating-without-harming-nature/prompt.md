# Celebrating Without Harming Nature

NCERT Class 3 Science | Our Wondrous World (The World Around Us) | Chapter 3: Celebrating Festivals
Reel length 40 s | 5 shots | audience age 8 to 11 | id `ncert-c03-science-ch03-t03-celebrating-without-harming-na`

## What the reel must teach
We can celebrate in ways that keep air, water and animals safe.

## Where the book teaches it
Celebrating Festivals (ceev1, edition printed 2026): ceev103#s1 Festival of Flowers (pages 1-11). Match: high.

Book terms to use: special food prepared, festivals, seasons, b.	 write, c.	 draw.

Depth: Teach at the level of the Class 3 NCERT book: use its words and examples, and do not bring in ideas from later classes.

Narration: about 80 words. short sentences, simple words, one new term at a time, Indian English, curious tone.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | A child makes a clay idol and paints it with natural colours (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | A child makes a clay idol and paints it with natural colours (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | it is gently placed in a bucket of water at home (wide establishing view) | slow push-in |
| 4 | 8 | demonstration | it is gently placed in a bucket of water at home (medium shot on the action) | slow lateral track |
| 5 | 8 | recap | a cloth bag of used flowers goes into a compost pit (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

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
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A child makes a clay idol and paints it with natural colours. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A child makes a clay idol and paints it with natural colours. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: It is gently placed in a bucket of water at home. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: It is gently placed in a bucket of water at home. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. The first frame of this moment: A cloth bag of used flowers goes into a compost pit. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A child makes a clay idol and paints it with natural colours. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A child makes a clay idol and paints it with natural colours. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. It is gently placed in a bucket of water at home. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. It is gently placed in a bucket of water at home. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A cloth bag of used flowers goes into a compost pit. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A child makes a clay idol and paints it with natural colours. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A child makes a clay idol and paints it with natural colours. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: It is gently placed in a bucket of water at home. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: It is gently placed in a bucket of water at home. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. Scene and action: A cloth bag of used flowers goes into a compost pit. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A child makes a clay idol and paints it with natural colours. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A child makes a clay idol and paints it with natural colours. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. It is gently placed in a bucket of water at home. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. It is gently placed in a bucket of water at home. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
bright friendly 3D animated explainer: clean saturated colours, rounded stylised characters and objects, soft cinematic lighting, tidy uncluttered sets, Indian everyday settings. A cloth bag of used flowers goes into a compost pit. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
