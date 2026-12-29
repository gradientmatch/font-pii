# Names: model design

Finds personal names in one shaped line of text. Trained on data, then compiled to OpenType rules
with no loss: the font must give exactly the same answer as the Python model.

## Why this model

A transformation-based tagger fits a font exactly. Every word starts with a tag from a word list.
Then an ordered list of learned rules changes tags: "change tag A to B when the neighbours have
these tags". One learned rule is one chained context substitution. Rules are learned from errors on
training data, each one chosen because it fixes the most mistakes.

Measured on 2026-12-24 (HarfBuzz and CoreText agree in both):
- Rules can see whole words. Inner letters and spaces are turned into GDEF marks, and rules that
  ignore marks then see one glyph per word (`docs/reference/word_rules_spike.py`).
- A word list costs 1.3 ms per 1,000 words of text at 16,000 words
  (`docs/reference/word_list_spike.py`). In the font a listed word costs about 3.7 bytes of the
  WOFF2 (measured 2026-12-26 by building with every second word left out).

## What the model sees

- **One line only.** Browsers shape each line by itself, so nothing crosses a line break. Training text
  is split at line breaks, and part of it is also wrapped at random widths of 30 to 100 characters.
- Details that `oracle.py` already found become one `<PII>` token each.
- Tokens: a run of letters (A-Z, a-z and the accented letters in the font), a run of digits, or one
  punctuation character. Spaces are dropped. A character outside the font ends the line.
- Nothing else: no position in the document, no document type, no memory of earlier lines.

## Parts

1. **Word list**, at most 20,000 words, ignoring case. Each word has one class out of at most 32. The
   classes come from the training data (how often the word is a first name, a last name, an ordinary
   word, a place, part of a company, or a word that announces a name such as `Dear`, `Dr`, `Patient`).
2. **Shape** of the word: lower, Capitalised, ALL CAPS, one capital letter, mixed. Class and shape
   together give the starting tag.
3. **Endings** for words not in the list: at most 300 endings of 2 to 4 letters, each giving a class.
4. **Context rules**, at most 800, in order. A rule looks at tags from three tokens before to three
   tokens after, tests at most three of them besides the word itself, and may use sets of tags. Within
   one rule, changes are applied left to right and are visible to the tokens that follow, as in GSUB.
5. **Spans.** Words tagged as names that are joined by single spaces, a hyphen or an apostrophe form
   one name. A single capital letter, with or without a dot, between two name words is part of it.
6. **Surname behind a middle initial**, a fixed step after all context rules. In `First M. Last`,
   with or without the dot, the word behind the capital letter is tagged when the word in front of
   the letter is tagged, and that word is capitalised, all capitals or mixed and is either not a
   known word or of a class that starts as a name in that shape. It takes one initial only and goes
   from the start of the line to the end, so `Ann B. Zorbek C. Quell` chains. The word in front must
   not be a single capital letter itself.
7. **Initials**, a fixed step after that one and before the spans are joined. An initial is
   a word of one capital letter followed by a dot. It goes from the end of the line to the start.
   - An initial in front of a word tagged as a name is tagged too, so `J. R. Smith` chains.
   - Two initials in a row also tag the word after them when it is capitalised, all capitals or
     mixed, and is either not a known word or of a class that starts as a name in that shape. One
     initial alone is no evidence: it is as often `Plan B.` or a list letter.
   - Exception to the last point: these pairs are abbreviations far more often than initials, so they
     are no evidence: US, UK, UN, EU, DC, BC, PO, PS, AM, PM, NY, LA, NW, NE, SW, SE, MD, RN, NB, NS,
     NJ, NC, SC, NH, NM, ND, SD, RI, WV, IT, HR, VP, AI, TV, PR, QA, ID, OK, SA, BA, MA, BS, MS, ER
     (`NOT_INITIALS`). The pair is the last two letters before the word, so `U.S.A.` counts as `SA`.
     In front of a word that is a name by itself they are still tagged with it (`U.S. Smith`).
8. **Surname in front of a comma** (`Surname, Given`), a fixed step after the initials and before the
   spans are joined. A word that could be a name (capitalised, all capitals or mixed, and either not
   a known word or of a class that starts as a name in that shape) is tagged when right behind it
   stand a comma, at most one space, and a tagged word that is no single capital letter. Not:
   - when the word is not all capitals and a second tagged name word follows the first
     (`Cordially, Maria Lee`: a sign-off or a place in front of a full name);
   - when the token behind the tagged words that follow (at most three of them are looked over) is
     a word in lower case (`In Zorbek, Maria met him`);
   - when the word in front is a word in lower case (`at Zorbek, Maria`);
   - when the token in front is `@` or `/`: the word is a site or organisation code of a
     directory address (`Lee/NA/Corp@Zorbek, Maria`).
9. **Name in front of a directory address** (`Ysolde Quellmar/NYC/Orvane@Orvane`), a fixed step
   after the one for the comma. An address behind a word is `/`, a code and `/` or `@`, or `/` and
   then a detail (an e-mail address and the like). A detail counts only where the word is tagged
   already or a name stands in front of it: never for a word on its own merit, so
   `Chromium/118.0.0.0` stays as it is. A code is one to three tokens: first a word that is not in
   lower case and no single letter, then such words, single capital letters or `&`, and at its end a
   word. The word in front of the address is a name when it is tagged already, or when it is
   capitalised or mixed and one of two holds. Either the word in front of it, with one initial
   stepped over, is tagged or could be a name (as in part 8): then any address will do. Or the word
   itself could be a name and the address is a sure one: the first word of the code is in capitals
   (`Quellmar/NYC/Orvane`), or `@` stands behind the code (`Quellmar/Orvane@Halden`), or behind the
   code stand `/`, a second code and `@` (`Quellmar/Legal/Orvane@Orvane`). Not when `/` or `@`
   stands in front of the word (`Web/Zorbek/NYC/Orvane`). Up to two words in front of it that are
   tagged or could be names belong to the name too, and in front of each of these words one initial,
   with or without the dot (`Dana R. Lee/TOR/Halden`).
   - **The line ends inside the name** (`Dana Lee/TOR/Halden@Halden, Ysolde`, the surname stands on
     the next line). Behind the last comma of the line stand one or two words, then at most one
     initial, and nothing else; at most one space follows the comma. The first word is capitalised
     or mixed and is tagged or could be a name; the second is tagged or could be one, or is a single
     capital letter. In front of the comma stands a code with `/` or `@` in front of it (here any
     one to three words not in lower case and `&`). All the words behind the comma are tagged.
10. **List with `;`** (`To: Okonjo, Helen; Stock, Maria; Quellmar, Ysolde A.`), the last fixed step.
    An item is a surname, a comma with at most one space, and a given name, then at most one
    initial. Both words are not in lower case and no single letters; the given name is tagged or
    could be a name, the surname may be any such word (`Stock`). A `;` stands on one side of the
    item, and on the other `;`, `:` or the start of the line (in front), or `;` or the end of the
    line (behind). All of the item is tagged.
    A given name is sure when it is tagged, or is a known word that could be a name. An item whose
    given name is a word not known (`Apples, Oranges; Pears, Plums`) is tagged only when a neighbour
    vouches for it: the word in front of the `;` in front of it is tagged (a dot behind a tagged
    initial is stepped over), or the item behind its `;` has a word not in lower case, a comma and a
    sure given name. The step goes from left to right, so a tagged item vouches for the next one.

Size budget for all of this in the WOFF2: 150 KB, so the whole font stays under 190 KB.

## Data

In `data/`, not in git. Checksums in `data/SHA256SUMS`.
- `nemotron-pii` (NVIDIA, CC BY 4.0): text with labelled spans. `first_name` and `last_name` are names.
- `quebec-first-names` (Retraite Québec, CC BY 4.0): first names with yearly counts, upper case.
- `census-1990` (US Census Bureau): first and last names with frequencies.

Development set: the last 5,000 rows of the training file, never trained on. **The test file is only
for final scoring.** No list, class, rule or threshold may be chosen from it.

## Legal and business text

The font is for business and legal documents. Besides the data above, the rules and starting flags
learn from our own legal and business lines (`LEGAL_WITH` and `LEGAL_WITHOUT` in
`train/templates.py`, every fifth held back) and from two sources (`train/legal.py`):

- `tab-train` (Text Anonymization Benchmark, training part, MIT, Norsk Regnesentral; Pilán, Lison,
  Øvrelid, Papadopoulou, Sánchez and Batet, 2022): judgments of a European court. A name is a
  `PERSON` mention with a leading `Mr`, `Mrs`, `Ms`, `Miss`, `Dr`, `Prof`, `Sir`, `Judge` or
  `Justice` taken off; a pseudonym of one letter and initials alone are neither a name nor a wrong
  mark. One row per `doc_id`. Training also uses a copy with US and Canadian names in place of the
  labelled ones. Lines with a pseudonym or ` v. ` are left out, and
  so are lines where a name starts with an initial (`Mr S. Kaya`): they taught the rules to take
  `U.S.` in front of a capital word for part of a name. The word list and classes do not
  count this text: its people are not the font's target population.
- `cuad` (CUAD v1, CC BY 4.0, The Atticus Project): 510 US commercial contracts, without labels for
  people. Lines that hold no person are used, and these do count for the word list and classes.
  A line is taken to hold none if:
  1. it has no signature label (`By:`, `Name:`, `/s/`, `Signed`, `Signature`, `Witness`, `Attn`,
     `Attention`, `Notary`), no honorific, not the word "individual" or "residing", and no initial
     in front of a capitalised word;
  2. none of its capitalised words is a given name of the name lists (200 births, or in the 1990
     census), unless the word is one of the contract's own defined terms (`(the "Distributor")`,
     `"Licensee" means`), or a word the training contracts write in lower case at least as often as
     with a capital that does not stand right in front of a capitalised surname.

  These rules are not proof: a person named only by surname can slip through, and did: the training
  text held lines such as `Surname shall deliver` as lines without a person. The last step of
  training therefore uses contract lines that know their document (below).

**Contract lines that know their document** (`train/contracts.py`). CUAD has no labels for people,
but a second opinion (`bench/second_opinion.py`, docs below) marked the names of the training
contracts, 318 of them. The 90 contracts that are read for the development measure are left out of
these lines, with and without a person. The rule that carries a surname through its contract:

- A *person* is a marked name with a score of 0.5 or more and no digit; a name the marks call a
  company more often than a person in that contract is left out, and so is one that holds a company
  word (`Inc`, `LLC`, `Ltd`, `Corp`, `LLP`, ...). An honorific in front is taken off.
- A *surname* is the last word of a person's name of two or more words: three letters or more,
  capitalised, not an ordinary word of the contracts, and no word of the name more often company
  than person.
- Every other occurrence of a surname in its contract, capitalised or all capitals, is a name,
  unless a company form stands right behind it (`Inc.`, `LLC`, `Ltd`, `Corp.`, `&`,
  `Communications`, `Enterprises` and the like) or it lies inside a marked company. A name marked
  as one word counts where the word is part of a full name of the same contract.
- The **lines without a person** (40,000 cached, 30,000 used) refuse every line that holds a
  surname of its contract, a defined term or not; otherwise they are picked as above. They take the
  place of the lines above for the rules of the last step; the word list and classes go on counting
  the old ones.
- The **lines with a person** (1,703 lines, 2,746 names) are the lines that hold a marked name or a
  carried surname, twice as they are and four times with each person's name replaced by a drawn
  one. The word list and classes do not count them.

A sample of the carried surnames that was read held under one in twenty that was no person (mostly
law firms and product names); the rule is not proof either.

Splits, by a fixed rule, one fifth of each never trained on: TAB documents whose `doc_id`, read as
a number, divides by five (195 of 1,014); contracts whose index in the file gives 4 when divided by
five (102 of 510). `train/legal_test.py` measures a model on those two parts. No other TAB file is
used.

With this text the model learns 1,050 rules in a first step, 24 more with the block lines and 52
more with the contract lines that know their document, of which 2 are left out again (1,124 in
all; see the third step under "Signature and notice blocks"), keeps 21,850 words, and some words of such
documents join the hand-written word classes (`LEGAL` in `train/cues.py`).

## Form pages

Applications, intake forms, claims, account and loan forms, HR forms, invoices, pay slips, cheques
and receipts. The rules also learn from 20,000 made-up form lines (`train/forms.py`, added by
`augment.add_forms`; `--forms` of `train/learn.py`). The word list and the classes do not count
them, and no rule or class was written by hand for them.

- **Settings of the model that ships** (the defaults of `train/learn.py`): 20,000 form lines,
  30,000 contract lines without a person, seed 8 (`LEGAL_SEED`, of the made-up text, the clustering
  and the dropout).
- **Lines.** Half hold a person and half do not. The layouts: one field per line, two to four fields
  on a line, a value alone on its line, table rows with and without `|`, capitals, `Last, First`,
  middle initial, honorific, dot leaders and underscores, a label without a colon, signature and
  cheque lines. Lines without a person hold company, bank and clinic names, headings, status values,
  occupations, places, plans and, in training only, fields that ask for another kind of name
  (`Company Name:`, `Campaign Name:`), so that `Name:` alone does not mean a person follows.
- **Names in the training lines** are drawn as for the other made-up text (`augment.Pool`).
- **The split.** `train/forms.py` keeps every label, value list, separator and sentence frame in two
  lists, `train` and `held`. Training lines use `train` only. The measure builds half of its lines
  from `train` and half from `held`, and reports the two apart. What the two sides share is the
  code of the layouts, the kinds of value made by rule (dates, numbers, addresses, amounts, towns,
  streets) and the writer: the measure is not independent evidence about real forms.
- **The measure** (`train/forms_test.py`, any model with `--model`): 1,500 lines with a person and
  1,500 without for each of the 12 layouts, with a fixed seed. Its names are drawn by how common
  they are: first names of births of 1945 to 2005 (four in five from US Social Security, one in five
  from Quebec, from 1980 on, and Ontario) and surnames of the 2010 US census. A name is hidden whole
  when every letter of its first and last name is covered and missed when none is; a mark that
  touches no letter of a name is wrong.

The model reads a tab as the end of a line's segment (a character outside the font), so the parts of
a line with tabs are read apart. CoreText draws a tab with the space glyph and reads on, so there the
font and the model can differ.

## Signature and notice blocks

The signature pages and notice clauses of contracts: a label and a name (`By: /s/`, `Name:`, `Print
Name:`, `Witness:`, `Attn:`), the same name printed again, two signers side by side or flattened to
one line, signature rules, a company in capitals in the other column.

- **Lines.** `train/blocks.py` makes them; half hold a person. The layouts: a label and a name (five
  kinds of label), a whole block on one line, two columns, signature rules, the name printed again, a
  company in the other column, notice lines and bare names. Lines without a person hold empty
  fields, companies, titles, offices (`Attn: Chief Financial Officer`), headings and witness clauses.
  Training also has lines made for marks that were wrong in trial runs: underlined headings, a fund's
  partners in a row and `Mr A. Surname` with the title not a name.
- **Sources.** The layouts were read from contracts of CUAD's training part. No name of a person in a
  contract is in the code. Training names are drawn as for the other made-up text (`augment.Pool`);
  the words of companies, titles, streets and headings are written by hand.
- **The split.** Every label, title, company form, separator and sentence frame is in two lists,
  `train` and `held`. Training uses `train` only (and the extra lines above, which the measure does
  not have). Half of the measure's lines are built from each list. The extra lines have a word list of their own for
  headings, which repeats a few of the held-back heading words.
- **The measure** (`train/blocks_test.py`, any model with `--model`): 1,600 lines with a person and
  1,600 without for each of the 12 layouts, fixed seed, names drawn by how common they are. It shares
  the code of the layouts with training, so it is not independent evidence about real contracts; the
  90 contracts of the second opinion are.
- **Training has two steps** (`MORE_RULES` in `train/learn.py`). First the model is learned as
  before, without these lines: that gives the same 1,050 rules as round 7. Then 24 more rules are
  learned on the text with 20,000 block lines added. The word list, classes and endings are those of
  the first step; the block lines do not count for them. A single step with the block lines finds more
  names in blocks but changes so many rules that it marks over 100 new words in the 90 contracts that
  are no names, and finds fewer names in the court judgments.
- **A third step** (`CONTRACT_RULES`) keeps those 1,074 rules and learns 52 more with the contract
  lines that know their document (30,000 without a person in place of the older contract lines, and
  the lines with a person; see "Legal and business text"). Word list, classes and endings stay. Of
  the 52, a rule that tags a word behind an abbreviation at the end of a line (`D.C. Metro`,
  `guard_abbreviations`) is left out: the initials step leaves those letter pairs alone, and the
  older lines without a person hold no line with initials in front of a word. A
  model learned from the start with those lines finds many more surnames said again alone, and also
  marks ordinary and defined words of contracts: it was not used.
- **Settings of the model that ships** (the defaults): 20,000 block lines (`--blocks`), 24 more rules
  (`--more-rules`), 1,050 kept (`--keep-rules`), then 30,000 contract lines (`--contracts`), two
  copies of the lines with a person as they are (`--people`) and four with drawn names (`--swapped`),
  52 more rules (`--contract-rules`), seed 8. 1,124 rules, 21,850 words.

## A second opinion on real contracts

There are no hand-labelled contracts to measure on, so names in real contracts are counted against
another detector's marks (`bench/second_opinion.py`).

- **The marks.** The NVIDIA GLiNER PII model, asked for every label of its card, on contracts of
  CUAD; a mark counts from score 0.5 (`bench/make/second_opinion.py`, which needs `.venv-bench`).
  They are not the truth: that model misses names too, and takes companies for people. They are
  trusted for names, addresses, ZIP codes and phone numbers only. A name that it more often calls
  a company in the same contract is left out, and so is one with a digit.
- **Three parts.** `read` is 90 contracts of CUAD's training part (seed 1). Its items may be read,
  and rules and training are chosen on it. `held-out` is the 102 contracts of CUAD's development
  fifth. Only its counts are read (the command does not list its items), and it is run once a
  round is chosen, as the measure of before and after. `rest` is the other 318 contracts of the
  training part. Nothing is measured on it: its marks are training material for the contract lines
  that know their document (`train/contracts.py`), so training the name model needs
  `python -m bench.make.second_opinion rest` to have been run first.
- **What is counted.** Each name of the second opinion is hidden whole, in part or not at all by
  the reference. Names are split by place: in a signature or notice block (a label such as `/s/`,
  `By:`, `Name:`, `Title:` or `Attn`, or a rule line, stands close by), in running text, a bare
  surname said again, or one word. Then the contracts and the persons with a name that can still
  be read, and the reference's marks that no mark of the second opinion touches. Among names,
  most of those are companies and defined terms, and some are names the other model missed.

## Scoring

- Merge a first name and the last name next to it into one expected name.
- A hit needs both ends exactly right. Report found, missed, false alarms, precision, recall and F1.
- Report set: the first 2,000 rows of the test file, scored line by line as the model sees them, then
  joined per document. Cloaked published 1,698 found, 86 missed and 389 false alarms of 1,784 names on
  2,000 documents of the same dataset, but not which ones, so the comparison is approximate.
- Also report character coverage (share of name characters hidden) and false alarms per 1,000 words.
- Second report set, `train/canadian_test.py`: at least 1,000 sentences and form lines made from
  templates, with Québécois, South Asian, Chinese, Indigenous, Caribbean, Arabic and other names common
  in Canada, and as many lines without names, using places, companies, months and streets that look
  like names. The names there are written by hand and split in two halves: one may feed the word list,
  the other is held out. Report both halves separately.

Target: precision at least 88% and F1 at least 88% on the first report set.

## Steps

1. Scoring code and both baselines: word list only, and word list plus capital letter.
2. A small neural tagger (PyTorch) that sees the same input. It shows what accuracy is possible under
   the one-line limit. It is a yardstick and is never shipped.
3. The tagger above. Compare it with 2 and study the errors by type.
4. The compiler to font rules, and a differential test against the Python model.

## How the font does it

`src/pii_font/name_rules.py` turns the model into GSUB lookups. They run inside `calt`, after the
structured rules, and read words, classes, endings, rules, token kinds and joiners from `names.py`
and `names_model.json`.

- **Carriers.** Every token gets one extra empty mark glyph: behind the last letter of a word, a run
  of digits or a run of detected characters, and behind each punctuation character. A character
  outside the font gets a boundary carrier. Letters become mark variants (first of a word or later).
- **Word tag.** The carrier of a word holds (class, shape, flag): 32 x 5 x 2 glyphs. Shape comes
  from rules that skip upper or lower case letters with a mark filtering set. The word list is one
  format 2 rule per word, on folded letter classes; endings are one more such table, on the carrier
  of an unlisted word. The word rules stand in sets of 32 words of one length, set n of every first
  letter in one subtable, and the words that fill no set are grouped the same way, shortest first.
  Brotli then meets the same lists of rule offsets again and again, which makes the WOFF2 about
  27 KB smaller than filling subtables letter by letter; only one rule can match a word, so the
  order changes nothing else.
- **Context rules.** One lookup per model rule, seeing carriers only; neighbouring rules that cannot
  tell the difference share a lookup. A test that also holds beyond the line's ends is written as an
  `ignore` rule for "there is a neighbour, and it is not in the set".
- **Surname behind a middle initial.** One chain lookup: the candidate word, behind a tagged word
  and a capital letter with or without its dot. A lookup applies from the start of the line, so the
  step chains as the model does.
- **Initials.** First the dot between the letters of an excluded pair loses its carrier early; this
  is the one rule after the word list that reads letters. Then one chain rule tags the word after
  two initials, and a reverse lookup, which runs from the end of the line, tags each initial in
  front of a tagged word.
- **Surname in front of a comma.** One lookup after the initials. A first lookup takes the carrier
  from a comma that may not count (two spaces, or punctuation or a space between the comma and the
  name); then `ignore` rules for each "Not" of the step, and one chain rule that tags the word. It
  adds no glyph.
- **Names in e-mail headers.** Three groups of lookups after the comma step, in the order of parts 9
  and 10. A `/` that opens an address gets a carrier of its own (one for a sure address, one for any
  other), and so does a comma behind a code, so that the following rules need not look back through
  the code. A comma that may not count (see the comma step) has its own carrier too. The words in
  front of a surname are one match for each form the walk can take, so the match that starts first
  takes the longest walk. "Nothing in front" and "nothing behind" are `ignore` rules for any other
  token. The rules of the line-end step begin at that comma carrier, and those of the list at the
  comma of the item (the surname is flagged by one more lookup, in front of the carrier a taken
  comma gets), so that a plain word of ordinary text does not try them. No glyph is added to the
  text.
- **Spans.** Letters of flagged words are tagged, carriers are removed by ligatures (so the output
  has one glyph and one cluster per character), the gaps inside a name are filled, and the tagged
  letters become `.T` glyphs, which `ss01` blocks like any other.

`tests/test_names_font.py` compares the font with `names.py` in both shapers, also for random
models.

### Where the font can differ from the model

A shaper changes some characters before any rule sees them:

- Characters that are not drawn (U+00AD, U+200B, U+200D, U+FEFF) are stepped over. The model skips
  the soft hyphen too, so the two agree on names; CoreText drops its glyph. The structured rules
  also step over it, and `oracle.py` does not. The others end a segment in the model but not in the
  font.
- A Unicode space outside the font (such as U+2009) is drawn with the space glyph by HarfBuzz, and
  CoreText does the same with tab. The model ends the segment there; the font does not.
- A combining accent is composed with its letter, so the font reads `y` + U+0301 as `ý`.
- CoreText, and browsers for any character taken from another font, shape each side on its own, so
  the structured edge rules see a line edge there.

### Where a browser may break a line

HarfBuzz marks a glyph as unsafe to break before when a contextual rule, `ignore` rules included,
matched across that place. Chromium and Firefox shape a wrapped line again only from the nearest
safe place, so a font with none makes the time grow with the square of the paragraph's length.
Every rule that looks across a space must therefore first narrow down to a real candidate:

- The last glyph of the text is marked only if it is a digit or follows an `@`.
- An `ignore` rule of a name rule asks for everything else the rule needs, so it matches only a
  word that the rule would otherwise have changed.

`tests/test_breaks.py` checks that most spaces of ordinary prose stay safe, that no safe place lies
inside a match, and that shaping the pieces of a wrapped line again hides as much as it should.

Where a place is safe, the browser keeps the glyphs of the unwrapped line, so a name can be found
there that the model would not find in that line alone, and the other way round.
