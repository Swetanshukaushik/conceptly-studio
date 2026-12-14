# Writer v1 (published) vs v2 (blind judge)

Engine: CLAUDE_CODE. 12 topics. v2 won 11 of 12.

Average total out of 80: **v1 47.8**, **v2 60.5**.

| Quality | v1 | v2 |
|---|---|---|
| hook | 5.2 | 7.7 |
| clarity | 7.4 | 7.2 |
| reasoning | 6.2 | 7.3 |
| accuracy | 8 | 7.7 |
| engagement | 4.3 | 7.7 |
| visual | 5.5 | 7.9 |
| voice | 5.8 | 7.4 |
| payoff | 5.2 | 7.7 |

Model-free rule checks (averages): fewer explain problems, no quiz invitations, fewer 1–3 word fragments is better.

| Check | v1 | v2 |
|---|---|---|
| explain-gate problems | 1.17 | 0.75 |
| ends with a quiz invitation (share) | 1.0 | 0.0 |
| average sentence length (words) | 11.39 | 6.04 |
| 1–3 word fragments | 1.25 | 4.58 |
| words | 118.75 | 104.83 |

Caveat: the judge is the same model family as the writer. Treat the scores as a direction and the rule checks as the model-free cross-check.

| Topic | v1 /80 | v2 /80 | Winner |
|---|---|---|---|
| Reading A Scale Without Parallax Error (Class 6 Physics) | 41 | 66 | v2 |
| Leaf Venation And Root Types (Class 6 Biology) | 51 | 66 | v2 |
| Estimating Large Quantities (Class 7 Mathematics) | 64 | 48 | v1 |
| Getting Salt From Sea Water By Evaporation (Class 6 Chemistry) | 53 | 63 | v2 |
| How A Scientist Thinks (Class 6 Science) | 37 | 65 | v2 |
| Natural Resources: Nature's Free Gifts (Class 6 Environmental Science) | 45 | 58 | v2 |
| Find The Pole Star With The Big Dipper (Class 6 Physics) | 51 | 60 | v2 |
| What A Seed Needs To Germinate (Class 6 Biology) | 50 | 56 | v2 |
| Square And Triangular Numbers (Class 7 Mathematics) | 45 | 70 | v2 |
| The Iodine Test For Starch (Class 6 Chemistry) | 53 | 56 | v2 |
| Unexpected Results And Discovery (Class 6 Science) | 43 | 60 | v2 |
| Trees, Soil And The Cost Of Cutting Forests (Class 6 Environmental Science) | 40 | 58 | v2 |

## Reading A Scale Without Parallax Error (Class 6 Physics)

Judge: A builds a concrete story of three friends getting eleven, twelve and thirteen, explains why with the ruler's thickness, and returns to the opening puzzle in a satisfying close. B states the rule and names parallax but never shows why the reading shifts, and it ends on generic filler like 'Try the quiz!'.

### v1 (published): Read A Ruler Without The Mistake

[The Puzzle] Why does the same pencil seem to measure twelve centimetres from one angle and thirteen from another? The mistake is where your eye is.
[Zero Mark] First, place the zero mark of the ruler exactly at one end of the pencil, so you start counting from the right place.
[Eye Position] Then read the scale with your eye straight above the other end. If you look from the side, the end seems to line up with a different mark, and that error is called parallax.
[Look Straight] So always look straight down at the mark, with your eye directly above it, and the reading will be accurate.
[Takeaway] Start at zero, and keep your eye straight above the mark. Try this at home: measure a pencil with your eye straight above the mark. Try the quiz!

### v2: Who Read the Ruler Right?

[Three Answers] Same pencil, same ruler, three different answers. Who is right?
[The Tempting Idea] Is the reading the same from anywhere? From the left, the tip lines up with eleven.
[The Raised Tip] The ruler has thickness, so the tip sits above the marks. A slanted look hits the wrong mark. Right side, thirteen.
[Straight Down] Who's right? Straight down, the line hits right under the tip. Twelve.
[Slide the Eye] Slide your eye. The pencil stays still, yet the reading goes eleven, twelve, thirteen.
[Eye Above the Mark] So keep your eye above the mark, and start at zero.
[Back to the Friends] That's why three sides gave three answers. Eye straight above the mark: twelve.

Visual world: A school desk in a classroom with a 15 cm steel ruler (long grey box with tick marks) and a yellow pencil lying along it; the pencil tip is raised a little above the marks. Three stylised student figures stand at left, centre and right. The recurring hero objects are the ruler, the pencil tip (a glowing sphere) and the thin line of sight that goes from an eye to the scale. Red means the wrong, slanted reading, and green means the correct, straight-above reading. The visual aha is the single line of sight sliding with the moving eye so that its landing point crawls along the ruler from 11 to 12 to 13, then locks on 12 when the eye is directly above the tip.

## Leaf Venation And Root Types (Class 6 Biology)

Judge: A opens with a challenge, busts the size myth, matches vein type to root type with concrete scenes, then tests the rule on mustard so the viewer predicts before the reveal, which makes the ending land. B states the rule correctly but flatly, with a generic question hook, little interaction, and a closing 'try the quiz' that dilutes the payoff.

### v1 (published): What Leaf Veins Reveal

[The Puzzle] Look at a blade of grass and a rose leaf. How can their veins tell us about the roots hiding underground? The pattern is a clue.
[Parallel] In grass and maize, the veins run side by side in parallel lines. These plants usually have many thin roots spreading out, called fibrous roots.
[Net] In a mango or a rose, the veins branch out like a net. These plants usually have one main root with smaller side roots, called a tap root.
[The Clue] So just by looking at the veins of a leaf, you can often guess the kind of roots below.
[Takeaway] Parallel veins go with fibrous roots, and net veins go with a tap root. Try this at home: look at the veins on a grass leaf and a rose leaf. Try the quiz!

### v2: Guess the Root from the Leaf

[Hidden roots] Guess this plant's root without digging. Only its leaf is allowed. Can that work?
[Size fails] Tall banana, giant root? Lift the cover… a crowd of thin roots. Size doesn't decide.
[Two vein patterns] Hibiscus veins branch like a net: reticulate. Banana and grass veins run side by side, never crossing. That's parallel.
[The match] Under hibiscus: one thick main root with small branches. That's a taproot. Under grass: many thin roots, all alike. That's fibrous.
[Test the rule] Mustard has net veins. Guess first… now lift the cover. One main root, so the rule works.
[Payoff] Net veins, one main root. Parallel veins, many thin roots. The leaf tells you what's underground.

Visual world: The whole reel happens in one school garden bed shown as a cut-away: a transparent box of soil with leaves and stems above ground and a dark cover hiding the roots below. The hero objects are the hibiscus plant with its net-veined leaf, the banana or grass plant with its parallel-veined leaf, and the hidden roots under each. Red marks the trap (the big single root guess and the cross) and green marks the right idea (the matching glow lines, ticks and correct roots). The visual aha is the cover lifting under each plant, while a glowing line links the leaf's vein pattern to the roots in the soil.

## Estimating Large Quantities (Class 7 Mathematics)

Judge: A poses a concrete, relatable question, walks through sample, scale and check with clean, correct numbers, and ends by answering the hook. B's reasoning is rigorous and accurate, but it is crammed with spoken six- and seven-digit numbers, brings in an unexplained 'day one/day two' context, and runs too long and abstract for a 30-60 second reel for a 13-year-old.

### v1 (published): Count Less, Know More

[The Seat Puzzle] Can you know how many seats a city stadium has... without counting every single seat? Yes! The trick is estimating — which means finding a number that is close, not exact.
[Count a Small Part] First, count only a small part. Take three rows: one hundred eighteen, one hundred twenty, and one hundred twenty-two seats. Because the rows are nearly alike, one typical row is about one hundred twenty seats — the average of those three.
[Scale It Up] Now scale up. The stadium has fifty rows, so multiply fifty times one hundred twenty... and the estimate is six thousand seats! Multiplying works because every row adds about the same amount.
[Compare With Real] Finally, compare. The ticket office says the real count is six thousand forty. The difference is only forty seats — so estimating is not wild guessing; a small sample, scaled up, gives a close answer.
[Takeaway] Count a small part, then scale it up — that is how we estimate large numbers, so try the quiz!

### v2: Which Lakh Is Nearest?

[Three Seconds] A reporter has three seconds. Is 4,63,128 plus 4,19,682 nearer 8 lakh or 9?
[The Chop-Off Trap] Chop the tail: four lakh plus four lakh is eight lakh. Neat? But the chopped pieces, 63,128 and 19,682, make 82,810. Almost a whole lakh, thrown away!
[The Halfway Mark] Day one has 63,128 left over after four lakh. Halfway to the next lakh is 50,000. More, so five lakh is closer. Day two has 19,682 left. Which way? Less, so four lakh.
[Nine Lakh Wins] Five lakh plus four lakh is nine lakh. The real total, 8,82,810, is only 17,190 short of nine lakh, but 82,810 from eight.
[A Bit More Than Real] Nine lakh is a bit more than the real total. Why? Day one went up by 36,872. Day two came down by only 19,682. The extra is 17,190.
[Subtraction Too] Try subtraction: 14,63,128 minus 4,90,020. Fifteen lakh minus five lakh is ten lakh. The real answer, 9,73,108, is just under.
[Payoff] So the answer was about nine lakh. Don't chop the tail. Check the halfway.

Visual world: The whole reel happens inside a Delhi book fair hall: a base_slab floor, a gate with a signboard, a sabzi_stall-style counter used as the reporter's desk, and crowd props on either side. Hero objects: lakh blocks (one box = 1 lakh people, with a fat slice for the leftover), a long number line on the counter with a sliding marker, and two crowds for Day 1 and Day 2. Colours: red = the chopped-off wrong estimate (8 lakh); green = the nearest-lakh method and the 9 lakh answer; yellow glow = the halfway mark at 50,000. The visual aha: the leftover slice that the red blade cuts off is shown to be more than half a block, so it jumps up to complete the next block, and the real sum marker lands right beside the 9 lakh post.

## Getting Salt From Sea Water By Evaporation (Class 6 Chemistry)

Judge: B builds the idea step by step with questions, such as tasting a drop to show the salt is still there and asking what rises, water or salt. It also explains why a shallow pan speeds up drying and ends with a real example, the Gujarat salt farms. A is clear and correct, but it reads more like a summary, its ending 'Try the quiz!' is filler, and it gives no reason for using a shallow pan.

### v1 (published): Salt From Sea Water

[The Puzzle] How can you get salt out of sea water when you cannot even see it? The Sun can do the job.
[Dissolved] Salt dissolves in sea water, so it is mixed in completely, and a filter cannot catch it.
[Evaporate] Pour the salty water into a shallow pan and leave it in the Sun. The water slowly turns to vapour and escapes into the air.
[Crystals] But salt does not evaporate, so white crystals are left behind in the pan. This is how salt is made near the sea.
[Takeaway] Evaporation separates dissolved salt from water. Try this at home: leave salty water in a shallow plate in the sun. Try the quiz!

### v2: Can Salt Come Back?

[Hook] Salt vanishes in water. Can you get it back?
[The trap] Some say it is destroyed. Taste a drop — salty! So the salt is still there, too tiny to see.
[Build] The salt is inside, so what must we remove? The water! Spread it in a shallow pan under the sun. More surface, faster drying.
[Aha] What rises, water or salt? Only water becomes vapour. This is evaporation. Salt does not, so it stays.
[Proof] Water dries, white crystals appear. Salt farms in Gujarat do this in huge shallow pans.
[Payoff] Yes! Water evaporates, salt stays.

Visual world: The whole reel happens at a sunny seaside salt farm with a sabzi-stall-style wooden table at its edge. Hero objects: a steel bowl or flat pan of water, white salt cubes that become tiny dots in the water, blue vapour particles, and a stylised worker figure with a rake. Red means the trap ('salt is gone'), green means the right idea (salt stays), blue means water and vapour. The visual aha: blue vapour particles lift off the pan and leave the frame while the green salt dots stay behind and gather into white crystals.

## How A Scientist Thinks (Class 6 Science)

Judge: B teaches the scientific method through a concrete story: Ramesh observes, guesses, tests the guess, finds it wrong, then tests again with water and fixes the leak. This is visual and memorable, and it shows that a guess must be tested. A is an abstract list of steps with a generic hook and no scene, and it ends with a stock 'try the quiz' call to action.

### v1 (published): How A Scientist Thinks

[The Puzzle] What is the first thing every scientist does before finding any answer? They notice something curious, and they wonder about it.
[Observe And Ask] First, observe closely, and then ask why it happens.
[Test] Next, test your idea with a fair experiment, where only one thing changes at a time. That way you know exactly what caused the result.
[Record] Then record what you find honestly, even if the result surprises you.
[Takeaway] Observe, ask, test, record: that is how science works. Try this at home: pick a question, guess the answer, then test it. Try the quiz!

### v2: Guess, Then Test

[Hook] Ramesh fixed this tyre twice. Why is it flat again?
[Wonder] He pumps it. Slowly, it sags. He looks closely and wonders: where is the air going?
[The Guess] The valve looks old, so he guesses: the valve. He swaps it, but the tyre sags again.
[The Test] How do you find a hidden leak? Water. Bubbles rise from one tiny spot, far from the valve. They show where air escapes.
[The Fix] He patches that spot, and the tyre stays round.
[Payoff] A guess is a start. Test it, and the tyre tells the truth.

Visual world: The whole reel happens at one roadside cycle repair stall with a steel_bucket of water, a cycle wheel on a stand built from rings and tubes, and a humanoid repairer. Air is shown as small white particles. Colours: yellow is wondering and questions, red is the untested guess that fails, green is the tested truth. The visual aha is a thin stream of bubbles rising from one tiny spot on the tube in the bucket, far from the valve he had blamed.

## Natural Resources: Nature's Free Gifts (Class 6 Environmental Science)

Judge: A challenges a common belief with a hook, uses concrete scenes (matka, scoops, saplings) and ends on a memorable rule (use it slower than nature refills it). B is accurate and clear but is a generic list of resources with a weak hook, little reasoning, and a payoff that ends on a quiz prompt instead of answering its opening question.

### v1 (published): Nature's Free Gifts

[The Puzzle] What do you use every day that nature gave you for free? Look around you, because gifts from nature are everywhere.
[Four Gifts] Air to breathe, water to drink, soil to grow food, and sunlight for light and warmth.
[More Gifts] Forests give us wood and shelter, and rocks give us minerals and metals.
[Wise Use] All these gifts are called natural resources, and we must use them wisely. Some, like coal, took millions of years to form, so they can run out.
[Takeaway] Use less, reuse and recycle, so nature's treasures last. Try this at home: list a few things you used today that come from nature. Try the quiz!

### v2: Free Doesn't Mean Forever

[The belief] Nature's gifts are free, so they never run out. Right? Wrong.
[Coal is gone for good] Coal took millions of years to form. We can't wait that long, so once burnt, it's gone: non-renewable.
[Water is refilled] Rain refills the matka again and again, so water is renewable.
[Use faster than refill] Ten scoops. Rain adds two, we take three. Days till empty? Ten.
[Forests too] Same with trees. Cut five, one sapling grows. The forest thins. Cut slower, and it stays green.
[Save petrol] Petrol can't be refilled, so skip trips: walk or cycle.
[Payoff] Free doesn't mean forever: use it slower than nature refills it.

Visual world: The whole reel happens in a monsoon courtyard of an Indian home: a base slab with a kitchen-counter edge and a wall. Hero objects that stay on screen are the clay_matka (water, shown as blue spheres), a steel_bucket of 10 black coal spheres, a tree (the neem), and a humanoid child. Colours: red means the trap and non-renewable (empty bucket, long 'use' arrow, felled trees), green means the right idea and renewable (refill loop, saplings, ticks), blue is water, and black is coal. The visual aha is the matka's blue spheres falling one per day because a long red 'use' arrow beats the short blue 'rain' arrow, set against the coal bucket that empties and never refills.

## Find The Pole Star With The Big Dipper (Class 6 Physics)

Judge: B opens with a real question and a surprise (the brightest star is not the one that shows north), and it gives concrete visuals such as the Saptarishi ladle and the fist-measuring trick. It ends by answering the hook directly. A explains more accurately that Earth's rotation makes the other stars circle, but its hook is flat and it ends on filler like "Try the quiz!".

### v1 (published): Finding North By Night

[The Puzzle] How did travellers find north at night, long before compasses? They looked up at the stars.
[The Dipper] The Big Dipper is a pattern of seven stars shaped like a big spoon.
[The Pointers] Follow the two stars at the end of its bowl, called the pointer stars, upward. About five times the gap between them, you reach the Pole Star.
[Standing Still] The Pole Star sits almost exactly above the north pole, so it hardly moves. The other stars seem to circle around it, because Earth rotates.
[Takeaway] A pattern of stars like the Big Dipper is called a constellation. Try this at home: on a clear night, find the Big Dipper with an adult. Try the quiz!

### v2: Not the Brightest Star

[Which star shows north?] Which star shows you north? Not the brightest one.
[Bright stars slide] Wait hours. That blazing star slides across the sky and sets. Bright isn't fixed.
[Find the ladle] Seven stars make a ladle: the Big Dipper, Saptarishi. Its two outer stars, the pointers, aim at the Pole Star.
[Five gaps to north] Draw a line through the pointers, then go five gaps further. Where? About two and a half fists.
[The still star] Other stars circle one that hardly moves. Which one? The Pole Star, almost exactly north.
[Find north] The Pole Star isn't the brightest. It stays still, so it shows you north.

Visual world: The whole reel is set on a small-town terrace at night during a power cut: a low parapet wall, a water tank, a neem tree silhouette and one girl figure, with a deep navy sky above. The hero objects are the Big Dipper (seven glowing spheres joined by lines), the Pole Star (a gold sphere), a distractor bright star (a larger white sphere), and a green gap ruler that is copied five times. Colours: red is the trap (the bright wandering star, its trail and cross); green is the right method (Dipper outline, pointer arrow, ruler, north arrow); gold is the Pole Star itself. The visual aha is the gap ruler copying itself five times along the arrow until the gold star lights up at the end.

## What A Seed Needs To Germinate (Class 6 Biology)

Judge: A turns the topic into a guess-and-test story with Meena, so every beat is a concrete scene, and the ending answers the opening question. It leaves out warmth and the dark-cupboard beat is muddled, but B is a flat list of facts with no surprise and ends on a generic "Try the quiz!", even though it is more accurate and complete.

### v1 (published): What Wakes A Seed

[The Puzzle] A dry seed can sleep for years, waiting quietly in the dark soil. So what wakes it up?
[Water] First, a seed needs water. It soaks up the water, swells up, and its hard outer coat becomes soft, so the tiny plant inside can push out.
[Air and Warmth] It also needs air, so the baby plant inside can breathe, and the right warmth, because a seed in freezing cold stays asleep.
[Growing] Then the root grows down into the soil to hold the plant and drink water, and the shoot grows up towards the light to make food.
[Takeaway] Water, air and warmth wake up a seed. Try this at home: soak some gram seeds overnight and watch them swell. Try the quiz!

### v2: Dark Cupboard, Waking Seed

[Guess the bowl] Which seed sprouts: dry in bright sun, or wet in a dark cupboard? Meena tries both.
[Sun alone fails] Three days pass. Did they sprout? No. Sun, but no water, so sun alone fails.
[Water wakes it] Wet the cloth. The seed swells, a white root pokes out. It was alive, just waiting.
[Air is needed too] Is more water better? Fill a jar to the top: no air, no sprouts.
[Sprout in the dark] Without light? A damp cloth stays wet, yet air reaches it. A root grows down, a shoot rises.
[Water plus air] So the dark cupboard seed sprouts. Seeds don't wait for sunshine; they wake for water and air.

Visual world: The whole reel happens on a kitchen counter in an Indian home, with a window and sunlight patch on one side and an open dark cupboard on the other, using the ready-made kitchen_counter, wall_clock, steel_bucket-style steel katoris, jug_01 and clothesline-style muslin cloth. The recurring hero objects are brown chana seed spheres, a steel katori with a wet cloth, a glass jar, and the sunbeam. Colours: red marks the trap and failures (dry seeds, drowned seeds), green marks the right idea and sprouting, blue marks water drops and light-blue particles mark air, and warm yellow is sunlight. The visual aha is the dark cupboard: the camera pushes in, a dull seed on a wet cloth sends out a white root and a green shoot with no sun, while the dry seed in the bright beam stays unchanged.

## Square And Triangular Numbers (Class 7 Mathematics)

Judge: B opens with a concrete lemon puzzle, builds a causal chain (the diagonal is double-counted, the leftover staircase is a smaller triangle, so two consecutive triangles make a square), and ends by answering the opening question. A is accurate but reads like a plain list of counts, has a weak hook, and ends with a generic 'try the quiz' instead of a memorable payoff.

### v1 (published): Why Squares Gain More Dots

[The Puzzle] Why does each new square need more dots than the last? Let us arrange dots... and find out!
[Growing Squares] One dot is the first square. Add a border of three dots, one row and one column... and we get two rows of two, which is four. The next border has five dots, making nine. Then seven, making sixteen. Each border grows by two, because the new row and the new column each need one more dot than before.
[Growing Triangles] Now triangles — start again with one dot. Add a row of two, so three dots. Add a row of three, so six. Then a row of four, so ten. A triangular number counts dots that fill a triangle.
[Compare the Counts] Compare the counts... Squares: one, four, nine, sixteen. Triangles: one, three, six, ten.
[Takeaway] So squares gain more dots each time, because they add a row and a column, while triangles add just one row — try the quiz!

### v2: Two Triangles Make a Square

[The lemon challenge] Fifteen lemons make a triangle. What shape are the missing ten?
[The square tray] The tray holds a square number: five rows of five, twenty-five lemons.
[The triangular pile] Rows grow by one: one, two, three, four, five make fifteen. A pile like this is a triangular number.
[The two-halves trap] The vendor says: cut the tray along the diagonal, two triangles of fifteen! But fifteen plus fifteen is thirty. Too many! Why five extra? Because the diagonal lemons sit in both triangles.
[The staircase fits] So the diagonal stays put. The other piece is the staircase below: four, three, two, one. That's ten. Ten is a triangle too! Turn it half a circle, slide it in: fifteen plus ten is twenty-five.
[Why it works every time] Why always? One piece of any square keeps the diagonal; the other has one row fewer, so they are neighbours. Four by four: ten and six. Three by three: six and three.
[The answer] So the missing ten make a triangle too. Two triangles, one step apart, make a perfect square.

Visual world: The whole reel happens at a sabzi_stall with a wooden counter. The hero objects are the lemons (countable spheres, yellow), a square wooden tray with a 5 x 5 outline (a flat box), and a vendor figure who points and reacts. Colours: the trap (the double-counted diagonal and the overflow of 30) is red; the right idea (the staircase piece and the fitted square) is green; the triangular pile is yellow and stays yellow so it can be recognised in every beat. The visual aha is the 10-lemon staircase lifting out of the tray, rotating 180 degrees and sliding under the 15-lemon triangle until the 5 x 5 tray is exactly full.

## The Iodine Test For Starch (Class 6 Chemistry)

Judge: B opens with a guessing challenge that pulls a scroller in, uses a vivid reveal (blue-black spreading like ink), and ends by testing real foods to land the point that eyes can't find starch but iodine can. A is cleaner and more accurate, but it is a flat demonstration with a weaker hook and ends on a quiz prompt rather than a memorable payoff.

### v1 (published): The Iodine Test

[The Puzzle] How can one drop of brown liquid prove there is starch in your food? It is called the iodine test.
[Potato] Iodine solution is brown. Put a drop on a slice of potato, and the spot turns blue-black.
[Why] Potato is rich in starch, a carbohydrate that gives us energy, and iodine reacts with starch to make that dark colour.
[Sugar] Now try a drop on sugar. The colour stays brown, so there is no starch in it.
[Takeaway] Blue-black means starch, and no change means none. Try this at home: ask an adult to test a potato and a sugar cube with iodine. Try the quiz!

### v2: The Iodine Test For Starch

[Hook] Two white powders look identical. One hides starch. Guess which.
[The guess] Floury and soft, so the left must be starch, right? But looks and taste can't prove it. Left is maida, right is sugar.
[The test] Iodine solution is brown. What will a drop on sugar do? It stays brown. No starch.
[The reveal] Maida… blue-black, spreading like ink! Starch turned the iodine blue-black, so maida has starch. Sugar is sweet, not starch.
[Real foods] Potato, what now? Blue-black, so starch! Cucumber stays brown, so no starch shows up.
[Payoff] Eyes can't find starch. Iodine can: brown turns blue-black.

Visual world: The whole reel happens on one Indian kitchen counter (kitchen_counter) with two steel plates holding white heaps (maida and sugar), a dropper bottle of amber-brown iodine solution, a boiled potato slice and a cucumber slice. The hero objects that carry through every beat are the two white heaps, the dropper bottle and the food slices. Colours: the trap (the look-based guess, tick and '?') is red, the right idea ('no change', 'starch present' labels, and the pulsing ring) is green, iodine is amber-brown, and the positive test is a glowing blue-black. The visual aha is the brown drop turning blue-black and spreading like ink on the maida, while an identical-looking drop on the sugar stays brown.

## Unexpected Results And Discovery (Class 6 Science)

Judge: A builds a concrete, visual scene with a real puzzle (twelve vs fourteen), walks through a clear cause (the pencil starting at the 2 mark), and closes by tying the surprise back to a lesson. B is accurate but abstract, opens with a generic question, and ends with a to-do list and 'Try the quiz!' rather than a memorable payoff, with the Fleming story only loosely connected to the advice.

### v1 (published): When The Result Surprises You

[The Puzzle] What should a scientist do when an experiment gives a result nobody expected? Many people would hide it, but good scientists do not.
[Check] First, check that the test was fair and repeat it. Then record exactly what happened, even if it looks strange.
[A Famous Surprise] In 1928, Alexander Fleming noticed that a mould had stopped bacteria from growing around it on a dish. That surprise led to penicillin, the first antibiotic.
[Why It Matters] An unexpected result can show that an old idea is incomplete, and that is how science grows.
[Takeaway] Record surprises honestly and follow them up. Try this at home: write down a result that surprised you, then ask why. Try the quiz!

### v2: Who Measured Wrong?

[Two readings] Same pencil, same scale. One says twelve, one says fourteen. Who's wrong?
[The tempting shortcut] Feeling silly? Rub out Riya's answer, copy Aman's? Then the reason stays hidden.
[Look closely] Look at where each pencil begins. Spot the difference? Aman's pencil begins at zero. Riya's begins at two.
[The hidden cause] Riya's pencil starts at the two mark, so its end lands at fourteen. But the first two centimetres of her scale are empty. Move the tip to zero, and the end lands on twelve.
[The right way] So line up one end with zero, and keep the scale right alongside.
[Surprise is a clue] Different answers aren't a mistake to hide. They're a clue to chase.

Visual world: The whole reel happens on one school desk (school_desk prop) in a bright classroom. The hero objects are a yellow 12-cm pencil (cylinder), a 15-cm ruler (a long box with tick marks and counting-block cubes for each cm) and the two student figures, Aman and Riya. A glowing gold question mark, which turns into a lightbulb at the end, follows the story. Colours: red means the trap (rub it out, copy), green means the right idea (scale in contact, starting at 0), gold means curiosity and the clue, and orange marks the 2 cm of 'not pencil'. The visual aha is the pencil sliding from the 2 mark back to the 0 mark while the 2 extra blocks float away and the reading drops from 14 to 12.

## Trees, Soil And The Cost Of Cutting Forests (Class 6 Environmental Science)

Judge: A opens with a curious puzzle about why forest soil never runs out of food and closes the loop with a memorable line that a forest feeds itself, so the ending answers the hook. B is accurate on erosion but reads like a textbook summary, with a flat hook, a list of extra losses, and a generic call to action instead of a payoff.

### v1 (published): Why Forests Matter

[The Puzzle] What happens to the soil on a hillside when the forest is cut down? The hill slowly loses its good soil.
[Trees Help] Tree roots grip the soil like fingers, and fallen leaves rot and add food for the soil.
[Erosion] Without trees, heavy rain washes the loose soil away, which is called soil erosion, and the land becomes poor for growing crops.
[More Loss] Fewer trees also means less shade, less clean air and less rain, and animals lose the homes they need to survive.
[Takeaway] So plant trees and protect forests. Try this at home: plant a seed or a sapling and look after it. Try the quiz!

### v2: Who Feeds the Forest Soil?

[The Puzzle] Nobody feeds a forest's soil. So why does it never run out of food?
[The Myth] Cut ten trees. Only ten lost? Watch the soil.
[Leaves Become Food] A leaf falls and rots. Its food, the nutrients, sinks into the soil. What if leaves stop?
[The Meals Slow Down] Where trees are cut, fewer leaves fall. Every leaf is a meal for the soil, so the soil gets less.
[Years To Return] Birds drop seeds. But seeds need rich soil and years. Cutting takes a day. Regrowing takes years.
[Close The Circle] A forest feeds itself. Cut the trees, and you cut the food for the next ones.

Visual world: The whole reel happens at the edge of a school ground in July: a small patch of neem and peepal trees on the left, a bare cleared patch with 10 tree stumps on the right, and children's saplings ready on a base_slab. The hero objects that stay on screen are the tree, the leaf shapes, two side-by-side soil blocks and a nutrient bar. Red means the trap and loss (cut patch, pale soil, empty bar). Green means the right idea (the tree, leaf and soil loop, full bar). Gold particles mean nutrients. The visual aha is a falling green leaf shrinking, turning brown and dissolving into gold particles that sink into the soil block until it darkens, while the cut-side soil block gets no leaves, and its nutrient bar drains to red.
