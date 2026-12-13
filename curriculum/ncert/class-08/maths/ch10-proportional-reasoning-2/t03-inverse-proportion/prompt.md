# Inverse Proportion

NCERT Class 8 Maths | Ganita Prakash (Part I and Part II) | Chapter 10: Proportional Reasoning-2
Reel length 48 s | 6 shots | audience age 11 to 14 | id `ncert-c08-maths-ch10-t03-inverse-proportion`

## What the reel must teach
In inverse proportion, when one quantity grows the other shrinks so that their product stays the same.

## Where the book teaches it
Proportional Reasoning-2 (hegp2, edition printed 2025): hegp203#3.6 Inverse Proportions (pages 9-15). Match: high.

Book terms to use: direct proportions, increases, decreases, inverse proportions.

Depth: Teach at the level of the Class 8 NCERT book: use its words and examples, and do not bring in ideas from later classes.

Narration: about 110 words. clear explanatory sentences, introduce the scientific term with its everyday meaning, Indian English, calm and confident.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | One worker paints a wall slowly (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | One worker paints a wall slowly (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | two workers finish in half the time (wide establishing view) | slow push-in |
| 4 | 8 | demonstration | two workers finish in half the time (medium shot on the action) | slow lateral track |
| 5 | 8 | result | four workers finish even faster (wide establishing view) | slow push-in |
| 6 | 8 | recap | four workers finish even faster (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

Style (identical in every shot): clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts

Rule: Video and image models draw numerals and symbols badly. Maths visuals therefore use countable real objects, shapes, motion and colour only; any numeral, equation or label is added afterwards as an overlay by the studio compositor (see overlay_hint in each pack).

## Workflow
1. Flux: render one keyframe per storyboard shot from prompts.flux (9:16). Reject any frame containing writing or a different-looking subject.
2. Pick one video model (omni, kling or seedance). For every shot, give it that shot's keyframe as the first frame and its prompt from prompts.<model>.
3. Request the clip length in clip_request_sec and trim to the shot's seconds. Re-roll a shot that drifts from its keyframe rather than editing the prompt.
4. Write the narration with _spec/master_prompt.md (word budget above), render the voice with the studio voice step, then place the shots on the timeline, add overlays and captions, and export 9:16.

## Flux keyframes (one image per shot)

**Shot 1**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: One worker paints a wall slowly. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: One worker paints a wall slowly. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: Two workers finish in half the time. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: Two workers finish in half the time. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: Four workers finish even faster. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 6**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: Four workers finish even faster. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. One worker paints a wall slowly. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. One worker paints a wall slowly. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Two workers finish in half the time. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Two workers finish in half the time. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Four workers finish even faster. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 6** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Four workers finish even faster. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: One worker paints a wall slowly. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: One worker paints a wall slowly. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: Two workers finish in half the time. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: Two workers finish in half the time. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: Four workers finish even faster. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 6** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: Four workers finish even faster. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. One worker paints a wall slowly. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. One worker paints a wall slowly. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Two workers finish in half the time. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Two workers finish in half the time. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Four workers finish even faster. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 6** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Four workers finish even faster. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
