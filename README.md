# font-pii: PII Mono

**PII Mono** is a monospace font that highlights or blocks out personal details while text is
drawn: names, e-mail addresses, phone numbers, payment cards, SSNs and SINs, street addresses,
birth dates, account, health, tax and ID numbers, and more. It is one WOFF2 file of 198,272 bytes.
There is no script, no server and no model to run: the detector is the font's own OpenType rules,
so it works wherever a text engine applies them.

It is made for business and legal documents in English from the US and Canada: contracts,
letters, forms, court documents and business messages.

[![A made-up letter set in PII Mono, with every personal detail highlighted](media/pii-mono-demo.png)](media/pii-mono-demo.mp4)

The picture is a frame of a 15-second video (`media/pii-mono-demo.mp4`), drawn by the font itself;
`media/record.mjs` makes it again.

> **This is not redaction.** The font changes only how text is drawn. Copy and paste, search,
> screen readers and the page source still give the original text, and a PDF made from the page
> can keep it too. Use it to see what a document holds, or to keep details off a screen. Details
> that must be gone have to be removed from the text itself.

## Use it

```css
@font-face {
  font-family: "PII Mono";
  src: url("PIIMono.woff2") format("woff2");
}
.pii       { font-family: "PII Mono", monospace; font-feature-settings: "calt" 1; letter-spacing: 0; }
.pii.block { font-feature-settings: "calt" 1, "ss01" 1; }  /* solid blocks */
.pii.plain { font-feature-settings: "calt" 0; }            /* the original text */
```

With `calt` on, each found detail gets a highlight behind it; with `ss01` as well it is drawn as
solid blocks. Every character keeps its width, so nothing on the page moves. A second colour
palette is there for dark pages (`font-palette`, as in `demo/index.html`).

Try it locally:

    python3 -m http.server --bind 127.0.0.1

and open `http://127.0.0.1:8000/demo/index.html`.

## What it finds

| Found by its form | Found behind a label or cue |
| --- | --- |
| e-mail addresses, account handles (`@name`) | bank routing and account numbers, CVV, PIN |
| phone numbers of the US and Canada, with extension | tax, passport, licence, plate, health and ID numbers |
| payment cards; SSN and SIN | user names and passwords |
| street addresses with town, state or province, ZIP or postal code | birth dates (`born`, `DOB`) |
| IP and MAC addresses, VIN, IMEI | court case numbers (`Case No.`, `Docket No.`) |
| codes of capitals and digits (`K4829175`, `RX-204-88157`), numbers of 9 to 19 digits | card expiry, the last four digits of a card |
| personal names, by a small trained model stored in the font | |

Left visible on purpose: toll-free numbers, and numbers behind words such as `order`, `invoice`
or `tracking`. `docs/DESIGN.md` and `docs/DETAILS.md` say exactly what counts as a match;
`docs/NAMES.md` describes how names are found.

## How well it works

It is measured with a public benchmark: `docs/BENCHMARK.md` is the rule book and
`docs/BENCHMARK-RESULTS.md` has every table. Over the seven sets of the headline, which are
business and legal documents, the font as drawn:

| tool | mean F1 | mean recall | wrong marks per 1,000 words |
| --- | --- | --- | --- |
| **PII Mono (this font)** | 84.9 | 78.3 | 2.3 |
| Cloaked Sans PII (font) | 66.7 | 56.6 | 3.6 |
| Presidio, core kinds | 71.3 | 61.5 | 4.4 |
| GLiNER PII small (Knowledgator), core kinds | 77.7 | 78.6 | 11.4 |
| GLiNER PII (NVIDIA), core kinds | 90.8 | 89.1 | 6.0 |

- **What it is good at.** Details with a fixed form, and few wrong marks: on a test set of US and
  Canadian formats its F1 is 90.9, and on generated US documents 95.3.
- **What it is weak at.** Names without a known first name or a clue around them. In the court
  judgments its makers may read, it hides 93% of the names behind a title such as `Mr` or
  `Judge` whole, and 44% of the names without one. It hides a third to three fifths of the
  personal details in real social-media posts. NVIDIA's model, more than a thousand times
  larger, finds more of the details in six of the seven headline sets.
- **What the last round cost.** Since 2026-12-29 a code or a long number is marked by its shape
  alone (`docs/DETAILS.md`, Round 10). That raised the mean F1 from 83.0 to 84.9 and the wrong
  marks from 2.0 to 2.3 per 1,000 words: a shape does not say whose number it is. On the test
  set of US and Canadian formats the wrong marks rose from 94 to 153.
- **Court judgments.** On 127 real judgments of the European Court of Human Rights, with every
  name labelled by hand, the font hides 819 of 931 names whole: F1 92.2, with 0.3 wrong marks
  per 1,000 words. Presidio reaches 94.2 and NVIDIA's model 92.7, Cloaked Sans PII 83.7 and the
  small GLiNER model 60.8. The name of the person a judgment is about is hidden whole 228 times
  of 239. The font's name model was trained on other judgments of the same court. The set
  scores names only and says nothing about docket numbers or about US and Canadian courts.
- **Real business e-mail.** On 411 real e-mails of one US company, with every name labelled by
  hand, the font hides four fifths of the names whole: F1 83.8, ahead of Presidio's 77.2 and
  the small GLiNER model's 77.5, and behind NVIDIA's 90.6. Its first score there was 76.5. The
  rules for names in e-mail headers that raised it were written from other e-mails of the same
  company, so the gain says little about mail from another company's programs. It leaves 5.6 wrong marks
  per 1,000 words there, the most of the seven sets, and most names it still misses stand
  inside sentences.
- **Two outside benchmarks, without code and logs.** On the 115 business documents of
  RedactionBench the font reaches 0.639 with that set's own score: place 3 of the 12 tools run
  here, behind two neural detectors that were run with their published settings (the best,
  Perplexity's PII-Tracer, reaches 0.746) and ahead of nine: CobuildX's three models, four
  GLiNER models, Cloaked Sans PII and Presidio. Its score there was 0.544 until town, state and
  code were made part of an address, and 0.606 until codes and long numbers were found by their
  shape. Three rules of that last round were built because of counts on these very documents
  (their text was not read), so part of that gain is fitted to them. Over all 200 documents,
  technical ones included, it reaches 0.534, which would be place 9 of the 44 models on the
  leaderboard (`docs/REDACTIONBENCH.md`).
  Inside privaite-bench it fully masks 58.5% of the direct identifiers over the six corpora in
  its scope, place 11 of 22 (it was 54% and place 14), and 60% in court judgments (`docs/PRIVAITE-BENCH.md`).

The headline changed on 2026-12-28. A set of court judgments came in, and three sets of
social-media posts and Wikipedia sentences went to a table of their own, because they are not
business or legal documents. That was decided with every score on them known, and the font
scored below its old mean on all three, so the change flatters it; over the old nine sets its
mean F1 was 74.4. On the three it reaches a mean F1 of 61.9, behind Presidio's 69.6 and NVIDIA's 78.5.

These figures are from 2026-12-29 and change with every version; the pages named are generated
from saved predictions. They were measured on the build before the font was renamed from its
working name; the two files differ in the name table only, and their rule tables are the same
byte for byte.

## Limits

The full list is in `docs/LIMITS.md`. The ones to know first:

- **Only the drawing changes.** See the note at the top.
- **Names are a guess.** A small model reads one line at a time. It misses names it has no clue
  for, and it marks some companies and defined terms as people. Do not rely on it to hide a name.
- **Most numbers need a label or a known form.** A birth date needs a cue such as `born` or `DOB`
  on the same line.
- **A shape does not say whose number it is.** A code or a long number is marked whether it names
  a person, a parcel or a part, unless a trade word says otherwise.
- **US and Canada, English.** Other countries' formats, look-alike characters and other scripts
  are not matched.
- **Line wraps are only partly covered.** A browser shapes each wrapped line by itself, so a
  detail broken over two lines can show in part.
- **It is a monospace font,** and the text must be set in it, with `calt` on and no extra letter
  spacing.
- **It is slower than a plain font:** about 18 ms to lay out 1,000 words in Chromium on one Mac.

## Where it works

| | |
| --- | --- |
| Chromium and WebKit (Safari's engine) | looked at with the demo page |
| HarfBuzz and CoreText | every test runs in both |
| Microsoft Word 16 on a Mac | works once "Use contextual alternates" is ticked for the text (Format > Font > Advanced); blocks also need stylistic set 1 |
| Firefox, Word on Windows, Google Docs, LibreOffice, Pages | not looked at |

## How it works

OpenType substitution rules (`GSUB`) are used as a small computer. Helper glyphs carry state along
the line: they count digits, work out a check digit, remember that a label stood in front, and
hand a word to the name model, which is a word list and about a thousand context rules compiled
into lookups. `src/pii_font/oracle.py` is a plain Python reference of what the font must mark, and
the tests hold the drawn font to it in HarfBuzz and CoreText. `docs/DESIGN.md` has the details,
and `docs/IDEAS.md` lists what was tried and what was not.

## Build and test

Needs Python 3.12 or later with `fonttools` and `brotli`, and `hb-shape` on the path. The build
was run with fontTools 4.69.1 and leans on one of its internals (`docs/DESIGN.md`, "Font"); with
a version that differs there it stops with an error and writes no font.

    python3 -m venv .venv && .venv/bin/pip install fonttools brotli
    PYTHONPATH=src .venv/bin/python -m pii_font.build
    PYTHONPATH=src .venv/bin/python -m unittest discover -s tests

The build writes `build/PIIMono.ttf`, `build/PIIMono.woff2` and `build/OFL.txt`, and gives the
same bytes every time. Training the name model and running the benchmark need more packages and
downloaded data sets (`docs/NAMES.md`, `docs/BENCHMARK.md`); none of that is needed to build or
use the font.

## Licence and credits

- **The font files** (`PIIMono.woff2`, `PIIMono.ttf`) are under the SIL Open Font License 1.1.
  They are made from IBM Plex Mono (`vendor/ibm-plex-mono/`, copyright IBM Corp., with the
  reserved font name "Plex"), carry a different name as that licence requires, and ship with
  its text.
- **Everything else in this repository** (the rules, the build, the tests, the benchmark code
  and the set of US and Canadian formats written for it) is under the Apache License 2.0
  (`LICENSE`).

The name model was learned from, and its word list built with, these sources:

- [Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) by NVIDIA, CC BY 4.0;
- [gretel-pii-masking-en-v1](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1) by
  Gretel AI, Apache 2.0;
- [WNUT 2017 Emerging Entities](https://github.com/leondz/emerging_entities_17), CC BY 4.0:
  Derczynski, Nichols, van Erp and Limsopatham, "Results of the WNUT2017 Shared Task on Novel and
  Emerging Entity Recognition", 2017;
- [first names from Social Security card applications](https://catalog.data.gov/dataset/baby-names-from-social-security-card-applications-national-data),
  US Social Security Administration, CC0;
- [2010 Census surnames](https://catalog.data.gov/dataset/2010-decennial-census-of-population-and-housing-surnames),
  US Census Bureau, CC0;
- 1990 first and last name frequencies from the US Census Bureau;
- Ontario baby names, 1913-2025. Contains information licensed under the
  [Open Government Licence - Ontario](https://www.ontario.ca/page/open-government-licence-ontario);
- first names of children born in Québec, from Retraite Québec, CC BY 4.0;
- [MultiCoNER v2](https://huggingface.co/datasets/MultiCoNER/multiconer_v2), English part, CC BY
  4.0: Fetahu, Chen, Kar, Rokhlenko and Malmasi, "MultiCoNER v2: a Large Multilingual dataset for
  Fine-grained and Noisy Named Entity Recognition", 2023;
- the [Broad Twitter Corpus](https://huggingface.co/datasets/GateNLP/broad_twitter_corpus), CC BY
  4.0: Derczynski, Bontcheva and Roberts, "Broad Twitter Corpus: A Diverse Named Entity
  Recognition Resource", 2016. Its training parts are used; its test part only measures;
- the [Text Anonymization Benchmark](https://github.com/NorskRegnesentral/text-anonymization-benchmark)
  (TAB), training part, MIT, Norsk Regnesentral: Pilán, Lison, Øvrelid, Papadopoulou, Sánchez and
  Batet, "The Text Anonymization Benchmark (TAB): A Dedicated Corpus and Evaluation Framework for
  Text Anonymization", 2022;
- [CUAD v1](https://www.atticusprojectai.org/cuad), CC BY 4.0, The Atticus Project: Hendrycks,
  Burns, Chen and Ball, "CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review", 2021.

The sets and tools of the benchmark are credited in `docs/BENCHMARK.md` and
`docs/PRIVAITE-BENCH.md`.

The base font is IBM Plex Mono under the SIL Open Font License 1.1 (`vendor/ibm-plex-mono/`).
The built font has a different name, as the licence requires, and ships with the licence text.
