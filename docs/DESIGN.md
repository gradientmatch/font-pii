# PII font: design

A font that highlights or masks personal details while text is drawn, using OpenType rules only.
No JavaScript, no WASM shaper. Target size for the finished web font: 190 KB or less.

It changes only what is drawn. Copy, search, screen readers and page source still give the
original text. Never describe it as sanitising or removing data.

Focus: Canada and the US, in English.

## Stages

1. Prototype (this document): emails, phones, SINs, SSNs, payment cards. Exact rules, no neurons.
2. Names: a very small sparse model, trained, then compiled to substitutions.
3. Scoring: the 2,000 Nemotron-PII documents Cloaked used, plus our own Canadian test set.

## Layout

    src/pii_font/oracle.py   reference detector in plain Python (re + Luhn). Defines what is right.
    src/pii_font/rules.py    writes the OpenType feature (.fea) text
    src/pii_font/detail_rules.py  rules for birth dates, IP and street addresses, postal codes
    src/pii_font/build.py    subsets the base font, adds glyphs, compiles, saves to build/
    src/pii_font/shape.py    runs hb-shape and returns which characters were detected
    tests/                   unittest (standard library)
    demo/                    static pages that load build/PIIMono.woff2

Only `fonttools` and `brotli` are allowed as dependencies. `hb-shape` is a system tool.

    PYTHONPATH=src .venv/bin/python -m pii_font.build
    PYTHONPATH=src .venv/bin/python -m unittest discover -s tests

## What counts as a match

`ALNUM` is `[A-Za-z0-9]`. `D` is `[0-9]`. Kinds run in the order below. A character that an earlier
kind matched is out of play for later kinds and does not count as ALNUM for their boundaries. The
oracle does the same by replacing matched characters with a private marker before the next kind.
Within a kind, scan left to right without overlaps. A candidate that fails its checksum or its
dot check is still consumed for that kind, then becomes ordinary text again for the next kind.

1. **Email.** `[A-Za-z0-9._%+-]+@[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*`, and the domain must contain a
   dot followed by two letters. A sentence full stop after the address is not part of it.
2. **International phone.** `\+[2-9]` and then at least 7 more digits (no upper limit). Before each
   later digit there may be one of: space, `-`, `.`, `(`, `)`, ` (`, `) `, `)-`. Greedy. `+1` is not
   handled here. No boundary is needed on either side.
3. **North American phone.** Optional `1` or `+1`, optionally followed by one of space `-` `.`.
   Then area code `[2-9]DD`, exchange `[2-9]DD`, four digits, written as `(DDD) DDD-DDDD`,
   `(DDD)DDD-DDDD`, `DDD-DDD-DDDD`, `DDD.DDD.DDDD`, `DDD DDD DDDD` or `DDDDDDDDDD`. A match that
   starts with a digit must not follow ALNUM. No match may be followed by ALNUM.
4. **Card.** Not next to ALNUM on either side, one separator style throughout (all spaces, all
   hyphens, or none). Without separators it must be Luhn-valid. In groups it is a card also when
   the checksum fails, unless a separator and another digit follow (`docs/DETAILS.md`).
   16 digits grouped 4-4-4-4, starting 4, 51-55, 22-27, 35, 6011, 62, 644-649 or 65.
   15 digits grouped 4-6-5, starting 34 or 37. 14 digits grouped 4-6-4, starting 300-305, 36, 38
   or 39.
5. **SSN.** `DDD-DD-DDDD` or `DDD DD DDDD`, not next to ALNUM. No area-number exclusions: hiding a
   made-up number costs little. Also 9 bare digits right after the keyword `SSN`.
6. **SIN.** `DDD-DDD-DDD` or `DDD DDD DDD`, Luhn-valid, not next to ALNUM. Also 9 bare Luhn-valid
   digits right after the keyword `SIN`.

Since Round 4 (see `DETAILS.md`) nine bare digits are found behind a label instead of this keyword.

Keyword form: the upper-case keyword (not preceded by ALNUM), then an optional `:` or `#`, then an
optional single space, then the digits, then no ALNUM. Only the digits are matched. Nine bare
digits without a keyword are never matched.

MAC addresses, VINs, Medicare numbers, Canadian business numbers, IP addresses, birth dates,
street addresses, postal codes, ZIP codes and then the labelled values follow, in that order, as
`docs/DETAILS.md` says. A North American phone number takes its extension with it. `oracle.py` is the exact definition.

U+00A0, U+2007, U+2009 and U+202F are mapped to the same glyph as space, and U+2011 to the same
glyph as hyphen, so they behave as those characters. The oracle must treat them the same way.

## Line edges

Browsers shape each wrapped line by itself, so a rule never sees both halves of a detail that is
split across two lines. Seen in Chromium on 2026-12-24: `4111 1111 1111 1111`, `046 454 286`,
`(416) 555-0199` and an email with a hyphen all became readable in Redact view. Cloaked Sans PII
leaks in the same way.

The font cannot stop the wrap, but it can tell that a glyph has no neighbour. So after the SIN
stage, one more kind, `edge`, matches what looks like half a detail at the start or end of the
shaped text. It hides too much rather than too little. Goal: **a detail split once, at a space or
after a hyphen, leaves at most one group of digits readable**, not counting a country code. (`+1 416-`
at the end of a line is accepted: it shows an area code.)

`SEP` is one space or one hyphen, the same one throughout a match. Characters matched by an earlier
kind are out of play, as always.

**End of text.** The match ends at the last character, or is followed only by one final space or
hyphen, which is matched too. It must not follow ALNUM, nor a digit plus SEP.
- `DDDD SEP DDDD` and `DDDD SEP DDDD SEP DDDD`, first group a valid 16-digit card start
- `3[47]DD SEP DDDDDD`
- `DDD SEP DDD` and `DDD SEP DD`, each with an optional `1` or `+1` and one space, `-` or `.` before
- `(DDD) DDD` and `(DDD)DDD`, with the same optional prefix
- `+[2-9]` followed by 2 to 6 more digits, separated as in an international phone number
- an email with no dot-and-two-letters in the domain yet: local part, `@`, domain so far

**Start of text.** The match begins at the first character. One of:
- **Long row:** at least 7 digits, no upper limit, greedy, starting with a digit or `(`. Before each
  later digit there may be one of: space, `-`, `(`, `)`, ` (`, `) `, `)-` (no dots, so that prices and
  versions stay visible). At least one such separator must be present. Not a match if the text starts
  with a date: `DDDD-DD-DD` or `DD-DD-DDDD`, with hyphens or spaces, not followed by another digit.
- **Nine bare digits**, not followed by ALNUM: the label `SIN` or `SSN` may be on the line before.
- **Six digits:** groups of 3-3 or 2-4 joined by SEP, not followed by ALNUM, nor by SEP plus a digit.

"Its own separator" is meant wherever a rule says SEP plus a digit. A start match and an end match
that overlap are both masked. "Not after a digit plus SEP" concerns only matches that start with a
digit.

Still readable after one split, and accepted: a tail of two or three pairs (`67 89`, `45 67 89`, French style), and the
hyphenated first pieces of an email's local part.

Dates such as `2026-12-24` stay visible. Known cost: at a line edge, `350 400` or `2026 2027` is
masked too, and so is an order number of nine digits or a long number with spaces at the start of a
line. A change of font or style inside a line also counts as an edge.

In the font, "at the start" and "at the end" are `ignore sub` rules whose neighbour class holds every
glyph in the font, `.T` glyphs included.

## How the rules work

GSUB lookups run in order, each one left to right across the glyphs. Backtrack context sees glyphs
that this same lookup has already changed. So a lookup can carry a running state along the text by
storing the state in the glyph identity. `docs/reference/luhn_spike.py` proves this for the SIN
checksum in both HarfBuzz and CoreText; read it first and reuse its approach.

- **Intermediate glyphs** are empty outlines, 600 units wide, never visible at the end:
  `X.c` (X is a candidate), `digit.a` / `digit.b` (single or doubled in the Luhn sum), and
  `digit.s0` to `digit.s9` (digit carrying a state: Luhn sum, or phone digit count).
  Reuse this one pool for every kind. Each kind must clean up before the next one starts.
- The edge stage adds `X.e` (last glyph of the text), `X.k` and `X.m` (possible unfinished address and
  its local part) and `period.x` (a dot that rules one out). `.e` is put only on a digit or on
  what follows an `@` (tagged `.k` first), so ordinary text stays safe to break (`docs/NAMES.md`).
- **`X.T`** means detected. It is also the highlight glyph.
- **Counting** (international phones): `digit.sK` holds the number of digits so far, and stays at 8.
- **Spreading a decision backwards:** use reverse chaining substitution (`rsub`, type 8) with the
  lookahead glyph already `.T`. Fixed-length patterns can mark every position from one rule.
- **Email:** tag `@` when it has a local character before and ALNUM after; tag domain characters
  forwards (`.` and `-` only when ALNUM follows); turn a tagged dot followed by two tagged letters
  into `.T`; spread `.T` backwards to the `@`, forwards over the rest of the domain, then backwards
  over the local part. Clean up what is left.
- **Text edges:** a context rule that needs a neighbour cannot match at the start or end of the
  text. Express "not next to X" with `ignore sub`, never with a class of allowed neighbours.

### Birth dates, addresses, IP addresses, postal codes

`detail_rules.py` adds these between the SIN stage and the edge stage.

- Letters and digits become marks (`X.nm`, `digit.a`), so that rules can skip them.
- A carrier glyph (`dc.*`) is put behind every word and number. A word carrier learns the word's
  shape and the lists it is in (cue, month, street type, direction, unit ...). A number carrier
  learns its length and range. The rules are then sequences of carriers and punctuation, a few
  glyphs long, however long the words are.
- A birth cue passes a marker on from glyph to glyph, which counts the words and stops at a
  number or at the end of a sentence. Only numbers and months that it reaches can be dates.
- A street address starts from a house number that was tagged behind it, and needs a type.
- Accepted carriers lead back to their letters and digits by reverse chaining. The rest is put
  back as it was, and all carriers are removed.
- IPv6 uses its own carriers, one per group, to carry "has a digit" across the address. What is
  left of them stands behind every word and number as a mark, so a rule that reads letters on
  both sides of a carrier must skip it.
- An address ends in a carrier of its own kind. Behind the address rules, the word carriers that
  are left are reused to say which word is a state, has a ZIP code behind it or names a
  country, and the rules for town, state, code and country read those.
- Postal codes are plain rules on the letters and digits.

`label_rules.py` adds the labelled values and the ZIP codes behind the postal codes: the last
letter of each label gets a marker, markers pass through the gap, each value shape accepts or
refuses the glyphs behind its marker, and everything else is put back.

`late_rules.py` runs behind the line edges and adds what needs no label (`docs/DETAILS.md`,
Round 10): codes and long numbers known by their shape, counted along a row of mark glyphs; two
more labels; the words behind which a value stays visible; and the step that gives a toll-free
number back.

For speed, rules start at a glyph that is rare in ordinary text wherever they can: a marker, the
separator of a MAC address, the last digit of a matched phone number, or a first digit that a short
lookup has tagged (states, VINs, Medicare and business numbers). A matching rule also stops the
browser from breaking a line inside its glyphs without shaping again, so rules look past a space
only when something does follow.

A lookup flag stays in force for the lookups that follow in feature text, so every lookup here
sets its flag.

### Names: initials in front of a name

The model and its rules are in `docs/NAMES.md`. After the last model rule, `names.py` has one fixed
step for initials (`Model.apply_initials`), and `name_rules.py` builds it on the carrier glyphs, so it
does not depend on what the model learned:

- **Two initials make a name of the word after them.** `X.` `Y.` and then a capitalised, all-capital
  or mixed word that is not listed or starts as a name in that shape. The rule starts at the first
  initial, which is rare in prose, so no other word is looked at. Abbreviations such as `U.S.`
  (`names.NOT_INITIALS`) do not count: a rule before this one reads their two letters and takes the
  carrier off the dot between them.
- **An initial in front of a name is part of it.** A reverse lookup, which runs from the end of the
  line: each initial that joins lets the one before it join.

The span rules then treat the initials as any other name word, so the dots and spaces are covered.
One of them needs a second form for a soft hyphen: it ends a word, but a shaper steps over it.

Where a line wraps between the initials and the name, the word on the second line is judged alone,
like the second half of any name. The initials on the first line stay hidden in Chromium, which
keeps the glyphs of the unwrapped line there. WebKit shapes each line by itself, and initials alone
on a line are not a name, so they are shown.

## Features

| Feature | Effect |
|---|---|
| `calt` (on by default) | detect, show highlight glyphs |
| `calt` + `ss01` | detect, then every `.T` becomes one solid `block` glyph |
| `calt` off | original text |

Register them for DFLT and latn. `ss01` lookups come after all `calt` lookups. `ss01` alone does
nothing. No other features from the base font are kept.

Microsoft Word (16.118 on a Mac, probe fonts, 2026-12-28) applies `ccmp`, `rlig`, `liga` and
`rclt` by itself, `calt` only where "Use contextual alternates" is ticked, and a stylistic set
where it is chosen. It applies single, multiple, ligature, chained context and reverse chained
substitutions, and not a substitution by nothing (`sub X by NULL`), which the OpenType
specification does not allow either. So no rule of the font deletes a glyph
(`tests/test_word_rules.py`):

- A helper glyph that is done with becomes `dc.rm`, or `dc.rf` if it stands in front of its
  character. Both are marks, so the lookups that follow skip them as they would a glyph that is
  gone.
- A ligature then merges it into the glyph it was split from. Every character stays one glyph
  with a cluster of its own, and a space is never part of a ligature.
- The structured rules merge at once, in their finishing step. The label rules merge once, at
  the end of their stage: a pass over the line behind each of their eight places made shaping 3
  to 6% slower. Until then every lookup of that stage skips the two glyphs by its mark set.
- The name rules do the same with `nc.z`.

Against the font with deleting rules this costs 9 lookups, 2 glyphs, 1,376 bytes of WOFF2 and 1
to 2% of shaping time, and the output of HarfBuzz and CoreText is the same on every line
compared. A build that needs no setting in Word is idea 19 of `docs/IDEAS.md`.

## Font

- Base: `vendor/ibm-plex-mono/IBMPlexMono-Regular.ttf`, unhinted, subset to U+0020-007E,
  U+00A0-017F, U+2010-2011, U+2013-2014, U+2018-201A, U+201C-201E, U+2022, U+2026, U+20AC, U+2122.
- Highlight glyphs: COLR version 0 with a full-cell box behind the letter. The box uses palette
  colour 0, the letter uses the text colour (index 0xFFFF). Palette 0 is for light pages (#FFE08A)
  and palette 1 for dark pages (#6B5200), with the CPAL light/dark flags set. The plain outline of
  `X.T`, for renderers without colour support, is the letter plus an underline bar.
- `block`: a solid cell, 600 wide, tall enough to hide ascenders and descenders; neighbours join
  with no gap.
- Every glyph stays 600 wide, so nothing moves when a match appears. Length is still visible.
- Family name `PII Mono`. "Plex" is a reserved name under the OFL: it must not appear in
  name IDs 1, 3, 4, 6, 16, 17. Drop name ID 7. Keep the copyright and OFL licence entries.
- Output: `build/PIIMono.ttf` (glyph names kept, used by the tests) and `build/PIIMono.woff2` (same
  font, `post` format 3, compressed a few ways and the smallest kept), and a copy of the OFL text
  next to them.
- The rule table (GSUB) holds 1,689 lookups with 5,479 subtables, nearly all of them reached
  through an extension record of eight bytes. fontTools writes each lookup and then its
  extension records, so the offset to a late lookup, which has 16 bits, counts every record in
  front of it: in the font before Round 10 the largest was 65,218 of 65,535, and Round 10 does
  not fit that way. `build._stubs_last` has all lookups written first and all extension records
  behind them, which is the same table in another order. The largest offset is 49,362 now, from
  a lookup to its record, which leaves room for 1,600 to 2,000 more subtables. The step wraps one
  private method of fontTools (4.69.1) while the font is saved, so a newer fontTools can break
  it. Without the step the build stops with fontTools' offset overflow error and writes no font.
  fontTools could pack the table with HarfBuzz's repacker instead, which it uses by itself where
  `uharfbuzz` is installed; the build switches that off, so that it needs no further package and
  gives the same bytes with or without it. Chromium (which checks a web font with the OpenType
  Sanitizer), HarfBuzz, CoreText and Word read the table as it is written.
- The build is repeatable: the same input gives the same bytes. The WOFF2 must be under 200,000
  bytes (the prototype without names was under 40,000). The rules for birth dates, addresses, IP
  addresses and postal codes may bring it to at most 166,000, and those for ZIP codes, labelled
  numbers, vehicles and devices to at most 191,000, with the name model of that time. The step for
  initials adds under 2,100 bytes, its exception included. Since Round 10 of `docs/DETAILS.md`
  the file has 198,272 bytes, so 1,728 are left. Names are described in
  `docs/NAMES.md`.
