# More details: birth dates, IP addresses, addresses, postal codes, cards

Extends `DESIGN.md`. Scope: the US and Canada, English text only (decided 2026-12-24). The same rule holds: `oracle.py` says what the font must do, and the font
must agree with it in HarfBuzz and CoreText. All patterns work on one line of text. "Boundary"
means no ASCII letter or digit directly before or after; next to birth dates, IP addresses and
street addresses, accented letters count too. Measured on the 100,000 training rows
of the dataset, never on the test file.

## Cards (changed)

A number in card groups (4-4-4-4, or 4-6-5 for 34/37) with one separator kind and a card prefix
is a card **even when the checksum fails**: in training, 8,291 of 8,335 such numbers are cards.
A number without separators still has to pass the checksum. When another separator and
digit follow, only a number that passes the checksum is a card (`4111 1111 1111 1111 12/25`).

## Birth dates (new kind `birth`)

A date is a birth date only when a cue word stands before it on the same line. A year alone is
no clue: that would hide historical dates.

- **Cue**, any case, whole words (a word is a run of letters): `born`, `birth`, `birthdate`,
  `birthday`, `dateofbirth`, `dob`, `d.o.b` with or without a last dot, `bday`. `date_of_birth` counts, because `_` is not a letter.
- **Between cue and date:** at most 5 words, no digit, and no `.`, `!`, `?` or `;` that is
  followed by a space. (The dot of `D.O.B.` is part of the cue.) Other punctuation is fine.
- **Date:** `1986-03-04`, `1986/3/4`, `1986.03.04`; `04/03/1986`, `4-3-1986`, `04.03.1986`, also
  with a two-digit year; `March 4, 1986`, `Mar. 4th 1986`, `4 March 1986`, `4th of March, 1986`,
  the forms with a month name also without a year. English month names, full and short, first letter in either case, or all capitals. Month 1-12
  and day 1-31 where the order makes that clear. `T` and a time may follow a date.
- **Masked:** the date only, not the cue.
- **Line edge:** a cue followed by the start of a date at the end of the text masks that start
  (`born on 1986-03-`, `born March`). A lone one- or two-digit number directly after `<` is not
  such a start (`happy birthday <3`).

Not matched: `opened on May 2, 1975`, `updated 1975-05-02`, `born in 1975`.

## IP addresses (new kind `ip`)

- **IPv4:** four numbers 0-255 without leading zeros, joined by dots; boundary; no `.` plus digit
  on either side.
- **IPv6:** eight groups of 1-4 hex digits joined by `:`; or a form with exactly one `::`, at
  least two groups and fewer than eight, and at least one decimal digit. No letter, digit or `:`
  directly on either side. Times (`10:30:45`), MAC addresses and `std::add` are not matched.

## Canadian postal codes (new kind `postal`)

`A9A 9A9` with the letters Canada Post uses (first `ABCEGHJ-NPRSTVXY`; the others also exclude
`D F I O Q U`). One space between the halves: capitals or small letters. No space: capitals only.

## Street addresses (new kind `address`)

- **House number:** 1-6 digits; may have `-12`, `/12`, a letter, or ` 1/2`. No comma after it, and
  no `$` before it.
- **Street:** an optional direction, 1-4 name words, a street type, an optional direction, and an
  optional unit. A name word starts with a capital, or is a number with `st nd rd th`, or is
  `of`/`the` (not as the first word); it has no dot inside except in `St.`. All capitals count too.
- **Street types:** about 45 common ones with their short forms, plus Canadian ones (`Crescent`,
  `Gate`, `Grove`, `Heights`, `Gardens`, `Mews`, `Sideroad`, `Concession Line`). The full US Postal
  Service list was tried: its rare words (`River`, `Key`, `Ways`, `Island` ...) gave about 2% of
  the right matches and most of the false ones.
- **Unit without a type:** number, 1-4 capitalised words and `Apt`, `Apartment`, `Suite` or `Ste`
  with a number is an address too (`1050 Bewick Apt 4`).
- **Numbered roads:** house number and `Highway 7`, `Hwy 41 West`, `County Road 12`, `Route 9`.
- **Unit:** `, Apt 4`, ` Unit 12B`, `, Suite 500`, ` #4`, and since Round 9 a floor.
- **Boxes:** `PO Box 123`, `P.O. Box 123`.
- **Masked:** from the house number to the last part above, and since Round 9 the town, state,
  code and country behind it (below).
- A street without a number (`Maple Street`) is not an address, and it is not a name either.

Some words cannot stand directly before a type, because the phrase is not a street: `Supreme Court`,
`Food Drive`, `MPG Highway` and similar. The list is tuned on training rows.

International orders such as `Via Roma, 42` are out of scope for now.

## Round 2: ZIP codes, labelled numbers, vehicles and devices (decided 2026-12-25)

The whole font may now be up to 200,000 bytes of WOFF2 (the user's decision: quality first, but
under 200 KB). These rules may bring it to at most 191,000 with the present name model. Found on
3,000 US development rows before this round: all 265 ZIP codes, 183 of 184 bank routing numbers,
all VINs, MAC addresses, CVVs and PINs, and 82% of account numbers were visible.

If size or speed does not allow everything, keep the kinds in this order of importance: ZIP,
cards and phone extensions, bank and card numbers, health and government numbers, vehicles, MAC,
personal IDs, logins and secrets.

### Cards (changed again)

- 16 digits in 4-4-4-4 also start with `62` or `644`-`649`.
- 14 digits in 4-6-4 that start with `300`-`305`, `36`, `38` or `39` are a card.
- As before: in groups a card even when the checksum fails; without separators the checksum
  must pass.

### Phone (changed): extensions

After a North American phone number an extension belongs to the match: an optional `,`, an
optional space, then `x`, `ext`, `ext.` or `extension` (any case), then at most two of space
`.` `:` `#`, then 1-6 digits, boundary behind. So `398-225-1585 x362`, `871.224.7473x307`,
`(416) 555-0199, ext. 22`. The number alone still matches when the extension is malformed.

### ZIP codes (new kind `zip`)

- **After a state:** a state or territory as two capitals (boundary before), or its full name
  (each word with a capital first letter, the other letters in either case; no boundary needed
  before it), then `,` and a space, or one space, then 5 digits and optionally
  `-` and 4 digits, boundary behind. The first two digits must fit the state (table below), so
  `Columbus, OH 43228`, `Stafford, Virginia 22554` and `CA, 92647` match and `ID 12345`,
  `OR 12345` and `IN 20240` do not.
- **After a label:** the labels `zip`, `zip code`, `zipcode`, `postal code`, `postcode` and
  `post code`, with the gap of labelled values below, then 5 digits and optionally `-` and 4.
- **Masked:** the ZIP only. City and state stay, as with Canadian postal codes.
- Five digits alone are not a ZIP. A ZIP on the line after its state is not found.

First two digits by state: AL 35-36, AK 99, AZ 85-86, AR 71-72, CA 90-96, CO 80-81, CT 06,
DE 19, DC 20, FL 32-34, GA 30-31 39, HI 96, ID 83, IL 60-62, IN 46-47, IA 50-52, KS 66-67,
KY 40-42, LA 70-71, ME 03-04, MD 20-21, MA 01-02, MI 48-49, MN 55-56, MS 38-39, MO 63-65, MT 59,
NE 68-69, NV 88-89, NH 03, NJ 07-08, NM 87-88, NY 10-14, NC 27-28, ND 58, OH 43-45, OK 73-74,
OR 97, PA 15-19, PR 00, RI 02, SC 29, SD 57, TN 37-38, TX 75-79 88, UT 84, VT 05, VA 20 22-24,
WA 98-99, WV 24-26, WI 53-54, WY 82-83.

### Numbers that explain themselves

- **MAC address (kind `mac`):** six pairs of hex digits joined by `:`, or all by `-`, with at
  least one letter `a`-`f` among them (lottery numbers and times have none); boundary; no further
  `:` or `-` with a hex digit on either side.
- **VIN (kind `vin`):** 17 capitals and digits without `I`, `O`, `Q`, the last five digits, at
  least two letters; boundary. After the labels `vin`, `vehicle identification` or
  `vehicle identifier`: any 17 characters of that alphabet.
- **Medicare number (kind `health`):** `1EG4-TE5-MK73`: digit 1-9, capital, capital or digit,
  digit, `-`, capital, capital or digit, digit, `-`, two capitals, two digits; boundary.
- **Canadian business number (kind `taxid`):** 9 digits, an optional space, `RT`, `RC`, `RP`,
  `RM`, `RR` or `RZ`, and 4 digits; boundary.

### Labelled values

One mechanism for many kinds: a **label**, a **gap** and a **value**, all on one line.

- **Label:** whole words in any case, but no capital behind a small letter inside one word
  (`pasSword` is no label; `accountNumber` and `PASSWORD` are). Between the words of a label one
  space, `_` or `-`, or nothing. A possessive `'s` behind a word that is not the last is ignored
  (`driver's license`). The label starts where no letter stands before it, and ends where no
  letter follows, or where a small letter is followed by a capital (`userId`). `cvv2` and `cvc2`
  take no digit behind them. A label whose last word is `number`, `id`, `no`, `identifier`,
  `plate` or `key`, and `ssn` and `mrn`, is also found with an `s` behind it (Round 8); a capital
  `S` counts only behind a capital (`IDS`), so in `idS8U` the `S` starts the value.
- **Gap:** any number of gap words (`number`, `numbers`, `no`, `nos`, `num`, `nbr`, `code`, `id`,
  `ids`, `is`, `was`, `are`, `of`, `the`, `as`, `which`, `such`) and of space `: # , - = ( ) [ ] " ' * | _`. A `.` only
  directly behind `no`, `num` or `nbr`. Nothing else: no other word, no digit, no sentence end.
  A digit, transit, ZIP, tax, passport, plate or VIN value does not run into the gap behind a
  second label.
- **Masked:** the value only.
- A value that an earlier kind has taken stays that kind.

Value shapes:

| shape | what |
|---|---|
| digits *n* | exactly *n* digits; boundary |
| id | letters and digits with single `-`, `/`, `.` or spaces inside, with a run of at least three digits; not three or four digits alone (a year is no value). A space goes on only when what follows starts with a digit and a letter or digit, or with 1-5 capitals or digits and then a digit |
| plate | one group of 5-10 capitals and digits; or two groups of 2-4 joined by one space; or groups joined by `-`, the first of 1-4, the others of 1-6, at least five capitals and digits in all; with a digit; boundary |
| bare | letters and digits with single `-`, `/`, `.` inside, no space, starting with a capital or digit; it starts with a capital and holds four digits in a row that do not start with `19` or `20` (five in a row always do), or starts with six digits; not six to ten digits alone with one space and a capital behind |
| token | letters and digits with single `-` inside, at least 8 characters, with a digit |
| word | letters and digits with up to three of `. _ -` between them, at least 3 characters, that hold a digit, `.` or `_`; behind `user name` and `user id` also any such word when the gap has `:` or `=` |
| secret | at least 6 printable characters without a space that hold a digit or one of `! @ # $ % ^ & + = ? ~`; it neither starts nor ends with `. , ; : * ) " '`, and no more than two of these stand in a row inside |

| kind | labels | value |
|---|---|---|
| `routing` | `routing`, `aba`, `rtn` | digits 9 |
| `routing` | `transit number`, `transit no`, `branch transit` | digits 5, optionally `-` and 3 digits |
| `routing` | `institution number`, `institution no`, `institution code` | digits 3 |
| `account` | `account`, `acct` | id |
| `cvv` | `cvv`, `cvc`, `cvv2`, `cvc2`, `security code` | digits 3 or 4 |
| `pin` | `pin` | 4-8 digits |
| `zip` | `zip`, `zip code`, `postal code`, `post code` | digits 5, optionally `-` and 4 digits |
| `taxid` | `ein`, `fein`, `tin`, `itin`, `tax id`, `tax identification`, `taxpayer id`, `taxpayer identification`, `employer identification`, `business number`, `gst`, `hst` | `DD-DDDDDDD`, 8 to 11 digits, or `DDD-DD-DDDD` |
| `passport` | `passport` | 6-9 capitals and digits: at most two capitals, then at least five digits |
| `licence` | `driver license`, `drivers license`, `driver licence`, `dl`, `license number`, `licence number`, `certificate number`, `permit number` | id |
| `plate` | `plate` (so also `license plate`) | plate |
| `vin` | `vin`, `vehicle identification`, `vehicle identifier`, `vehicle id` | 17 capitals and digits without `I`, `O`, `Q` |
| `health` | `health card`, `health number`, `ohip`, `phn`, `ramq`, `medicare`, `medicaid`, `mbi`, `beneficiary`, `health plan`, `policy number`, `policy no`, `policy id`, `insurance id`, `insurance number`, `subscriber id`, `mrn`, `medical record`, `patient id` | id |
| `id` | `employee id`, `employee number`, `staff id`, `customer id`, `customer number`, `client id`, `member id`, `membership number`, `student id`, `student number`, `badge number`, `national id` | id |
| `id` | `employee`, `customer`, `client`, `member`, `patient`, `student`, `subscriber` (each also with `s`), `with id`, `with the id`, `with identifier`, `with the identifier` | bare |
| `id` | `biometric identifier`, `biometric id`, `unique identifier`, `unique id`, `device identifier`, `device id` | token |
| `login` | `user name`, `user id` (so also `username`, `userid`), `login` | word |
| `secret` | `password`, `passcode`, `passphrase`, `pwd`, `api key`, `secret key`, `access key`, `access token`, `auth token` | secret |

Where a label already ends in a gap word (`customer id`, `license number`), that word is part of
the label. A shape may be made simpler where that is much cheaper in the font, when the
recall and false matches on training rows are reported and this text is changed to match.

Not matched, and each a unit test: `order number 046454286`, `invoice no. 20231107`,
`tracking number 1Z999AA10123456784`, `page 2 of 12`, `PIN the note`, `account opened in 2019`,
`password must be at least 8 characters`, `Username and password are required`,
`plate 4 of 12`, `policy of 2019`, `institution of 150 years`, `Last login: Monday`,
`Winning numbers: 05-12-23-34-41-49`, `LA 90210`.

A label on one line and its value on the next, or in the next table cell behind other text, is
not found. No line-edge rule covers these values: one that a browser wraps onto the next line,
or in two, shows in part or in full.

## Order

email, codes with a prefix, phone, card, ssn, sin, ip, mac, birth, address, postal, zip, vin, the Medicare and
business numbers, the labelled kinds in the order of their table with `case` (Round 6) behind them
all, then line edges, then the kinds of Round 10 (expiry, tail, code, number), then names.

## Limits

| | now | at most |
|---|---|---|
| WOFF2 | 181,244 before, 190,544 after | 191,000 after these rules; 200,000 for everything |
| 1,000 words in one paragraph (Chromium, after warm-up) | 13.6 ms before, 15.1 ms after (same session) | 15 ms, or 2 ms over the font before |
| 1,000 bare numbers (up to 7 digits), same browser | 0.23 s before, 0.24 s after (same session) | at most a quarter slower |
| Spaces safe to break at, in prose | 97.0% before and after | not below 90% |

## Round 3: shapes that explain themselves, and more labels (decided 2026-12-25)

Found on the development half of the US and Canadian formats before this round: the font hid 32%
of Ontario health numbers, 25% of Quebec ones, 17% of Canadian driver's licences and 3% of phone
IMEI numbers. The WOFF2 file may be at most 197,000 bytes, and shaping at most 12% slower than
before. The items are listed in order of importance. In this section a capital is `A`-`Z`.

### Health numbers (kind `health`)

- **Ontario, British Columbia, Nova Scotia:** ten digits in 4-3-3, with the same space or `-`
  twice and a first digit 1-9; boundary. A version code may follow (the same separator or a
  space, then two capitals, boundary) and belongs to the match. Without a version code there is
  no space or `-` with a digit behind the number. With or without one, there is no digit with a
  space or `-` in front: a 4-3-3 group inside a longer row of digit groups is no health number.
- **The same written together:** ten digits, the first 1-9, directly followed by two capitals;
  boundary.
- **Quebec:** four capitals and eight digits, written `AAAA DDDD DDDD` or `AAAADDDDDDDD`;
  boundary. Digits 3-4 are a month (01-12 or 51-62), digits 5-6 a day (01-31).
- **Medicare without dashes:** the eleven characters of a Medicare number written together
  (`1EG4TE5MK73`), with the positions of Round 2, and no letter `S L O I B Z`; boundary.

### Driver's licences (kind `licence`)

- **Ontario:** a capital and 14 digits, together or as `A1234-12345-12345` (the same `-` or space
  twice); boundary.
- **Quebec:** a capital and 12 digits, together or as `A1234-123456-12` (hyphens); boundary.

### IMEI (new kind `imei`)

- `DD-DDDDDD-DDDDDD-D`; boundary.
- 15 digits that start with `01`, `35` or `86` and pass the Luhn checksum; boundary.
- After the label `imei` (labelled values): any 15 digits, in either writing.

### Birth dates: day, month name, year

Behind a cue also `13-FEB-2000`, `13-Feb-2000`, `13-feb-00` and `3-Feb-2000`: a day, an English
month name (full or short, in small letters, with a first capital or in capitals) and a year of
two or four digits, with two hyphens or two slashes; no digit or letter behind.

### Labels: more ways to say "number"

- A **stem** is a label only when an ending follows it: after at most one space, `_` or `-`, one
  of the words `id`, `number`, `no`, `num`, `nbr` (any case, no letter or digit behind) or `#`.
  The ending is part of the gap, so `member no.`, `member #`, `memberID` and `Emp # ` work. A
  stem ends as every label does, so `memberno` in small letters is not found.
- `id` stems: `employee`, `emp`, `staff`, `payroll`, `badge`, `customer`, `cust`, `client`,
  `member`, `membership`, `student`, `loyalty`, `national`. `badge` alone is a label too.
- `health` stems: `hospital`, `hosp`, `patient`, `subscriber`, `health`, `health services`,
  `care card`, `policy`, `insurance`. So `health no.` and `care card number` work, and `health
  insurance no.` through `insurance`.
- `licence` stems: `licence`, `license`, `certificate`, `permit`. `operator license` and
  `operator licence` are labels alone.
- `emp`, `cust` and `hosp` may take a `.` (`Hosp. no. 4471203`).
- `chart` is a label when an ending follows, or `:` or `#` (see below).
- **More labels alone:** `hcn`, `hsn`, `uli`, `mcp`, `nam`, `phin` (health), `ppt` (passport).
- **Capitals only,** because they are common words in small letters: `NAM`, `MCP`, `ULI`, `HSN`,
  `HCN`, `PHIN`, `PPT`. The older labels `mbi`, `phn`, `mrn` and `dl` are found in any case, as
  before, and so are `ohip` and `ramq`.
- The `id` value shape also takes a single run of 5-16 capitals and digits with at least two
  digits (`TZ42E68`); no letter or digit behind.

Still not matched: `order number`, `invoice no.`, `tracking #`, `item no.`, `page no.`,
`room no.`, `unit number`, `flight no.`, `staff of 4000`, `member since 2019`, `chart 3 of 12`.

### Logins and secrets

- `login` labels: also `logon` (as `login`), `gamertag`, `handle`, `screen name` (as
  `user name`), and `user` when a `:` or `=` stands behind it. The value behind `user` does not
  start with a capital `A`-`Z`: `User: Lisa Buck` is left to the name model.
- **A sign behind a label** (`user`, `pass`, `chart`): at most two of space `"` `'` `*` `_` `)`
  `]`, then `:` or `=` (for `chart`: `:` or `#`).
- `secret` labels: also `pw`, `token`, `bearer`, `secret`, `client secret`, `temporary password`,
  `temp password`, and `pass` with a sign. Behind a label of this row, a value that holds a run
  of ten or more letters with a small letter and a capital that is not the run's first letter is
  a secret too (`aAaAaaAaaaAAaaaA`, not `Complexity`).
- `cvv` labels: also `3-digit code`, `4-digit code` (no letter straight in front) and
  `card code`.
- **Account handle (new kind `handle`):** `@` at the start of the line or behind a space or one
  of `( [ " '`, then a letter and at least two more letters, digits or `_`; a dot may stand
  between two of these characters. No letter or digit behind. It is no handle when the part
  behind its last dot is `com`, `net`, `org`, `edu`, `gov`, `ca`, `us`, `uk`, `io` or `co` (any
  case): that is an address of the web or of mail. It is looked for behind the labelled values.

## Round 4: nine small gaps (decided 2026-12-25)

- **SIN and SSN behind a label.** Nine digits behind `ssn`, `sin`, `social security` or
  `social insurance` are a labelled value in any letter case; no checksum is asked. `ss` counts only
  with `#` or behind its ending words, `social` only with `is`, `:` or `#` in the gap. `social
  security code` with one space, hyphen or underscore before `code` is read as the card's
  `security code`, not as this label. This replaces
  the older upper-case keyword rule. `social insurance` written as one word (`SocialInsurance`) is
  the label, but its second half is no health stem of its own. `health care` is a health stem.
- **Dotted MAC** (kind `device`): `0a1b.2c3d.4e5f`, all capitals or all small, at least one letter
  and one digit, nothing glued, no dot and hex digit on either side.
- **ZIP+4** (kind `zip`): `DDDDD-DDDD` with no letter, digit or hyphen glued to it.
- **Rural routes** (kind `address`): `RR` or `R.R.`, an optional space or space and `#`, one to
  three digits: `RR 7`, `RR #7`, `R.R. 7`, `RR7`.
- **French streets** (kind `address`): a house number; `rue`, `chemin`, `avenue`, `boulevard`,
  `côte`, `rang`, `montée`, `place`, `route` or `boul.`, `av.` (small, first capital or all
  capitals; the two short forms need their dot); up to two of `de`, `du`, `des`, `la` (a name word
  may be `St.`, as in `rue St. Jean`); optionally one
  small letter with an apostrophe (`d'`, `l'`); then one to three words with a first capital (behind
  the first, a unit word with its number ends the name), or a number with one letter and a street
  word with a first capital (`3e Avenue`). `Est`, `Ouest`, `Nord`, `Sud` or `O` may follow any
  street, and a unit as before.
- **Numbered streets**: house number, space, one to three digits, space, a known street type, then
  direction and unit as before: `10230 104 Street NW`. The house number has no leading zero. No
  other street begins inside one (nor the form with a unit and no street type), and no French
  street begins at a number inside another address.
- **`Line` and `Sideroad`** are street types only when the number has four or five digits
  (`8357 Bloor Line`, `4411 Fifth Line`, `12-4411 Fifth Line`), since ordinary phrases end in them
  (`24 Hour Crisis Line`, `the 50 Yard Line`). That number stands in front of the space: a house
  number, or the long number of a grid address (`5 W 10001 Line`). `Concession Line` stays behind
  any house number. `Concession` with a number is a road (`3170 Concession 5`).
- **Version numbers.** Four dotted numbers are no IP address when `version`, `versions`, `ver`,
  `build`, `builds`, `release`, `firmware`, `update`, `changelog` or `patch` stands in front, with at
  most two words between and no digit. Between two of these one or two of space `:` `#` `=` `(` `"`
  `'` `.` `,` `-`, and one to four in front of the number; `v1.2.3.4` stays as before.
- **Ticket numbers.** Ten digits written together are no phone number behind `ticket`, `claim`,
  `order`, `citation`, `dossier`, `case`, `invoice`, `reference`, `ref`, `confirmation`, `booking`,
  `tracking` or `file`, with an optional `no` or `number`, and up to three of space `#` `:` `.`
  before each. A number with separators is still a phone number.

## Round 5: narrow spaces

The font is for business and legal documents. Text taken from PDF and word processor files often
has narrow spaces between the groups of a number or the words of a name.

- **Narrow no-break space (U+202F), thin space (U+2009) and figure space (U+2007)** are read
  exactly as the no-break space (U+00A0) is, by every rule and by the name model. The font maps
  all of them to the glyph of the space (`cmap`), so they are drawn as wide as a space.
  `Call 416` U+202F `555` U+202F `0199` marks the phone number.
- **`pam_`.** The name of a Linux login module is not a person: the small-letter word `pam` with
  `_` right behind it is not a name, and neither is the word right behind that `_`
  (`pam_unix`, `pam_limits`). Nothing else about `_` changed: `mary_jones`, `invoice_mary_jones.pdf`,
  `pam` alone and `Pam Smith` are marked as before.
- **WOFF2 compression.** The build compresses the WOFF2 in a few ways and keeps the smallest. The
  size of one setting moves by more than a thousand bytes with any small change to the font.

## Round 6: court case numbers

In a legal document the case number leads straight to the parties in a public register. The new
labelled kind `case` masks it, with the label, gap and value of "Labelled values"; only the value
is masked.

- **Labels:** `case`, `docket`, `court file`, `civil action`, `criminal action`, `cause`, `index`,
  `appeal`, in any case. Each needs an ending (`no`, `number`, `num`, `nbr`, `id` or `#`, as the
  stems of Round 3); `docket` is also a label with `:` behind it, as `chart` is.
- **`use case` and `test case` are no labels:** `case` is none when the word in front of it is
  exactly `use` or `test` (any case, no letter in front of that word) with one space, `_` or `-`
  between them (`Use Case ID: UC001`, `test_case_id=88213`). `Contest Case No.` and `End of test.
  Case No.` are labels.
- **Not labels:** `claim`, `file` alone, `application`, `reference`, `matter` and a bare `No.`
  (`Smith v. Jones, No. 19-1392`): insurance claims, loan applications and office files are not
  court cases.
- **Value:** letters and digits in groups joined by single `-`, `/`, `.` or spaces, and one `:`
  behind a first group of one or two digits (`2:19-cv-01234-JAK`). A space goes on only behind a
  digit or a capital (so `Case No. of the year 2019` is nothing), and only in front of what the
  `id` shape allows or of two capitals, a space and a digit (`2021 CV 000123`). The value holds
  at least two digits in a row.
- **No case number:** one to four digits alone, with or without a decimal part of one or two
  (`1024`, `2019`, `104.2`), and a date (`2021-03-04`, `4/3/2021`; any two of `-`, `/`, `.`).
- **Behind `case` and `index`, digits alone of any length are none either:** support desks and
  offices number their cases so (`case no. 3866983924`), statistics and catalogues their index
  numbers (`price index number 10425`). Behind the other six labels five digits or more are a
  case number (`Docket No. 123456`).
- A value that an earlier kind has taken stays that kind, and `case` comes last among the
  labelled kinds. A secret can end in one of these labels (`docket#`); the number behind it is
  still found.
- As for the other labelled kinds there is no line-edge rule: a number that a browser wraps onto
  the next line, or in two, shows in part or in full.

Measured on 2026-12-26, with the reference, on material used for development:

| text | marks | what they are |
|---|---|---|
| CUAD, 510 contracts | 5 | case 4, docket 1; four court cases and one carrier docket of a transport authority |
| TAB training file, 1,014 judgments | 31 | all behind `case`; of the 31 case and application numbers labelled there that stand behind one of the labels, 29 are masked whole (missed: `IX K 2252/01`, `2 BvR 2268/12`) |
| Nemotron, 90,000 training rows | 321 | case 289, docket 28, cause 3, appeal 1; 62 inside a labelled detail, 14 partly, 245 outside |
| Gretel, 50,000 training rows | 130 | case 126, docket 3, civil action 1; none inside a labelled detail |

Neither generated set labels court case numbers, so in the benchmark such a mark counts as a wrong
mark: 7 more on `docs-nemotron-us` and 9 more on `docs-gretel`, with the headline mean F1 unchanged
at 71.3. The rules cost 1,292 bytes of WOFF2 (171,564 to 172,856). The drawn font and the reference
agree on every made line of `tests/test_round6_font.py` in HarfBuzz and CoreText, and on all 27,549
documents of the benchmark.

## Round 7: clause numbers and ZIP spacing

### Clause numbers are no IP addresses

Contracts number their clauses four deep (`6.3.2.1`). Four dotted numbers are no IP address
when one of these holds; everything else stays an address as before.

- **Paragraph number:** the four parts are each 1 to 99, nothing but spaces stands in front of
  it on the line (the narrow ones of Round 5 too), and behind it stands a space, or a period and
  then a space. So `6.3.2.1.  $500` and `14.2.4.1 This Agreement` are nothing; `10.1.2.3` alone
  on its line, `10.1.2.3:8080`, `10.0.0.1 is the gateway` (a part is 0), `192.168.1.10 printer`
  and `(a) 6.3.2.1 applies` are marked.
- **A paragraph number inside a flattened line:** the same form (parts 1 to 99, a space or a
  period and a space behind) with three or more spaces directly in front, or a period or a
  semicolon and then one or more spaces, whatever stands before: `as follows:     8.1.2.1 The
  first day`, `in Section 15 below. 6.3.4.4 We`, `legal name; 9.2.7.2 as part`. A colon or a word
  is not enough, since real addresses stand behind them (`IP Address: 60.69.53.67 (Seller)`),
  nor is a comma or two spaces.
- **Section word:** `section`, `sections`, `subsection`, `subsections`, `clause`, `clauses`,
  `paragraph`, `paragraphs`, `article`, `articles` or `§` stands in front, as a version word
  does (Round 4): at most two other words, no digit. `§` may also stand straight in front
  (`§5.4.4.1`, `§§5.4.4.1`), as a word glued to a number never is an address.
- **A run:** it stands right behind one that these rules ruled out, with only ` through `,
  ` to `, ` and `, ` or ` (one space on each side, any case), `, `, or `-` or `–` (with or
  without a space on each side) between: `Sections 7.7.7.1, 7.7.7.2 and 7.7.7.11`. `, and `
  is none of these. Behind a version number no run starts.

**Line edges:** a browser shapes each wrapped line by itself. An address that a wrap puts at the
start of a line, with a space behind it and parts from 1 to 99, is not marked there.

The same forms are lost when they are addresses: `10.1.2.3 is the proxy` at the start of a
line, or behind a period and a space, and `the article information: 125.124.51.27 and
168.86.143.9` (both, the second as a run).

A clause number is still marked behind a colon and one or two spaces (`the following: 3.4.2.1
DISTRIBUTOR will`), behind a word or a comma, glued to a period (`A.5.3.1.1 Single Tones`), and
alone on its line.

### A ZIP code further from its state

Between the state and the ZIP stand an optional `,`, or an optional `.` behind the two letters
(not behind a full name), and then one to three spaces: `CA  92614`, `NJ. 08054`,
`Boston, MA,  02210`. The ZIP still begins as that state's ZIPs do. Not found: four or more
spaces, a tab, a line break, `CA.92614`, `California. 94043`. `IN  46204 units` is marked, as
`IN 46204` was: 46 begins Indiana's ZIPs. Street addresses end in front of the state and did
not change.

Measured on 2026-12-26, with the reference, before (`a69d61d`) and after:

| text | IP marks | ZIP marks |
|---|---|---|
| CUAD, training part, 408 contracts | 379, then 33 (197 paragraph numbers at the start of a line, 62 inside one, 84 behind a section word, 3 in a run) | 1,137, then 1,181 |
| CUAD, development fifth, 102 contracts (counts only) | 100, then 14 | 218, then 227 |
| Nemotron, 90,000 training rows | of 7,986 labelled IPv4, 7,980 hidden whole before and after | 4,331, then 4,332 (the new one labelled) |
| Gretel, 48,440 training rows | of 8,157 labelled IPv4, 8,131 hidden whole, then 8,129 (`article` above) | 90, then 90 |

The WOFF2 file grew from 172,856 to 174,496 bytes (at most 175,500). The drawn font and the
reference agree on the lines of `tests/test_round7_font.py` in HarfBuzz and CoreText, except
for a tab in CoreText (below).

## Round 8: numbers and codes behind labels

### Codes that carry their label (new)

`MRN`, `MED`, `HPBN`, `POL` (kind `health`), `EMP`, `CUST`, `CUS`, `CID`, `BIO` (kind `id`),
`ACCT` (kind `account`), `CERT` and `LIC` (kind `licence`), in capitals, then nothing, `_`, `-`,
or `-` and one capital, then 5 to 12 digits. No letter or digit directly in front or behind. The
whole code is marked, and no label is needed: `MRN-304417`, `EMP660213`, `ACCT-X55120983`.
Codes are found behind email addresses, so an address that starts with a code is hidden whole, and
in front of phone numbers. The prefixes come from the training parts of the Gretel and Nemotron
sets.

### Lists

Behind a value of a label, and behind a code, further values are marked without a label of their
own. Between two of them stands exactly `, and `, `, or `, `, `, ` and `, ` or `, ` & `, `; ` or
` / `.

- **Behind an `id`, `bare` or `token` value and behind a code:** letters and digits with single
  `-`, `/`, `.` inside, no space, with five digits in a row. Any number of them.
- **Behind nine digits, a tax, passport, plate or VIN value:** a value of the same shape, without
  a space. Any number of them.

A list ends at the first item that does not fit, or that something found earlier has taken.

### Role words, tokens, plates

The table above has the new rows. A role word alone takes only the `bare` shape; with an ending
behind it (`employee id`, `customer number`) the older, wider rules apply. A role word does not
end in front of a capital (`memberIdle`). A label written inside a value (`plate CUST-9953`,
where `cust` is no label here) does not end the value.

Three limits keep ordinary business text unmarked:

- **A year is not enough behind a role word:** `member FY2025 dues` and `client CY2024 results`
  stay, `customer R7044` and `customer R19044` are marked. A code such as `R1904` is lost with it.
- **A numbered company is no value behind a role word:** six to ten digits alone with one space
  and a capital behind (`Client: 1048822 Ontario Inc.`). `Patient 00518307 was admitted` and
  `customer 4471203, Halifax branch` are marked. This holds only for the value directly behind the
  role word, not for items of a list and not behind `employee id` and the like.
- **A plate with a hyphen holds at least five letters and digits,** so `Plate 12-B` and
  `base plate BP-4` stay. It holds for a plate in a list too.

### What is not covered

- No labels for claim, order, invoice, ticket or tracking numbers, none for
  `identification number`, no further role words, no free words in the gap, no user name behind
  `user` alone.
- A labelled value that an earlier kind has taken in part is not taken again: in
  `Account Number: 023-5678901234` the part a phone number rule took stays as it is.
- A `.` belongs to the gap only behind `no`, `num` and `nbr`, not behind `nos`.
- In a list, an item with a space in it is not found, and a fixed shape does not change from one
  item to the next.

### Cost

| | before | after |
|---|---|---|
| WOFF2, bytes | 175,664 | 177,956 |
| HarfBuzz time, contract lines | | 7.1% more |
| HarfBuzz time, lines with several details | | 8.2% more |
| HarfBuzz time, project documents | | 7.1% more |

The aim was at most 4% more time, and this round misses it. Measured on contract-like prose, the
list rules take about half of the added time, and the new labels, plural forms and gap words the
rest.

The reference marks the same as the prototype that the rules were written against, with the three
limits above, on 319,151 lines of development material. The drawn font and the reference agree on the lines of
`tests/test_round8_font.py` in HarfBuzz and CoreText.

## Round 9: town, state, code and country

`1420 Maple Street, Suite 400, Dunmere, IL 62704, USA` is one address. All of this is the kind
`address`, within one line.

### What is found

The words below are these. A *town* is one to three capitalised words with one space between them
(`New Dunmere`, `St. Louis`, `SALT LAKE CITY`). A *state* is the two letters of a US state, DC, PR
or a Canadian province or territory, in capitals only, with no letter, digit or joined word behind.
A *code* is an optional `.` or `,`, one to three spaces, then five digits with no letter, digit or
hyphen behind, or a ZIP+4. A code here needs no prefix that fits its state.

- **A tail behind an address** (a street, a road, a grid address, a unit without a street type, a
  French street or a box; not a rural route). The longest of these is taken:

  | form | example, the address being `12 Oak Street` |
  |---|---|
  | `, town, state` or `, town state`, a code or none | `, Dunmere, IL 62704`, `, Dunmere IL` |
  | ` town, state`, a code or none | ` Dunmere, IL` |
  | `, state` or ` state`, and a code | `, IL 62704` |
  | ` town state` and a code | ` Dunmere IL 62704` |
  | `, town, one or two capitalised words` and a code | `, Dunmere, New Jersey 07047` |
  | ` town, one or two capitalised words` and a code | ` Dunmere, Illinois 62704` |

  The dot of a short street type or direction may stand in front (`12 Oak St., Dunmere, IL`).
- **A country behind a tail:** an optional comma, one or two spaces, then `USA`, `U.S.A.`,
  `United States of America`, `United States` or `Canada`, as written or in capitals, with no
  letter, digit or joined word behind (`Canada's` is another word), and no code behind
  (`, USA 10230`: there the word may be the one in front of a code, as in
  `, Dunmere, Canada 10230`). Without a tail there is no country.
- **Town, state and code without a street:** `Dunmere, OR 97201`, with a country if there is one.
  The comma and the code are required. Of more than three capitalised words in front of the
  comma, the last three are the town.
- **A floor is a unit:** one or two digits with `st`, `nd`, `rd`, `th` (small or capitals) and
  `floor`, `Floor` or `FLOOR`; or `Floor` or `FLOOR` and one or two digits. An address has a unit
  or a floor, not both.
- **Canada behind a postal code:** `K1A 0B1, Canada` is one `postal` span.

A state ZIP code (Round 2) is still found where a tail took the state and left the code.

### What is not covered

- A town and state with no street and no code (`Dunmere, IL`), and a town without a state.
- A street without a number: it is no address, so it gets no tail.
- A state written out, without a code behind it, or without a street.
- A state code that is also a street type or direction, where no comma stands in front of the
  town: in `12 Oak Street Dunmere CT 06102` the street ends at `CT` and the code stays.
- A rural route takes no tail.
- A state with a broken code behind it ends no tail: five digits and a hyphen that make no ZIP+4
  (`12 Oak Street, Dunmere, IL 62704-12`), or up to six digits with a letter outside ASCII glued
  on. The town and state stay, so that the ZIP rule can still read the state and mark `62704`.

`Customer, ID 48213` is marked, since `ID` is Idaho.

### The font

The tail is read from the carriers, behind the address rules. The word carriers that are left are
free by then, so they say more: two capitals, a state code, a word with a code behind it, a word
of a country. A tail starts only at the carrier an address ends in, which a date or an IP address
never has. Town, state and code without a street start at the state.

### Cost

| | before | after |
|---|---|---|
| WOFF2, bytes | 182,384 | 187,568 |
| TTF, bytes | 1,871,296 | 1,937,240 |
| GSUB lookups | 1,501 | 1,538 |
| glyphs | 2,917 | 2,937 |
| HarfBuzz time, 4,604 made-up lines | | 1 to 2% more |
| CoreText time, the same lines | | 0 to 2% more |

### Result

The rules were fixed on development material: on 121,515 lines of it the reference marks the same
as the prototype they were written against, but for 28 lines where it marks more (the dot behind a
short street type no longer ends the address). In 90 real contracts, counted against the marks of
a larger model, whole US and Canadian addresses hidden went from 25 to 140 of 171.

The benchmark was then run once. The drawn font and the reference agree on every document.

| | before | after |
|---|---|---|
| headline mean F1, seven sets | 82.3 | 83.0 |
| headline mean recall | 74.3 | 75.4 |
| wrong marks per 1,000 words, mean | 2.0 | 2.0 |
| `docs-redactionbench-business`, F1 | 70.0 | 75.0 |
| the same set, details hidden whole, of 1,886 | 1,093 | 1,233 |
| the same set, details hidden in part | 113 | 46 |
| the same set, wrong marks | 154 | 153 |
| RedactionBench's own score, business documents | 0.544 | 0.606 |
| `forms-hyperbots`, F1 (not in the headline) | 60.0 | 61.2 |

The other six headline sets moved by 0.03 points or less. In `support-presidio` 30 of 598
addresses are hidden whole, as before: what keeps the others visible is not known, since that set
is not read.

In Microsoft Word (16.118 on a Mac, with the two settings of `docs/DESIGN.md`) 124 made-up address
lines, printed to a PDF, are drawn as HarfBuzz draws them: every line and each of the 4,791 marked
characters, with the highlight and with the block.

## Round 10: what a label does not have to say

Until this round a number or code was found by a form that names its kind (a card, an SSN) or
behind a label. Many identifiers in business documents have neither: `Please look up K4829175`.
This round finds some of them by shape alone, and leaves visible some things that were marked
without being personal. All of it works within one line, behind everything the earlier rounds
found: a value counts only where nothing of it is taken yet. What stands directly in front of or
behind a value is read from the line as written, whatever was found there before.

### What is found

- **A code by its shape** (new kind `code`), in capitals and digits only. No letter, digit or one
  of `# / _ . -` stands in front; no letter, digit, `_` or `-` behind, no `.` or `/` with a letter
  or digit behind it, and no colon with a digit behind it (`2025-03-14T09:30` is a time).

  | shape | example | what it is |
  |---|---|---|
  | token | `K4829175` | one to three capitals, six to twelve digits, and one capital or none |
  | groups | `RX-204-88157` | two to five groups of capitals and digits with single hyphens between, the first of one to six characters and the others of one to eight; a capital somewhere and five digits or more in all |
  | digits | `4471-203-9958` | three to five groups of digits with single hyphens, the first of two to six digits and the others of one to ten; ten digits or more in all |
  | pairs | `ZT 48 21 97 K` | two capitals, six digits written together or in pairs, one capital, with single spaces between |

  The last shape is one that generated documents use for a social security number; written
  together it is a token.
- **A long number** (new kind `number`): 9 to 19 digits. No letter, digit or one of
  `$ # . , / _ -` in front; no letter, digit or `_` behind, and none of `. , / -` with a digit
  behind it.
- **Card expiry** (new kind `expiry`): a month of two digits, `/` with one space or none on
  either side, and a year of two or four digits with no digit or `/` behind it (`Exp: 09/27`).
  It stands behind one of `exp`, `expires`, `expiry`, `expiration`, `exp date`, `expiry date`,
  `expiration date`, `exp. date`, `valid thru`, `valid through`, `valid until`, `good thru`.
- **The last four digits** (new kind `tail`): four digits with no letter, digit or hyphen behind,
  behind one of `ending in`, `ending with`, `ending`, `last four digits`, `last 4 digits`,
  `last four`, `last 4` (`card ending 4821`). Not where `year`, `years`, `period`, `quarter`,
  `month`, `months`, `week` or `weeks` stands in front of the label (`year ending 2025`).
- **An SSN with spaced hyphens:** `123 - 45 - 6789` is the kind `ssn`, with the conditions of
  the plain form.

The two kinds of label are written in any case, with a space, `_`, `-` or nothing between their
words, and with the gap of Round 8 between label and value (`Exp. Date: 09/27`,
`last four digits: 4821`). A dot belongs to that gap behind an expiry label only. A label of which
an earlier rule took a part is no label.

### What stays visible

- **Toll-free numbers.** A North American number whose area code is 800, 833, 844, 855, 866, 877
  or 888 is a company's line: it gets no mark, and neither does its extension. It is decided by
  the digits, behind one leading `1`. A number that starts with `+2` to `+9` has a country code,
  not an area code (`+855` is Cambodia), and is marked as before. Nothing later marks such a
  number either.
- **The value behind a trade word.** Behind one of the words below, across the gap of a label,
  the next run of letters and digits (with single `-`, `/` or `.` inside) is neither a `code`
  nor a `number`: `Order number 730155208841 has shipped`. The words: `order invoice ticket po purchase part
  serial tracking project sow receipt transaction shipment recall incident reference ref quote
  booking model sku item batch lot isbn memo feedback assessment campaign claim catalog product
  version release form section exhibit schedule flight confirmation rma work barcode upc ean gtin
  roll accession session encounter citation error issue dossier file application waybill lading
  imo complaint exp iat nbf timestamp epoch build commit bug case docket patent cusip isin`, as
  whole words in any case. Every such word speaks for the value behind it, also where it is
  itself the value of the word in front (`Booking ref: 4471-203-9958`). The older kinds do not
  ask: `Case No. 2:21-cv-04417` is found as in Round 6.
- **A code with a trade prefix:** one that starts with `INV`, `ORD`, `PO`, `TKT`, `INC`, `PN`,
  `SN`, `SKU`, `REF`, `TXN`, `SHP`, `CLAIM`, `RMA`, `WO`, `SO`, `QU`, `ISO`, `ISBN`, `COVID` or
  `FORM` and then a hyphen or a digit (`INV-204-88157`).

### What is not covered

- **A shape says nothing about the owner.** A code or a long number is marked whether it names a
  person, a parcel or a part, unless a trade word or a trade prefix says otherwise. Such marks
  are the price of this round: see the wrong marks under "Result".
- **Dates and periods that look like a code.** `14-MAR-2025` and `2024-Q3` are marked. In 9,665
  development documents such a date is marked 52 times: 7 are details that must be hidden and 45
  are dates that may be. Such a period is marked 28 times: 12 are wrong marks, 16 may be hidden
  and none must be. A rule against periods moved no score and was not built.
- **`ending` with four digits is taken for a tail** wherever no period word stands in front:
  `the term ending 2027` marks the year.
- A code in small letters (`k4829175`), a group of more than eight characters, a code with two
  hyphens in a row.
- An expiry with a month of one digit (`9/27`) or without a label; four digits behind `last 4 of
  the card:`.
- A toll-free number is never marked, also where it is a person's own.
- No line-edge rule covers the new kinds: a code or number that wraps shows in part or in full.
  The line edges are worked out first, so half a phone or card number at a line edge is still
  taken as before, also where it is a code written out (`4471-203-9958` alone on a line).

### The font

`late_rules.py` runs behind the line edges, so whatever anything else found is a marked glyph by
then.

- **Labels and trade words:** the words of a line are tagged at both ends, a label or trade word
  marks its last letter, and the gap behind it is passed on glyph by glyph, as in Round 8. A
  trade word takes the first letter or digit behind its gap out of play; so does a trade prefix
  with the first letter of its code.
- **Codes and long numbers:** a mark glyph is put behind every capital, digit and hyphen of what
  could be one. A first pass from left to right counts along the marks (capitals and digits of a
  token, digits of a number, hyphens of a code in groups); a reverse lookup carries the answer
  back to the first mark; a second pass counts the digits of a code in groups and looks for its
  capital. The marks are then removed by ligature, which is what Word needs (`docs/DESIGN.md`,
  "Features").
- **Toll-free numbers** are found like any other phone number, with the first digit of the area
  code tagged, and given back at the very end, the extension with them.

The font's rule table has outgrown what fontTools writes by itself: see "Font" in
`docs/DESIGN.md`.

### Cost

| | before | after |
|---|---|---|
| WOFF2, bytes | 187,568 | 198,628 |
| TTF, bytes | 1,937,240 | 1,993,708 |
| GSUB lookups | 1,538 | 1,689 |
| glyphs | 2,937 | 3,018 |
| HarfBuzz time, 23,246 lines of development material | | 8 to 9% more |
| CoreText time, the same lines | | 8 to 9% more |
| Chromium, 1,000 words of the demo's paragraph, median of 31 | 16.4 ms | 17.8 ms |
| Chromium, 1,000 bare numbers of up to seven digits, median of 11 | 0.22 s | 0.23 s |

1,372 bytes are left under the limit of 200,000 (1,728 in the released build, whose name and
version entries differ: 198,272 bytes). About 1,400 bytes of the round keep the font
equal to the reference on one kind of made-up line (an extension glued to a toll-free number with
more text glued to it, `800-555-0142ext42X@`); a round that needs room can take them back at the
price of one more known difference.

### Result

The parts were found by reading what the font left visible in development material (the
training parts of the two generated document sets and the development half of the formats set),
and by counts on RedactionBench's business documents: which kinds of marks lose score there, by
rule kind and by shape, never by its text. Toll-free numbers, the last four digits and card
expiry were tried because of those counts, so the gain on that set is partly fitted to it. The
rule for a time came from development material: there 423 marks of the first build were the
start of a timestamp and none of them a personal detail.

On development material the reference with this round, against the one before:

| | before | after |
|---|---|---|
| formats, development half, F1 | 90.4 | 92.3 |
| the same, precision | 98.1 | 97.7 |
| generated documents (Gretel, training part, 3,000 documents), F1 | 82.5 | 87.5 |
| generated documents (Nemotron, training part, 2,000 documents), F1 | 94.6 | 95.2 |
| 408 real contracts, 3.2 million words: new marks | | 100 codes, 67 numbers |
| the same contracts: toll-free numbers no longer marked | | 26 |

The benchmark was then run once. The drawn font and the reference agree on every document.

| | before | after |
|---|---|---|
| headline mean F1, seven sets | 83.0 | 84.9 |
| headline mean recall | 75.4 | 78.3 |
| wrong marks per 1,000 words, mean | 2.0 | 2.3 |
| `docs-gretel`, F1 | 82.6 | 87.6 |
| `formats-us-ca`, F1 | 88.6 | 90.9 |
| the same set, precision | 97.3 | 95.9 |
| the same set, wrong marks | 94 | 153 |
| `docs-redactionbench-business`, F1 | 75.0 | 78.1 |
| the same set, details hidden whole, of 1,886 | 1,233 | 1,314 |
| the same set, wrong marks | 153 | 153 |
| `support-presidio`, F1 | 64.1 | 66.3 |
| `docs-nemotron-us`, F1 | 94.8 | 95.3 |
| RedactionBench's own score, business documents | 0.606 | 0.639 |
| the font's place there, of the 12 tools run here | 5 | 3 |
| `formats-canpii`, F1 (not in the headline) | 70.0 | 66.8 |
| the same set, precision | 66.7 | 60.4 |
| the same set, wrong marks | 139 | 195 |
| `tech-redactionbench`, F1 (outside the scope) | 63.6 | 64.8 |
| the same set, wrong marks | 1,233 | 1,421 |

`emails-enron` and `court-tab` score names only and did not move. `formats-canpii` is the one
set that fell: the font leaves 56 more wrong marks there and hides 3 more details whole. What
the marks are is not known, since that set is not read. Five other sets outside the headline
rose by 0.9 to 7.0 points of F1, and the three sets of posts and sentences did not move.

In Microsoft Word (16.118 on a Mac, with the two settings of `docs/DESIGN.md`) 284 made-up lines
of this round, printed to a PDF, are drawn as HarfBuzz draws them: every line and each of the
1,243 marked characters, with the highlight and with the block. Chromium loads the WOFF2 and
draws the same marks.

## Known differences between the font and the reference

On the inputs below the font and the reference do not mark the same characters. The first two
need a label written inside another label's value; there the reference marks a value that the
font leaves visible.

- **A second label inside an over-long run.** A label of the `id` value shape (`account`,
  `member id`) stands in front of one unbroken run of more than 16 capitals and digits, and that
  run holds another such label in capitals with its value written straight on it. Example:
  `acct TZ42E68NAM1EG4TE5`: the reference marks `1EG4TE5`, the font marks nothing.
- **A secret label inside a login value.** The value of a login label (`user id`, `username`,
  `login`) holds a `secret` label followed by `-` or `_` and a gap word (`num`, `number`, `id`,
  `is`, `of`). Example: `user id 3password-num:3empdl`: both mark `3password-num`, only the
  reference marks `3empdl`. This is older than Round 3.
- **A passport or VIN label inside a plate value.** A plate without a hyphen that holds `vin` or
  `ppt` in front of its last characters: in `PLATE # VIN7C` only the reference marks `VIN7C`. This
  is older than Round 8.
- **A second extension letter.** A phone extension with more letters and digits glued behind it
  (`ext. 22x5`, `ext.5ext5`): the font marks ` ext. 22`, the reference only the number. This is
  older than Round 3. Behind a toll-free number (Round 10) the font gives the number back and
  can leave such a glued extension marked (`800-555-0142ext.5ext5`), where the reference marks
  nothing.
- **A soft hyphen (U+00AD) in or beside a detail.** The shaper steps over it, the reference reads
  it as a character of the line. Example: `org` U+00AD `a@b.com`: the font marks `org` too. This
  is older than Round 5.
- **A tab in CoreText.** CoreText draws a tab with the glyph of the space, so the font reads it
  as a space there: it marks the ZIP in `CA` tab `92614`, and it does not mark `10.1.2.3` in
  front of a tab and text at the start of a line. The reference and HarfBuzz read a tab as no
  space. This is older than Round 7.
- **A state code as the town of the next.** In `PO Box 5 ME, LA, NE, 62704` the tail ends at `LA`,
  and `LA, NE, 62704` is a town, state and code too. The font marks the first only.
- **A unit in a French street.** In `8327 rue Corwyth Unit 12B` the font takes `Unit` as a name
  word and does not mark `12B`, nor anything behind it. This is older than Round 9.
