# What has not been tried

A working list, started 2026-12-27. It holds ideas that no round has tried, what each could give
as far as that is measured, and what it costs. An idea leaves the list when a round tries it; the
result then goes to `NAMES-RESULTS.md` or `DETAILS.md`.

## What was tried and gave little

These are in `NAMES-RESULTS.md` with their numbers. They are here so that nobody tries them again
without a new reason.

- **More words** (27,500 and 33,000 instead of 21,850): a few more names on forms, more wrong
  marks in contracts, nothing in judgments.
- **More rules** (3,000 instead of 1,050): nothing found, more wrong marks.
- **Twice the model** (60,000 words, 3,000 rules, 600 endings): 1.3 points of mean F1.
- **More of the same training text** (more made-up lines, more seeds, more public sets of posts
  and sentences): inside the spread between seeds.
- **Learned rules for e-mail headers** (a fourth step of training on real e-mail lines, round
  10): they fit one company's directory codes and cost wrong marks in contracts. Fixed steps
  found as many names without that cost.
- **A capital inside a sentence as a rule by itself** (2026-12-28, measured as a step added to
  the reference, not built into the font): a capitalised word that the word list does not hold,
  behind a word in lower case, is taken for a name. Headline mean F1 74.4 to 73.3, mean recall
  64.8 to 67.4, wrong marks 2.3 to 4.8 per 1,000 words. It gains on `posts-wnut17` (43.9 to 48.3)
  and `support-presidio` (64.1 to 64.8) and loses on `docs-redactionbench-business` (70.0 to
  64.5), `emails-enron` (83.8 to 79.7) and `posts-btc` (68.7 to 64.9). The form was chosen on the
  two development sets and scored once. Anywhere "not behind a full stop" instead of "behind a
  word in lower case" is worse: `emails-enron-dev` 86.0 to 73.9 (81.7 for the form above). The
  reason: the rules already hide 71 to 80% of the persons among such words, and what is left
  stands among companies, places and products (in the judgments that may be read, unknown
  capitalised words inside a sentence are 43% organisations, 22% persons, 11% places; in the
  contracts 1% persons). A lower-case word is a person's name 1 to 13 times in 10,000, so the
  capital is a good "no" and a weak "yes".

So the size limit is not what holds the font back. Every round so far gave the model more of what
it already had. The ideas below give it something it does not have.

## Findings of 2026-12-27 behind this list

1. **Our own training text taught the wrong thing about a surname alone.** The 30,000 contract
   lines used as "no person here" are picked by a rule that looks for first names and signature
   labels only. A line such as `Hargrove shall deliver to the Company ...` goes in as text to
   leave unmarked, and a surname that a training contract uses as a defined term gets the word
   class of a defined term.
2. **A known surname alone is already hidden** in most clause positions. What the model cannot do
   is tell an unknown surname from a company's short name: both stand in the same sentences, and
   in the training contracts the companies are about ten times as many.
3. **Memory is worth a lot, and a font has none.** Measured on the 90 contracts that may be read:
   if every surname found in a full name were hidden wherever it stands again in the same
   document, surnames said again alone would go from 46 to about 100 of 107 hidden. The same rule
   also repeats the font's mistakes (one company short name 496 times), so it needs a test for
   company names. A rule with such tests, which uses nothing but what the font marked, reaches
   103 of 107 with 5 more name marks that a larger model does not share. On the 102 contracts
   held back, which the rule was not chosen on, it reaches 60 of 168 with 50 more such marks: the
   font marks fewer full names there (65% of all names whole, against 82%), and the rule has
   nothing to repeat where the full name was not marked.
4. **On RedactionBench's business documents** the font hides 58% of the must-hide details whole.
   Hiding all of them with today's wrong marks would score 0.83; removing every wrong mark with
   today's misses would score 0.67. Missed details cost more than wrong marks there. Counted by
   shape only: 235 of the 795 details not hidden whole are one word with a capital, 129 are words
   mixed with digits, 156 are numbers of up to 9 digits, 56 are codes of letters and digits.

5. **The font's place among dedicated detectors.** On RedactionBench's business documents the
   seven neural detectors placed 6 to 13 on its leaderboard, run here with their published
   settings, score 0.60 to 0.75 against the font's 0.544, and Gretel's 0.41: the font is place 8
   of 12 tools (`REDACTIONBENCH.md`). Since town, state and code are part of an address
   (2026-12-28, idea 11) the font scores 0.606 there, place 5 of 12. Since codes and long numbers
   are found by their shape (2026-12-29, ideas 12 and 13) it scores 0.639, place 3 of 12; the two
   ahead score 0.663 and 0.746.
6. **What the remaining lone surnames need.** A surname alone that the font does not know is
   hidden only through its full name. So the next gain for them is in full names: in capitals in
   a party line (`WALTER BRISCOE ("Briscoe")`), and behind `hereinafter`, where the font today
   marks the first name only or nothing (ideas 14 and 17).

## The list

"Evidence" is a measurement on development material, never on a test set.

| # | Idea | What it could give | Cost and risk | State |
|---|---|---|---|---|
| 1 | **Training labels that use the whole document.** A larger model marks real contracts; each person's surname is carried through their contract; the font is trained on those lines, one line at a time as before. | Stops finding 1. Gives the first real contract lines with a person in them. | The larger model's mistakes are learned too. Company short names may get marked. | Tried in round 9: as a third step of training it gave 4 more names of 792 on the 90 contracts and did not move surnames said alone (46 of 107). Learned from the start it hid 84 of 107, with about 100 new marks that were nearly all wrong, and was not used (`NAMES-RESULTS.md`) |
| 2 | **Surname in front of a comma and a given name** (`Okonjo, Helen`), as a fixed step. | Development half of the formats set: names with every letter hidden 886 to 917 of 1,085. | Repeats a wrong mark behind a comma (`Halifax, Nova Scotia`). | Done in round 9, with two more conditions: `Surname, Given` 58 to 81 of 95 on the development half |
| 3 | **A companion script for memory.** A script of about 4 KB reads what the font marked on the page and hides each found surname everywhere else in the document. The font stays the only detector. | Finding 3: surnames alone 46 to about 100 of 107 in the 90 contracts. | No longer a font alone. Needs a test for company names. | Built and measured on 2026-12-27, then left out: the project stays a font alone, and the gain on contracts it was not chosen on was modest. On the 102 contracts held back: surnames alone 16 to 60 of 168, names whole 564 to 610 of 864, and 50 more name marks that a larger model does not share. On the benchmark's headline mean F1 71.6 to 71.8 |
| 4 | **A build option "always hide these names".** The user gives a list (parties, clients, staff) and gets a font that hides them wherever they stand. | Perfect memory for names known in advance. Still a font alone. | No use for unknown documents or for benchmarks. | Not tried |
| 5 | **Memory inside one line.** A short fingerprint of a found surname is carried along the line and compared with later words. | Only where the full name and the surname share a visual line; browsers shape a wrapped line again, so nothing crosses a line break. | Many glyphs and rules for a small gain. | Not tried |
| 6 | **A second, stricter profile** as a stylistic set that marks more (every unknown capitalised word in a name position). | Finding 4: on business documents a missed detail costs more than a wrong mark. Leaderboard models tune their threshold on the benchmark; ours was never tuned. | More wrong marks for readers who do not want them, so it must be a switch. | Its simplest form was measured on 2026-12-28 (see "What was tried"): 2.6 points more recall for twice the wrong marks, 1.1 points less F1. Not built |
| 7 | **Run the small neural yardstick again**, on legal and business text. It sees the same single line as the font. | Tells whether the limit is the single line or our model. Last run in round 4, on older sets. | Training time only; nothing ships. | Not tried |
| 8 | **New senses for the rules.** Which kind of detail stands next to a word (today every detail is the same token); facts about the whole line (a label, a detail or another name somewhere in it); more than 32 word classes, or a second class for cue words; how name-like an unknown word is beyond its ending (beginnings such as `Mc`, `O'`, `Van`). | Rules see three tokens each way and 32 classes; each of these gives them something new to test. | Glyph count, size and shaping time; each needs its own trial. | Not tried |
| 9 | **Votes in place of ordered rules.** Each clue adds a small weight to a counter on the word; the word is a name above a threshold. | Weak clues add up; ordered rules cannot do that. | A new model, learner and compiler. Shaping time unknown. | Not tried |
| 10 | **Real business documents of other kinds** as development material (e-mails, notes, medical and government text), marked by a larger model. | Today only contracts and judgments can be read as real text; findings on e-mails and notes are guesses. | Needs downloads. The larger model's marks are not hand labels. | Partly done in round 10: 1,245 real e-mails with hand-labelled names are development material now, and the fixed steps for e-mail headers came from reading them (`NAMES-RESULTS.md`). Notes, medical and government text: not tried |
| 11 | **Growing a part mark to the whole detail** (address with unit and town, name with `Jr.` or `III`, a date with its weekday). | 111 business details on RedactionBench are hidden in part only. | Can grow a wrong mark too. | Addresses done on 2026-12-28 (`DETAILS.md`, Round 9): town, state, code and country join the street. On RedactionBench's business documents details hidden in part 113 to 46 and hidden whole 1,093 to 1,233 of 1,886, wrong marks 154 to 153; headline mean F1 82.3 to 83.0. On 90 real contracts, by a larger model's marks, whole US and Canadian addresses hidden 25 to 140 of 171. Names with `Jr.` or `III` and dates with a weekday: not tried |
| 12 | **Short numbers behind a label** (age, extension, unit, "ending in"). | 72 of 85 numbers of 1 to 4 digits are missed on RedactionBench's business documents; what they are is not known, since its text is not read. | Guesswork without readable examples. | Partly done on 2026-12-29 (`DETAILS.md`, Round 10): four digits behind `ending` or `last four`, and a card's expiry behind its label. Age, extension and unit are not tried. |
| 13 | **Codes of letters and digits behind more labels** (employee, policy, claim, invoice, file). | 56 of 86 missed on the same documents. | Labels differ by trade; wrong marks on product codes. | Done another way on 2026-12-29 (`DETAILS.md`, Round 10): a code or a long number is found by its shape without any label, and trade words keep it visible. Open: dates and periods that look like a code (`14-MAR-2025`, `2024-Q3`); the fall of `formats-canpii` from 70.0 to 66.8, whose cause is not known. 1,728 bytes are left under the size limit, and about 1,400 can be won back from the step for toll-free extensions. |
| 14 | **Names in capitals outside signature blocks**, and a role word in front of a surname (`ESTATE OF X`, `PLAINTIFF X`, `Witness X`). | My check lines: 1 of 4 in capitals hidden. | Headings in capitals are mostly not names. | Not tried |
| 15 | **Apple's state tables (`morx`)** next to the OpenType rules. They are real state machines that keep a state along a run. | Could make idea 5 and line-wide facts cheap. | Which engines run them is not checked; Windows text engines probably do not. Research only. | Not tried |
| 16 | **A wider window for the rules** (more than three tokens, or rules that step over tokens). | Clues further away on the line (`Sarah shouted at Emilio`). | More candidate rules to search; more places a browser must shape again at a line break. | Not tried |
| 17 | **The defining place of a contract** (`FULL NAME ("Surname")`, `(hereinafter "Surname")`) as a fixed step, so that the full name is marked whole. | Finding 6. Round 9 did not build it: among the names still missed on the 90 contracts 2 surnames stand in such a place, and 3 short names of organisations that it would mark wrongly. | Marks a company's short name where the name in front is a company the font took for a person. | Not tried |
| 18 | **Make the rules run in Word.** Word (16.118 on a Mac) applies every kind of rule the font uses except rules that delete a helper glyph (`sub X by NULL`). The nine places in `detail_rules.py` and `label_rules.py` that deleted one now turn it into a removed mark, which a ligature merges into the glyph next to it, as the name step did already (`docs/DESIGN.md`, "Features"). | With "contextual alternates" on, 200 made-up lines printed from Word match HarfBuzz cell for cell, highlights and blocks, and so do the highlights of 199 wrapped lines. With the deleting rules 21 of the 200 did: a blank cell stayed behind most words and numbers, and a ZIP code behind a state stayed visible. | 9 lookups, 2 glyphs, 1,376 bytes of WOFF2, 1 to 2% of shaping time. No benchmark points: the benchmark reads HarfBuzz, and its output did not change. | Done 2026-12-28 |
| 19 | **A build for Word that needs no setting.** Word applies `ccmp`, `rlig`, `liga` and `rclt` by itself, and `calt` only where "contextual alternates" is ticked for the text (probe font, 2026-12-28). A second font file with the rules under a feature Word always applies, and a family whose marked letters are always blocks, would work by choosing the font. | Nobody has to open Word's advanced font panel. | More files to ship. A browser cannot switch a required feature off with CSS, so the web build stays as it is. Needs idea 18 first. | Not tried |
