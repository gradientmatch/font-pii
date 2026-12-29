# Names: results

## Size: a compact word list, and what a larger budget would buy

Measured on 2026-12-26, after round 7 and with the same model (sha256 `6b379420...`). The question
was whether a limit of 250 KB instead of 200 KB would help, or whether the model can be stored
smaller. Answer: the same model is stored about 28 KB smaller now, and a larger model buys little.

### Where the bytes were

The round 7 font was 197,296 bytes. Built again with one part of the model taken out:

| part | bytes of the WOFF2 |
|---|---|
| word list (21,850 words) | 118,528 |
| context rules (1,050) | 19,324 |
| endings (300) | 1,708 |
| everything else (letters of the base font, detail rules, the rest of the name stage) | 57,736 |

A word cost 5.4 bytes. A copy of the word list's table bytes, compressed with Brotli by parts, says
where they went: about 2.3 bytes for the letters, 0.5 for the class, 1.2 for the list of rule
offsets (16-bit numbers that never repeat, which Brotli cannot shorten), and the rest for the fixed
fields that sit between them.

### The compact layout

One rule per word as before, but laid out so that the lists of offsets repeat: the words of one
length and one first letter are cut into groups of 32, and group n of every first letter goes into
one subtable; what fills no group is cut the same way, shortest words first (`_word_list` in
`src/pii_font/name_rules.py`, `docs/NAMES.md`). Only one rule can match a word, so the order changes
nothing that the font does.

| layout, same model, round 7 font | WOFF2 bytes |
|---|---|
| as it was (subtables filled letter by letter, words in alphabetical order) | 197,296 |
| the same, words sorted by length inside a letter | 182,936 |
| groups of 16 | 170,808 |
| groups of 24 | 169,944 |
| **groups of 32** | **169,248** |
| groups of 40 | 169,324 |
| groups of 48 | 169,488 |
| groups of 64 | 169,636 |

- Same marks: the old and the new font give the same glyphs on 117,400 lines (every listed word
  alone, capitalised, as `Dear Xxxx Xxxx,` and in capitals behind `signed by Mr.`, and 30,000
  contract lines of CUAD), and on 79,047 made lines with details and names in HarfBuzz and
  CoreText, with and without `ss01`. The rules are the same set before and after.
  `tests/test_word_list_font.py` keeps this checked.
- Speed, whole `hb-shape` runs, medians of 21 alternating runs, round 7 font against the font
  as it is now (new layout and the case number rules): contract lines +0.3%, form lines with
  several details -4.1%, bare numbers -0.3%. No browser was timed; Chromium loads the font and
  marks as before.
- A listed word now costs about 3.7 bytes (built with every second word left out), and the
  33,000-word trial model below is 207,156 bytes in this layout instead of 251,776.
- The font as it is now, with the rules for court case numbers that were added the same day
  (`docs/DETAILS.md`, Round 6), is 172,856 bytes; without the new layout it would be about
  200,300. On the benchmark the name counts of every set are the same as before the change, and
  the drawn font and the reference agree on all 27,549 documents.
- Not built: rules in slots of a fixed size with unused bytes between them. A copy of the table
  bytes says about 3 KB less than the groups; it needs tables written by hand.

### What a larger model would buy

Trial trainings of the round 7 recipe with larger limits (`train/learn.py --no-ship`), measured as
the runs of round 7 were, against the 17 seeds of the shipped recipe from round 7. Development
measures only; no test set of the benchmark was scored.

| model | seeds | WOFF2, old layout | form names missed of 18,675 | wrong /1000 on form lines without a person | TAB names found of 2,364 | CUAD marks /1000 | names hidden of 1,085 | details hidden | wrong marks | mean F1, 11 sets |
|---|---|---|---|---|---|---|---|---|---|---|
| **shipped recipe** (21,850 words, 1,050 rules) | 1 to 17 | 197,675 | 926 | 3.78 | 1,599 | 1.70 | 895 | 3,417 | 69 | 80.7 |
| its spread between seeds (standard deviation) | | 376 | 88 | 0.34 | 144 | 0.23 | 10.2 | 10.1 | 9.1 | 0.3 |
| 27,500 words | 2, 8, 12, 13 | 225,786 | 768 | 4.25 | 1,623 | 1.91 | 910 | 3,430 | 68 | 80.6 |
| 33,000 words | 2, 8, 12, 13 | 252,303 | 774 | 4.07 | 1,472 | 2.08 | 916 | 3,438 | 69 | 81.0 |
| 33,000 words, 16,000 of them from training text | 2, 8 | 255,122 | 859 | 3.71 | 1,664 | 1.90 | 901 | 3,422 | 76 | 81.1 |
| 3,000 rules | 2, 8 | does not build | 874 | 3.54 | 1,752 | 1.72 | 912 | 3,434 | 82 | 81.0 |
| 27,000 words, 2,000 rules | 2, 8 | does not build | 713 | 4.10 | 1,716 | 1.93 | 922 | 3,443 | 86 | 80.8 |
| 60,000 words (25,000 from training text), 3,000 rules, 600 endings | 2, 8 | does not build | 720 | 3.23 | 1,621 | 1.77 | 948 | 3,469 | 76 | 82.0 |

Every figure is the mean over the seeds of its row. Form names: `train/forms_test.py`. TAB and
CUAD: `train/legal_test.py`. Names hidden, details hidden and wrong marks: the development half of
`formats-us-ca`. Mean F1: the eleven older development sets of the training log.

- **More words** find more names on form lines and in the generated documents of the development
  half (895 to 910 and 916 of 1,085; the spread between seeds is 10), and change nothing on the
  older development sets. They also mark more in contracts, where most marks are no person (1.70
  to 1.91 and 2.08 per 1,000 words), and find no more names in judgments (33,000 words: fewer in
  each of four seeds than the mean of the shipped recipe).
- **More rules** give nothing: 3,000 rules instead of 1,050 find no more and mark wrongly more
  often (wrong marks 69 to 82). The font cannot be built with them as it is: the lookup of the
  context rules passes its 16-bit offsets.
- **Far more of everything** (60,000 words, 3,000 rules, 600 endings; roughly twice the size of
  the font) gains 1.3 points of mean F1 and 5 points of names in the generated documents.

So the size limit is not what holds the model back. The limit stays at 200,000 bytes and the model
as it is; the 27,500-word model would fit under the limit in the new layout (about 189 KB) if its
trade is wanted later.

## Round 10: names in e-mail headers

The benchmark gained real business e-mail one commit before this round (`emails-enron`), and the
font's first score there was F1 76.5. For this round the development part of that set was read
item by item (`emails-enron-dev`: 1,245 e-mails, 169,808 words, 5,785 names). Most of what it
showed stands in the header lines that a mail program writes, not in sentences, so the round
adds fixed steps and no learned rule (`docs/NAMES.md`, parts 8 to 10):

1. **The surname step of round 9 does not fire behind `@` or `/`.** It took the company word of
   every directory address in a recipient list for a surname
   (`... /TOR/Halden@Halden, Dana Lee/...`: the second `Halden` stands in front of a comma and a
   given name).
2. **A name in front of a directory address** (`Ysolde Quellmar/NYC/Orvane@Orvane`): the words
   in front of `/`, a short code and `/` or `@`.
3. **The start of a name that the line end cuts off** in a list of such addresses
   (`...@Halden, Ysolde`, the surname stands on the next line).
4. **`Surname, Given` in a list with `;`** (`To: Okonjo, Helen; Stock, Maria; Quellmar, Ysolde A.`).

The model is that of round 9, byte for byte: no word, class, ending or rule changed (sha256
`d9fa808839df32a3dd680e918be92b704e387af94f39c48119912d5d0fa773d0`).

### The e-mails that were read (development measure)

"Round 9" is the last commit; "comma" is change 1 alone.

| | round 9 | comma | round 10 |
|---|---|---|---|
| names hidden whole, of 5,785 | 4,525 | 4,525 | 4,832 |
| hidden in part / missed | 496 / 764 | 496 / 764 | 259 / 694 |
| wrong marks (per 1,000 words) | 1,187 (6.99) | 731 (4.30) | 742 (4.37) |
| recall / precision / F1 | 78.22 / 82.62 / 80.36 | 78.22 / 88.53 / 83.06 | 83.53 / 88.68 / 86.03 |

By step, on a third of the mailboxes (1,296 names; the third kept out of the training trials
below): 1,041 hidden whole before the steps, 1,104 with the directory step, 1,120 with the list
step, 1,131 with the line-end step, and 1,130 with the conditions added afterwards (below).

These e-mails were read while the steps were written, so the table is no clean evidence. The
test part of the set was scored once, after the round was fixed (`docs/BENCHMARK-RESULTS.md`):

| `emails-enron`, 411 e-mails, 1,622 names | round 9 | round 10 |
|---|---|---|
| F1 / recall / precision | 76.5 / 75.3 / 77.7 | 83.8 / 82.1 / 85.6 |
| names hidden whole / in part / missed | 1,221 / 177 / 224 | 1,332 / 88 / 202 |
| wrong marks (per 1,000 words) | 433 (9.2) | 264 (5.6) |
| F1 by collection: *meetings* (532 names) / *random* (1,090) | 74.8 / 75.5 | 75.4 / 85.4 |

Nearly all of the gain is in the *random* collection, whose mail holds the directory addresses
and the lists with `;`. The headline of the benchmark moves with this one set: mean F1 73.6 to
74.4, mean recall 64.0 to 64.8, wrong marks per 1,000 words 2.7 to 2.3. On the other 16 sets the
font as drawn marks exactly what it marked before the round, and so does the reference. Both
parts of the set are mail of one company, in the header formats of its mail programs: the test
part shows that the steps were not fitted to single e-mails, not that they carry over to other
mail.

**The labels of the set miss names.** Of the marks counted as wrong inside directory entries,
most that were read are names of people that the set's labels leave out (about one such name
in twenty has no label), so the wrong marks are counted too high. 50 name words are hidden as
part of an address detail (`Lee@Halden` at the end of a line) and count as missed, because a
name counts as hidden only under a name mark.

### Every other measure

All 669 counts of the development measures are those of round 9 to the last digit: the 90
contracts (652 of 792 names whole, 173 name marks that no other detector marked), the
benchmark's development half (921 of 1,085 names, 68 wrong marks), TAB (1,779 names found, 392
wrong marks), the form lines, the blocks and the development sets. The steps ask for
`/` and a code in front of `/` or `@`, or for `;` between items, which those texts do not hold.

The contracts held back, run once, counts only (`python -m bench.second_opinion held-out`): every
count is that of round 9 (564 of 864 names hidden whole, 410 of 451 in blocks, 16 of 168 surnames
said again alone, 241 name marks that the other detector does not share).

### Conditions added after trying the steps on other text

Once the steps matched the e-mails they were tried on made-up lines that are no headers. Three
kinds of wrong mark came up, and each got a condition:

- `Chromium/118.0.0.0`: the detail rules take the version number for an address, so "`/` and a
  detail" marked the product word. A detail now counts as an address only behind a word that is
  tagged or has a name in front of it.
- `Kubernetes/Docker/Linux`: a word the list does not hold, in front of any chain with `/`. A
  word with no name in front of it now needs a surer address: the first code in capitals
  (`/NYC/`), or `@` behind the first or second code.
- `Apples, Oranges; Pears, Plums` and, in a contract, `Affiliates, Subsidiaries; Officers,
  Directors`: a given name the list does not hold is now taken only beside an item that is a
  name (the one in front, or the one behind if its given name is a listed name).

Together they cost 3 of the 5,785 names and take 4 wrong marks away. Lists of `City, State;`
for every state and province get the marks they had before the round. Known and left:
`Georgia, Chad; ...` in a list of places whose second word is a first name, and a lone unknown
word in front of a code in capitals (`Halden/TOR/Canada`).

### What was tried and not used

**A fourth step of training on e-mail lines** (`train/emails.py`, `--email-rules`; off by
default, the shipped model does not use it). A third of the mailboxes was kept out of it (1,296
names). F1 there, with the comma change in place:

| | names whole, of 1,296 | F1 | name marks on the 90 contracts that no other detector marked | wrong marks, benchmark development half |
|---|---|---|---|---|
| no learned rule, no header step | 1,041 | 83.27 | 173 | 68 |
| 10 / 60 / 120 learned rules | 1,120 / 1,142 / 1,146 | 86.20 / 86.91 / 87.28 | 195 / 196 / 187 | 73 / 73 / 72 |
| the same with the directory codes swapped in the copies, 10 / 60 rules | 1,096 / 1,098 | 85.41 / 85.41 | 187 / 184 | 73 / 75 |
| the header steps, no learned rule | 1,130 | 86.86 | 173 | 68 |
| header steps (before their last conditions) and 10 / 60 / 120 learned rules | 1,145 / 1,152 / 1,155 | 87.06 / 87.20 / 87.53 | | |

- The learned rules fit one company's directory codes: on made-up lines with other codes a name
  the list does not hold stayed unmarked, also after the codes were swapped in the training
  copies.
- They cost wrong marks on contracts. The rules behind that name no word class (a capitalised
  word in front of `/` and a word in capitals; a word between `;` and `,`).
- On top of the fixed steps they add 0.2 to 0.7 of a point.

Variants of the steps that were measured and left out as too small: a list item whose given
name is an ordinary word, taken when its neighbours are names (3 names); any word at the start
of a line in front of an address (3 names, 2 wrong marks); any first word at the end of a line
(none); a list item cut by the line end (none).

### What is still missed

953 of the 5,785 names are not hidden whole; they hold 1,298 missed words.

| what the model knows of the word | words |
|---|---|
| listed as an ordinary word (`Will`, `Mark`, `May`) | 405 |
| not in the word list | 431 |
| listed as a name, and still unmarked | 243 |
| a single letter | 101 |
| in lower case | 68 |
| hidden as part of an address | 50 |

| where it stands | words |
|---|---|
| inside a sentence or a list | 665 |
| subject line | 156 |
| alone on its line (sign-off, list) | 137 |
| cut by a line end | 126 |
| another header line | 125 |
| directory entry | 51 |
| greeting at the start of a line | 38 |

Of the 1,079 missed words that are capitalised or in capitals, 350 lose their mark to a later
rule and 729 never get one. No rule stands out: the one that costs most (a first name in
front of a capitalised word that is no name, `Marcus Will went through the file`) takes 66
marks off names and 105 off other words on the same e-mails. About 90 lost marks stand beside a
number, most of them the tab that the source files keep as `=09`, which a mail program would
not show. The rest is spread over pairs with `&`, lists with `and`, and names beside a date, a
few each.

### Check lines

`tests/test_names.py` (class `Headers`) holds example lines of every step with their exact marks, and
`tests/test_names_font.py` compares the font with the reference on them with every wrap and on
8,000 random lines for each step, with both shapers. The full suite: 414 tests pass (373 before
the round), with the 12 expected failures of round 9. A fresh run of `python -m train.learn`
with the training script of this round gives the shipped model byte for byte.

### Cost

- WOFF2 181,008 bytes (177,956 at the last commit), limit 199,700. GSUB lookups 1,480 to 1,492.
- Shaping, `hb-shape`, medians of 61 alternating runs against the font of the last commit:
  contract lines +1.2%, form lines +1.4%, lines with several details +1.2%, header lines +1.9%
  (limit 3%). No browser was timed.
- As first built the steps cost +2.5%, +3.4%, +2.9% and +3.6%. The rules of the list step and of
  the line-end step began at a word, so every capitalised word of any text tried 46 subtables
  and failed. They now begin at the comma of the item and at the comma behind a code, and one
  lookup with a single rule flags the surname. The directory step still has 25 subtables that
  begin at a word (the word in front of the address, and the walk over the given names); it
  costs 0.6% to 1.2% by itself.

## Round 9: names written alone

A surname written alone often stayed readable (46 of 107 such mentions hidden on the 90 contracts).
Two changes (`docs/NAMES.md`): a fixed step that takes the surname in front of a comma and a given
name (`Zorbek, Maria`), and a third step of training with contract lines that know their document,
which adds 50 rules (1,074 to 1,124). The word list, classes and endings are those of round 7.
Model sha256 `d9fa808839df32a3dd680e918be92b704e387af94f39c48119912d5d0fa773d0`.

**The aim of the round was mostly not met.** Surnames said again alone did not move on the 90
contracts (46 of 107; target 75). The gains are in `Surname, Given`, in blocks and in made-up forms.

"Today" is the model and code of round 8; "step" is the same model with the fixed step only.

### The 90 contracts (development measure)

| | today | step | round 9 |
|---|---|---|---|
| all names hidden whole, of 792 | 648 | 648 | 652 |
| block names hidden whole, of 517 | 460 | 460 | 466 |
| names in running text hidden whole, of 134 | 116 | 116 | 114 |
| surnames said again alone, of 107 | 46 | 46 | 46 |
| one-word names, of 34 | 26 | 26 | 26 |
| contracts with a name not hidden whole, of 84 | 42 | 42 | 39 |
| persons with a name readable somewhere, of 334 | 69 | | 66 |
| name marks that no other detector marked | 172 | 172 | 173 |
| of those, new | | 0 | 9 |

The 9 new marks: 8 are wrong (`Schedule`, `Major`, `Party` twice, `Exhibit`, `Mobile`, `SEF`, a
vehicle maker) and 1 is a surname in a brand name. These contracts took no part in the contract
lines of the third step, but the word list and the 1,074 rules before it learned from lines of them,
as in every round, so the counts are not clean evidence. The contracts held back were not run for
this section.

### The contracts held back (run once, after the round was chosen)

102 contracts of CUAD's development fifth, counts only (`python -m bench.second_opinion held-out`).
"Round 8" is the model and code of that round.

| | round 8 | round 9 |
|---|---|---|
| all names hidden whole, of 864 | 561 | 564 |
| block names hidden whole, of 451 | 407 | 410 |
| names in running text hidden whole, of 167 | 86 | 86 |
| surnames said again alone, of 168 | 16 | 16 |
| contracts with a name not hidden whole / not at all, of 96 | 48 / 31 | 48 / 30 |
| persons with a name readable somewhere, of 387 | 90 | 87 |
| name marks that no other detector marked | 224 | 241 |

On contracts it has not seen the round is close to neutral: 3 more names hidden whole and 17 more
name marks that the other detector does not share, which were not read. The step and the third
step of training were not run apart here, so this section cannot say which of them the marks come
from. A script beside the font that repeats the surname of a marked full name through the
document was tried and left out of the project (`IDEAS.md`, idea 3): with it the same model
hides 610 names whole and 60 of the surnames said alone, with 291 such marks.

Checked after the round: a fresh run of `python -m train.learn` gives this model byte for byte;
the built font agrees with the reference on 252 lines kept apart from training, with both shapers;
on 400 made-up form pages kept apart the names hidden whole went from 1,471 to 1,490 of 1,600 and
the wrong name marks from 46 to 49.

### The other measures

| | today | step | round 9 |
|---|---|---|---|
| benchmark development half: names hidden / part / missed, of 1,085 | 886 / 41 / 158 | 917 / 18 / 150 | 921 / 15 / 149 |
| `Surname, Given` there, of 95 | 58 | 81 | 81 |
| all details hidden / part / missed | 3,408 / 44 / 673 | 3,439 / 19 / 667 | 3,443 / 18 / 664 |
| wrong marks there | 68 | 68 | 68 |
| TAB development: names found, of 2,364 | 1,757 | 1,757 | 1,779 |
| TAB wrong marks / per 1,000 words | 375 / 1.386 | 377 / 1.393 | 392 / 1.448 |
| form lines: names hidden whole | 90.99% | 92.09% | 92.33% |
| form lines: wrong marks / without a person, per 1,000 | 852 / 3.37 | 852 / 3.37 | 856 / 3.37 |
| blocks: names hidden whole | 92.84% | 92.84% | 93.87% |
| blocks: wrong marks / without a person, per 1,000 | 2,404 / 13.77 | 2,428 / 13.99 | 2,244 / 13.27 |
| CUAD development: name marks (per 1,000 words) | 1,061 (1.34) | | 1,077 (1.36) |
| marks that are a defined term / capitals in a capital line | 162 / 37 | | 163 / 37 |
| names behind `/s/` or `Name:` hidden whole, of 230 | 226 | | 228 |

| development set, F1 | today | step | round 9 |
|---|---|---|---|
| dev / dev_wrapped | 94.76 / 93.44 | 94.73 / 93.43 | 94.70 / 93.42 |
| dev_us / dev_us_wrapped | 94.31 / 92.93 | 94.31 / 92.92 | 94.28 / 92.94 |
| casual_hand / casual_held | 91.72 / 81.72 | 91.72 / 81.69 | 92.99 / 81.98 |
| wnut / gretel / btc | 55.83 / 90.55 / 45.51 | 55.83 / 90.48 / 45.44 | 55.83 / 90.35 / 45.59 |
| canadian_feed / multiconer | 86.55 / 62.83 | 86.55 / 62.83 | 87.75 / 63.31 |
| held-back legal templates / Canadian held | 91.40 / 83.66 | 91.40 / 83.78 | 91.64 / 84.27 |

Losses: 2 names in running text on the 90 contracts, 17 more wrong marks on TAB (+4.5%, limit 5%),
4 more on form lines, and at most 0.20 of a point of F1 on a development set (gretel).

### The fixed step

As first specified (any tagged word behind the comma) the step lost 0.77 of a point on the Canadian
feed set: a sign-off or a place in front of a full name (`Cordially, Maria Lee`), and words of
headings in capitals. The two conditions added (a second name word only behind a surname in
capitals; no word in lower case in front) took that loss away and most of the new wrong marks, at
the cost of 8 names on the form lines.

### What was tried

Names hidden whole of 792 on the 90 contracts, surnames said again alone of 107, and name marks
there that no other detector marked. Seeds 8, 2, 3; each row's "today" is the same seed.

| recipe | whole | surname alone | name marks |
|---|---|---|---|
| today | 648 / 650 / 649 | 46 / 48 / 43 | 172 / 193 / 183 |
| third step, lines with a person 2 as they are and 4 drawn, 52 rules learned (ships, seed 8) | 652 / 659 / 659 | 46 / 48 / 43 | 173 / 220 / 181 |
| third step, 1 and 1, 100 more rules | 661 / 663 / 655 | 46 / 48 / 43 | 179 / 208 / 183 |
| first step learned anew on the contract lines, 1 and 1 | 692 / 681 / 690 | 84 / 79 / 78 | 242 / 290 / 339 |

- **A third step does not move surnames said alone**, at any number of rules up to 100, with any
  number of contract lines tried (15,000 to 40,000).
- **Learning the first step anew** does, by marking far more words: at seed 8
  about 100 new marks, nearly all wrong (`Exhibit`, `Major Markets`, `may`, defined terms), and it
  loses up to 4.5 points on development sets (seed 3). Without the lines with a person it still makes 98.
- **The third step with 100 more rules** finds 9 more names on the 90 contracts than the one that
  ships (661), 6 more in blocks, with 17 new marks (limit 20). With the abbreviation rules left out
  it loses 0.79 of a point on btc (limit 0.3) and nothing else over that limit, and finds 914 names
  of the benchmark development half (921). It was not shipped for the btc limit.
- **The number of rules** (52) was chosen on the development sets: the Canadian feed set lost 0.30
  from the 54th rule learned. So that number is fitted to them.
- **Rules that take up abbreviations.** Every model of the third step learned, within its first 25
  rules, one that marks the word behind two initials at the end of a line, `D.C. Metro` and
  `P.O. Drawer` among them, which a test of the initials step forbids. Lines with such abbreviations added to
  the contract lines did not stop it. `guard_abbreviations` in `train/learn.py` leaves out any rule of
  the third step that tags an unknown word behind such a pair (2 of 52 here). The rules behind them
  were learned with them in place.
- On seeds 2 and 3 the shipped recipe loses 0.75 (btc) and 0.44 (wnut) of a point against the same
  seed, so not every limit holds on every seed.

### Carried surnames that were read

A first version of the rule carried the given name of a restaurant chain through its contract
(about one line in ten held a wrong name). After company words and possessives were handled, a
random sample of the carried surnames held few that are no person, under one in twenty (law firms,
product names). A random sample of 300 lines without a person held no person.

### Check lines

18 lines to mark and 14 to leave unmarked (`tests/test_lone_font.py`). Today 10 and 13 passed; now
12 and 13. Held as expected failures: `ACCOUNT HOLDER BRANTLEY, JOYCE BRANCH` (`BRANCH` is marked),
`("Briscoe")` behind a full name in quotes and brackets, `(hereinafter "Lindholm")`, the three
clause lines with an unknown surname alone (`Lindholm acknowledges ...`), and `Nova Scotia` behind
`Halifax,`. Two of the three expected failures of round 8 now pass (`Facsimile` behind an office,
and `GRANT` in a heading); their marks in `tests/test_blocks_font.py` are taken off. The fixed step for a defining place was not built: among the names still missed on
the 90 contracts, 2 surnames said alone stand in such a place (and 3 short names of organisations,
which such a step would mark wrongly).

### Cost

- WOFF2 175,664 bytes (today 174,984), limit 199,700.
- Shaping, `hb-shape`, medians of 61 alternating runs against the round 8 font: contract lines
  +1.8%, form lines +2.1%, lines with several details +1.6% (limit 3%). Another job was running on
  the machine. No browser was timed.

## Round 8: signature and notice blocks

Names in the signature and notice blocks of contracts were often left readable: on 2026-12-26 the
second opinion on 90 contracts found 418 of 517 names in such blocks hidden whole, and 52 of 84
contracts with a person still showing a name. Two changes (`docs/NAMES.md`): a fixed step that takes
the surname behind a middle initial, and a second step of training with made-up block lines that adds
24 rules (1,050 to 1,074). The word list and endings are those of round 7. Model sha256
`697e0ba2f7128977ffc635ee4d9ea11f352a294fa7eddb20975013e4ed7ba835`.

"Today" is the model and code of round 7; "step" is the same model with the fixed step only.

### The 90 contracts (development measure)

| | today | step | round 8 |
|---|---|---|---|
| block names hidden whole, of 517 | 418 | 443 | 460 |
| block names not hidden at all | 50 | 35 | 31 |
| names in running text hidden whole, of 134 | 115 | 116 | 116 |
| all names hidden whole, of 792 | 603 | 631 | 648 |
| contracts with a name not hidden whole, of 84 | 52 | 47 | 42 |
| name marks that no other detector marked | 204 | 204 | 172 |
| of those, new and wrong | | 0 | 12 |

By label: `/s/` 167 to 180 of 191, `Name:` 121 to 130 of 145, `Attn` 33 to 34 of 38, no label 95 to
114 of 136, `By:` 2 of 7 in both. Before a rule line 25 to 44 of 45.

The 12 new marks are all wrong: `B` and `Page` in `Party B.   Page 2` (4), `THUS DONE` before `AND
SIGNED` (3), a capital letter with the next word in a company's name (2), `BIA` in `BIA GP L.P.` (2)
and `Partners` in a fund's signature line (1).

Targets not met: 470 of 517 block names (460) and at most 40 contracts with a readable name (42).

### The contracts held back (counts only)

The 102 contracts of CUAD's development fifth (`docs/NAMES.md`, "A second opinion on real
contracts"), run once, after the model was chosen. No training line, rule or setting was chosen on
them, and their items were not read.

| | round 7 | round 8 |
|---|---|---|
| block names hidden whole, of 451 | 377 | 407 |
| block names not hidden at all | 36 | 25 |
| names in running text hidden whole, of 167 | 86 | 86 |
| all names hidden whole, of 864 | 529 | 561 |
| contracts with a name not hidden whole, of 96 | 57 | 48 |
| contracts with a name not hidden at all | 38 | 31 |
| persons with a name readable somewhere, of 387 | 108 | 90 |
| name marks that no other detector marked | 233 | 224 |

By label: `/s/` 131 to 138 of 150, `Name:` 73 to 81 of 84, `Attn` 70 to 71 of 77, no label 94 to
107 of 127, `By:` 9 to 10 of 13. Before a rule line 8 to 19 of 20. With a middle initial 50 to 62
of 65.

So the gain holds on contracts that had no part in the choice: 83.6% to 90.2% of block names
hidden whole here, 80.9% to 89.0% on the 90. Half of these contracts still show a person's name
somewhere. Names outside blocks did not change: a surname said again alone is hidden 16 times of
168, and names in running text 86 times of 167.

### The blocks measure

Names not hidden whole, of those in lines of the held-back lists (14,267) and of all (28,580):

| | today | step | round 8 |
|---|---|---|---|
| held-back wording | 1,975 | 1,515 | 1,048 |
| all | 4,108 | 3,140 | 2,046 |
| wrong marks per 1,000 words, lines without a person | 16.62 | 16.62 | 13.77 |

| layout, names hidden whole | today | round 8 |
|---|---|---|
| by_slash | 89.5% | 95.3% |
| slash | 89.9% | 95.0% |
| name | 88.0% | 92.0% |
| print | 87.5% | 92.7% |
| witness | 88.9% | 94.0% |
| flat | 85.7% | 93.2% |
| columns | 89.2% | 93.9% |
| rule | 73.5% | 94.8% |
| reprint | 83.0% | 92.5% |
| capco | 76.7% | 88.3% |
| notice | 86.9% | 91.1% |
| bare | 86.1% | 90.0% |

By form of the name, round 8: initials and surname 82.2% (today 70.5%), two given names 90.0%
(86.7%), middle initial with a dot 98.0% (84.1%). The target of half of today's names not hidden
whole (987 held-back) is missed by 61.

### The other measures

| | today | round 8 |
|---|---|---|
| form lines: names hidden whole, of 18,675 | 16,897 (90.48%) | 16,992 (90.99%) |
| form lines: missed / part / wrong marks | 989 / 789 / 835 | 977 / 706 / 852 |
| form lines without a person: wrong /1000 | 3.37 | 3.37 |
| TAB development: found / missed / wrong | 1,752 / 612 / 387 | 1,757 / 607 / 375 |
| TAB wrong per 1,000 words | 1.430 | 1.386 |
| benchmark development half: names hidden / part / missed, of 1,085 | 885 / 42 / 158 | 886 / 41 / 158 |
| all details hidden / part / missed | 3,407 / 45 / 673 | 3,408 / 44 / 673 |
| wrong marks there | 68 | 68 |
| CUAD development: name marks (per 1,000 words) | 1,073 (1.36) | 1,061 (1.34) |
| marks that are a defined term / capitals in a capital line | 168 / 37 | 162 / 37 |
| names behind `/s/` or `Name:` hidden whole, of 230 | 200 | 226 |

| development set, F1 | today | round 8 |
|---|---|---|
| dev / dev_wrapped | 94.77 / 93.46 | 94.76 / 93.44 |
| dev_us / dev_us_wrapped | 94.35 / 92.97 | 94.31 / 92.93 |
| casual_hand / casual_held | 91.72 / 81.68 | 91.72 / 81.72 |
| wnut / gretel / btc | 55.83 / 90.43 / 45.44 | 55.83 / 90.55 / 45.51 |
| canadian_feed / multiconer | 86.55 / 62.91 | 86.55 / 62.83 |
| held-back legal templates | 89.29 | 91.40 |
| everyday / Canadian test, feed / held | 91.72 / 86.55 / 83.66 | 91.72 / 86.55 / 83.66 |

No set loses more than 0.09.

### Cost

- WOFF2 174,984 bytes (today 174,496), limit 199,700.
- Shaping, `hb-shape`, medians of 61 alternating runs against the round 7 font: contract lines
  +1.4%, form lines +1.1%, lines with several details +1.2% (limit 3%). No browser was timed.
- A second measure of the same kind (41 runs): +1.2%, +1.1%, +1.2% against the round 7 font, and
  +2.3%, +2.1%, +3.2% against the font of commit `a69d61d`, which is this round together with the
  clause-number rules of `docs/DETAILS.md`, Round 7.

### Check lines

18 lines to mark and 18 to leave unmarked (`tests/test_blocks_font.py`). Today 13 and 15 passed; now
17 and 16. Held as expected failures: the surname in `/s/ T. Ashcombe    NORTHERN FREIGHT LIMITED  )`
is not marked, and `Facsimile` in `Attention: Chief Executive Officer Facsimile: ***` and `GRANT` in
`4.0 TERM; GRANT OF LICENSE; USE OF MARKS` are. A model with more of the block rules passes two of
these, with more wrong marks than the limit allows.

### What was tried

Held = names not hidden whole on the blocks measure, held-back wording; new = new name marks in the
90 contracts that no other detector marked (nearly all wrong). Seeds 8, 2, 3.

| recipe (20,000 block lines) | held: mean (range) | 90 contracts, names whole of 792 | new marks |
|---|---|---|---|
| today's, no block lines, fixed step | 1,299 (1,135 to 1,515) | 631 to 643 | 0, 91, 92 |
| one step, block lines in all 1,050 rules | 628 (591 to 701) | 650 to 662 | 123, 149, 161 |
| two steps, 60 more rules | 801 (706 to 911) | 653 to 658 | 17, 141, 95 |
| two steps, 100 more rules | 744 (649 to 824) | 653 to 664 | 28, 141, 105 |

- Seeds 2 and 3 learn other first steps, so over 90 marks of theirs are new against the shipped
  model before any block line: only seed 8 can keep the limit of 15 new wrong marks.
- Seed 8 only: 40 and 150 more rules; 10,000, 30,000 and 40,000 block lines; 200 more rules; 950 or
  1,030 rules of the first step kept; three sets of extra training lines. 30,000 and 40,000 lines
  found more block names and made about 40 new marks. Before the underlined headings and the titled
  initials were added to training, the two-step runs lost about 500 TAB names (one rule took `Mr` in
  `Mr A. Surname`) and marked over 100 new headings.
- **Chosen:** none of the recipes keeps every limit on the mean of three seeds, so the choice was
  made among seed 8 models that keep every limit: the fewest names not hidden whole on the blocks
  measure and the 90 contracts together, with every test of earlier rounds passing. That is 24 more
  rules. The 25th marks `Metro` in `D.C. Metro` and three like it (a test of the initials step), and
  the 26th brings `GRANT OF RIGHTS` and a product name (16 new wrong marks).
- **Two cautions.** The number of rules and the extra training lines were chosen while reading the
  new wrong marks of the 90 contracts, so the count of 12 is fitted to them. On the contracts held
  back, the name marks that no other detector marked fell from 233 to 224; new and lost marks
  cannot be told apart there, as the items are not read. And the chosen number of rules was run
  with one seed only.
- **CUAD's development fifth** was counted by `train.legal_test` on two models: one with 25 more
  rules, which failed the test of the initials step, and the one that ships. Both gave 1,061
  marks, and that test made the choice between them, not these counts.

## Round 7: form pages

Measured on 2026-12-26. The shipped model is now this round's: sha256
`6b379420597fe0b0e5867ec7c226463bef62fac16fbeb0fb238f5694362db9c7`. 21,850 words, 1,050 rules, 58
classes, 300 endings. WOFF2: 197,296 bytes (197,744 before; limit 199,700). The sections below this
one are about earlier models.

What is new in training: 20,000 made-up form lines (`train/forms.py`; `docs/NAMES.md`, Form pages),
30,000 contract lines without a person instead of 25,000, and seed 8 instead of 2. Nothing was
changed in what the model sees or in the hand-written word classes.

**Two limits are not met:** some development sets of names lose more than 0.3 points of F1, and
shaping lines with several details is more than 5% slower than with the round 3 font (both below).
Three form check lines and one legal check line are missed.

### Form pages

`train/forms_test.py`: 36,000 made lines, 18,675 names. Half of the lines use labels, values and
frames that no training line has, but the layouts' code and the writer are the same, so this is a
development measure and not independent evidence. No set of real form pages was scored.

| layout | names | hidden whole, before | **now** | missed, before | **now** | wrong marks /1000, lines without a person, before | **now** |
|---|---|---|---|---|---|---|---|
| all | 18,675 | 80.8% | **90.5%** | 12.6% | **5.3%** | 3.98 | **3.37** |
| one field per line | 1,500 | 95.0% | **96.1%** | 4.5% | **3.4%** | 3.36 | **1.78** |
| two to four fields | 1,827 | 70.9% | **90.4%** | 25.1% | **8.0%** | 3.66 | **3.10** |
| a value alone on its line | 1,500 | 89.3% | **91.8%** | 4.1% | **3.3%** | 13.05 | **8.70** |
| table row with `|` | 1,500 | 89.9% | **91.1%** | 5.4% | **3.9%** | 5.16 | **4.59** |
| table row without `|` | 1,500 | 52.5% | **75.3%** | 32.5% | **12.5%** | 7.68 | **8.80** |
| capitals | 1,609 | 88.2% | **89.4%** | 8.5% | **6.0%** | 4.02 | **3.05** |
| `Last, First` | 1,588 | 71.0% | **85.1%** | 11.0% | **6.4%** | 2.53 | **2.29** |
| middle initial | 1,574 | 82.7% | **92.2%** | 5.0% | **3.4%** | 2.06 | **1.70** |
| honorific | 1,577 | 87.1% | **96.8%** | 11.2% | **2.7%** | 3.13 | **2.05** |
| dot leaders, underscores | 1,500 | 83.4% | **92.6%** | 13.5% | **5.5%** | 2.82 | **2.44** |
| label without a colon | 1,500 | 82.4% | **93.6%** | 13.7% | **4.5%** | 2.17 | **2.67** |
| signature, cheque | 1,500 | 78.9% | **91.5%** | 14.3% | **3.7%** | 2.47 | **0.86** |
| **2 or more fields on a line** | 4,528 | 70.8% | **89.1%** | 20.5% | **7.4%** | 3.16 | **2.45** |
| held-back wording | 9,333 | 83.4% | **91.1%** | 11.0% | **4.9%** | 4.64 | **4.62** |
| trained wording | 9,342 | 78.2% | **89.9%** | 14.1% | **5.7%** | 3.27 | **2.02** |
| a name word not in the word list | 5,863 | 76.3% | **86.8%** | 15.1% | **7.1%** | - | **-** |

By kind of page the missed share fell from 11.6-14.6% to 4.1-5.9%. Wrong marks per 1,000 words on all
lines went from 6.40 to 3.81, and on the lines without a person from 3.98 to 3.37.

**Worse:** on lines without a person, wrong marks rose in table rows without `|` (7.68 to 8.80), with
a label without a colon (2.17 to 2.67) and on loan pages (2.58 to 2.84). More names are hidden only in
part in capitals (54 to 75), table rows with `|` (70 to 76) and single-field lines (7 to 8). Table
rows without `|` are still the weakest layout (12.5% of names missed).

### Check lines

16 of the 19 form lines to mark (12 before) and all 14 lines without a name pass, in the reference
and in the drawn font (`tests/test_forms_font.py`). **Missed**, each held as an expected failure:

- `CLAIMANT NAME: ROBERT HARRINGTON` (only `HARRINGTON` is marked);
- `CLAIMANT NAME: ROBERT HARRINGTON   CLAIM NO: 20-88412` (neither word);
- `0048812   Natalie Brooks   Chequing   2,410.00` (neither word).

Of the legal check lines, **`Justice Abella wrote` is lost**: earlier models marked `Abella`, this one
marks nothing on that short line. The other 22 pass, and `Justice Abella wrote for the majority.` and
`Mr. Justice Binnie agreed.`, now in the test, are marked. One earlier case changed:
`tests/test_round5_font.py` expected `pdf` in `invoice_mary_jones.pdf` to be marked as a name, as
models up to round 6 did. The new model marks `mary` and `jones` only, and the case now says so.

### Legal text and the benchmark

| measure | before | **now** |
|---|---|---|
| TAB: names found of 2,364 (limit: 1,505) | 1,520 | **1,752** |
| TAB: precision / recall / F1 | 81.2 / 64.3 / 71.8% | **81.9 / 74.1 / 77.8%** |
| TAB: name characters hidden | 67.5% | **77.0%** |
| TAB: wrong marks per 1,000 words | 1.30 | **1.43, worse** |
| TAB: direct identifiers hidden whole, of 377 | 353 | **347, worse** |
| TAB: other names hidden whole, of 1,987 | 1,223 | **1,460** |
| CUAD: marks per 1,000 words | 1.65 (1,300) | **1.36 (1,073)** |
| CUAD: marks that are a defined term | 413 | **168** |
| CUAD: capitals in capital lines marked | 36 | **37, worse** |
| CUAD: names behind `/s/` or `Name:` hidden, of 230 | 188 | **200** |
| held-back legal templates, F1 (wrong /1000) | 89.9% (8.41) | **89.3% (9.52), worse** |
| benchmark dev half, names of 1,085: hidden / part / missed | 882 / 36 / 167 | **885 / 42 / 158** |
| all details of 4,125: hidden / part / missed | 3,403 / 39 / 683 | **3,407 / 45 / 673** |
| wrong marks | 72 | **68** |

Benchmark names by the way they are written (hidden / part / missed):

| way | before | **now** |
|---|---|---|
| label before (695) | 688 / 0 / 7 | **689 / 0 / 6** |
| sentence (350) | 239 / 0 / 111 | 239 / 0 / 111 |
| form row (370) | 272 / 1 / 97 | **273 / 1 / 96** |
| key and value (365) | 301 / 1 / 63 | **312 / 1 / 52** |
| label after (175) | 100 / 1 / 74 | 100 / 1 / 74 |
| no label (185) | 116 / 1 / 68 | **116 / 0 / 69** |

More names are hidden only in part (36 to 42). By kind of name, the common Canadian ones are hidden
whole less often (291 to 287 of 328, with the same 31 missed); one more name without a label is
missed. The test half of the benchmark and its other test sets were not scored while the
model was being chosen (they were scored afterwards, see below).

### The earlier development sets

"Before" is the shipped model of round 6. The last two columns compare the two recipes on the same
five seeds (1, 2, 3, 4, 12), mean, which separates the recipe from the luck of a seed.

| set | before F1 | **now F1** (seed 8) | change | today's recipe, 5 seeds | new recipe, 5 seeds |
|---|---|---|---|---|---|
| dev | 95.17 | **94.77** | -0.40 | 94.9 | 94.5 |
| dev wrapped | 93.79 | **93.46** | -0.33 | 93.6 | 93.2 |
| dev_us | 94.23 | 94.35 | +0.12 | 94.1 | 94.0 |
| dev_us wrapped | 93.01 | 92.97 | -0.04 | 92.7 | 92.6 |
| casual, hand-written | 91.61 | 91.72 | +0.11 | 91.4 | 91.9 |
| casual, held templates | 80.88 | 81.68 | +0.80 | 80.1 | 80.2 |
| Canadian feed | 85.08 | 86.55 | +1.47 | 84.7 | 85.8 |
| WNUT17 dev | 56.92 | **55.83** | -1.09 | 57.0 | 56.9 |
| Gretel validation | 90.95 | **90.43** | -0.52 | 90.7 | 90.6 |
| btc_dev | 46.47 | **45.44** | -1.03 | 46.4 | 46.2 |
| multiconer_dev | 63.94 | **62.91** | -1.03 | 62.9 | 63.0 |
| lower_neg, false alarms /1000 | 4.45 | 3.09 | -1.36 | | |

In bold: a loss over the limit of 0.3. False alarms per 1,000 words rose on `dev` (0.32 to 0.36), dev
wrapped (0.41 to 0.45), `dev_us` (0.22 to 0.25), dev_us wrapped (0.29 to 0.33), casual hand-written
(3.40 to 4.53), WNUT17 (6.69 to 7.06), Gretel (2.19 to 2.25) and multiconer (10.50 to 10.91); they
fell on the held casual templates (16.10 to 15.37), btc_dev (5.35 to 5.19) and the Canadian feed
(21.68 to 17.67).

Over five seeds the recipe costs about 0.4 points on `dev` and dev wrapped and next to nothing on the
other sets.

### Size, speed, word list, tests

Shaping with `hb-shape`, medians of 61 alternating runs, two times, on texts made like the ones round
6 timed (not the same files):

| text | against the round 3 font (limit +5%) | against the round 6 font |
|---|---|---|
| 3,000 contract lines | +3.1% and +2.9% | +0.8% and +0.7% |
| 1,000 lines with several details | **+6.5% and +6.7% (over)** | -0.1% and -0.2% |
| 1,000 bare numbers | -12.6% and -12.5% | -0.2% and -0.1% |

On the lines with several details the font is over the limit against the round 3 font. The round 6
font is as far over it on these texts (613 ms against 575), so this round adds nothing to it; round
6's own texts were not timed again.

152 words left the list and 152 came in (107 and 91 of them on a name list). All 5,000 most used
listed names are still in; of the next 15,000, 11 fewer.

The whole suite passes: 281 tests, four expected failures (the check lines above). The font and the
reference agree on every line it checks.

### The benchmark's test sets, scored after the round

Scored once, after the model was chosen; only scores and counts were read (`docs/BENCHMARK.md`).
The font as drawn, F1 before and now. The drawn font and the reference agree on all 27,549
documents.

| set | before | **now** |
|---|---|---|
| posts-wnut17 | 44.1 | **43.4, worse** |
| posts-btc | 70.3 | **68.3, worse** |
| wiki-fewnerd | 73.4 | **72.6, worse** |
| support-presidio | 64.3 | **63.8, worse** |
| docs-nemotron-us | 93.0 | **92.9, worse** |
| docs-gretel | 71.7 | **71.6, worse** |
| formats-us-ca | 87.3 | **87.7** |
| docs-redactionbench-business | 70.0 | **69.6, worse** |
| headline: mean F1 / recall / precision | 71.7 / 60.2 / 90.9 | **71.3 / 59.8 / 90.3, worse** |
| forms-hyperbots | 57.5 | **60.0** |
| mixed-openpii-en | 62.3 | **61.2, worse** |
| mixed-pretendata | 83.7 | **83.3, worse** |
| formats-canpii | 70.0 | 70.0 |
| lookalikes-pretendata | 68.0 | 68.0 |
| tech-redactionbench (outside the scope) | 63.9 | **63.8, worse** |

- **Form pages are back.** `forms-hyperbots`: names hidden / part / missed of 231 went from
  185 / 16 / 30 to 210 / 17 / 4 (211 / 15 / 5 before round 6). `formats-us-ca`: 879 / 42 / 149 of
  1,070 to 912 / 43 / 115.
- **Everything else is a little worse**, as the development sets said it would be. The headline
  loses half a point of F1, most of it on the two sets of social posts and on Wikipedia. Wrong
  marks per 1,000 words over the headline went from 1.7 to 1.9 (`posts-btc` 50 to 68 wrong marks,
  `support-presidio` 11 to 20, `formats-us-ca` 86 to 98).
- **More names hidden only in part** on `mixed-openpii-en`: hidden / part / missed of 1,445 went
  from 766 / 166 / 513 to 696 / 259 / 490. Its items were not read, so the cause is not known.
- **Bare names in tables are not repaired.** `lookalikes-pretendata`: 1,618 to 1,613 of 2,600;
  `mixed-pretendata`: 966 to 942 of 1,085.
- **Outside benchmarks.** RedactionBench's R-Score went from 0.470 to 0.472 (business documents
  0.542 to 0.540). In privaite-bench direct identifiers fully masked went from 52.0% to 51.4% over
  its seven corpora and from 61.1% to 60.3% on TAB's test part, where the other (quasi)
  identifiers went from 9.5% to 11.6%: the names this round adds in judgments are mostly not the
  directly identifying ones.

A separate set of 400 form pages and 2,800 form lines, written for the review and held back from
whoever trained the model (not in this repository), gave: names hidden whole on pages 76.4% before
and 91.2% now, with two or three fields on a line about 50% before and 81 to 86% now; wrong name
marks per 1,000 words 2.12 before and 2.03 now.

### How the mix was chosen

46 training runs, at most 3 at a time, about 8 minutes each. Today's recipe with seed 2 gave the
shipped model of round 6 byte for byte, and the shipping run of the new defaults gave the trial
`h30_s8` byte for byte.

| measure, seeds 1, 2, 3, 4, 12 | today's recipe | new recipe |
|---|---|---|
| forms missed | 2158 (1930-2344) | 891 (821-1004) |
| 2+ fields missed % | 17.4 (15.0-20.5) | 7.0 (5.3-8.7) |
| clean wrong /1000 | 4.33 (3.71-4.87) | 3.91 (3.77-4.33) |
| TAB found | 1518 (1477-1545) | 1673 (1506-1783) |
| CUAD /1000 | 1.56 (1.34-1.74) | 1.69 (1.36-1.93) |
| benchmark names hidden | 878 (867-886) | 899 (882-917) |
| benchmark hidden | 3399 (3388-3408) | 3420 (3404-3438) |
| benchmark wrong | 71 (60-76) | 63 (54-81) |
| dev F1 | 94.9 (94.8-95.2) | 94.5 (94.4-94.8) |
| dev_wrapped F1 | 93.6 (93.3-93.8) | 93.2 (92.9-93.4) |
| dev_us F1 | 94.1 (93.8-94.2) | 94.0 (93.6-94.3) |
| dev_us_wrapped F1 | 92.7 (92.3-93.0) | 92.6 (92.2-93.0) |
| casual_hand F1 | 91.4 (90.6-91.8) | 91.9 (91.6-92.4) |
| casual_held F1 | 80.1 (78.8-81.6) | 80.2 (77.9-82.6) |
| wnut_dev F1 | 57.0 (56.3-57.3) | 56.9 (56.6-57.2) |
| gretel_val F1 | 90.7 (90.3-90.9) | 90.6 (89.9-91.3) |
| btc_dev F1 | 46.4 (44.1-47.9) | 46.2 (44.6-47.2) |
| canadian_feed F1 | 84.7 (83.1-86.7) | 85.8 (84.2-87.9) |
| multiconer_dev F1 | 62.9 (61.8-63.9) | 63.0 (59.8-64.1) |

(mean and range over the seeds 1, 2, 3, 4 and 12)

Settings: `base` today's recipe; `f10`, `f20`, `f40` that many thousand form lines; `c` with a new
hand-written class for the words of field labels (`g20c` with 59 classes); `r` 1,150 rules and 21,450
words; `u` 40,000 contract lines; `k` form and contract lines counted for the word list and classes
(35,000 contract lines in `g20k`); `g` as `f` with training lines that hold other "... Name:" fields
(`Campaign Name:`); `h30`, `h35` as `g20` with 30,000 or 35,000 contract lines. `s` is the seed. The
`f` runs used the form lines from before the other "Name:" fields were added.

What the runs showed:

- Form lines do the work: 10,000 already halve the missed names.
- The word class for field labels did not help (fewer names found on the measure in both runs), so it
  was taken out again.
- 1,150 rules in place of words did not repair the losses.
- Counting the form and contract lines helped several casual sets and raised the marks on contracts
  well over their limit.
- More contract lines do not reliably lower the marks on contracts; a seed moves them more.
- No model met every limit. **`h30_s8` ships.** It breaks the limit on the earlier development sets
  (at worst 1.09) and the shaping limit, and misses the check lines above; it meets the size,
  benchmark, TAB, CUAD and form limits. Because the model was picked from many runs, its numbers are likely a little better than
  another seed would give.
- **Not taken: `h30_s1`**, the first choice, with more check lines met and fewer names missed on the
  form measure (821 against 989). On a separate set of form pages and lines held back for the review
  (not in this repository) the two were equal (91.3% and 91.2% of names on pages hidden whole, 2.25 and 2.03 wrong marks per 1,000 words), while
  seed 8 finds 246 more names on TAB at the same figure on CUAD and loses much less on the older sets
  (seed 1: 3.0 points on the held casual templates, 4.1 on multiconer).

Every run (F1 in percent for the last eight columns; `check` is the check lines passed of 19):

| run | missed of 18,675 | 2+ fields missed % | clean wrong /1000 | TAB found | CUAD /1000 | name hidden / part / missed | hidden | wrong | check | WOFF2 | dev | dev wrapped | dev_us | us wrapped | hand | held | Canadian | multiconer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base_s1 | 2,131 | 16.2 | 4.74 | 1,477 | 1.64 | 878 / 36 / 171 | 3,400 | 76 | 14 | 197,296 | 94.8 | 93.5 | 94.2 | 92.9 | 91.7 | 81.6 | 83.5 | 61.8 |
| base_s2 | 2,344 | 20.5 | 3.98 | 1,520 | 1.65 | 882 / 36 / 167 | 3,403 | 72 | 12 | 197,744 | 95.2 | 93.8 | 94.2 | 93.0 | 91.6 | 80.9 | 85.1 | 63.9 |
| base_s3 | 2,225 | 18.6 | 4.87 | 1,505 | 1.74 | 876 / 38 / 171 | 3,397 | 60 | 13 | 197,032 | 94.9 | 93.5 | 94.1 | 92.8 | 91.5 | 78.8 | 86.7 | 63.1 |
| base_s4 | 2,159 | 16.9 | 3.71 | 1,543 | 1.45 | 867 / 44 / 174 | 3,388 | 75 | 11 | 197,164 | 94.8 | 93.3 | 93.8 | 92.3 | 91.8 | 79.4 | 85.2 | 63.5 |
| base_s12 | 1,930 | 15.0 | 4.35 | 1,545 | 1.34 | 886 / 34 / 165 | 3,408 | 74 | 13 | 197,780 | 95.0 | 93.8 | 94.0 | 92.6 | 90.6 | 80.0 | 83.1 | 62.4 |
| f20_s2 | 861 | 6.4 | 4.02 | 1,793 | 1.83 | 892 / 38 / 155 | 3,414 | 64 | 17 | 198,036 | 94.4 | 93.1 | 93.9 | 92.8 | 90.4 | 80.1 | 84.1 | 62.5 |
| f20_s3 | 798 | 5.5 | 4.42 | 1,811 | 1.84 | 890 / 36 / 159 | 3,412 | 67 | 18 | 197,828 | 94.4 | 92.9 | 94.2 | 92.5 | 92.3 | 77.3 | 85.2 | 63.9 |
| f20_s4 | 990 | 6.6 | 2.97 | 1,547 | 1.50 | 873 / 48 / 164 | 3,393 | 65 | 18 | 197,620 | 94.4 | 93.0 | 93.6 | 92.2 | 91.7 | 80.7 | 81.4 | 60.2 |
| f20c_s2 | 1,154 | 7.0 | 3.23 | 1,764 | 1.81 | 859 / 42 / 184 | 3,380 | 64 | 15 | 197,292 | 94.6 | 93.1 | 94.2 | 92.8 | 91.5 | 79.0 | 85.7 | 61.9 |
| f10_s2 | 1,106 | 7.0 | 4.36 | 1,781 | 1.91 | 884 / 42 / 159 | 3,405 | 76 | 16 | 198,436 | 94.6 | 93.3 | 94.0 | 92.9 | 89.9 | 80.8 | 83.4 | 61.5 |
| f40_s2 | 732 | 4.6 | 3.83 | 1,777 | 1.85 | 916 / 21 / 148 | 3,437 | 75 | 17 | 198,156 | 94.3 | 93.0 | 93.5 | 92.3 | 87.9 | 80.2 | 82.0 | 61.0 |
| f20r_s2 | 1,010 | 6.7 | 3.00 | 1,762 | 1.85 | 895 / 37 / 153 | 3,416 | 69 | 15 | 197,344 | 94.5 | 93.0 | 93.8 | 92.5 | 88.6 | 81.8 | 86.5 | 61.3 |
| f20u_s2 | 1,029 | 7.0 | 3.93 | 1,482 | 1.32 | 879 / 38 / 168 | 3,401 | 77 | 16 | 197,268 | 94.3 | 92.8 | 94.1 | 92.9 | 92.4 | 81.3 | 83.7 | 61.7 |
| f20k_s2 | 859 | 5.7 | 3.67 | 1,816 | 2.15 | 891 / 40 / 154 | 3,413 | 69 | 16 | 199,060 | 94.7 | 93.6 | 94.2 | 92.8 | 88.1 | 82.6 | 84.3 | 62.0 |
| g20_s2 | 894 | 6.3 | 3.85 | 1,772 | 1.94 | 918 / 17 / 150 | 3,438 | 67 | 18 | 198,096 | 94.5 | 93.3 | 94.2 | 93.0 | 90.4 | 79.4 | 84.5 | 61.9 |
| g20r_s2 | 854 | 6.1 | 3.72 | 1,773 | 1.91 | 908 / 27 / 150 | 3,430 | 76 | 17 | 197,436 | 94.5 | 93.2 | 93.6 | 92.2 | 91.8 | 81.0 | 86.3 | 62.6 |
| g20k_s2 | 759 | 4.8 | 3.37 | 1,664 | 2.24 | 905 / 31 / 149 | 3,427 | 78 | 17 | 198,564 | 94.5 | 93.3 | 93.8 | 92.2 | 93.8 | 83.3 | 88.2 | 63.3 |
| g20kr_s2 | 935 | 7.6 | 2.69 | 1,475 | 2.10 | 907 / 27 / 151 | 3,428 | 71 | 15 | 198,024 | 94.6 | 93.2 | 93.8 | 92.2 | 90.0 | 83.1 | 89.4 | 63.4 |
| g30r_s2 | 819 | 6.1 | 3.53 | 1,783 | 1.88 | 920 / 16 / 149 | 3,442 | 77 | 15 | 197,584 | 94.5 | 93.1 | 93.8 | 92.5 | 90.6 | 80.3 | 86.5 | 61.4 |
| g20c_s2 | 1,239 | 9.8 | 3.30 | 1,519 | 1.90 | 886 / 34 / 165 | 3,408 | 58 | 18 | 196,844 | 94.8 | 93.2 | 94.5 | 93.1 | 90.4 | 78.9 | 87.5 | 60.7 |
| h30_s1 | 821 | 5.3 | 3.77 | 1,506 | 1.36 | 896 / 32 / 157 | 3,418 | 54 | 18 | 197,628 | 94.4 | 93.1 | 93.6 | 92.2 | 91.7 | 77.9 | 86.2 | 59.8 |
| h30_s2 | 846 | 6.9 | 4.33 | 1,762 | 1.93 | 917 / 18 / 150 | 3,438 | 56 | 17 | 198,096 | 94.8 | 93.4 | 94.3 | 93.0 | 91.6 | 79.1 | 86.0 | 63.7 |
| h30_s3 | 1,004 | 8.7 | 3.85 | 1,783 | 1.85 | 901 / 33 / 151 | 3,423 | 60 | 18 | 197,732 | 94.4 | 92.9 | 94.0 | 92.5 | 92.4 | 82.6 | 84.2 | 64.0 |
| h30_s4 | 938 | 7.4 | 3.77 | 1,534 | 1.45 | 898 / 37 / 150 | 3,418 | 81 | 16 | 197,792 | 94.6 | 93.4 | 94.3 | 92.8 | 91.7 | 80.5 | 87.9 | 63.3 |
| h30_s5 | 919 | 6.4 | 3.72 | 1,482 | 1.52 | 906 / 30 / 149 | 3,427 | 67 | 18 | 197,820 | 94.7 | 93.2 | 94.3 | 93.0 | 91.1 | 81.3 | 86.6 | 64.5 |
| h30_s6 | 1,068 | 10.3 | 3.66 | 1,455 | 1.91 | 893 / 49 / 143 | 3,414 | 63 | 15 | 198,116 | 94.4 | 93.1 | 93.6 | 92.3 | 91.2 | 79.1 | 83.9 | 64.8 |
| h30_s7 | 840 | 6.3 | 3.73 | 1,494 | 1.91 | 899 / 34 / 152 | 3,421 | 67 | 17 | 197,608 | 94.3 | 92.9 | 93.7 | 92.2 | 90.4 | 80.6 | 82.9 | 65.8 |
| h30_s8 | 989 | 7.4 | 3.37 | 1,752 | 1.36 | 885 / 42 / 158 | 3,407 | 68 | 16 | 197,296 | 94.8 | 93.5 | 94.3 | 93.0 | 91.7 | 81.7 | 86.6 | 62.9 |
| h30_s9 | 866 | 7.2 | 4.28 | 1,731 | 1.80 | 897 / 37 / 151 | 3,418 | 76 | 17 | 197,796 | 94.7 | 93.3 | 94.2 | 93.0 | 91.7 | 79.3 | 82.6 | 64.2 |
| h30_s10 | 928 | 6.3 | 3.81 | 1,514 | 1.37 | 887 / 39 / 159 | 3,407 | 62 | 15 | 198,044 | 94.6 | 93.1 | 93.8 | 92.4 | 92.3 | 80.9 | 84.2 | 61.1 |
| h30_s11 | 994 | 8.3 | 4.04 | 1,466 | 1.87 | 879 / 50 / 156 | 3,401 | 75 | 15 | 198,004 | 94.8 | 93.4 | 93.9 | 92.6 | 93.7 | 78.9 | 83.3 | 63.2 |
| h30_s12 | 845 | 6.7 | 3.80 | 1,779 | 1.87 | 882 / 34 / 169 | 3,404 | 62 | 17 | 197,976 | 94.5 | 93.2 | 93.9 | 92.5 | 92.3 | 80.7 | 84.5 | 64.1 |
| h30_s13 | 767 | 5.8 | 3.77 | 1,746 | 1.90 | 885 / 40 / 160 | 3,406 | 65 | 17 | 197,492 | 94.9 | 93.2 | 93.9 | 92.2 | 93.0 | 78.8 | 85.8 | 64.3 |
| h30_s14 | 975 | 7.7 | 3.68 | 1,421 | 1.85 | 887 / 40 / 158 | 3,408 | 83 | 17 | 197,536 | 94.6 | 93.2 | 94.2 | 92.7 | 91.0 | 80.3 | 84.2 | 62.8 |
| h30_s15 | 1,006 | 6.2 | 2.86 | 1,493 | 1.57 | 903 / 35 / 147 | 3,423 | 83 | 17 | 197,548 | 94.7 | 93.1 | 93.8 | 92.2 | 90.0 | 79.6 | 84.7 | 63.9 |
| h30_s16 | 1,061 | 7.8 | 3.66 | 1,478 | 1.44 | 908 / 23 / 154 | 3,430 | 76 | 16 | 196,568 | 94.5 | 93.0 | 94.0 | 92.7 | 91.7 | 81.3 | 87.3 | 61.8 |
| h30_s17 | 882 | 6.7 | 4.15 | 1,789 | 1.94 | 898 / 30 / 157 | 3,420 | 73 | 18 | 197,424 | 94.7 | 93.3 | 94.4 | 93.0 | 91.1 | 80.1 | 84.3 | 64.0 |
| h30r_s2 | 862 | 5.7 | 3.58 | 1,512 | 1.92 | 910 / 25 / 150 | 3,432 | 72 | 16 | 196,656 | 94.5 | 93.2 | 94.0 | 92.8 | 88.8 | 80.9 | 86.4 | 62.6 |
| h30r_s3 | 766 | 5.4 | 3.75 | 1,774 | 1.89 | 893 / 36 / 156 | 3,413 | 79 | 17 | 196,988 | 94.8 | 93.5 | 93.8 | 92.4 | 92.4 | 80.0 | 86.7 | 62.2 |
| h30r_s4 | 907 | 6.2 | 4.03 | 1,449 | 1.96 | 876 / 37 / 172 | 3,398 | 71 | 17 | 197,148 | 94.8 | 93.4 | 94.3 | 93.0 | 91.1 | 80.9 | 86.9 | 62.1 |
| h35_s2 | 1,014 | 8.3 | 3.72 | 1,725 | 1.87 | 897 / 30 / 158 | 3,418 | 75 | 17 | 198,040 | 94.6 | 93.0 | 93.6 | 92.3 | 90.6 | 80.7 | 87.7 | 63.4 |
| h35_s3 | 1,014 | 8.7 | 4.19 | 1,744 | 1.81 | 880 / 43 / 162 | 3,400 | 80 | 16 | 197,928 | 94.2 | 92.8 | 94.0 | 92.6 | 90.4 | 82.1 | 86.5 | 62.2 |
| h35_s4 | 909 | 6.6 | 4.00 | 1,468 | 1.94 | 897 / 37 / 151 | 3,419 | 68 | 18 | 197,416 | 94.9 | 93.6 | 93.9 | 92.7 | 90.0 | 80.9 | 86.2 | 61.6 |

## Round 6: legal and business documents

Measured on 2026-12-26. The model of this round is sha256
`2815213649c8c92efe8c5ad22a0839e17f1107dfa8e78ce4d0c54cf4287fe561`, trained against
`src/pii_font/oracle.py` sha256 `32f9377b...`. 21,850 words, 1,050 rules, 58 classes, 300 endings.
WOFF2: 197,744 bytes (197,956 before; limit 199,700). The sections below this one are about earlier
models.

What is new in training: our legal and business templates (20,000 lines), the TAB training judgments
and a copy of them with US and Canadian names, 25,000 contract lines of CUAD that hold no person
(`docs/NAMES.md`, Legal and business text), Broad Twitter Corpus twice, and a few more hand-written
words in the existing word classes (`LEGAL` in `train/cues.py`: honorifics such as `Justice`,
signature labels such as `Title` and `Attention`, `shall`, company words such as `LLP`).

### Legal and business development sets

One fifth of TAB (195 judgments, Europeans) and of CUAD (102 US contracts, 789,610 words), never
trained on; `train/legal_test.py`. The legal templates held back share their wording with the ones
trained on, so their score is not independent.

| measure | before | **now** |
|---|---|---|
| TAB: names found of 2,364 (exact ends) | 1,103 | **1,520** |
| TAB: precision / recall / F1 | 65.9 / 46.7 / 54.6% | **81.2 / 64.3 / 71.8%** |
| TAB: name characters hidden | 53.8% | **67.5%** |
| TAB: wrong marks per 1,000 words | 2.11 | **1.30** |
| TAB: direct identifiers hidden whole, of 377 | 217 | **353** |
| CUAD: marks per 1,000 words (nearly no true names are labelled) | 2.33 (1,836) | **1.65 (1,300)** |
| CUAD: marks that are a defined term of the contract | 827 | **413** |
| CUAD: marks that are a label or role word alone (`Title`, `Reseller`, `By`, ...) | 216 | **0** |
| CUAD: marks that are a capitalised word in a capitals line | 14 | **36 (worse)** |
| CUAD: names behind `/s/` or `Name:` hidden, of 230 | 156 | **188** |
| CUAD: 100 marks drawn at random, judged wrong by eye (one reader) | 76 | **61** |
| held-back legal templates, F1 | 75.7% | **89.9%** |

By the two samples, wrong marks on the contracts fell from about 1,400 to about 800, roughly 40%.
The aim of this round was half, and it was not reached. What is left is mostly companies and
institutions with person-like names; one contract about `MD Anderson` alone gives about 280 marks
(313 before).

The 23 check lines of `tests/test_legal_font.py` (12 to mark, 11 not to) all come out right, in the
reference and in the drawn font. They are not an independent test: the templates were written with
them in view.

### The earlier development sets and the benchmark

| set | before F1 | **now F1** | change |
|---|---|---|---|
| dev | 94.9 | **95.2** | +0.3 |
| dev wrapped | 93.5 | **93.8** | +0.3 |
| dev_us | 94.5 | **94.2** | -0.29 |
| dev_us wrapped | 93.3 | **93.0** | -0.24 |
| casual, hand-written | 88.2 | **91.6** | +3.4 |
| casual, held templates | 81.4 | **80.9** | **-0.52** |
| Canadian feed | 85.5 | **85.1** | **-0.46** |
| WNUT17 dev | 54.7 | **56.9** | +2.2 |
| Gretel validation | 90.8 | **91.0** | +0.1 |
| btc_dev | 45.1 | **46.5** | +1.3 |
| multiconer_dev | 62.5 | **63.9** | +1.4 |
| lower_neg, false alarms /1000 | 3.94 | **4.45** | **worse** |

The limit for this round was a loss of at most 0.3 points. The held casual templates and the
Canadian feed are over it, by 0.22 and 0.16. False alarms per 1,000 words also rose on the held
casual templates (13.8 to 16.1), the Canadian feed (19.6 to 21.7) and `dev_us` (0.21 to 0.22).

Benchmark, development half of `formats-us-ca` (`pii-font-reference`):

| | before | **now** |
|---|---|---|
| names of 1,085: hidden / part / missed | 861 / 45 / 179 | **882 / 36 / 167** |
| all details of 4,125: hidden / part / missed | 3,383 / 47 / 695 | **3,403 / 39 / 683** |
| wrong marks | 72 | **72** |
| usernames of 95: hidden / part / missed | 71 / 0 / 24 | **70 / 2 / 23** |
| health ids of 430: hidden / part / missed | 365 / 2 / 63 | **365 / 1 / 64** |

The held-out test rows and the Canadian held-out half were not scored in this round, and the
test half of the benchmark not while the model was being chosen (it was scored afterwards, see
below).

Shaping with `hb-shape`, against the font of the round before, medians of 61 alternating runs, two
times: 3,000 contract lines +3.9% and +2.8%; 1,000 lines with several details +3.2% and +2.9%;
1,000 bare numbers -5.8% and -5.6% (limit +5%).

### The benchmark's test sets, scored after the round

Scored once, after the model was chosen; only scores and counts were read (`docs/BENCHMARK.md`).
The font as drawn, F1 before and now. The drawn font and the reference agree on all 27,549
documents.

| set | before | **now** |
|---|---|---|
| posts-wnut17 | 40.8 | **44.1** |
| posts-btc | 64.1 | **70.3** |
| wiki-fewnerd | 71.6 | **73.4** |
| support-presidio | 63.4 | **64.3** |
| docs-nemotron-us | 93.0 | **93.0** |
| docs-gretel | 71.6 | **71.7** |
| formats-us-ca | 87.0 | **87.3** |
| docs-redactionbench-business | 68.5 | **70.0** |
| headline: mean F1 / recall / precision | 70.0 / 58.6 / 89.4 | **71.7 / 60.2 / 90.9** |
| mixed-openpii-en | 59.5 | **62.3** |
| mixed-pretendata | 83.1 | **83.7** |
| formats-canpii | 69.9 | **70.0** |
| forms-hyperbots | 60.3 | **57.5, worse** |
| lookalikes-pretendata | 68.4 | **68.0, worse** |
| tech-redactionbench (outside the scope) | 64.3 | **63.9, worse** |

- **Worse on form pages.** `forms-hyperbots`: names hidden / part / missed of 231 went from
  211 / 15 / 5 to 185 / 16 / 30, five or six names lost in each of five kinds of form. Its items
  were not read, so the cause is not known; about 250 listed names left the word list (below).
- **Worse on bare names in tables.** `lookalikes-pretendata`: names hidden of 2,600 went from
  1,669 to 1,618.
- **More wrong marks in technical files.** `tech-redactionbench`: 1,124 to 1,183.
- **Court judgments never trained on.** In privaite-bench, which tests on TAB's test part, direct
  identifiers fully masked went from 38.9% to 61.1%, and over its seven corpora from 48.3% to
  52.0% (`docs/PRIVAITE-BENCH.md`). RedactionBench's R-Score went from 0.465 to 0.470.

### Word list

726 words left the list and 576 came in (22,000 to 21,850). Of those that left, 583 are on a name
list, of those that came in, 337, so about 250 listed names are gone. All 5,000 most used listed
names are still in; of the next 15,000, about 220 fewer. The counted CUAD lines bring in contract
words.

### What went wrong on the way

- With the TAB lines as they are, most models marked `U.S. Embassy`, `D.C. Metro`, `P.O. Drawer` and
  `N.Y. Yankees` as names (`tests/test_names_font.py` caught it). The European way of writing
  `Mr S. Kaya` taught the rules that a capital and a full stop go with the name behind them. Lines
  whose names start with an initial are now left out of training. This costs about 9 points of TAB
  F1 (about 81 before the change).
- Taking only the initials off the labels instead did not help.
- Leaving the original TAB lines out (only the copy with US names) did not reliably help either.

### How the mix was chosen

One run says little: the same settings with another seed move the held casual templates, `btc_dev`
and the benchmark's wrong marks (56 to 105) by more than most settings do. None of the 92 trained models in the
table is known to meet every limit. The one that ships meets the size, benchmark, check-line, shaping
and test-suite limits, with two development sets over theirs. Because it was picked from many runs
on the development sets, its numbers are likely a little better than another seed would give.

Settings, each letter a base that later settings override:

- `B`: `--legal 20 --cuad 20 --counted 1 --legal-cues --rules 1100 --words 21850`
- `H`: `--legal 20 --cuad 20 --tab 1 --tabswap 1 --counted 1 --btc 1`
- `M`: `B --tab 1 --tabswap 1 --btc 2 --seed 2`
- `R`: `M` with lines like `the U.S. Treasury` added to the templates
- `S`: `R` with initials taken off the TAB labels
- `U`: `R` with TAB lines that start a name with an initial left out, but by a faulty pattern that
  also changed which pseudonyms were ignored
- `V`: `U` with the pattern mended (what ships)

`--legal-cues` was a switch for the added word classes, which are now always in. The TAB figures of
`S` and `U` were measured against a changed set of labels and do not compare with the others. F1 in
percent; `name hidden`, `hidden` and `wrong` are the benchmark's development half, `-` where it was
not run.

| run | settings | dev | dev_us | us wrapped | hand | held | Canadian feed | TAB F1 | CUAD /1000 | CUAD defined | name hidden | hidden | wrong | WOFF2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| before | shipped model before this round | 94.9 | 94.5 | 93.3 | 88.2 | 81.4 | 85.5 | 54.6 | 2.33 | 827 | 861 | 3383 | 72 | 197,956 |
| control | retrained, no legal text | 95.0 | 94.6 | 93.3 | 88.8 | 82.3 | 86.1 | 54.2 | 2.44 | 933 | 870 | 3391 | 71 | 197,548 |
| t20 | `--legal 20` | 94.7 | 94.2 | 92.9 | 89.3 | 80.8 | 85.5 | 62.5 | 2.28 | 896 | - | - | - | 197,776 |
| t20c20 | `--legal 20 --cuad 20` | 94.7 | 94.0 | 92.8 | 88.6 | 80.4 | 85.3 | 63.0 | 2.20 | 852 | - | - | - | 197,880 |
| t20tab | `--legal 20 --tab 1 --tabswap 1` | 94.8 | 94.2 | 92.9 | 89.2 | 80.7 | 85.1 | 80.1 | 2.36 | 976 | - | - | - | 198,204 |
| t20c20tab | `--legal 20 --cuad 20 --tab 1 --tabswap 1` | 94.8 | 94.1 | 92.7 | 88.3 | 81.6 | 83.8 | 80.3 | 2.27 | 891 | - | - | - | 197,548 |
| t20c20k | `--legal 20 --cuad 20 --counted 1` | 94.9 | 93.6 | 92.4 | 90.4 | 80.6 | 86.9 | 66.0 | 1.93 | 372 | - | - | - | 198,220 |
| F | `--legal 20 --cuad 20 --tab 1 --tabswap 1 --counted 1` | 94.5 | 94.5 | 93.0 | 88.8 | 81.0 | 88.1 | 80.4 | 2.20 | 577 | - | - | - | 198,152 |
| G | `--legal 20 --cuad 50 --tab 1 --tabswap 1 --counted 1` | 94.4 | 93.9 | 92.5 | 89.9 | 80.7 | 87.5 | 79.8 | 2.01 | 620 | - | - | - | 197,812 |
| H | `H` | 94.8 | 93.9 | 92.4 | 90.3 | 79.4 | 88.8 | 80.4 | 1.44 | 270 | 873 | 3394 | 65 | 197,052 |
| I | `--legal 10 --cuad 20 --tabswap 1 --counted 1` | 94.8 | 93.9 | 92.7 | 92.4 | 81.0 | 87.5 | 76.8 | 2.20 | 655 | - | - | - | 198,228 |
| J | `--legal 20 --cuad 20 --tab 1 --tabswap 1 --counted 1 --everyday 90 --wnut 3` | 94.6 | 94.0 | 92.8 | 89.3 | 81.9 | 86.8 | 79.3 | 2.30 | 584 | - | - | - | 198,176 |
| K | `--legal 10 --cuad 20 --tab 1 --counted 1 --btc 1` | 95.1 | 94.2 | 92.8 | 90.3 | 77.2 | 88.2 | 80.0 | 1.38 | 228 | 874 | 3396 | 62 | 197,100 |
| L | `--legal 30 --cuad 40 --tabswap 2 --counted 1 --btc 1` | 94.7 | 94.4 | 93.2 | 90.3 | 78.6 | 87.6 | 70.7 | 1.85 | 520 | 880 | 3401 | 72 | 197,336 |
| H_r1100 | `H --rules 1100` | 94.8 | 93.8 | 92.3 | 91.0 | 79.7 | 88.7 | 80.2 | 1.43 | 268 | - | - | - | 198,748 |
| H_cue | `H --legal-cues` | 95.0 | 94.1 | 92.8 | 92.3 | 80.1 | 87.2 | 80.7 | 1.83 | 539 | 889 | 3411 | 75 | 198,120 |
| H_cue_r1100 | `H --legal-cues --rules 1100` | 95.0 | 94.2 | 92.8 | 93.0 | 80.1 | 85.4 | 80.7 | 1.81 | 530 | 890 | 3412 | 80 | 199,788 |
| H_btc2 | `H --btc 2` | 95.0 | 93.8 | 92.4 | 92.9 | 81.1 | 87.1 | 79.6 | 1.69 | 230 | 869 | 3390 | 59 | 196,596 |
| H_ev90 | `H --everyday 90` | 94.5 | 93.6 | 92.1 | 86.8 | 81.0 | 87.8 | 78.7 | 1.58 | 316 | - | - | - | 197,400 |
| H_c40 | `H --cuad 40 --legal-cues` | 94.8 | 94.1 | 92.7 | 89.2 | 79.2 | 84.9 | 80.5 | 1.85 | 563 | - | - | - | 198,156 |
| H_s2 | `H --seed 2` | 95.0 | 94.3 | 93.1 | 91.7 | 79.9 | 84.2 | 80.3 | 1.98 | 631 | 873 | 3394 | 82 | 197,424 |
| H_cue_ev90 | `H --everyday 90 --wnut 3 --legal-cues --rules 1100` | 94.4 | 93.6 | 92.3 | 89.2 | 82.2 | 86.0 | 80.5 | 1.86 | 278 | - | - | - | 199,284 |
| M_btc2 | `B --tab 1 --tabswap 1 --btc 2` | 94.7 | 94.2 | 92.8 | 91.7 | 79.6 | 87.5 | 80.6 | 1.80 | 535 | 861 | 3383 | 80 | 198,640 |
| M_swap3 | `B --tabswap 3 --btc 1` | 94.7 | 94.4 | 93.2 | 91.8 | 82.8 | 87.7 | 78.1 | 1.84 | 552 | 858 | 3378 | 75 | 198,648 |
| M_l10 | `B --legal 10 --tab 1 --tabswap 1 --btc 1` | 94.7 | 94.5 | 93.2 | 91.8 | 81.5 | 86.1 | 80.0 | 1.77 | 516 | 850 | 3372 | 95 | 198,552 |
| M_l10s2 | `B --legal 10 --tab 1 --tabswap 2 --btc 2` | 94.7 | 94.0 | 92.7 | 90.6 | 80.1 | 84.7 | 81.0 | 1.76 | 489 | 856 | 3378 | 68 | 198,352 |
| M_s3 | `B --tab 1 --tabswap 1 --btc 1 --seed 3` | 95.0 | 94.4 | 93.0 | 90.4 | 79.9 | 86.4 | 80.8 | 1.90 | 384 | 876 | 3397 | 70 | 198,428 |
| M_rep30 | `B --tab 1 --tabswap 1 --btc 1 --replaced 30` | 94.6 | 94.6 | 93.5 | 90.6 | 81.9 | 85.2 | 79.8 | 1.85 | 498 | 875 | 3396 | 85 | 198,048 |
| M_btc2s2 | `B --tab 1 --tabswap 1 --btc 2 --seed 2` | 95.0 | 94.4 | 93.4 | 93.1 | 81.8 | 88.0 | 80.8 | 1.87 | 565 | 887 | 3408 | 80 | 198,776 |
| M_tw | `B --tab 1 --tabswap 1 --btc 1 --train-words 10000` | 94.6 | 93.8 | 92.5 | 94.3 | 79.2 | 84.0 | 80.5 | 1.83 | 266 | 869 | 3391 | 82 | 197,624 |
| M_btc1 | `B --tab 1 --tabswap 1 --btc 1` | 94.8 | 94.7 | 93.4 | 91.1 | 81.0 | 85.4 | 79.7 | 1.77 | 512 | 862 | 3383 | 89 | 198,908 |
| N_s3 | `M --seed 3` | 94.3 | 94.0 | 92.7 | 90.4 | 82.2 | 86.3 | 81.3 | 1.93 | 617 | 880 | 3399 | 68 | 198,020 |
| N_s4 | `M --seed 4` | 94.8 | 94.5 | 93.2 | 91.0 | 79.3 | 85.8 | 80.8 | 1.78 | 255 | 882 | 3404 | 66 | 197,616 |
| N_s5 | `M --seed 5` | 95.2 | 94.3 | 93.1 | 89.4 | 80.9 | 83.1 | 80.0 | 1.90 | 327 | 881 | 3401 | 73 | 198,428 |
| N_s6 | `M --seed 6` | 95.0 | 94.1 | 92.8 | 90.4 | 82.2 | 85.0 | 80.3 | 1.94 | 616 | 839 | 3360 | 70 | 198,456 |
| N_s3sw2 | `M --seed 3 --tabswap 2` | 94.5 | 94.3 | 92.9 | 90.4 | 80.4 | 85.7 | 80.4 | 1.87 | 568 | 885 | 3405 | 66 | 197,808 |
| N_s3sw3 | `M --seed 3 --tabswap 3 --btc 1` | 94.8 | 94.3 | 93.0 | 90.4 | 78.0 | 85.8 | 80.6 | 1.85 | 335 | 843 | 3364 | 85 | 198,648 |
| N_s2sw2 | `M --tabswap 2` | 95.0 | 94.2 | 93.1 | 91.8 | 80.9 | 89.3 | 81.1 | 1.88 | 260 | 853 | 3373 | 97 | 198,340 |
| N_s2c30 | `M --cuad 30` | 94.9 | 94.6 | 93.4 | 90.4 | 79.8 | 83.7 | 80.7 | 1.78 | 508 | 867 | 3388 | 74 | 198,180 |
| N_s3c30 | `M --seed 3 --cuad 30` | 94.9 | 93.7 | 92.5 | 91.0 | 80.8 | 83.5 | 80.1 | 1.84 | 244 | 888 | 3409 | 63 | 198,488 |
| P_r1150 | `M --rules 1150` | 95.1 | 94.4 | 93.4 | 93.1 | 81.9 | 88.0 | 80.8 | 1.87 | 565 | 889 | 3410 | 80 | 199,672 |
| P_r1050 | `M --rules 1050` | 95.0 | 94.4 | 93.4 | 94.3 | 81.6 | 88.0 | 80.8 | 1.88 | 565 | 887 | 3408 | 80 | 198,128 |
| P_c25 | `M --cuad 25` | 95.3 | 94.4 | 93.2 | 93.0 | 80.0 | 86.1 | 80.6 | 1.83 | 546 | 881 | 3402 | 76 | 198,716 |
| P_c15 | `M --cuad 15` | 94.8 | 94.2 | 93.1 | 91.7 | 79.5 | 85.1 | 80.6 | 1.87 | 571 | 859 | 3378 | 70 | 198,160 |
| P_l15 | `M --legal 15` | 95.0 | 94.3 | 93.2 | 93.7 | 81.0 | 85.5 | 80.7 | 1.88 | 256 | 854 | 3375 | 85 | 198,532 |
| P_l25 | `M --legal 25` | 94.9 | 94.3 | 93.3 | 92.5 | 81.4 | 86.5 | 80.4 | 1.83 | 229 | 859 | 3377 | 105 | 198,404 |
| P_w18 | `M --words 21800` | 94.6 | 94.1 | 93.0 | 91.0 | 81.8 | 83.2 | 80.4 | 1.85 | 579 | 841 | 3361 | 83 | 198,100 |
| P_s7 | `M --seed 7` | 94.4 | 94.6 | 93.4 | 90.4 | 79.1 | 83.6 | 80.6 | 1.79 | 320 | 882 | 3403 | 65 | 198,180 |
| P_s8 | `M --seed 8` | 95.1 | 94.4 | 93.1 | 89.7 | 79.2 | 86.3 | 80.3 | 1.68 | 379 | 890 | 3411 | 74 | 198,504 |
| Q_s9 | `M --seed 9 --rules 1050` | 94.9 | 94.2 | 93.0 | 91.0 | 79.0 | 85.5 | 80.9 | 1.82 | 543 | 884 | 3405 | 74 | 197,052 |
| Q_s10 | `M --seed 10 --rules 1050` | 95.2 | 94.2 | 92.8 | 91.1 | 81.0 | 87.0 | 80.9 | 1.85 | 358 | 876 | 3397 | 61 | 198,064 |
| Q_s11 | `M --seed 11 --rules 1050` | 95.1 | 94.3 | 92.9 | 90.3 | 80.5 | 83.9 | 80.3 | 1.93 | 331 | 868 | 3390 | 71 | 197,540 |
| Q_s12 | `M --seed 12 --rules 1050` | 94.7 | 93.9 | 92.7 | 91.6 | 78.1 | 82.4 | 81.0 | 1.92 | 620 | 876 | 3398 | 81 | 197,268 |
| Q_s13 | `M --seed 13 --rules 1050` | 94.7 | 94.3 | 93.0 | 91.0 | 79.7 | 86.7 | 80.5 | 1.65 | 446 | 847 | 3368 | 71 | 198,104 |
| Q_s14 | `M --seed 14 --rules 1050` | 94.8 | 94.3 | 93.1 | 89.7 | 80.8 | 84.6 | 80.8 | 1.88 | 602 | 863 | 3382 | 74 | 197,728 |
| Q_s15 | `M --seed 15 --rules 1050` | 94.8 | 93.7 | 92.3 | 89.9 | 79.8 | 88.1 | 80.3 | 1.97 | 366 | 857 | 3378 | 89 | 197,572 |
| Q_s16 | `M --seed 16 --rules 1050` | 94.5 | 94.3 | 93.2 | 89.7 | 81.0 | 84.6 | 80.4 | 1.83 | 546 | 863 | 3385 | 66 | 197,620 |
| Q_s17 | `M --seed 17 --rules 1050` | 94.7 | 93.9 | 92.7 | 90.9 | 79.1 | 86.7 | 80.3 | 1.91 | 281 | 882 | 3403 | 81 | 197,960 |
| R_s2 | `R --seed 2 --rules 1050` | 94.9 | 94.3 | 93.1 | 91.1 | 81.6 | 86.5 | 80.7 | 1.93 | 631 | 894 | 3414 | 85 | 197,960 |
| R_s10 | `R --seed 10 --rules 1050` | 95.1 | 94.4 | 93.0 | 91.2 | 79.8 | 85.1 | 80.9 | 1.76 | 328 | 867 | 3387 | 63 | 197,748 |
| R_s3 | `R --seed 3 --rules 1050` | 94.6 | 94.5 | 93.1 | 90.4 | 81.7 | 84.9 | 79.9 | 1.84 | 519 | 852 | 3373 | 76 | 197,724 |
| R_s4 | `R --seed 4 --rules 1050` | 94.9 | 94.4 | 93.1 | 91.7 | 80.8 | 84.7 | 80.5 | 1.82 | 305 | 875 | 3397 | 75 | 196,972 |
| R_s11 | `R --seed 11 --rules 1050` | 94.9 | 94.4 | 93.2 | 89.2 | 78.7 | 84.6 | 80.6 | 1.79 | 212 | 878 | 3398 | 75 | 198,028 |
| R_s13 | `R --seed 13 --rules 1050` | 94.6 | 94.2 | 93.0 | 90.3 | 80.9 | 86.3 | 80.0 | 1.69 | 460 | 856 | 3377 | 85 | 197,512 |
| R_s14 | `R --seed 14 --rules 1050` | 94.9 | 94.1 | 93.0 | 89.0 | 82.8 | 85.6 | 80.9 | 1.54 | 285 | 886 | 3405 | 57 | 197,932 |
| R_s2c25 | `R --seed 2 --cuad 25 --rules 1050` | 95.2 | 94.4 | 93.2 | 89.2 | 81.2 | 86.5 | 81.1 | 1.83 | 342 | 882 | 3404 | 72 | 198,016 |
| R_s10c25 | `R --seed 10 --cuad 25 --rules 1050` | 95.1 | 94.5 | 93.2 | 91.0 | 79.5 | 83.0 | 80.6 | 1.74 | 459 | 864 | 3385 | 63 | 197,884 |
| S_s2 | `S --seed 2 --rules 1050` | 95.0 | 94.0 | 92.9 | 92.4 | 80.6 | 89.1 | 69.5 | 1.97 | 254 | 879 | 3401 | 68 | 197,848 |
| S_s10 | `S --seed 10 --rules 1050` | 94.8 | 94.0 | 92.7 | 91.0 | 79.4 | 85.5 | 68.8 | 2.00 | 318 | 864 | 3383 | 56 | 198,028 |
| S_s3 | `S --seed 3 --rules 1050` | 94.5 | 94.0 | 92.5 | 91.7 | 81.8 | 85.5 | 69.0 | 1.85 | 445 | 888 | 3409 | 68 | 197,852 |
| S_s2c25 | `S --seed 2 --cuad 25 --rules 1050` | 95.1 | 94.1 | 92.8 | 91.1 | 81.2 | 87.0 | 69.5 | 1.88 | 435 | 863 | 3384 | 65 | 197,512 |
| S_s14 | `S --seed 14 --rules 1050` | 94.7 | 93.9 | 92.8 | 90.3 | 81.7 | 84.9 | 68.6 | 1.56 | 218 | 867 | 3388 | 58 | 197,864 |
| T_s1 | `S --seed 1 --rules 1050 --tab 0 --tabswap 3 --btc 1` | 94.1 | 94.3 | 93.2 | 89.9 | 81.0 | 88.3 | 70.5 | 2.07 | 603 | 844 | 3366 | 75 | 197,892 |
| T_s2 | `S --seed 2 --rules 1050 --tab 0 --tabswap 3` | 94.5 | 93.9 | 92.7 | 93.0 | 82.2 | 86.5 | 71.9 | 2.14 | 647 | 838 | 3360 | 67 | 197,960 |
| T_s10 | `S --seed 10 --rules 1050 --tab 0 --tabswap 3` | 94.7 | 93.9 | 92.7 | 90.9 | 81.1 | 85.8 | 72.0 | 2.06 | 315 | 856 | 3377 | 57 | 197,636 |
| T_s14 | `S --seed 14 --rules 1050 --tab 0 --tabswap 3` | 94.5 | 94.1 | 92.8 | 89.6 | 82.6 | 86.0 | 71.5 | 2.06 | 440 | 856 | 3377 | 64 | 197,228 |
| U_s2 | `U --seed 2 --rules 1050` | 95.2 | 94.3 | 93.0 | 92.4 | 81.6 | 88.3 | 73.2 | 1.85 | 560 | 831 | 3351 | 70 | 197,852 |
| U_s10 | `U --seed 10 --rules 1050` | 94.9 | 94.2 | 92.9 | 89.9 | 80.8 | 83.8 | 64.1 | 1.87 | 362 | 866 | 3387 | 61 | 197,676 |
| U_s3 | `U --seed 3 --rules 1050` | 94.6 | 94.0 | 92.6 | 91.7 | 82.7 | 86.1 | 69.0 | 1.75 | 527 | 872 | 3392 | 70 | 197,904 |
| U_s2c25 | `U --seed 2 --cuad 25 --rules 1050` | 95.2 | 94.2 | 93.0 | 89.6 | 79.7 | 84.2 | 73.7 | 1.76 | 511 | 880 | 3401 | 61 | 197,604 |
| U_s14 | `U --seed 14 --rules 1050` | 95.0 | 94.1 | 92.9 | 90.9 | 80.5 | 86.9 | 67.5 | 1.86 | 604 | 852 | 3373 | 68 | 197,792 |
| U_s2b1 | `U --seed 2 --rules 1050 --btc 1` | 95.3 | 93.8 | 92.7 | 92.4 | 80.9 | 87.1 | 73.1 | 1.76 | 551 | 871 | 3392 | 62 | 197,600 |
| U_s10sw2 | `U --seed 10 --rules 1050 --tabswap 2` | 95.0 | 94.5 | 93.2 | 90.6 | 80.4 | 85.2 | 69.1 | 1.91 | 384 | 869 | 3389 | 60 | 197,568 |
| U_s1l30 | `U --seed 1 --rules 1050 --legal 30 --cuad 40 --tabswap 2 --btc 1` | 95.0 | 94.3 | 92.8 | 90.4 | 81.3 | 86.2 | 70.8 | 1.62 | 467 | 873 | 3395 | 77 | 198,652 |
| U_s2l30 | `U --seed 2 --rules 1050 --legal 30 --cuad 40 --tabswap 2 --btc 1` | 94.9 | 93.8 | 92.7 | 89.2 | 81.8 | 86.9 | 70.1 | 1.69 | 232 | 888 | 3409 | 72 | 198,156 |
| V_a | `V ` | 95.1 | 93.7 | 92.4 | 89.2 | 82.1 | 87.1 | 68.8 | 1.73 | 288 | 884 | 3405 | 75 | 198,004 |
| V_s1 | `V --seed 1` | 94.9 | 94.0 | 92.5 | 89.9 | 81.0 | 86.4 | 71.0 | 1.36 | 156 | 879 | 3399 | 75 | 198,148 |
| V_s3 | `V --seed 3` | 94.7 | 93.9 | 92.6 | 91.8 | 79.5 | 84.2 | 69.4 | 1.89 | 296 | 880 | 3401 | 64 | 197,592 |
| V_s10 | `V --seed 10` | 95.1 | 94.7 | 93.4 | 91.8 | 80.6 | 87.3 | 65.7 | 1.74 | 520 | 880 | 3402 | 74 | 198,352 |
| V_s2l20 | `V --legal 20 --cuad 20` | 95.2 | 93.7 | 92.5 | 91.7 | 79.2 | 86.3 | 74.0 | 1.84 | 552 | 874 | 3395 | 85 | 197,204 |
| **V_s2c25** | **`V --cuad 25 --legal 20 --btc 2 --tabswap 1`** | **95.2** | **94.2** | **93.0** | **91.6** | **80.9** | **85.1** | **71.8** | **1.65** | **413** | **882** | **3403** | **72** | **197,744** |
| V_s2sw1 | `V --tabswap 1` | 95.0 | 93.9 | 92.5 | 92.3 | 81.7 | 88.9 | 72.7 | 1.75 | 224 | 894 | 3414 | 91 | 197,420 |
| V_s4 | `V --seed 4` | 95.0 | 94.3 | 93.0 | 91.1 | 79.8 | 82.8 | 77.6 | 1.69 | 440 | 863 | 3385 | 66 | 197,536 |
| V_s2b2 | `V --btc 2` | 94.8 | 94.2 | 92.9 | 91.6 | 78.5 | 85.9 | 78.7 | 1.31 | 186 | 863 | 3383 | 70 | 197,984 |

### Commands (round 6)

With `data/` in place and `NAMES_WORK` an empty folder; about 10 minutes.

```sh
NAMES_WORK=$PWD/build/names/fresh6 PYTHONPATH=src:. .venv/bin/python -m train.learn        # writes names_model.json
NAMES_WORK=$PWD/build/names/fresh6 PYTHONPATH=src:. .venv/bin/python -m train.legal_test   # TAB and CUAD development parts
```

A second run of these settings in another empty folder gave the same file. The round 3 and round 4
commands were not run again in this round.

## Round 4: new data, lower-case names, initials

Measured on 2026-12-25. The shipped model is now the round 4 one: sha256
`8127bb5486fb36ce277e264bc211b94b86ef53f8d9abefe1bc9f78a0fc6f368c`, trained against
`src/pii_font/oracle.py` sha256 `7c797bb8...`. 22,000 words, 1,000 rules, 58 classes, 300 endings.
The whole font is 191,636 bytes of WOFF2 with the `src/` code of that hour (the round 3 model in the
same code: 191,156), so the new model adds about 480 bytes.

It differs from round 3 in three things: 16,000 MultiCoNER sentences as training text, a lower-case
copy of 15% of the made-up everyday lines, and the initials step in `names.py`. The model format
did not change.

The test rows and the Canadian held-out half were scored twice (`build/names/final-runs.log`).
The first run (2026-12-25 11:34:59) used the initials step without its abbreviation exception. The
second (11:53:33) uses the rule that ships, and its numbers are the ones below. Errors were not
read either time and nothing was chosen from them; the model did not change. The only differences
were one or two false alarms fewer (test F1: round 3 95.0 to 95.1, wrapped 94.1 to 94.2; round 4
wrapped 93.8 to 93.9). The test files of Broad Twitter Corpus, Gretel and WNUT17 were not opened;
MultiCoNER's was not downloaded. The experiments below were scored before the exception was added.

### Final scoring

All models are scored on the same oracle, and with the initials step, so earlier rounds differ a
little from their own sections.

| set | round 3 F1 | **round 4 F1** | round 4 precision | round 4 recall | neural yardstick F1 |
|---|---|---|---|---|---|
| test 2,000 | 95.1% | **95.1%** | 96.6% | 93.7% | 98.4% |
| test wrapped | 94.2% | **93.9%** | 95.4% | 92.4% | 97.1% |
| Canadian held | 82.5% | **82.5%** | 81.4% | 83.5% | 87.5% |

**No gain on the test rows or on the held Canadian names.** False alarms on the held half went from
110 to 121.

### Development sets

F1, precision and recall in percent; `false /1000` is false alarms per 1,000 words.

| set | round 3 F1 | **round 4 F1** | round 4 precision | round 4 recall | round 4 false /1000 | neural yardstick F1 |
|---|---|---|---|---|---|---|
| dev | 95.5% | **94.9%** | 93.1% | 96.7% | 0.34 | 97.7% |
| dev wrapped | 94.3% | **93.5%** | 91.6% | 95.5% | 0.43 | 96.7% |
| dev_us | 94.5% | **94.5%** | 95.9% | 93.2% | 0.21 | 97.5% |
| dev_us wrapped | 93.2% | **93.3%** | 94.6% | 91.9% | 0.28 | 96.1% |
| casual, hand-written | 91.7% | **88.2%** | 88.8% | 87.7% | 10.19 | 96.3% |
| casual, held templates | 81.1% | **81.4%** | 86.2% | 77.2% | 13.78 | 88.3% |
| WNUT17 dev | 56.7% | **54.7%** | 66.1% | 46.7% | 8.24 | 59.8% |
| Gretel validation | 90.5% | **90.8%** | 87.7% | 94.0% | 2.16 | 95.1% |
| btc_dev | 44.6% | **44.4%** | 55.5% | 37.1% | 4.99 | 50.7% |
| Canadian feed | 85.6% | **85.3%** | 80.8% | 90.3% | 20.20 | 93.4% |
| multiconer_dev (lower case) | 19.2% | **62.5%** | 64.6% | 60.6% | 12.07 | 77.4% |
| lower_neg (no names) | - | - | - | - | 3.94 (round 3: 2.14) | - (false /1000: 2.52) |

Against round 3, the plain development numbers are a little lower in places: hand casual 91.7 to
88.2, WNUT17 dev 56.7 to 54.7, `dev` 95.5 to 94.9, dev wrapped 94.3 to 93.5. Round 3's model was
chosen partly on the hand-written set; six runs of its settings gave 89.9 +- 1.6 there.

### Lower case, the reason for the change

Casual sets written fully in lower case (round 3 and round 4 shipped models, final oracle):

| | round 3 | round 4 |
|---|---|---|
| hand-written casual: recall / F1 / false | 37.0% / 51.7% / 5 | **70.4% / 78.1%** / 8 |
| held templates: recall / F1 / false | 36.0% / 48.8% / 176 | **65.2% / 72.2%** / 236 |
| false alarms per 1,000 words, lower-cased lines without names (`lower_neg`) | 2.14 | **3.96** |

The price is real: about twice the false alarms on lower-case lines without names, and up to 0.43
per 1,000 words on the Nemotron document sets (dev wrapped; the limit was raised from 0.4 to 0.45
for this). Text written with capitals is about as before. The templates and the hand-written set are
our own or were read during development, so these are not independent scores.

### How much one run says

The round 3 settings were trained six times with other seeds (made-up text, clustering, dropout,
which Gretel documents). Mean and standard deviation: choosing mean 75.7 +- 0.6; `dev_us`
94.5 +- 0.3; hand casual 89.9 +- 1.6; held templates 79.9 +- 1.6; WNUT17 dev 54.6 +- 2.3; Gretel
validation 91.1 +- 0.4; `btc_dev` 44.2 +- 1.4; `multiconer_dev` 19.1 +- 5.2; Canadian feed
84.4 +- 2.1. So a difference of a point or two in one run means nothing.

The settings are now chosen on the mean F1 of six sets: `dev_us`, hand casual, held templates,
WNUT17 dev, Gretel validation and `btc_dev` (new). It does not compare with round 3's five-set mean.
Watched only: `multiconer_dev`, Canadian feed, `lower_neg`.

`btc_dev` drops the corpus's person labels on `@` signs and account handles, which were most of its
labels; 421 names remain. The training files of the corpus are treated the same way.

The shipped run is seed 1, the default. It was not picked from several. Its choosing mean is 75.7.

### What did and did not work

Three seeds each unless noted, against 75.7 +- 0.6. "None" means inside the spread. These runs used
the oracle committed before the detail rules of this round.

| change | choosing mean | effect |
|---|---|---|
| MultiCoNER 4,000 sentences | 75.6 | `multiconer_dev` 53; lower-case false alarms up |
| **MultiCoNER 16,000 (shipped)** | 76.1 | `multiconer_dev` 64, lower-case names found much more often; false alarms up |
| Broad Twitter Corpus, once | 75.3 | none |
| Broad Twitter Corpus, three times | 74.3 | worse (`btc_dev` 36) |
| Statistics Canada first names (list and drawn names) | 75.6 | none; see below |
| real places in the templates' town slot | 75.3 | none |
| 500 Canadian places as words | 75.4 | none |
| round 4 templates (initials, table cells, places) | 75.4 | none; Canadian feed +2, within its spread |
| 23,000 words | 75.9 | none |
| 23,000 words, more of them from training rows | 75.3 | none |
| Gretel 50,000 | 75.9 | Gretel validation +0.7, the rest none |
| WNUT17 four times | 75.3 | none |
| 100,000 everyday lines | 75.1 | worse false alarms |
| dropout 0.15 | 75.9 | none |
| 23,000 words and Gretel 50,000 (5 seeds) | 75.7 | none |
| the same with MultiCoNER 4,000 (5 seeds) | 75.6 | none |
| clustering: best of five (steadier training) | 75.9 | no clear gain in spread |
| dropout chosen by word only (steadier training) | 75.5 | no clear gain in spread |

The last experiment, on top of MultiCoNER 16,000 (recall and false alarms on the two casual sets in
lower case; 3 seeds):

| | lower-case recall | lower-case false alarms /1000 (casual sets and `lower_neg`) | `lower_neg` alone | choosing mean | `dev_us` | documents, false /1000 |
|---|---|---|---|---|---|---|
| MultiCoNER 16,000 | 53.4 +- 1.5 | 12.50 +- 1.10 | 4.38 | 76.1 | 94.2 | 0.419 |
| (a) with lower-case copies of 15% of the lines (shipped) | 67.4 +- 2.4 | 11.71 +- 1.04 | 4.84 | 76.4 | 94.1 | 0.428 |
| (b) (a) and lower-case lines without names | 65.4 +- 3.7 | 11.39 +- 1.57 | 4.47 | 75.8 | 93.6 | 0.443 |

(a) passed: recall well above the spread, the choosing sets and document alarms within it. On
`lower_neg` alone its false alarms are higher than plain (4.84 against 4.38, spread 0.7); over the
three lower-case measures together they are not. (b) failed on `dev_us`.

Statistics Canada names were left out: first-name coverage of births since 1991 rose from 97.8% to
98.9%, but 2010-census surname coverage fell from 70.1% to 67.4%, because the list is a fixed size.

The round 4 templates, the places options and the Statistics Canada list are still in `train/`,
switched off.

### The initials step

Implemented in `names.Model.initial`, after all model rules, on each segment from right to left.
Token p is a word of one capital letter, p+1 is `.`, p+2 is a word:

- if p+2 is a name, p becomes one;
- otherwise p and p+2 become names only if all of these hold: p-2 and p-1 are an initial and `.`
  too (two in a row), inside the same segment; the two letters are not one of the 44 pairs in
  `names.NOT_INITIALS` (`US`, `UK`, `DC`, `PO`, `AM`, `PM`, ...); p+2 is not lower case; and p+2
  is not in the word list (class 0, 1 or 2) or its class starts as a name in its shape.

`cc: J. K. Rowling` and `J. K. Smith` are hidden whole. With one initial as evidence, outlines and
sentence ends were hidden (`C. Criticisms`, `Plan B. Nobody`), so a single initial only joins a name
already found; `J. Zorbek` is found only if the model finds `Zorbek`. The exception keeps
`U.S. Embassy` and `U. S. Senate` visible. `train.learn` scores with the same step
(`learn.with_initials`; `tests/test_names_scoring.py` compares it with `names.py`).

It fires rarely. Spans that differ with and without the step, shipped model, development sets:

| set | full name | part of a name | not in the gold |
|---|---|---|---|
| dev, plain and wrapped | 2 | 3 | 0 |
| dev_us, plain and wrapped | 0 | 0 | 0 |
| hand casual | 1 | 1 | 0 |
| held templates | 0 | 0 | 0 |
| WNUT17 dev | 0 | 0 | 1 (`T. I. Quit`) |
| Gretel validation | 0 | 3 | 6 (`B. Singh`, `C. Lee`, `F. Jones` twice and others; most read as unlabelled names) |
| btc_dev | 2 | 1 | 0 |
| multiconer_dev | 0 | 0 | 0 |

### What still fails

Hand probes (not a scored set), shipped model: `about trump`, `Victoria is the capital`,
`Lake Linden`, `Forwarded from Gurdeep`, `RSVP from the Singh family`. WNUT17 posts stay low and
the Twitter corpus did not help them. 24 of 29 probe lines are right (round 3: 18).

### New data and credits

| data (`data/`) | used by the shipped model | licence and credit |
|---|---|---|
| `multiconer-v2-en` | yes: training text; development set | CC BY 4.0. Fetahu, Chen, Kar, Rokhlenko, Malmasi, "MultiCoNER v2: a Large Multilingual dataset for Fine-grained and Noisy Named Entity Recognition", 2023 |
| `broad-twitter-corpus` | development set only | CC BY 4.0. Derczynski, Bontcheva, Roberts, "Broad Twitter Corpus: A Diverse Named Entity Recognition Resource", 2016 |
| `statcan-first-names` | no (option off) | Statistics Canada Open Licence. "Adapted from Statistics Canada, Table 17-10-0147-01, First names at birth by sex at birth. This does not constitute an endorsement by Statistics Canada of this product." |
| `geonames-ca` | no (option off) | CC BY 4.0 (`readme.txt`). "GeoNames, geonames.org" |
| `census-gazetteer-places` | no (option off) | US government work, "US Census Bureau, 2024 Gazetteer"; terms not confirmed from a file we have |

The licences of the two corpora and GeoNames are stated in files in their folders; Statistics
Canada's is as recorded at download.

### Commands (round 4)

From a checkout with `data/` in place; `NAMES_WORK` must be an empty folder, or one whose caches
were made with this code and oracle. About 10 minutes.

```sh
NAMES_WORK=$PWD/build/names/fresh PYTHONPATH=src:. .venv/bin/python -m train.learn            # writes names_model.json
NAMES_WORK=$PWD/build/names/fresh PYTHONPATH=src:. .venv/bin/python -m train.neural           # yardstick
NAMES_WORK=$PWD/build/names/fresh PYTHONPATH=src:. .venv/bin/python -m train.evaluate         # development sets
# round 3 model again (6b29226a...):
NAMES_ORACLE=round3 NAMES_WORK=$PWD/build/names/fresh3 PYTHONPATH=src:. .venv/bin/python -m train.learn --no-ship
```

A second run in another empty folder with another hash seed gave the same file. The round 3 command
still gives `6b29226a...`. The experiment runs and their scripts are in `build/names/round4/`, which
is not in git.

## Round 3: casual US and Canadian English

Measured on 2026-12-24. The model shipped after this round was the round 3 one. It was trained and scored against
the published oracle `build/names/oracle-round3.py`, sha256 `c6136fa1...` (`src/pii_font/oracle.py`
changed slightly afterwards, for rare street types; nothing was rerun for that).

The test rows and the Canadian held-out half were scored once (23:32 in
`build/names/final-runs.log`); their errors were not read and nothing was changed afterwards. The
Gretel and WNUT17 test files were not opened.

All three models in the tables are scored on the same oracle, so round 1 and 2 numbers can differ a
little from the sections below.

| set | round 1 F1 | round 2 F1 | **round 3 F1** | round 3 precision | round 3 recall | neural yardstick F1 |
|---|---|---|---|---|---|---|
| test 2,000 | 95.0% | 95.3% | **95.1%** | 96.6% | 93.6% | 98.7% |
| test wrapped | 93.9% | 94.3% | **94.3%** | 95.9% | 92.7% | 97.5% |
| Canadian held | 74.6% | 77.6% | **82.5%** | 82.6% | 82.4% | 85.4% |
| Canadian feed | 83.9% | 86.0% | **85.8%** | 81.2% | 90.9% | 92.9% |
| casual, hand-written | 72.9% | 76.4% | **89.2%** | 92.1% | 86.4% | 95.1% |
| casual, held templates | 62.2% | 65.9% | **81.1%** | 86.2% | 76.6% | 89.8% |
| WNUT17 dev | 48.0% | 45.5% | **56.8%** | 74.1% | 46.0% | 59.2% |
| Gretel validation | 70.5% | 76.9% | **90.7%** | 88.0% | 93.6% | 95.2% |
| dev | 95.8% | 95.3% | **95.3%** | 93.9% | 96.8% | 97.8% |
| dev wrapped | 95.0% | 94.5% | **94.1%** | 92.6% | 95.6% | 97.0% |
| dev_us | 94.1% | 94.1% | **94.6%** | 96.2% | 92.9% | 97.4% |
| dev_us wrapped | 93.0% | 92.8% | **93.1%** | 95.0% | 91.4% | 96.4% |

**The hand-written casual set (`train/everyday_test.py`) is a development set in this round**: it
had been read, and settings were chosen partly on it. 89.2 there is not an independent result. The
held-back templates are our own too, and share authorship with the training templates.

What got worse: test F1 95.3 to 95.1 (precision 97.2 to 96.6), dev wrapped 94.5 to 94.1 (precision
93.8 to 92.6), Canadian feed 86.0 to 85.8. Conditions kept: `dev_us` F1 rose (94.1 to 94.6), the
document sets have at most 0.38 false alarms per 1,000 words (dev wrapped; limit 0.4).

### Why `My name is Harris.` found nothing

Not the learner's threshold or the rule order. The **features could not express the answer**. Words
reach the rules only as a class, and clustering by counts had put `name` with `city`, `ticket` and
`location`, `is` with `them` and `up`, and `Harris` with `cola` and `marble` (starting flag off).
A rule for "after my name is" would have fired on unrelated words as often, so none was learned.

The fix is `train/cues.py`: 28 hand-written groups of cue words (name words, greetings, sign-offs,
titles, family words, labels, street, school, event, firm and team words, names that are also
ordinary words, ...), each a class of its own; the other classes are clustered as before. The model
format did not change. `My name is Harris.`, `Name: Harris`, `My name is Zorbek.`, `tell Will I said
hi` and `Aunt Josephine is here` are now right, and are unit tests.

### What changed

1. 58 classes: 6 fixed, 28 cue groups, 24 clustered (was 32).
2. 1,000 rules (was 600), 22,000 words (was 20,000), 300 endings.
3. 1,493 new casual templates (`train/templates.py`, US and Canadian English only, no French), 748
   with names and 745 without; 1,775 with the older ones. None equals a line or template of the two
   report sets. Every fifth of each list is never trained on (1,421 trained, 354 held). 60,000
   everyday lines (was 10,000), 15% replaced documents (was 30%).
4. WNUT17 training posts, twice; 35,000 Gretel documents (titles such as `Mr.` cut from their name
   labels; rows with a likely unlabelled name dropped, about 3%).
5. Name lists: Social Security first names (births since 1940) and Ontario first names lead, the 1990
   census first names count at 0.3; 2010 census surnames replace the 1990 ones. A listed name whose
   ending would find it anyway has lower priority. 11,000 words now come from the training rows
   (was 13,000).

Settings were chosen on the mean F1 of `dev_us`, hand-written casual, held templates, WNUT17 dev and
Gretel validation: **82.47** (round 2: 71.76). Two runs that differ only in a small setting differ by about 1
point of this mean, so smaller differences between settings mean nothing.

### How much of the population the word list knows

| | round 2 | round 3 |
|---|---|---|
| surnames, share of people in the 2010 census | 68.7% (9,500 names) | **70.0%** (10,739) |
| first names, share of US births since 1940 | 90.6% (8,353 names) | **94.3%** (11,250) |

A listed word counts whether it is there as a name or as an ordinary word.

### Size

Whole font: **180,932 bytes** of WOFF2 with the code used for the measurement, 180,520 with the
`src/pii_font` code an hour later (limit 185,000). The round 2 model in the same code gives 165,564,
so the new model adds about **15,400 bytes** (limit about 19,400). `names_model.json` is 196 KB.

### Data sources and licences

For the open-source release. "Confirmed" says where the terms were read.

| data (`data/`) | used for | licence and credit | confirmed |
|---|---|---|---|
| `nemotron-pii` (NVIDIA) | word list, classes, endings, rules; dev and test sets | CC BY 4.0. "Nemotron-PII dataset, NVIDIA" | yes (README in `data/`) |
| `wnut17` | rules; development set | CC BY 4.0. Derczynski, Nichols, van Erp, Limsopatham, "Results of the WNUT2017 Shared Task on Novel and Emerging Entity Recognition", 2017 | yes (README in `data/`) |
| `gretel-pii-en` (Gretel AI) | rules; development set | Apache 2.0. "gretel-pii-docs-en-v1, Gretel AI, 2024" | yes (README in `data/`) |
| `ssa-first-names` (US Social Security Administration) | word list, drawn names | CC0 per the data.gov record. "US Social Security Administration, baby names" | yes (data.gov record, 2026-12-25) |
| `census-2010-surnames` (US Census Bureau) | word list, drawn names; only `name` and `count` are read | CC0 per the data.gov record. "US Census Bureau, 2010 surnames" | yes (data.gov record, 2026-12-25) |
| `census-1990` (US Census Bureau) | word list (first names), a filter on Gretel rows | US government work. "US Census Bureau, 1990 name files" | **no** |
| `quebec-first-names` (Retraite Québec) | word list, drawn names | CC BY 4.0. "Retraite Québec, first names" | yes (donneesquebec.ca record, 2026-12-25) |
| `ontario-first-names` | word list, drawn names | Open Government Licence - Ontario. "Contains information licensed under the Open Government Licence - Ontario" | yes (data.ontario.ca record, 2026-12-25) |
| `train/canadian_test.py`, `templates.py`, `augment.py`, `cues.py`, `everyday_test.py` | written for this project | the project's own | - |

The terms of the 1990 census files were not found at their source. Check them before release.

### What each source and step did

Each row is the final setting with one thing left out, at 1,000 rules. The mean is over the five sets
used for choosing; differences of about 1 point are noise. "Canadian feed" is watched, not in the
mean. Alarms: the worst false alarms per 1,000 words on the four Nemotron development sets.

| left out | mean | dev_us | hand casual | held casual | WNUT17 dev | Gretel val | Canadian feed | dev (intl) | alarms |
|---|---|---|---|---|---|---|---|---|---|
| nothing (shipped) | 82.47 | 94.6 | 89.2 | 81.1 | 56.8 | 90.7 | 85.8 | 95.3 | 0.38 |
| everyday template lines | 76.03 | 94.6 | 76.3 | 68.8 | 48.6 | 91.9 | 80.1 | 95.7 | 0.28 |
| WNUT17 and Gretel | 77.40 | 94.8 | 85.5 | 78.6 | 52.2 | 75.9 | 88.5 | 95.1 | 0.41 |
| Gretel | 78.40 | 94.5 | 85.0 | 79.4 | 55.8 | 77.3 | 87.4 | 95.0 | 0.40 |
| cue classes (32 classes) | 79.78 | 94.2 | 85.9 | 74.3 | 53.4 | 91.0 | 84.5 | 95.0 | 0.41 |
| Ontario names (word list) | 81.12 | 94.3 | 85.9 | 79.6 | 55.4 | 90.5 | 84.7 | 95.1 | 0.40 |
| 2010 surnames (word list) | 81.38 | 94.4 | 87.1 | 78.6 | 55.7 | 91.2 | 86.7 | 95.1 | 0.39 |
| Social Security names (word list) | 81.45 | 94.4 | 87.9 | 79.5 | 54.5 | 91.0 | 84.9 | 95.0 | 0.43 |
| replaced documents | 81.51 | 94.5 | 86.1 | 81.4 | 54.5 | 91.1 | 81.6 | 95.3 | 0.37 |
| international rows | 81.77 | 94.3 | 87.3 | 82.5 | 52.3 | 92.4 | 77.4 | 82.1 | 1.53 |
| WNUT17 | 81.84 | 93.9 | 89.4 | 80.8 | 53.8 | 91.3 | 86.8 | 95.0 | 0.42 |
| 200 rules (800) | 82.27 | 94.4 | 90.4 | 79.9 | 56.2 | 90.4 | 87.7 | 95.3 | 0.37 |

- **The templates matter most**, then Gretel and the cue classes.
- Gretel is most of the gain on its own validation set (which it is trained to resemble), and also
  about 4 points on the hand-written casual set. WNUT17 adds about 3 points on its own dev set.
- Each name list alone moves the mean by about 1 point, which is the noise. Their clear effect is the
  population coverage above. The three switches change the word list only; drawn names still come
  from all lists.
- **International rows stay.** Without them `dev_us` is 0.3 lower and the hand-written set 2 lower
  (both within noise), WNUT17 4.5 lower and the Canadian feed 8 lower; only the held templates and
  Gretel gain.

**The false-alarm limit is kept on the Nemotron document sets only.** Gretel validation, also
documents, has 2.10 false alarms per 1,000 words (round 2: 5.16); part of that is missing labels.

### What still fails

On the hand-written casual set (11 of 81 names not exact):

- `Forwarded from Gurdeep`, `I think MacKenzie has the keys.`, `Booking for Delacroix`, `RSVP from
  the Singh family`, `Please welcome Ikechukwu Obi` find nothing.
- Ends are wrong: `Grace Okonkwo` gives `Okonkwo`, `Ravi Chandrasekar` gives `Ravi`, `A. J. Whitman`
  and `L. Morin` give the surname only, `Salut Antoine` and `Mme Fortier` take the word before (French
  is no longer a target).

Other lines tried: `liam and harper are here` and `my name is singh` find nothing (lower case);
`Met Nguyen Thi Mai today` gives only `Mai`; `Meet me at Tim Hortons` hides `Hortons`; `Terry Fox
Run` is taken as a name. `Go Leafs go!`, `Happy Victoria Day!`, `the Stanley Cup`, `OFFICE USE ONLY`,
`road trip to Kitchener`, `Johns Hopkins Hospital` and `Sir John A. Macdonald School` are correctly
left alone.

WNUT17 stays low (F1 56.8, neural 59.2): many of its persons are lower-case celebrities, handles and
fictional characters. The neural yardstick is still well ahead on casual lines (95.1 and 89.8).

### Full tables

| set | model | names | found | missed | false | precision | recall | F1 | chars hidden | false /1000 words | unseen names | unseen recall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test 2,000 | word list only | 2003 | 1259 | 744 | 763 | 62.3% | 62.9% | 62.6% | 70.2% | 3.05 | 220 | 30.9% |
| test 2,000 | word list + capital | 2003 | 1311 | 692 | 606 | 68.4% | 65.5% | 66.9% | 72.2% | 2.42 | 220 | 30.9% |
| test 2,000 | neural yardstick | 2003 | 1969 | 34 | 19 | 99.0% | 98.3% | 98.7% | 98.6% | 0.08 | 220 | 95.9% |
| test 2,000 | tagger, round 1 | 2003 | 1854 | 149 | 48 | 97.5% | 92.6% | 95.0% | 94.0% | 0.19 | 220 | 74.1% |
| test 2,000 | tagger, round 2 | 2003 | 1872 | 131 | 54 | 97.2% | 93.5% | 95.3% | 94.5% | 0.22 | 220 | 82.7% |
| test 2,000 | **tagger, round 3** | 2003 | 1875 | 128 | 66 | 96.6% | 93.6% | 95.1% | 94.4% | 0.26 | 220 | 87.7% |
| test wrapped | word list only | 2056 | 1309 | 747 | 753 | 63.5% | 63.7% | 63.6% | 70.3% | 3.01 | 240 | 30.0% |
| test wrapped | word list + capital | 2056 | 1362 | 694 | 599 | 69.5% | 66.2% | 67.8% | 72.2% | 2.40 | 240 | 30.0% |
| test wrapped | neural yardstick | 2056 | 1988 | 68 | 35 | 98.3% | 96.7% | 97.5% | 97.5% | 0.14 | 240 | 92.9% |
| test wrapped | tagger, round 1 | 2056 | 1868 | 188 | 56 | 97.1% | 90.9% | 93.9% | 92.6% | 0.22 | 240 | 67.9% |
| test wrapped | tagger, round 2 | 2056 | 1889 | 167 | 62 | 96.8% | 91.9% | 94.3% | 93.3% | 0.25 | 240 | 76.7% |
| test wrapped | **tagger, round 3** | 2056 | 1905 | 151 | 81 | 95.9% | 92.7% | 94.3% | 93.6% | 0.32 | 240 | 82.5% |
| Canadian held | word list only | 636 | 304 | 332 | 341 | 47.1% | 47.8% | 47.5% | 57.2% | 50.63 | 182 | 22.5% |
| Canadian held | word list + capital | 636 | 315 | 321 | 343 | 47.9% | 49.5% | 48.7% | 58.8% | 50.93 | 182 | 22.5% |
| Canadian held | neural yardstick | 636 | 545 | 91 | 95 | 85.2% | 85.7% | 85.4% | 88.9% | 14.11 | 182 | 69.2% |
| Canadian held | tagger, round 1 | 636 | 447 | 189 | 115 | 79.5% | 70.3% | 74.6% | 77.9% | 17.07 | 182 | 44.0% |
| Canadian held | tagger, round 2 | 636 | 486 | 150 | 131 | 78.8% | 76.4% | 77.6% | 78.8% | 19.45 | 182 | 51.6% |
| Canadian held | **tagger, round 3** | 636 | 524 | 112 | 110 | 82.6% | 82.4% | 82.5% | 85.7% | 16.33 | 182 | 72.0% |
| Canadian feed | word list only | 636 | 564 | 72 | 226 | 71.4% | 88.7% | 79.1% | 93.0% | 33.56 | 191 | 100.0% |
| Canadian feed | word list + capital | 636 | 586 | 50 | 219 | 72.8% | 92.1% | 81.3% | 94.8% | 32.52 | 191 | 100.0% |
| Canadian feed | neural yardstick | 636 | 620 | 16 | 79 | 88.7% | 97.5% | 92.9% | 99.7% | 11.73 | 191 | 97.9% |
| Canadian feed | tagger, round 1 | 636 | 550 | 86 | 125 | 81.5% | 86.5% | 83.9% | 97.2% | 18.56 | 191 | 82.7% |
| Canadian feed | tagger, round 2 | 636 | 590 | 46 | 146 | 80.2% | 92.8% | 86.0% | 97.3% | 21.68 | 191 | 93.7% |
| Canadian feed | **tagger, round 3** | 636 | 578 | 58 | 134 | 81.2% | 90.9% | 85.8% | 96.3% | 19.90 | 191 | 90.1% |
| casual, hand-written | word list only | 81 | 50 | 31 | 21 | 70.4% | 61.7% | 65.8% | 70.0% | 23.78 | 15 | 66.7% |
| casual, hand-written | word list + capital | 81 | 52 | 29 | 16 | 76.5% | 64.2% | 69.8% | 70.4% | 18.12 | 15 | 73.3% |
| casual, hand-written | neural yardstick | 81 | 78 | 3 | 5 | 94.0% | 96.3% | 95.1% | 97.7% | 5.66 | 15 | 86.7% |
| casual, hand-written | tagger, round 1 | 81 | 51 | 30 | 8 | 86.4% | 63.0% | 72.9% | 75.6% | 9.06 | 15 | 46.7% |
| casual, hand-written | tagger, round 2 | 81 | 55 | 26 | 8 | 87.3% | 67.9% | 76.4% | 82.4% | 9.06 | 15 | 46.7% |
| casual, hand-written | **tagger, round 3** | 81 | 70 | 11 | 6 | 92.1% | 86.4% | 89.2% | 90.3% | 6.80 | 15 | 73.3% |
| casual, held templates | word list only | 1532 | 805 | 727 | 592 | 57.6% | 52.5% | 55.0% | 62.8% | 42.92 | 399 | 51.4% |
| casual, held templates | word list + capital | 1532 | 834 | 698 | 559 | 59.9% | 54.4% | 57.0% | 61.3% | 40.53 | 399 | 48.4% |
| casual, held templates | neural yardstick | 1532 | 1378 | 154 | 160 | 89.6% | 89.9% | 89.8% | 92.4% | 11.60 | 399 | 85.5% |
| casual, held templates | tagger, round 1 | 1532 | 829 | 703 | 303 | 73.2% | 54.1% | 62.2% | 64.6% | 21.97 | 399 | 39.3% |
| casual, held templates | tagger, round 2 | 1532 | 928 | 604 | 355 | 72.3% | 60.6% | 65.9% | 71.4% | 25.74 | 399 | 47.4% |
| casual, held templates | **tagger, round 3** | 1532 | 1173 | 359 | 187 | 86.2% | 76.6% | 81.1% | 82.5% | 13.56 | 399 | 73.4% |
| WNUT17 dev | word list only | 467 | 193 | 274 | 148 | 56.6% | 41.3% | 47.8% | 42.9% | 10.89 | 163 | 21.5% |
| WNUT17 dev | word list + capital | 467 | 162 | 305 | 85 | 65.6% | 34.7% | 45.4% | 34.8% | 6.25 | 163 | 15.3% |
| WNUT17 dev | neural yardstick | 467 | 223 | 244 | 63 | 78.0% | 47.8% | 59.2% | 47.4% | 4.63 | 163 | 34.4% |
| WNUT17 dev | tagger, round 1 | 467 | 162 | 305 | 46 | 77.9% | 34.7% | 48.0% | 36.8% | 3.38 | 163 | 12.9% |
| WNUT17 dev | tagger, round 2 | 467 | 162 | 305 | 83 | 66.1% | 34.7% | 45.5% | 38.3% | 6.11 | 163 | 14.7% |
| WNUT17 dev | **tagger, round 3** | 467 | 215 | 252 | 75 | 74.1% | 46.0% | 56.8% | 47.2% | 5.52 | 163 | 25.8% |
| Gretel validation | word list only | 2201 | 1338 | 863 | 2397 | 35.8% | 60.8% | 45.1% | 78.2% | 17.88 | 160 | 28.7% |
| Gretel validation | word list + capital | 2201 | 1399 | 802 | 2110 | 39.9% | 63.6% | 49.0% | 79.8% | 15.74 | 160 | 28.7% |
| Gretel validation | neural yardstick | 2201 | 2134 | 67 | 149 | 93.5% | 97.0% | 95.2% | 98.6% | 1.11 | 160 | 91.2% |
| Gretel validation | tagger, round 1 | 2201 | 1589 | 612 | 719 | 68.8% | 72.2% | 70.5% | 81.0% | 5.36 | 160 | 31.2% |
| Gretel validation | tagger, round 2 | 2201 | 1807 | 394 | 691 | 72.3% | 82.1% | 76.9% | 87.5% | 5.16 | 160 | 42.5% |
| Gretel validation | **tagger, round 3** | 2201 | 2061 | 140 | 282 | 88.0% | 93.6% | 90.7% | 96.4% | 2.10 | 160 | 82.5% |
| dev | word list only | 3288 | 2543 | 745 | 1465 | 63.4% | 77.3% | 69.7% | 83.4% | 2.14 | 47 | 19.1% |
| dev | word list + capital | 3288 | 2582 | 706 | 1000 | 72.1% | 78.5% | 75.2% | 84.3% | 1.46 | 47 | 19.1% |
| dev | neural yardstick | 3288 | 3219 | 69 | 77 | 97.7% | 97.9% | 97.8% | 98.5% | 0.11 | 47 | 80.9% |
| dev | tagger, round 1 | 3288 | 3151 | 137 | 136 | 95.9% | 95.8% | 95.8% | 96.9% | 0.20 | 47 | 53.2% |
| dev | tagger, round 2 | 3288 | 3167 | 121 | 190 | 94.3% | 96.3% | 95.3% | 97.4% | 0.28 | 47 | 68.1% |
| dev | **tagger, round 3** | 3288 | 3183 | 105 | 208 | 93.9% | 96.8% | 95.3% | 97.6% | 0.30 | 47 | 70.2% |
| dev wrapped | word list only | 3412 | 2656 | 756 | 1452 | 64.7% | 77.8% | 70.6% | 83.4% | 2.12 | 53 | 20.8% |
| dev wrapped | word list + capital | 3412 | 2695 | 717 | 981 | 73.3% | 79.0% | 76.0% | 84.4% | 1.43 | 53 | 20.8% |
| dev wrapped | neural yardstick | 3412 | 3322 | 90 | 119 | 96.5% | 97.4% | 97.0% | 98.3% | 0.17 | 53 | 75.5% |
| dev wrapped | tagger, round 1 | 3412 | 3234 | 178 | 160 | 95.3% | 94.8% | 95.0% | 96.0% | 0.23 | 53 | 47.2% |
| dev wrapped | tagger, round 2 | 3412 | 3248 | 164 | 216 | 93.8% | 95.2% | 94.5% | 96.5% | 0.31 | 53 | 60.4% |
| dev wrapped | **tagger, round 3** | 3412 | 3263 | 149 | 260 | 92.6% | 95.6% | 94.1% | 96.8% | 0.38 | 53 | 64.2% |
| dev_us | word list only | 3580 | 2174 | 1406 | 1575 | 58.0% | 60.7% | 59.3% | 69.8% | 2.32 | 321 | 34.0% |
| dev_us | word list + capital | 3580 | 2254 | 1326 | 1257 | 64.2% | 63.0% | 63.6% | 71.6% | 1.85 | 321 | 34.0% |
| dev_us | neural yardstick | 3580 | 3468 | 112 | 70 | 98.0% | 96.9% | 97.4% | 97.8% | 0.10 | 321 | 94.7% |
| dev_us | tagger, round 1 | 3580 | 3261 | 319 | 88 | 97.4% | 91.1% | 94.1% | 93.2% | 0.13 | 321 | 72.9% |
| dev_us | tagger, round 2 | 3580 | 3298 | 282 | 135 | 96.1% | 92.1% | 94.1% | 93.8% | 0.20 | 321 | 79.1% |
| dev_us | **tagger, round 3** | 3580 | 3327 | 253 | 130 | 96.2% | 92.9% | 94.6% | 94.0% | 0.19 | 321 | 85.7% |
| dev_us wrapped | word list only | 3692 | 2278 | 1414 | 1551 | 59.5% | 61.7% | 60.6% | 69.9% | 2.28 | 370 | 32.4% |
| dev_us wrapped | word list + capital | 3692 | 2358 | 1334 | 1236 | 65.6% | 63.9% | 64.7% | 71.7% | 1.82 | 370 | 32.4% |
| dev_us wrapped | neural yardstick | 3692 | 3530 | 162 | 105 | 97.1% | 95.6% | 96.4% | 96.7% | 0.15 | 370 | 89.2% |
| dev_us wrapped | tagger, round 1 | 3692 | 3301 | 391 | 109 | 96.8% | 89.4% | 93.0% | 92.0% | 0.16 | 370 | 64.3% |
| dev_us wrapped | tagger, round 2 | 3692 | 3343 | 349 | 166 | 95.3% | 90.5% | 92.8% | 92.7% | 0.24 | 370 | 70.3% |
| dev_us wrapped | **tagger, round 3** | 3692 | 3373 | 319 | 178 | 95.0% | 91.4% | 93.1% | 93.0% | 0.26 | 370 | 78.6% |

### Departures and things not verified

- `train/` imports `pii_font` from a copy in `build/names/round3/src` (with the published oracle), so
  that other work in `src/` could not change a run. `build/names/round3/run.py` does this.
- The model was rebuilt from empty caches with another hash seed and was byte-identical.
- That needs the oracle of the time, kept as `train/oracle_round3.py`: with `NAMES_ORACLE=round3`,
  `train.learn` gives the shipped file (repeated on 2026-12-25). With the current oracle it gives
  another model of the same size, with a mean of 80.8% on the development sets in place of 82.5%
  (casual_hand 83.7% in place of 89.2%). So a small change of the rules moves the casual scores by
  several points, and the best of many settings looks better there than it is.
- The font and `names.py` agree (the font tests, both shapers, all 0 mismatches).
- Shaping time with 58 classes and 1,000 rules is checked only by the existing test limits.
- Gretel labels are still noisy after cleaning: many of the "false alarms" on Gretel validation that
  were read are real names without a label. Gretel validation was filtered the same way as training
  (4,832 of 5,000 kept), so its score is a little kinder than on the whole file.
- WNUT17 text is rebuilt from tokens, so its spacing is not exactly the original.
- The everyday set of the competing font was not available here; the 2,000 test rows are the only
  shared ground.

## Commands (round 3)

    PYTHONPATH=src:. .venv/bin/python -m train.learn       # word list, classes, 1,000 rules (about 5 min)
    PYTHONPATH=src:. .venv/bin/python -m train.neural      # yardstick on the same text
    PYTHONPATH=src:. .venv/bin/python -m train.evaluate    # development sets; --final: test and Canadian held
    PYTHONPATH=src:. .venv/bin/python -m train.sources     # counts and samples of the added data sets
    PYTHONPATH=src .venv/bin/python -m unittest discover -s tests

Put `NAMES_ORACLE=round3` in front of `train.learn` to get the shipped model exactly.
`train.learn` overwrites `src/pii_font/names_model.json` unless `--no-ship` is given. The caches in
the work folder (`build/names`, or `NAMES_WORK`: `corpus2-all.pkl`, `augment.pkl`) are not rebuilt
when code or data change: delete them after editing tokenisation, the oracle,
`train/augment.py`, `train/templates.py`, `train/sources.py` or a name list.

**Adding a source.** A text set: a function in `train/sources.py` returning `(text, spans)` rows,
entered in `TRAIN` and, if it has a development split, in `DEV`. A name list: a function in
`train/data.py` returning `{folded word: count}`, entered in `FIRST_LISTS` or `LAST_LISTS` with the
count that stands for one percent of people.

---

# Earlier rounds

As written at the time.

## Round 2: context and everyday sentences

The shipped model is now the round 2 one. On the report set it has **precision 97.1%, recall 93.4%,
F1 95.2%** (round 1: 97.6 / 92.6 / 95.0). Recall on names that never occur in the training rows
rose from 74.2% to **82.5%**. The Canadian held-out half rose from F1 74.8% to **77.6%**, still
below 88%, and the new everyday set is at **76.4%** (round 1: 72.9%).

What changed:

1. **`* _ \`` and the soft hyphen are skipped** like spaces (`names.SKIPPED`), so `**Name:** X`
   reads like `Name: X`. A skipped character inside a name ends the span.
2. **Replaced names**: 30% of training documents are added a second time with the labelled names
   replaced (same name, same replacement within a document).
3. **Everyday lines**: 10,000 lines from our own templates, half with names (about 0.5% of the
   training tokens).
4. **600 rules** instead of 800.

The word list and classes are still built from the real rows only. The made-up text trains the rules
and the starting flags. So the model file keeps its format, and rare injected names reach the rules
as unlisted words.

The test file and the Canadian set were scored once in this round (`train.evaluate --final`, 19:33;
`build/names/final-runs.log` has one line per round). Their errors were not read and nothing was
changed afterwards. The everyday set was written before the training templates and was not used for
any choice.

### Report sets

"Wrapped": wrapped at random widths of 30 to 100 characters, expected names cut at the line breaks.
"Unseen": no word of the name occurs in the training rows. The neural yardstick was retrained on the
round 2 training text.

| set | model | names | found | missed | false | precision | recall | F1 | chars hidden | false /1000 words | unseen names | unseen recall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| test 2,000 | word list only | 2003 | 1204 | 799 | 814 | 59.7% | 60.1% | 59.9% | 67.8% | 3.25 | 217 | 18.0% |
| test 2,000 | word list + capital | 2003 | 1246 | 757 | 660 | 65.4% | 62.2% | 63.8% | 69.5% | 2.64 | 217 | 18.0% |
| test 2,000 | neural yardstick | 2003 | 1963 | 40 | 19 | 99.0% | 98.0% | 98.5% | 98.3% | 0.08 | 217 | 94.9% |
| test 2,000 | tagger, round 1 | 2003 | 1854 | 149 | 46 | 97.6% | 92.6% | 95.0% | 94.0% | 0.18 | 217 | 74.2% |
| test 2,000 | **tagger, round 2** | 2003 | 1871 | 132 | 55 | 97.1% | 93.4% | 95.2% | 94.4% | 0.22 | 217 | 82.5% |
| test wrapped | word list only | 2056 | 1254 | 802 | 784 | 61.5% | 61.0% | 61.3% | 67.9% | 3.13 | 237 | 16.9% |
| test wrapped | word list + capital | 2056 | 1297 | 759 | 631 | 67.3% | 63.1% | 65.1% | 69.6% | 2.52 | 237 | 16.9% |
| test wrapped | neural yardstick | 2056 | 1979 | 77 | 32 | 98.4% | 96.3% | 97.3% | 96.9% | 0.13 | 237 | 91.6% |
| test wrapped | tagger, round 1 | 2056 | 1868 | 188 | 52 | 97.3% | 90.9% | 94.0% | 92.6% | 0.21 | 237 | 67.9% |
| test wrapped | **tagger, round 2** | 2056 | 1888 | 168 | 61 | 96.9% | 91.8% | 94.3% | 93.2% | 0.24 | 237 | 76.4% |
| Canadian feed | word list only | 636 | 535 | 101 | 241 | 68.9% | 84.1% | 75.8% | 89.8% | 35.79 | 183 | 100.0% |
| Canadian feed | word list + capital | 636 | 564 | 72 | 245 | 69.7% | 88.7% | 78.1% | 92.2% | 36.38 | 183 | 100.0% |
| Canadian feed | neural yardstick | 636 | 614 | 22 | 88 | 87.5% | 96.5% | 91.8% | 99.8% | 13.07 | 183 | 96.7% |
| Canadian feed | tagger, round 1 | 636 | 550 | 86 | 125 | 81.5% | 86.5% | 83.9% | 97.2% | 18.56 | 183 | 83.6% |
| Canadian feed | **tagger, round 2** | 636 | 590 | 46 | 146 | 80.2% | 92.8% | 86.0% | 97.3% | 21.68 | 183 | 94.5% |
| Canadian held | word list only | 636 | 229 | 407 | 340 | 40.2% | 36.0% | 38.0% | 46.4% | 50.48 | 182 | 12.1% |
| Canadian held | word list + capital | 636 | 235 | 401 | 357 | 39.7% | 36.9% | 38.3% | 47.3% | 53.01 | 182 | 12.1% |
| Canadian held | neural yardstick | 636 | 507 | 129 | 83 | 85.9% | 79.7% | 82.7% | 81.7% | 12.32 | 182 | 62.1% |
| Canadian held | tagger, round 1 | 636 | 447 | 189 | 112 | 80.0% | 70.3% | 74.8% | 77.9% | 16.63 | 182 | 44.0% |
| Canadian held | **tagger, round 2** | 636 | 486 | 150 | 131 | 78.8% | 76.4% | 77.6% | 78.8% | 19.45 | 182 | 51.6% |
| everyday | word list only | 81 | 47 | 34 | 19 | 71.2% | 58.0% | 63.9% | 65.1% | 21.52 | 15 | 53.3% |
| everyday | word list + capital | 81 | 48 | 33 | 18 | 72.7% | 59.3% | 65.3% | 66.3% | 20.39 | 15 | 53.3% |
| everyday | neural yardstick | 81 | 63 | 18 | 5 | 92.6% | 77.8% | 84.6% | 88.1% | 5.66 | 15 | 53.3% |
| everyday | tagger, round 1 | 81 | 51 | 30 | 8 | 86.4% | 63.0% | 72.9% | 75.6% | 9.06 | 15 | 46.7% |
| everyday | **tagger, round 2** | 81 | 55 | 26 | 8 | 87.3% | 67.9% | 76.4% | 82.4% | 9.06 | 15 | 46.7% |

The everyday set (`train/everyday_test.py`) has 79 lines with names and 79 without. It is small (81
names), so one name is 1.2 points of recall. On it the tagger raised **no false alarm on a line
without a name**; all 8 false alarms are names with wrong ends.

### Development sets

| set | model | names | found | missed | false | precision | recall | F1 | chars hidden | false /1000 words | unseen names | unseen recall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | word list only | 3288 | 2569 | 719 | 1439 | 64.1% | 78.1% | 70.4% | 84.4% | 2.10 | 47 | 10.6% |
| dev | word list + capital | 3288 | 2592 | 696 | 991 | 72.3% | 78.8% | 75.4% | 85.0% | 1.44 | 47 | 10.6% |
| dev | neural yardstick | 3288 | 3219 | 69 | 83 | 97.5% | 97.9% | 97.7% | 98.6% | 0.12 | 47 | 89.4% |
| dev | tagger, round 1 | 3288 | 3151 | 137 | 136 | 95.9% | 95.8% | 95.8% | 96.9% | 0.20 | 47 | 53.2% |
| dev | **tagger, round 2** | 3288 | 3167 | 121 | 188 | 94.4% | 96.3% | 95.3% | 97.4% | 0.27 | 47 | 68.1% |
| dev wrapped | word list only | 3412 | 2686 | 726 | 1406 | 65.6% | 78.7% | 71.6% | 84.5% | 2.05 | 53 | 13.2% |
| dev wrapped | word list + capital | 3412 | 2709 | 703 | 951 | 74.0% | 79.4% | 76.6% | 85.0% | 1.39 | 53 | 13.2% |
| dev wrapped | neural yardstick | 3412 | 3322 | 90 | 120 | 96.5% | 97.4% | 96.9% | 98.3% | 0.17 | 53 | 73.6% |
| dev wrapped | tagger, round 1 | 3412 | 3234 | 178 | 160 | 95.3% | 94.8% | 95.0% | 96.0% | 0.23 | 53 | 47.2% |
| dev wrapped | **tagger, round 2** | 3412 | 3248 | 164 | 214 | 93.8% | 95.2% | 94.5% | 96.5% | 0.31 | 53 | 60.4% |
| dev_us | word list only | 3580 | 2091 | 1489 | 1728 | 54.8% | 58.4% | 56.5% | 67.9% | 2.54 | 312 | 24.7% |
| dev_us | word list + capital | 3580 | 2169 | 1411 | 1406 | 60.7% | 60.6% | 60.6% | 69.5% | 2.07 | 312 | 24.7% |
| dev_us | neural yardstick | 3580 | 3469 | 111 | 52 | 98.5% | 96.9% | 97.7% | 97.4% | 0.08 | 312 | 93.3% |
| dev_us | tagger, round 1 | 3580 | 3258 | 322 | 88 | 97.4% | 91.0% | 94.1% | 93.2% | 0.13 | 312 | 72.1% |
| dev_us | **tagger, round 2** | 3580 | 3298 | 282 | 133 | 96.1% | 92.1% | 94.1% | 93.8% | 0.20 | 312 | 79.5% |
| dev_us wrapped | word list only | 3692 | 2194 | 1498 | 1674 | 56.7% | 59.4% | 58.0% | 67.9% | 2.46 | 359 | 23.4% |
| dev_us wrapped | word list + capital | 3692 | 2272 | 1420 | 1355 | 62.6% | 61.5% | 62.1% | 69.6% | 1.99 | 359 | 23.4% |
| dev_us wrapped | neural yardstick | 3692 | 3534 | 158 | 75 | 97.9% | 95.7% | 96.8% | 96.6% | 0.11 | 359 | 88.0% |
| dev_us wrapped | tagger, round 1 | 3692 | 3299 | 393 | 106 | 96.9% | 89.4% | 93.0% | 92.0% | 0.16 | 359 | 64.1% |
| dev_us wrapped | **tagger, round 2** | 3692 | 3342 | 350 | 162 | 95.4% | 90.5% | 92.9% | 92.7% | 0.24 | 359 | 71.3% |
| template dev | word list only | 2207 | 1022 | 1185 | 931 | 52.3% | 46.3% | 49.1% | 58.4% | 50.30 | 484 | 52.3% |
| template dev | word list + capital | 2207 | 1022 | 1185 | 975 | 51.2% | 46.3% | 48.6% | 56.9% | 52.67 | 484 | 49.2% |
| template dev | neural yardstick | 2207 | 1918 | 289 | 140 | 93.2% | 86.9% | 89.9% | 91.6% | 7.56 | 484 | 83.7% |
| template dev | tagger, round 1 | 2207 | 1328 | 879 | 492 | 73.0% | 60.2% | 66.0% | 70.6% | 26.58 | 484 | 59.9% |
| template dev | **tagger, round 2** | 2207 | 1601 | 606 | 274 | 85.4% | 72.5% | 78.4% | 80.0% | 14.80 | 484 | 70.5% |

The cost of round 2 is on the international `dev` set: F1 down 0.5 (95.8 to 95.3), precision 95.9
to 94.4. `dev_us` F1 is unchanged (94.1) with precision down 1.3 and recall up 1.1.

### How each step was measured

Each row is the step added to the one before, at 800 rules.

| step | dev F1 | dev wrapped F1 | dev_us F1 | dev_us wrapped F1 | dev_us unseen recall | template dev F1 |
|---|---|---|---|---|---|---|
| round 1 | 95.8 | 95.0 | 94.1 | 93.0 | 72.1 | 66.0 |
| + skipped characters | 95.9 | 95.1 | 94.3 | 93.2 | 79.2 | 67.3 |
| + 30% replaced documents | 95.8 | 95.1 | 94.5 | 93.3 | 79.5 | 72.5 |
| + 10,000 everyday lines | 95.4 | 94.5 | 94.3 | 93.1 | 79.5 | 78.5 |

**The rise in unseen-name recall on `dev_us` comes almost entirely from skipping the Markdown
marks**, not from the replaced names. The replaced names and everyday lines show their value on
everyday phrasing (template dev), not on the document sets.

**Template dev** is every fifth everyday template, never trained on (4,000 generated lines). It was
added because the document sets cannot show what everyday lines do. It is an easy-to-bias measure:
we wrote both the training and the held-back templates.

**Skipped character inside a name** (30% replaced, no everyday lines; F1):

| behaviour | dev | dev wrapped | dev_us | dev_us wrapped |
|---|---|---|---|---|
| ends the span (shipped) | 95.78 | 95.05 | 94.46 | 93.33 |
| removed from the gap first | 95.78 | 95.05 | 94.46 | 93.33 |
| counts as a space, runs collapsed | 95.87 | 95.13 | 94.49 | 93.34 |

Joining across would gain at most 0.09 and would need the font to highlight runs of marks and spaces.

### Choosing the shares

At 800 rules, every fifth template held back. Constraints: `dev_us` F1 no more than 0.5 below round 1
(floor 93.6), more unseen recall, under 0.4 false alarms per 1,000 words.

| replaced | everyday lines | template dev F1 | dev F1 | dev_us F1 | dev_us wrapped F1 | dev_us unseen | dev false/1000 | dev wrapped false/1000 |
|---|---|---|---|---|---|---|---|---|
| 0% | 0 | 67.3 | 95.9 | 94.3 | 93.2 | 79.2 | 0.22 | 0.25 |
| 0% | 10,000 | 74.4 | 95.7 | 94.3 | 93.1 | 79.8 | 0.24 | 0.28 |
| 0% | 40,000 | 75.7 | 95.3 | 93.9 | 92.6 | 79.5 | 0.27 | 0.33 |
| 0% | 120,000 | 78.5 | 94.1 | 92.9 | 91.2 | 78.2 | 0.39 | 0.48 |
| 30% | 0 | 72.5 | 95.8 | 94.5 | 93.3 | 79.5 | 0.25 | 0.28 |
| 30% | 10,000 | 78.5 | 95.4 | 94.3 | 93.1 | 79.5 | 0.28 | 0.31 |
| 30% | 40,000 | 76.4 | 95.1 | 93.7 | 92.6 | 79.8 | 0.29 | 0.35 |
| 30% | 120,000 | 77.2 | 94.2 | 93.4 | 91.9 | 79.8 | 0.39 | 0.48 |
| 60% | 0 | 75.5 | 95.0 | 94.3 | 93.2 | 80.8 | 0.31 | 0.35 |
| 60% | 10,000 | 78.5 | 94.9 | 94.2 | 93.1 | 80.8 | 0.32 | 0.36 |
| 60% | 40,000 | 77.4 | 94.5 | 93.7 | 92.5 | 80.4 | 0.36 | 0.43 |
| 60% | 120,000 | 78.5 | 94.0 | 93.2 | 91.8 | 81.1 | 0.41 | 0.49 |

30% and 10,000 lines ties for the best template dev F1 and costs the least on the document sets
among those that do. 120,000 lines breaks the false-alarm or F1 limit. Template dev F1 differences
of a point or two are noise.

### Choosing the rule count (30%, 10,000 lines)

| rules | bytes | dev F1 | dev wrapped F1 | dev_us F1 | dev_us wrapped F1 | template dev F1 |
|---|---|---|---|---|---|---|
| 200 | 102,500 | 94.71 | 94.08 | 93.61 | 92.39 | 77.30 |
| 300 | 105,000 | 94.94 | 94.25 | 93.74 | 92.57 | 76.53 |
| 400 | 107,500 | 95.15 | 94.38 | 93.93 | 92.77 | 77.00 |
| 500 | 110,000 | 95.32 | 94.49 | 94.08 | 92.91 | 77.87 |
| 600 | 112,500 | 95.35 | 94.50 | 94.08 | 92.88 | 78.44 |
| 700 | 115,000 | 95.41 | 94.58 | 94.26 | 93.06 | 78.41 |
| 800 | 117,500 | 95.38 | 94.55 | 94.28 | 93.06 | 78.46 |

600 is the smallest within 0.2 of the best on all five. 500 is within 0.2 on the document sets but
0.6 behind on template dev.

### Size

20,000 words, 32 classes, 300 endings, 600 rules: an estimated **112,500 bytes** (round 1: 117,500).
`names_model.json` is 172 KB (74 KB gzipped).

### What still fails

Probe lines:

| line | round 2 finds |
|---|---|
| `Will Smith called` | `Will Smith` |
| `Sophie O'Brien and Nguyen Van An` | `Sophie O'Brien`, `Nguyen Van An` |
| `- **Last Name:** Zorbek` | `Zorbek` |
| `My name is Harris.` | nothing |
| `Name: Harris` | nothing |
| `My name is Zorbek.` | nothing |

The last three have the same shapes as training templates. A lone surname or unknown word with little
around it is still left alone.

On the everyday set (26 of 81 names not found exactly):

- **A word before the name is swallowed**: `hey Priyanka`, `Salut Antoine`, `Aunt Josephine`,
  `Coach Ramirez`, `Mme Fortier`.
- **A lone ordinary-word name is missed**: `Will`, `Bill`, `Grant`, `Sunny`, `Summer`, `Jun`.
- **A lone first name after short or unusual context**: `Your driver Mustafa`, `Forwarded from
  Gurdeep`, `I think MacKenzie has the keys.`, `Text Zoë`, `good morning sam`.
- **Some full names are missed or cut**: `Ikechukwu Obi`, `Nguyen Thi Mai`, `Singh Gill` without
  `Harpreet`, `Whitman` without `A. J.`.

On template dev, names in all lower or all upper case and short forms such as `1:1 Alma / Jason` are
often missed, and `Rose` in `Rose gold` and `Baker` in `Baker's dozen` are taken as names.

The neural yardstick is well ahead on everyday lines (template dev 89.9 against 78.4, everyday 84.6
against 76.4), so the gap is in what 600 window-of-three rules over 32 classes can express, or in
how they are learned, more than in the one-line limit.

## Commands

    export PYTHONPATH=src:.
    .venv/bin/python -m train.learn                # word list, endings, 600 rules; writes src/pii_font/names_model.json (about 5 min)
    .venv/bin/python -m train.neural               # yardstick, 3 epochs on mps (about 12 min)
    .venv/bin/python -m train.evaluate             # development sets, all systems
    .venv/bin/python -m train.evaluate --final     # test rows, Canadian and everyday sets
    .venv/bin/python -m train.shares 0:0 30:10     # replaced % : everyday thousands; "table" prints
    .venv/bin/python -m train.augment              # prints sample made-up lines
    .venv/bin/python -m train.errors dev_us 110    # error sample
    .venv/bin/python -m train.limits               # limit variants
    .venv/bin/python -m unittest tests.test_names

The caches `build/names/corpus2-all.pkl` and `augment.pkl` are not rebuilt when the code changes:
delete them after editing tokenisation or `train/augment.py`. The "tagger, round 1" rows need the
copy of the first code and model in `build/names/round1/`, which is not in git.

## The data, and one change to the development sets

The training file holds 50,000 US documents and then 50,000 international ones. The development set
of `docs/NAMES.md` (the last 5,000 rows) is therefore **all international**, while the report set
(first 2,000 test rows) is all US. A second development set, `dev_us` (training rows 45,000 to
49,999), was also held out. That leaves 90,000 training documents, plus a wrapped copy of 30% of
them.

Made-up names come from the census and Québec lists and the feed half of the Canadian names. No word
of the held-out half is drawn. The everyday templates differ from those of both report sets (checked
by a unit test).

Our scoring counts 2,003 expected names in the 2,000 test rows. Cloaked published 1,698 found, 86
missed and 389 false alarms of 1,784 names, and we do not know why the counts differ, so the two are
not directly comparable.

## What the limits cost (measured in round 1)

One run per row, everything else as in round 1 (800 rules, old tokens, no made-up text).

| variant | bytes | dev F1 | dev_us P | dev_us R | dev_us F1 | dev_us unseen recall |
|---|---|---|---|---|---|---|
| **round 1** | 117,500 | 95.8% | 97.4% | 91.0% | 94.1% | 72.1% |
| 200 rules | 102,500 | 95.3% | 96.9% | 90.6% | 93.6% | 70.8% |
| 400 rules | 107,500 | 95.8% | 97.3% | 91.0% | 94.1% | 72.1% |
| 831 rules (learner stops) | 118,275 | 95.8% | 97.5% | 91.1% | 94.2% | 72.1% |
| 16 classes | 114,750 | 95.7% | 96.9% | 90.6% | 93.7% | 71.8% |
| 64 classes | 117,500 | 95.6% | 96.6% | 91.7% | 94.1% | 72.1% |
| 10,000 words | 72,500 | 93.6% | 97.2% | 88.6% | 92.7% | 61.2% |
| 40,000 words | 207,475 | 96.1% | 96.8% | 91.2% | 93.9% | 73.4% |
| no endings | 108,125 | 95.6% | 97.0% | 90.6% | 93.7% | 66.7% |
| 100 endings | 112,500 | 95.4% | 96.9% | 91.3% | 94.0% | 72.4% |
| 600 endings | 125,000 | 95.7% | 97.0% | 91.2% | 94.0% | 73.1% |
| window of 2 | 116,675 | 94.8% | 96.6% | 90.0% | 93.2% | 65.7% |
| window of 4 | 117,500 | 96.1% | 97.3% | 91.1% | 94.1% | 72.1% |

No limit costs much: more words, rules, classes, endings or window would not close the gap to the
neural yardstick. 400 rules would do as well as 800.

Other things measured (not shipped):

| variant | dev F1 | dev_us P | dev_us R | dev_us F1 | dev_us unseen recall |
|---|---|---|---|---|---|
| 10,000 of 20,000 words from training | 95.4% | 96.8% | 90.9% | 93.7% | 72.8% |
| 16,000 of 20,000 words from training | 95.6% | 97.3% | 89.9% | 93.4% | 66.0% |
| no hiding of name words during training | 95.6% | 97.5% | 90.6% | 94.0% | 68.9% |
| 25% of name words hidden (shipped: 8%) | 95.1% | 96.7% | 91.3% | 93.9% | 72.4% |
| trained on US documents only | 69.7% | 95.2% | 93.3% | 94.2% | 81.7% |
| repeated punctuation (`**`) as one token | 95.9% | 97.2% | 91.3% | 94.2% | 71.2% |
| both of the last two | 71.5% | 95.8% | 94.1% | 94.9% | 89.7% |

Training on US documents only trades international accuracy for about 2 to 3 points of US recall and
much better unseen-name recall. That is a product decision (the focus is Canada and the US).

## Round 1 error analysis

100 errors drawn at random from the 410 on `dev_us` (322 missed, 88 false), read and sorted by hand.
The sorting is one reader's judgement.

| # | type | of 100 | examples |
|---|---|---|---|
| 1 | a lone name as the value of a field or table cell, often behind Markdown | 22 | `- **Last Name:** Hayward`, `\| **Last Name** \| Harris \|`, `\| First Name \| Li \|` |
| 2 | a name in running prose not recognised, often a later mention | 21 | `individuals such as Ovidio, with`, `My name is Yuanyuan.`, `please contact Enid Langille` |
| 3 | a name that is also an ordinary word or a place | 12 | `My name is Mark, and`, `That's great, Son.`, `Mr. Do.`, `For example, Austin has` |
| 4 | false alarm: a place in an address or City field | 11 | `**City:** Yorba Linda`, `56 Fm 731, Keller, TX`, `MN ... Winona` |
| 5 | alone at the start of a line | 7 | `Qu Cao`, `Savitri's overall experience`, `Trenten Shier (Customer)` |
| 6 | label noise: the expected "name" is not one | 7 | `[First Name]`, user name `suyapa`, `Cinderella For the last name of the patient`, `- First Name: S` |
| 7 | ALL CAPS names | 6 | `SON HA`, `JANE (a white executive`, `**JOHN DOE**` |
| 8 | label noise: a real name is unlabelled or half labelled | 5 | `Smith v. Jones`, `TABYTHA:`, `Lucy Tierney` with only `Lucy` labelled |
| 9 | right name, wrong ends | 5 | `Joseph P.`, `Jean Piaget` (only `Jean`), `Jan Turner has` |
| 10 | false alarm: another ordinary value | 4 | `**Shape**: Diamond`, `Occupation: Roofer`, `Duration: Eight weeks` |

**Label noise** (types 6 and 8, and some of 9) is about 12 to 15 of 100 errors. Removing it would
move recall and precision by at most about one point on `dev_us`.

Seen by probing the shipped model with single lines:

- `- Last Name: Zorbek` is found, but `- **Last Name:** Zorbek` is not: `**` and `:` fill the window of
  three, so the label is out of reach. Treating a run of one punctuation character as one token helps
  only a little overall (table above).
- A short line with nothing to lean on is often missed even for a common surname: `My name is Harris.`
  and `Name: Harris` give nothing, while `Last Name: Harris` is found.

In the international development set the false alarms are mostly company and place names
(`Mitra Niaga`, `Al Ahmadi`, `Zvolen`) and authors in reference lists.

## Model as built, where it goes beyond or departs from `docs/NAMES.md`

- `dev_us` is an extra development set, so 90,000 documents are trained on, not 95,000.
- Spaces, U+00AD, `*`, `_` and the backtick are not tokens (`names.SKIPPED`).
- Spans: an initial before a surname (`J. Roy`) is joined when the initial itself is tagged. `’` joins
  like `'`, and U+00A0 and U+2011 count as space and hyphen. A skipped `*`, `_`, backtick or soft
  hyphen between two name words ends the span.
- Touching hidden details form one `<PII>` token, as their glyphs cannot be told apart.
- Rules may test "start of line" and "end of line" (in the font: `ignore sub`).
- Quote and dash variants share a token class (`’‘‚` with `'`, `“”„` with `"`, `—` with `–`).
- A rule changes only the name flag of a word (name or not), never its class.
- The learner proposes rules from 273 templates, not every possible window combination.
- Word choice: all feed names, then up to 13,000 training words, then census and Québec names by
  frequency (Québec names need 20 births).

## Not verified

- Soft hyphen inside a word: `names.py` treats it like a space, so `Trem\u00adblay` is two tokens. A
  shaper that hides it and steps over it may see one word in word-level rules. No training or
  development row contains one. The font and the model should be compared on such a line.
- The bytes per rule and shaping time of the compiled font, which this document does not measure.
- The 4.5 bytes per word was measured on census surnames only.
- Why our scoring counts 2,003 names on the report set and Cloaked 1,784.
- All accuracy figures are on synthetic text from one generator, or on our own templates and lines.
