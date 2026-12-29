---
license: ofl-1.1
language:
  - en
tags:
  - pii
  - privacy
  - font
  - opentype
  - named-entity-recognition
  - token-classification
pretty_name: PII Mono
---

# PII Mono

A monospace font that highlights or blocks out personal details while text is drawn: names,
e-mail addresses, phone numbers, payment cards, SSNs and SINs, street addresses, birth dates,
account, health, tax and ID numbers, and more. One WOFF2 file of 198,272 bytes. It has no
weights to load and nothing to run: the detector is the font's own OpenType rules, among them a
small trained name model compiled into lookups. Made for business and legal documents in English
from the US and Canada.

**This is not redaction.** The font changes only how text is drawn. Copy and paste, search,
screen readers and the page source still give the original text.

## Files

- `PIIMono.woff2`: the web font.
- `PIIMono.ttf`: the same font with glyph names, for desktop use and for tests.
- `OFL.txt`: the licence of both.

## Use

```css
@font-face { font-family: "PII Mono"; src: url("PIIMono.woff2") format("woff2"); }
.pii       { font-family: "PII Mono", monospace; font-feature-settings: "calt" 1; letter-spacing: 0; }
.pii.block { font-feature-settings: "calt" 1, "ss01" 1; }
```

`calt` highlights each found detail; with `ss01` as well it is drawn as solid blocks.

## Results

Mean over seven public sets of business and legal documents, the font as drawn:

| tool | mean F1 | mean recall | wrong marks per 1,000 words |
| --- | --- | --- | --- |
| **PII Mono** | 84.9 | 78.3 | 2.3 |
| Cloaked Sans PII (font) | 66.7 | 56.6 | 3.6 |
| Presidio, core kinds | 71.3 | 61.5 | 4.4 |
| GLiNER PII small (Knowledgator), core kinds | 77.7 | 78.6 | 11.4 |
| GLiNER PII (NVIDIA), core kinds | 90.8 | 89.1 | 6.0 |

The source repository, [gradientmatch/font-pii](https://github.com/gradientmatch/font-pii), has the benchmark's rule book, every table, the limits, the build and the
credits for the data the name model was learned from.

## Limits, in short

Names are a guess and can be missed. Most numbers need a label or a known form. A code or a long
number is marked whoever it belongs to. US and Canada, English only. A detail broken over two
lines can show in part. The text must be set in this font with `calt` on.

## Licence

SIL Open Font License 1.1. Made from IBM Plex Mono (copyright IBM Corp., reserved font name
"Plex"). The source code is under the Apache License 2.0.
