# Reading A Line Graph

NCERT Class 9 Maths | Ganita Manjari (Part I and Part II) | Chapter 13: Two Variables, One Line
Reel length 64 s | 8 shots | audience age 14 to 16 | id `ncert-c09-maths-ch13-t02-reading-a-line-graph`

## What the reel must teach
The slope of a line tells how fast one quantity changes with another.

## Where the book teaches it
Two Variables, One Line (iemh2, edition printed 2026): iemh205#13.3.1 Understanding Slope (pages 10-14); iemh205#13.3.2 Slope-Intercept Form (pages 14-18). Match: high.

Book terms to use: slope, gradient, positive slope, negative slope, rise.

Depth: Teach at the level of the Class 9 NCERT book: use its words and examples, and do not bring in ideas from later classes. Leave for later classes: identity function (class 11), constant function (class 11), polynomial function (class 11), rational functions (class 11), signum function (class 11), greatest integer function (class 11).

Narration: about 160 words. precise but conversational sentences, correct terminology, units stated aloud, Indian English, exam-aware.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | A bus moves and its distance is plotted (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | A bus moves and its distance is plotted (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | A bus moves and its distance is plotted (close-up on the key detail) | slow macro push-in |
| 4 | 8 | demonstration | the steeper section is faster (wide establishing view) | slow push-in |
| 5 | 8 | demonstration | the steeper section is faster (medium shot on the action) | slow lateral track |
| 6 | 8 | demonstration | the steeper section is faster (close-up on the key detail) | slow macro push-in |
| 7 | 8 | result | a flat section is a stop (wide establishing view) | slow push-in |
| 8 | 8 | recap | a flat section is a stop (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

Style (identical in every shot): precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside

Rule: Video and image models draw numerals and symbols badly. Maths visuals therefore use countable real objects, shapes, motion and colour only; any numeral, equation or label is added afterwards as an overlay by the studio compositor (see overlay_hint in each pack).

## Workflow
1. Flux: render one keyframe per storyboard shot from prompts.flux (9:16). Reject any frame containing writing or a different-looking subject.
2. Pick one video model (omni, kling or seedance). For every shot, give it that shot's keyframe as the first frame and its prompt from prompts.<model>.
3. Request the clip length in clip_request_sec and trim to the shot's seconds. Re-roll a shot that drifts from its keyframe rather than editing the prompt.
4. Write the narration with _spec/master_prompt.md (word budget above), render the voice with the studio voice step, then place the shots on the timeline, add overlays and captions, and export 9:16.

## Flux keyframes (one image per shot)

**Shot 1**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: A bus moves and its distance is plotted. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: A bus moves and its distance is plotted. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: A bus moves and its distance is plotted. Framing: close-up on the key detail. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: The steeper section is faster. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: The steeper section is faster. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 6**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: The steeper section is faster. Framing: close-up on the key detail. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 7**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: A flat section is a stop. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 8**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: A flat section is a stop. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A bus moves and its distance is plotted. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A bus moves and its distance is plotted. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A bus moves and its distance is plotted. Framing: close-up on the key detail. Camera: slow macro push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The steeper section is faster. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The steeper section is faster. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 6** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The steeper section is faster. Framing: close-up on the key detail. Camera: slow macro push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 7** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A flat section is a stop. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 8** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A flat section is a stop. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: A bus moves and its distance is plotted. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: A bus moves and its distance is plotted. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: A bus moves and its distance is plotted. Framing: close-up on the key detail. Camera: slow macro push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: The steeper section is faster. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: The steeper section is faster. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 6** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: The steeper section is faster. Framing: close-up on the key detail. Camera: slow macro push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 7** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: A flat section is a stop. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 8** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: A flat section is a stop. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A bus moves and its distance is plotted. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A bus moves and its distance is plotted. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A bus moves and its distance is plotted. Framing: close-up on the key detail. Camera move: slow macro push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The steeper section is faster. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The steeper section is faster. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 6** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The steeper section is faster. Framing: close-up on the key detail. Camera move: slow macro push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 7** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A flat section is a stop. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 8** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. A flat section is a stop. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
