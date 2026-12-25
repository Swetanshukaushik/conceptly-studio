# Class 1 Mathematics: published reels and scores

All 26 reels of the Class 1 maths book (Joyful Mathematics, chapters 1 to 13, two topics each) were built on the free engine (Claude Code) and published to the app on 2026-12-24/25 (subject maths-1); copies are in `For Youtube/Class 1 Mathematics`.
Scores: the vision reviewer judges one frame from the middle of every scene of the final published video, 0 to 10 (`scripts/review_published.py`; details per reel in `output/reviews/<job>.json`).

**Mean 5.20 / 10** over 26 reels (best 6.0, worst 4.2); 955 scene notes in all.

\* made on 2026-12-25 with the newer engine and voice (male voice, gestures, one caption per thing, smaller subtitles, richer rooms, objects kept apart).

| Score | Reel | Job | Scenes | Scenes under 6 |
|---|---|---|---|---|
| 6.0 | How Many Times? | 62e5b594 | 10 | 1 |
| 5.9 | Number Fun On A Number Line | 55524ebb | 10 | 3 |
| 5.8 | More Or Fewer | 6d5579a1 | 9 | 3 |
| 5.8 | Long And Short | 0cdb6bc1 | 11 | 3 |
| 5.7 | Utsav Festival Counting | 53771931 | 11 | 3 |
| 5.7 | So Many Toys | 9dd3b75d | 9 | 3 |
| 5.7 | Groups That Repeat | 94849a7f | 9 | 4 |
| 5.7 | A Day In My Life | 92ca6b35 | 10 | 3 |
| 5.5 | Lina's Family | ed53ad9a | 10 | 5 |
| 5.4 | Taking Away * | aba6f033 | 10 | 5 |
| 5.4 | More Or Less Toys * | 7409bb4a | 10 | 4 |
| 5.3 | Round Things And Rolling Things | a606debd | 9 | 6 |
| 5.1 | Who Is Older, Who Is Younger | 821bf6ce | 10 | 7 |
| 5.1 | Morning, Noon, Evening, Night | 8174325b | 8 | 5 |
| 5.1 | Counting Groups Of Things | 716c39ca | 11 | 7 |
| 4.9 | Ten Frame Fun | b4ed759a | 9 | 6 |
| 4.9 | Finding The Furry Cat | 75b20b56 | 10 | 7 |
| 4.9 | Counting In Twos | 835bcaaa | 7 | 5 |
| 4.9 | Comparing Prices | 465b9625 | 10 | 7 |
| 4.8 | Patterns In Rangoli | c3af0483 | 9 | 7 |
| 4.8 | Counting Mangoes | 353b3fd5 | 8 | 6 |
| 4.7 | Making Ten With Fingers | 9430ab20 | 10 | 8 |
| 4.7 | Inside, Outside, Left And Right | 1d3e37dd | 10 | 8 |
| 4.6 | Adding Vegetables Together | 464ed2af | 10 | 8 |
| 4.5 | Vegetables On The Farm | 0c2ef143 | 10 | 9 |
| 4.2 | How Much Can We Spend? | ac0e107b | 10 | 9 |

## What the reviewer marked down most (scene notes mentioning it)

- idea not clearly shown: 197
- too small or far away: 161
- labels crowd, overlap or cover things: 113
- objects floating or passing into each other: 50
- toy-like or low detail: 42
- dark or low contrast: 34

24 of the 26 were made before the 2026-12-25 fixes. Regenerating them with the newer engine and re-scoring (`scripts/review_published.py --job <prefixes>`) would show the effect across the book.
