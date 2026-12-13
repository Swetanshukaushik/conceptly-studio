# Conditional Probability

NCERT Class 12 Maths | Mathematics (Part I and Part II) | Chapter 13: Probability
Reel length 64 s | 8 shots | audience age 16 to 18 | id `ncert-c12-maths-ch13-t01-conditional-probability`

## What the reel must teach
Conditional probability is the chance of an event given that another event has occurred.

## Where the book teaches it
Probability (lemh2, edition printed 2024): lemh207#13.3 Multiplication Theorem on Probability (pages 10-12); lemh207#13.2.1 Properties of conditional probability (pages 3-8). Match: high.

Depth: Teach at the level of the Class 12 NCERT book: use its words and examples, and do not bring in ideas from later classes.

Narration: about 160 words. precise, rigorous sentences with correct terminology and SI units stated aloud, Indian English, aware of board and entrance exams, one idea derived or applied carefully.

## Storyboard

| Shot | Seconds | Role | What happens | Camera |
| --- | --- | --- | --- | --- |
| 1 | 8 | hook | Cards are dealt and only red cards are kept (wide establishing view) | slow push-in |
| 2 | 8 | demonstration | Cards are dealt and only red cards are kept (medium shot on the action) | slow lateral track |
| 3 | 8 | demonstration | Cards are dealt and only red cards are kept (close-up on the key detail) | slow macro push-in |
| 4 | 8 | demonstration | the chance of a king is checked within the red cards (wide establishing view) | slow push-in |
| 5 | 8 | demonstration | the chance of a king is checked within the red cards (medium shot on the action) | slow lateral track |
| 6 | 8 | demonstration | the chance of a king is checked within the red cards (close-up on the key detail) | slow macro push-in |
| 7 | 8 | result | fewer cards change the chance (wide establishing view) | slow push-in |
| 8 | 8 | recap | fewer cards change the chance (slow pull-back to the whole scene, the result held in view) | slow pull-back to show the whole scene |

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
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: Cards are dealt and only red cards are kept. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 2**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: Cards are dealt and only red cards are kept. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 3**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: Cards are dealt and only red cards are kept. Framing: close-up on the key detail. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 4**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: The chance of a king is checked within the red cards. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 5**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: The chance of a king is checked within the red cards. Framing: medium shot on the action. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 6**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: The chance of a king is checked within the red cards. Framing: close-up on the key detail. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 7**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: Fewer cards change the chance. Framing: wide establishing view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```
**Shot 8**
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The first frame of this moment: Fewer cards change the chance. Framing: slow pull-back to the whole scene, the result held in view. Vertical 9:16 composition with the subject centred and clear space around it. Surfaces are plain and unmarked, with no writing of any kind.
```

## Google Omni (first frame = the Flux keyframe)

**Shot 1** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Cards are dealt and only red cards are kept. Framing: wide establishing view. Camera: slow push-in. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 2** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Cards are dealt and only red cards are kept. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 3** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Cards are dealt and only red cards are kept. Framing: close-up on the key detail. Camera: slow macro push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 4** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The chance of a king is checked within the red cards. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 5** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The chance of a king is checked within the red cards. Framing: medium shot on the action. Camera: slow lateral track. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 6** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The chance of a king is checked within the red cards. Framing: close-up on the key detail. Camera: slow macro push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 7** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Fewer cards change the chance. Framing: wide establishing view. Camera: slow push-in. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```
**Shot 8** (clip length to request: 8 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Fewer cards change the chance. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. One continuous take of 8 seconds with no cuts, vertical 9:16. Keep the same characters, objects, colours and set in every shot. Silent clip: no speech, no music. Everything in frame is clean and unlabelled: no text, letters, numbers, logos or watermarks anywhere.
```

## Kling (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: Cards are dealt and only red cards are kept. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 2** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: Cards are dealt and only red cards are kept. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 3** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: Cards are dealt and only red cards are kept. Framing: close-up on the key detail. Camera: slow macro push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 4** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: The chance of a king is checked within the red cards. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 5** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: The chance of a king is checked within the red cards. Framing: medium shot on the action. Camera: slow lateral track, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 6** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: The chance of a king is checked within the red cards. Framing: close-up on the key detail. Camera: slow macro push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 7** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: Fewer cards change the chance. Framing: wide establishing view. Camera: slow push-in, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```
**Shot 8** (clip length to request: 10 s)
```text
Style: precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Scene and action: Fewer cards change the chance. Framing: slow pull-back to the whole scene, the result held in view. Camera: slow pull-back to show the whole scene, steady and smooth. Continue directly from the previous shot with the same scene. Duration 8 seconds, vertical 9:16, one continuous shot. Keep the same characters, objects, colours and set in every shot. No sound needed.
```
Negative prompt:
```text
text, letters, numbers, digits, words, captions, subtitles, logos, watermarks, signs with writing, blurry, distorted hands, extra fingers, morphing faces, flicker, sudden scene cuts, camera shake, horror, violence
```

## Seedance (start image = the Flux keyframe)

**Shot 1** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Cards are dealt and only red cards are kept. Framing: wide establishing view. Camera move: slow push-in. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 2** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Cards are dealt and only red cards are kept. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 3** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Cards are dealt and only red cards are kept. Framing: close-up on the key detail. Camera move: slow macro push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 4** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The chance of a king is checked within the red cards. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 5** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The chance of a king is checked within the red cards. Framing: medium shot on the action. Camera move: slow lateral track. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 6** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. The chance of a king is checked within the red cards. Framing: close-up on the key detail. Camera move: slow macro push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 7** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Fewer cards change the chance. Framing: wide establishing view. Camera move: slow push-in. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```
**Shot 8** (clip length to request: 10 s)
```text
precise photoreal-leaning scientific visualisation: physically accurate light and materials, dark slate or clean white lab backdrop, luminous accent colour for the quantity being explained, macro and cutaway views where the idea lives inside. Fewer cards change the chance. Framing: slow pull-back to the whole scene, the result held in view. Camera move: slow pull-back to show the whole scene. Continue directly from the previous shot with the same scene. Single continuous shot, 8 seconds, vertical 9:16. Keep the same characters, objects, colours and set in every shot. The frame contains no writing, letters, numerals or logos; all surfaces are plain.
```

## Check each clip before keeping it
- The subject, colours and set match the keyframe and the previous shot.
- Exactly the action in the storyboard happens, once, at a calm speed.
- No writing, numerals, logos or watermarks anywhere in the frame.
- The science or the maths on screen is correct for the core fact above (a wrong picture is worse than no picture).
