# Herb, Shrub, Tree Or Climber

NCERT Class 6 Science | Curiosity | Chapter 2: Diversity in the Living World
Reel length 48 s | 6 shots | audience age 11 to 14 | id `ncert-c06-science-ch02-t02-herb-shrub-tree-or-climber`

Already published as an animated reel: `topic-science6-02-herb-shrub-tree-climber` (see docs/LIVE_CATALOG.md).

## What the reel must teach
Plants are grouped by their stems: herbs are soft and short, shrubs are woody and bushy, trees have one tall trunk, climbers need support.

## Where the book teaches it
Diversity in the Living World (fecu1, edition printed 2026): fecu102#2.2.1 How to group plants? (pages 7-12). Match: high.

Book terms to use: trees, shrubs, herbs, climbers, creepers.

Depth: Teach at the level of the Class 6 NCERT book: use its words and examples, and do not bring in ideas from later classes.

Narration: about 110 words. clear explanatory sentences, introduce the scientific term with its everyday meaning, Indian English, calm and confident.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | the camera moves along them in size order (wide establishing view) | slow push-in |
| 4 | 8 | demonstration | the camera moves along them in size order (medium shot on the action) | slow lateral track |
| 5 | 8 | result | a child stands beside each to show the height (wide establishing view) | slow push-in |
| 6 | 8 | recap | a child stands beside each to show the height (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

Style (identical in every shot): clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts

Rule: No text, labels or captions inside generated frames. Labels, arrows and names are added afterwards as overlays.

## Workflow
1. Flux: render one keyframe per storyboard shot from prompts.flux (9:16). Reject any frame containing writing or a different-looking subject.
2. Pick one video model (omni, kling or seedance). For every shot, give it that shot's keyframe as the first frame and its prompt from prompts.<model>.
3. Request the clip length in clip_request_sec and trim to the shot's seconds. Re-roll a shot that drifts from its keyframe rather than editing the prompt.
4. Write the narration with _spec/master_prompt.md (word budget above), render the voice with the studio voice step, then place the shots on the timeline, add overlays and captions, and export 9:16.

## Flux keyframes (one image per shot)

**Shot 1**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: The camera moves along them in size order. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: The camera moves along them in size order. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: A child stands beside each to show the height. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 6**
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The first frame of this moment: A child stands beside each to show the height. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The camera moves along them in size order. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The camera moves along them in size order. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A child stands beside each to show the height. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 6** (clip length to request: 8 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A child stands beside each to show the height. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: The camera moves along them in size order. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: The camera moves along them in size order. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: A child stands beside each to show the height. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 6** (clip length to request: 10 s)
```text
Style: clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. Scene and action: A child stands beside each to show the height. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A garden with a small soft-stemmed herb, a bushy woody shrub, a tall tree with one thick trunk and a creeper winding up a stick. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The camera moves along them in size order. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. The camera moves along them in size order. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A child stands beside each to show the height. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 6** (clip length to request: 10 s)
```text
clean semi-realistic 3D science-explainer look: accurate proportions, soft global illumination, neutral studio backdrop or a realistic everyday Indian setting, crisp edges, subtle colour coding for the key parts. A child stands beside each to show the height. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
