# Limits of PII Mono

Everything known that the font does not do, or does wrongly. The README has the short list.
`docs/DESIGN.md`, `docs/DETAILS.md` and `docs/NAMES.md` say exactly what counts as a match.

- **Names are a guess.** They are found by a small trained model, which can miss a name and can
  mark an ordinary word, more so for names it has not seen and for names that are less common in US
  text. Do not rely on it to hide a name. It reads one line at a time. Names written in lower case
  ("thanks john") are found about two times in three, and text that is all lower case draws more
  false marks than normal writing. Initials in front of a name are masked with it; two initials in
  a row also mark an unknown word behind them as a name ("J. K. Zorbek"), unless the two letters
  are a common abbreviation such as "U.S." or "P.O.". One initial alone is not enough.
  In contracts, a company or a defined term that looks like a person's name ("MD Anderson",
  "Blackwell") is often marked as one: in a sample of 100 name marks on contracts held back from
  training, about 45 were not a person. In the signature and notice blocks of 102 contracts
  that had no part in training or tuning, 410 of the 451 names that another detector found were
  hidden whole; all the same, in half of those contracts some person's name could still be read
  somewhere, most often a surname said again on its own or a name in running text. On form pages a name in a table row that has no label on
  its line is missed more often than a name behind its label, and a short label in capitals can be
  marked with the name beside it.
- **Birth dates need a cue.** A date is masked only when words such as "born", "birthday" or "DOB"
  stand a few words in front of it, in the same line. A birth date in a form field whose label is
  elsewhere, or behind other wording, stays visible.
- **Addresses are partly covered.** The font looks for a house number, up to four name words and a
  common street type (Street, Avenue, Road, Drive, Crescent and about thirty more) or a unit (Apt,
  Apartment, Suite or Ste with a number), a numbered road, or a PO box. It also knows streets
  written the French way (`412 rue Saint-Hubert`), streets named by a number
  (`10230 104 Street NW`), rural routes (`RR 3`), `Concession` roads, and `Line` or `Sideroad`
  behind a house number of four or five digits. Without such a unit, rarer types such as Valley,
  Stream or Park are not looked for, and a comma behind the house number ends the match. The
  town, state or province, ZIP or postal code and the country behind an address are part of it, as
  are `Town, ST 12345` without a street and a floor (`8th Floor`). A town and state with neither
  street nor code stay visible, and so do addresses written another way or
  from other countries. On one set of generated test documents it masked 86% of the US street
  addresses; on another, which uses many rare types and non-US forms, only 29%.
- **A ZIP code needs its state or a label.** Five digits alone are not looked for, nor a ZIP on
  the line after its state or more than three spaces behind it. The long form (`83702-1234`) is known by its form.
- **Most numbers need a label.** Bank routing and account numbers, CVVs, PINs, tax, passport,
  licence, plate, health and personal ID numbers, user names and passwords are masked only when a
  known label such as "account number" or "password:" stands directly in front, on the same line,
  with nothing but punctuation and a few words such as "number" or "is" between, or further on in a
  list behind such a value (`Employee IDs 5180227 and 5180391`). Codes that carry their label, such
  as `MRN-304417`, need none. Without a label, an identifier is found only if it has the shape
  of a code in capitals and digits (`K4829175`, `RX-204-88157`, `4471-203-9958`) or is a number
  of 9 to 19 digits. A value in another
  table column, or in code or JSON behind another key, stays visible. So do a user name of letters
  only without "username:" or "user id:", and a password without a digit or sign. No line-edge rule
  covers these values: one that wraps shows in part or in full. Nine digits written together are
  an SSN or SIN only behind such a label (`SSN`, `social security number`, `my social is`). Card
  and phone numbers, MAC
  addresses, VINs, IMEI numbers, Medicare numbers, Canadian business numbers, the health numbers
  of Ontario, British Columbia, Nova Scotia and Quebec, the driver's licences of Ontario and
  Quebec and account handles (`@name`) are known by their form. On a test set of US and
  Canadian formats the font hides about four details in five when a label stands right in
  front, and about three in five when the label is in a table heading, behind the value or
  missing (`docs/BENCHMARK-RESULTS.md`).
- **A shape does not say whose number it is.** A code or a long number is marked whether it
  names a person, a parcel or a part. It stays visible behind a word such as `order`, `invoice`,
  `tracking`, `serial`, `ref` or `case` and with a prefix such as `INV-` or `PO-`
  (`docs/DETAILS.md`, Round 10, has the lists), and in front of a colon and a digit, as in a
  time. A date written `14-MAR-2025` and a period written `2024-Q3` are marked as codes. Card
  expiry (`Exp: 09/27`) and the last four digits (`card ending 4821`) need their label;
  `the term ending 2027` marks the year.
- **Toll-free numbers stay visible.** A North American number with the area code 800, 833, 844,
  855, 866, 877 or 888 is taken for a company's line and never marked.
- **A court case number needs its label.** It is masked behind `Case No.`, `Docket No.`,
  `Court File No.`, `Civil Action No.`, `Criminal Action No.`, `Cause No.`, `Index No.` or
  `Appeal No.` (also `number`, `#` or `ID`, and `Docket:`), in forms such as
  `2:19-cv-01234-JAK`, `CV-21-00659870-0000`, `18-10248` or `652345/2019`. Digits alone are not
  masked behind `case` or `index`, because support desks and offices number their cases so; a
  number behind a bare `No.` (`Smith v. Jones, No. 19-1392`), `File No.` or `Claim No.` stays
  visible, and so do `Test Case ID` and `Use Case ID`.
- **Only the drawing changes.** Copy, search, screen readers and page source still give the
  original text. This does not remove or sanitise any data.
- **Line wraps are only partly covered.** A browser shapes each wrapped line by itself, so the
  font masks what looks like half a detail at the start or end of a line: a long row of digits,
  nine bare digits or a short pair of groups at the start, and known beginnings at the end. After
  a single break at a space or after a hyphen, at most one group of digits (not counting a
  country code) usually stays. Still readable:
  - two or more breaks in one detail, or a break inside a group or at any other character;
  - one group on a line, for example the area code in `+1 416-` or the last four digits;
  - a short tail of pairs, as in French numbers (`45 67 89`, `67 89`);
  - an email broken after the second hyphen of the part before `@`;
  - a birth date broken behind its cue word (the part on the cue's line is masked, the rest on the
    next line is not), and an address or postal code broken anywhere inside.
- The price is over-masking. At the start of a line, a row of seven or more digits with spaces,
  hyphens or brackets is masked, and so is any nine-digit number; at either edge `350 400` or
  `2026 2027` is masked too. A change of font or style inside a line also counts as an edge.
- **Some numbers are left alone on purpose.** Four dotted numbers behind words such as
  `version`, `build` or `release` are taken as a version, not an IP address, and ten digits
  behind `ticket`, `order`, `claim`, `invoice` and the like are not taken as a phone number. An
  IP address or phone number written right behind one of these words stays visible. Four dotted
  numbers from 1 to 99 that stand where a contract writes a clause number (`6.3.2.1` at the
  start of a line or sentence, or behind `Section`, `Clause`, `Article`, `§` and the like) are
  not taken as an IP address either, so a real address written there stays visible too. A clause
  number behind a colon or in the middle of a sentence is still marked as an address.
- Matched text keeps its length.
- Apart from names, exact patterns only. Other formats and look-alike characters (other
  dashes, full-width digits) are not matched. Zero-width characters inside a number can change
  the result, and differently in different engines.
- Made-up numbers with the right shape are masked too, and so is a number in card groups whose
  checksum is wrong.
- Text must use this font, with `calt` on and no extra letter spacing.
- A soft hyphen, and a few other characters a browser does not draw or takes from another font, can
  make the font's answer differ from the model's (`docs/NAMES.md`).
- **Speed.** In Chromium on one Mac, a wrapped paragraph of 1,000 words took 14 to 18 ms to lay
  out, depending on the text and on what else the computer was doing. The first paragraph after
  the computer has been idle, or in a hidden window, can take several times as long. A paragraph
  that is nothing but numbers is far slower: about 0.23 s for 1,000 numbers of up to seven digits.
- Tested with HarfBuzz and CoreText through `hb-shape`. The demo page was looked at in
  Chromium and in WebKit, the engine of Safari, not in Firefox.
- **Microsoft Word needs two settings** (Word 16.118 on a Mac, looked at on 2026-12-28). Word
  leaves the font's rules off until "Use contextual alternates" is ticked for the text
  (Format > Font > Advanced), and blocks also need stylistic set 1 in the same panel. With these
  on, 200 made-up lines and 40 wrapped paragraphs printed from Word showed the same highlights as
  HarfBuzz gives for the same lines, cell for cell, and the 200 lines the same blocks. Like a
  browser, Word shapes each wrapped line by itself, so the limits of line wraps above hold there
  too: in the 40 paragraphs, 4% of the marked characters lost their mark to a line break. A file
  that Word opens in Compatibility Mode shows no marks at all. Word on Windows, Google Docs,
  LibreOffice and Pages were not looked at.
- **A PDF keeps what the program that wrote it put there.** The font cannot be applied to a PDF
  that exists already. A PDF made from text shown in the font looks the same as the page did,
  and its text layer depends on the program. Printed from Chromium, every character under a
  block could still be copied out with the system's PDF reader. Written with macOS's own text
  drawing, the characters under a block came out as a row of one letter, so their number still
  shows, and highlighted ones came out as the real text. Printed to PDF from Word's Print dialog,
  the same: one symbol for each character under a block, and the real characters under a
  highlight, each behind one stray symbol. Word's own Save As PDF was not looked at.
  None of this is redaction: details that must be gone have to be removed from the text itself.
