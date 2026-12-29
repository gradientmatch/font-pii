# Benchmark for personal details in US and Canadian English text

Working title; the final name is not chosen. This file is the rule book. The code is in `bench/`.
Results go in `docs/BENCHMARK-RESULTS.md`.

The benchmark asks one question of any tool: **given a text, which characters would you hide?**
It does not ask what kind each detail is. So a font, a list of patterns, a tagging model and a
language model can all be scored the same way.

**Scope.** Personal details in business and legal documents and messages, in English, from the
US and Canada. Technical material (source code, logs, terminal sessions, configuration and
data-export files) is outside the scope: sets of that kind are scored in the same way, shown in
a section of their own, and do not count in the headline.

This was decided on 2026-12-25, after the first scores on RedactionBench were known. That is why
the technical part stays published, and nothing was deleted. RedactionBench's documents are
divided by the data set's own category of each one:

- business, in the headline as `docs-redactionbench-business`: `academic`, `emails`,
  `financial`, `government`, `legal`, `medical` and `operations`, 115 documents;
- technical, outside the scope as `tech-redactionbench`: `code`, `files`, `logs` and
  `terminal`, 85 documents.

`files` (configuration files, key and wallet exports, server inventories and some CSV exports)
went to the technical part as a whole, whatever a single file of it holds.

**General text.** Social-media posts and Wikipedia sentences (`posts-wnut17`, `posts-btc` and
`wiki-fewnerd`) are not business or legal documents either. Since 2026-12-28 they are reported
in a table of their own, with a mean of their own, and do not count in the headline. This was
decided when every score on them was known. The font scored below its old mean on all three
(43.9, 68.7 and 73.0 against 74.4), and Presidio and NVIDIA's model score higher on each of them
than the font does, so the decision raises the font's headline against theirs. That is why the
three sets stay published next to the headline and are scored for every tool as before. Until that
date the headline averaged nine sets, these three among them; the font's mean F1 over the nine
was 74.4.

## 1. What counts as personal

Every character of a test text has one of three verdicts.

- **Core: must be hidden.** A detail that points to one person, or to one account or device of a
  person, or that gives access to it.
- **Optional: not scored.** A detail that describes a place, a group or a trait, or that some
  rule books count and others do not. Hiding it is not rewarded and not punished.
- **Ordinary: must stay visible.** Everything else.

The split follows the US HIPAA "Safe Harbor" list of identifiers, NIST SP 800-122 and the
guidance of the Office of the Privacy Commissioner of Canada. Where they disagree, the detail is
optional.

| kind | verdict | what it is |
|---|---|---|
| `name` | core | a person's given name, family name, full name, initials that stand for a name |
| `email` | core | email address |
| `phone` | core | phone or fax number, with its extension |
| `address` | core | street address line: number, street, unit, PO box, rural route |
| `postal` | core | US ZIP code or Canadian postal code |
| `birth_date` | core | a date of birth |
| `gov_id` | core | SSN, SIN, ITIN, passport number, other national or state identity number |
| `licence` | core | driver's licence, professional licence or certificate number |
| `tax_id` | core | a tax number of a person or a number the source labels as tax ID |
| `health_id` | core | health card, Medicare, health plan member, medical record number |
| `card` | core | payment card number |
| `card_code` | core | card security code (CVV), PIN |
| `bank` | core | bank account number, IBAN |
| `record_id` | core | customer, employee, student, member or other number given to one person |
| `username` | core | login name or handle |
| `secret` | core | password, API key, access token |
| `ip` | core | IPv4 or IPv6 address |
| `device` | core | MAC address, IMEI, other device identifier |
| `vehicle` | core | VIN, licence plate |
| `biometric` | core | a stored biometric identifier |
| `unspecified` | core | a detail the source says must be hidden, without saying what it is |
| `place` | optional | city, county, state, province, country, coordinates |
| `org` | optional | company or organisation name |
| `date` | optional | any date or time that is not a date of birth; age |
| `url` | optional | web address, domain name, cookie |
| `bank_code` | optional | routing, transit, institution and SWIFT numbers: they name a bank, not a person |
| `trait` | optional | occupation, education, gender, ethnicity, religion, politics, health facts |
| `title` | optional | "Mr.", "Dr.", a job title next to a name |
| `other` | optional | any other label of a source data set |
| `lookalike` | ordinary | ordinary text a set made to look like a detail; counted when marked (section 4) |

Known limits of this split: a name is core even when the person is famous or made up, because
a tool cannot know; a business phone number is core for the same reason.

## 2. What a tool gives

A detector is a function from one document (a string that may contain line breaks) to a list of
`(start, end, kind)`: character offsets of what it would hide, and `kind` either `"name"`,
`"detail"` or `None` when the tool cannot tell. Overlapping and touching ranges are merged.

## 3. Scoring

Only letters and digits are counted ("counted characters"). Spaces and punctuation never count.

For every core detail of the gold labels:

- **hidden**: all its counted characters are inside the tool's ranges;
- **part**: some are;
- **missed**: none are.

Gold details of one kind that overlap are one detail. Names with only spaces or tabs between
them are one detail too ("Maya" and "Chen" labelled apart count as "Maya Chen"); names on
different lines stay apart.

A **mark** is one merged range of the tool that holds at least one counted character.

- A mark is **right** if it touches a core detail and at least half of its counted characters
  lie in core or optional details.
- A mark is **ignored** if it is not right and at least half of its counted characters lie in
  optional details.
- Every other mark is a **false mark**.

The scores of one tool on one set:

| score | meaning |
|---|---|
| recall | hidden core details / all core details |
| precision | right marks / (right marks + false marks) |
| F1 | 2 · precision · recall / (precision + recall). **This is the headline of a set.** |
| leak | core counted characters left visible / all core counted characters |
| over-marking | ordinary counted characters hidden per 1,000 ordinary counted characters |
| false marks per 1,000 words | words are split at white space |

A set may also point out cells of ordinary text that are made to look like details (kind
`lookalike`). They are ordinary text in every score above. The report gives apart, per column,
how many of them a tool marked: a cell counts as marked when any letter or digit of it is
hidden.

Recall is strict on purpose: half a card number shown is a leak. Precision is not hurt when a
mark is a little too wide ("Mr. John Smith" for "John Smith"), but a mark that is mostly ordinary
text is a false mark, so hiding everything scores badly.

Per kind, the table gives the count and the share hidden, part and missed. A kind with fewer
than 20 details in a set is not shown alone.

**Splits.** Where a set says more about a detail than its kind (the set of section 5 does), the
report also gives the share fully hidden by way of writing, for names by country and how the
person was drawn (so the rare names are apart), and by sub-kind. They count core details only; a
sub-kind with fewer than 10 is left out, and they do not enter the headline.

**Name-only sets.** Some sets label only names. There, a tool's ranges of kind `"detail"` are
dropped before scoring. For a tool that gives no kinds, web addresses, `@handles`, `#tags`,
email addresses and runs of five or more digits are treated as optional. The classic
exact-match precision, recall and F1 of name spans are reported too, after cutting spaces and
punctuation from both ends, so the numbers can be set beside published ones.

Where a corpus gives words and not running text, the words are joined with single spaces. One
exception: the Broad Twitter Corpus gives "@" and the account name as two words, and they are
joined again without a space, as they were typed.

**The headline of the whole benchmark** is the plain mean of the F1 of all sets in section 4
except the general sets, the extra sets and the set outside the scope, with the mean recall and
the mean false marks per 1,000 words beside it. The rule of a plain mean was fixed before any baseline was run.
RedactionBench was added to the sets later, after baselines had been run on the others, and only
its business part counts, by the decision under "Scope". `emails-enron` was added on 2026-12-28
as a ninth set, because real business mail labelled by hand is what the scope asks for; no tool's
score on it was known when that was decided. `court-tab` was added the same day, because court
judgments labelled by hand are what the scope asks for and no set held any. No score on it by
this benchmark's measure was known then. What was known: the font's share of names found on the
development fifth of the same collection's training part (three quarters), and the scores of the
font and of other tools on the same test judgments by privaite-bench's measure
([PRIVAITE-BENCH.md](PRIVAITE-BENCH.md)). With the three general sets moved out and this one
added, the headline averages seven sets.

**Cost.** For each tool the report also gives the size on disk of everything it needs to run
and its speed in words per second on one stated machine.

## 4. The sets

Only text that may be shared: public research corpora and made-up values. No set holds details
of a real private person that were not public before. One, `emails-enron`, holds the names of
real employees, in mail that a US regulator put on the public record (below).

| id | text | labels by | details | licence | source |
|---|---|---|---|---|---|
| `emails-enron` | 411 real business e-mails of one US company | people | names; e-mail addresses are optional | public record, no licence stated; not shipped | Enron e-mail name sets (Minkov, Wang and Cohen 2005), test folders of both collections |
| `court-tab` | 127 real judgments of the European Court of Human Rights, in English | people | names; initials, places, organisations, dates and codes are optional | MIT | Text Anonymization Benchmark (Pilán, Lison and others 2022), test part |
| `essays-crapii` | student essays; real details swapped for made-up ones | people | names, email, phone, address, IDs, usernames | CC BY-NC 4.0, not shipped | Cleaned Repository of Annotated PII |
| `support-presidio` | customer messages from written templates | template | 10 kinds | MIT | Presidio research, `synth_dataset_v2.json` |
| `docs-nemotron-us` | generated documents, US | generator | 30 kinds | CC BY 4.0 | Nemotron-PII test, fixed sample of 3,000 US rows |
| `docs-gretel` | generated documents | generator | 25 kinds | Apache 2.0 | Gretel PII masking, test |
| `formats-us-ca` | written contexts with made-up US and Canadian values, and look-alikes that must stay visible | by construction | all kinds | this project | section 5 |
| `docs-redactionbench-business` | 115 English business and legal documents, real and generated | people | not named; what must be hidden | CC BY 4.0 | RedactionBench, test, 7 categories |
| `posts-wnut17` (general) | real posts | people | names | CC BY 4.0 | WNUT 2017 test |
| `posts-btc` (general) | real tweets | people | names; account handles (`@name`) are optional | CC BY 4.0 | Broad Twitter Corpus, test part F |
| `wiki-fewnerd` (general) | Wikipedia sentences | people | names | CC BY-SA 4.0 | Few-NERD, supervised test, fixed sample of 5,000 |
| `tech-redactionbench` (outside the scope) | 85 English documents of code, technical files, logs and terminal sessions, real and generated | people | not named; what must be hidden | CC BY 4.0 | RedactionBench, test, 4 categories |
| `forms-hyperbots` (extra) | 100 generated pages of forms and statements | generator | 9 kinds, personal only | CC BY 4.0 | Hyperbots synthetic PII redaction |
| `mixed-openpii-en` (extra) | 1,256 generated English texts, region Canada | generator | 19 labels | CC BY 4.0 | ai4privacy OpenPII mini 10k |
| `formats-canpii` (extra) | 980 template sentences with Canadian identifiers and sentences with none | template | 6 kinds of identifier, in 6 kinds of ours | Apache 2.0 | canpii's own corpus generator |
| `mixed-pretendata` (extra) | 1,800 generated mails, tickets, chats, clinical notes, log lines and prompts, US | generator | 36 types of value | MIT | pretendata |
| `lookalikes-pretendata` (extra) | 100 generated CSV tables, US formats and Canadian SINs, with columns of look-alikes | generator | 26 columns of details, 13 of controls | MIT | pretendata |

**RedactionBench.** The two sets above are parts of one set, `docs-redactionbench`: 200
documents, 101 real and 99 generated. Tools are run on the whole set, and the predictions for a
part are cut out of those saved for the whole, so the counts of the two parts add up to the
counts of the whole and no tool is run again. Time per document is not known for a part. The
whole set has no column or section of its own in the results. A span marked `mandatory` is core (kind `unspecified`, as the set does not
say what it is), `contextual` is optional (kind `other`) and `benign` is ordinary text. The set
gives one entity in pieces where signs lie between its parts (a phone number, an IP address).
Pieces of one entity are joined into one detail when only signs, with no letter, digit or line
break, lie between them; pieces further apart stay details of their own. A detail that holds no
letter or digit is left out, as there is nothing in it to score. Results are also split by the
document's category and by real or synthetic.

The data set also has a measure of its own, R-Score, and a leaderboard. The saved predictions
are scored with its official scorer in [REDACTIONBENCH.md](REDACTIONBENCH.md), written by
`bench/rscore.py`, over the whole set and over each of its two parts; that measure does not enter the scores or the headline of this benchmark.

**The e-mail set.** `emails-enron` is made of two collections of Enron mail in which Einat
Minkov, Richard C. Wang and William W. Cohen labelled every personal name by hand ("Extracting
Personal Names from Email: Applying Named Entity Recognition to Informal Text", HLT/EMNLP 2005):
*meetings*, the messages of folders named "meetings" or "calendar", and *random*, one message
drawn at random from a user drawn at random. The mail itself was made public by the US Federal
Energy Regulatory Commission. The split is the paper's own:

- `emails-enron`, the test folders: 247 e-mails of *meetings* and 164 of *random*, 47,195 words,
  1,622 names (532 and 1,090). 75 of the e-mails hold no name.
- `emails-enron-dev`, the training folders: 729 and 516 e-mails, 169,808 words, 5,785 names. Tools
  may be tuned on this part. It is not reported.

The texts are read from the source's plain-text archives ("Minorthird format": the e-mail as it
was, with the labels in files of their own), with carriage returns removed. The source's other
format writes the labels into the text and puts a space behind every name and before most, which
changes the text a tool reads, so it is not used. Label lines of the source for e-mails that are
not in its archive (302, all in the training folders of *meetings*) are left out.

The labels are taken as they are, and it is a name-only set (section 3). A name that the mail's
line wrap splits is one detail over two lines (113 of the 1,622), which a tool that reads one
line at a time must find on both lines to hide it. A few labels are wrong: two names in one
span, or a word that is no name. Results are split by collection.

The source does not label the name inside an e-mail address (`first.last@company.example`), so
the set cannot say whether a mark there is right. Every e-mail address in the texts (2,980 in
the test part) is therefore an optional detail, for every tool: a mark inside one is ignored,
as a mark on an account handle is in `posts-btc`. This was decided after the first scores had
been seen (2026-12-28). Without it, 770 to 1,392 marks of each GLiNER model, more than three
quarters of all their wrong marks, were names inside addresses counted as wrong: the small
model's F1 on the set was 55.6 and is 81.6 with the rule (core kinds: 55.7 and 77.5), NVIDIA's
was 79.2 and is 90.5 (core kinds: 80.1 and 90.6), Presidio's was 77.0 and is 77.2. Both fonts
hide a whole address as an address, which a name-only set drops, so their scores are the same
either way.

The archives hold the names of real employees. They are not among this project's files, and no
line of them is quoted in this project's documents, tests or examples.

**The court set.** `court-tab` is the test part of the Text Anonymization Benchmark (TAB; Pilán,
Lison, Øvrelid, Papadopoulou, Sánchez and Batet, 2022; Norsk Regnesentral; MIT): 127 judgments
of the European Court of Human Rights in English, 107,109 words, in which people marked every
personal identifier by hand and said how much it needs masking to protect the applicant. A
judgment that several people marked is taken once: as marked by an annotator whose work was
quality-checked when there is one, else by the first annotator by id.

It is a name-only set (section 3), with 931 names: 239 that name the person to protect directly,
675 that the annotators call quasi-identifiers and 17 they would leave unmasked. All three count
alike, as a tool that reads one line cannot know whose name matters, and results are split by
them. The source marks "Mr" or "Judge" as part of the name; here the honorific is a title, which
is optional, and the name starts behind it. A person given only as initials or one letter
("A.B.", "X") is already anonymised and is optional. The set's other labels are optional too:
places, organisations, dates and times, demographic words, quantities, and codes. The codes are
application and file numbers in European forms, which are not the US and Canadian formats this
benchmark is about. So this set measures names in court prose, and nothing else. They are
European judgments: it says nothing about how docket numbers or parties are written in US and
Canadian courts, for which no labelled set was found.

- `court-tab`, the test part: 127 judgments, 931 names.
- `court-tab-dev`: the 195 judgments of the source's training part whose document number divides
  by five, 270,632 words, 2,359 names. Tools may be tuned on this part. It is not reported.

This project's name model is trained on the other four fifths of that training part.

**Extra sets.** An extra set is scored and shown in the results in a section of its own, with
its per-kind and split tables (the Hyperbots pages are split by document type), but it is not
part of the headline mean:

- the Hyperbots pages label personal details only, so a tool that also hides a company's phone
  number or address is counted wrong there;
- the OpenPII values are often not valid: 286 of the 322 card numbers fail the checksum, the
  social numbers have ten digits, and most postal codes are the first half only;
- the canpii sentences label Canadian identifiers only (below), so any other personal detail a
  tool hides in them, such as one of the made-up telephone numbers, counts as a wrong mark;
- both pretendata sets are made by one outside tool: its text documents label only the values
  it planted, and they come from a handful of fixed templates.

**The canpii corpus.** canpii (Apache 2.0) is a set of Presidio recognizers for Canadian
identifiers, with a generator of labelled sentences written by its authors from templates. The
set is made once with the generator's own defaults (`build_corpus(n_per_template=10,
seed=2026)`, which includes its lowercase Quebec health numbers) from the source at commit
`dc63f185f8da`, and only the English sentences are kept: `bench/make/canpii_corpus.py` writes
`data/canpii-corpus/corpus.jsonl`. It labels five kinds of identifier of canpii's own and the
SIN: health number (`health_id`), passport and SIN (`gov_id`), Business Number (`tax_id`),
bank account (`bank`) and driver's licence (`licence`). Its bank label also covers transit and
routing numbers, which name a bank and not a person: a value made by the corpus's transit
template (`DDDDD-DDD`) or routing template (nine digits starting with 0) is `bank_code`, which
is optional, and only an account number is `bank`. The 580 sentences without an identifier
(phone numbers, dates, order numbers, amounts, near misses, and unrelated numbers next to a
telling word) are documents with no details. Results are split by identifier and by whether the
sentence has a context word. canpii's recognizers were built and tuned against this corpus, so
its scores there say little about other text.

**The pretendata sets.** pretendata (MIT) is a generator of test data with answer keys. It
is run from the source at commit `f3c809bf4449`, generator version 5, with its US locale; it
has no Canadian one. `bench/make/pretendata_sets.py` writes both sets to `data/pretendata/`.

- `mixed-pretendata`: 300 documents of each of its six text packs, seeds 2026 to 2031 (one
  a pack), as the program writes them. The six packs have 35 templates of fixed English text
  between them, so this measures the values far more than the sentences around them. Some
  templates carry Indian and British identifiers (Aadhaar, PAN, UPI, NHS numbers); they are
  details of a person and count. Results are split by type of value and by pack.
- `lookalikes-pretendata`: ten layouts of a CSV export with ten tables of 20 rows each, seeds
  2100 to 2109 (one a layout). 26 columns hold details; 13 hold controls, which are ordinary
  text: identifiers with a broken check digit, never-issued SSNs, swapped card digits, order
  and tracking numbers, stock codes and timestamps. The headers are not pretendata's own,
  which name the controls as such, but what a business export might say (`batch_id`,
  `receipt_no`, `reference_no`). There are no street addresses: the generator has no such
  column.

Types are mapped to the kinds of section 1 by the meaning they have there, not by what
pretendata says a detector should do. So a date of birth and a ZIP code are core, and a city, a
routing number, a diagnosis code, an internal host name and a user agent are optional. An EIN
belongs to a business and an NPI is a health-care provider's number from a public register,
which organisations have too, so both are optional. A session cookie is optional, as
the Nemotron cookie label is; the whole of a URL that carries a password is a secret. A transaction
number and the generator's test string for script injection are ordinary. Numbers pretendata
breaks on purpose are ordinary, although a real number with a typing error would be a detail:
a tool that hides by shape alone is marked for it, which is what those columns measure.

Of `forms-hyperbots`, `mixed-openpii-en`, `formats-canpii` and the two pretendata sets only
scores are read. So it is for `emails-enron`: its development part is read item by item, its
test part never. When that set was first scored (2026-12-28) nothing in the font had been changed
for it or trained on it; its makers had read e-mails of the development part and counted what
the font missed there. Its F1 was 76.5 then. The font's fixed steps for names in e-mail headers
(`docs/NAMES-RESULTS.md`, round 10) were written afterwards from the development part, and the test
part was scored once more when they were finished (83.8). Both parts are mail of one company, in
the header formats of its mail programs, so that gain is no measure for other mail.
Of `court-tab` only scores are read too; `court-tab-dev` is read item by item. When `court-tab`
was first scored here (2026-12-28) the font was as it stood after the e-mail round, and nothing
in it had been changed with a score of this set in view. Its name model had been trained on four
fifths of the source's training part two days earlier, and its makers had read the font's scores
on these test judgments by privaite-bench's measure.
Of RedactionBench the makers of this project's font read scores on both parts,
and on `tech-redactionbench` also the shapes, not the text, of its wrong marks, which led to one
rule (`pam_`). On the business part they also read counts of what loses score, by kind of rule and
by shape and never by text, and built three rules because of those counts (2026-12-28,
`docs/DETAILS.md`, Round 10: toll-free numbers, the last four digits, card expiry). The font's
gain on that part since then is partly fitted to it. At its first run on RedactionBench (2026-12-25), before any score of that set was
known, the font had an F1 of 62.0 on the whole set and an R-Score of 0.462. The name model was
retrained on legal and business text on 2026-12-26, when the scores on all of these sets were
known; none of their items was read for it. It was retrained once more that day for form pages,
because the score of `forms-hyperbots` had fallen: on made-up form lines of this project, with the
model chosen on development measures before any of these sets was scored again, and again with
no item read. Rules for court case numbers followed the same day (`docs/DETAILS.md`, Round 6),
written on lines of this project's own and counted on CUAD, the TAB training file and training
rows; no set of this benchmark labels such numbers, so a mark on one counts as a wrong mark here
unless it lies inside a labelled detail.

**Credits.** The Text Anonymization Benchmark (MIT; Pilán, Lison, Øvrelid, Papadopoulou, Sánchez
and Batet, "The Text Anonymization Benchmark (TAB): A Dedicated Corpus and Evaluation Framework
for Text Anonymization", Computational Linguistics 2022); RedactionBench (CC BY 4.0); Hyperbots synthetic PII redaction (CC BY 4.0);
ai4privacy OpenPII (CC BY 4.0); canpii (Apache 2.0);
pretendata (MIT); the Enron e-mail name sets of Minkov, Wang and Cohen (Carnegie Mellon
University, 2005; no licence stated), from the Enron mail made public by the US Federal Energy
Regulatory Commission.

A set that a tool's makers used for training or tuning is marked in the results ("seen").
This project's own model saw the training parts of Nemotron-PII, WNUT 2017, Gretel and
MultiCoNER and, since 2026-12-26, of the Broad Twitter Corpus (parts A, B, E and G) and of the
Text Anonymization Benchmark (TAB), and contract lines of CUAD. It was tuned on WNUT dev, Broad
Twitter part H, Gretel validation, and a held-back fifth of TAB's training part and of CUAD.
privaite-bench tests on TAB's test part, which is `court-tab` here and was not read. Its training code refuses the test parts above, but its makers read its scores on
the public ones while choosing between versions, and on `docs-gretel` and `docs-nemotron-us`
a few wrong marks of one version as well; the results say so. `formats-us-ca` was
written after the model; of that set only the development half is looked at.

The file `bench/kinds.py` maps every label of every source to a kind of section 1.

## 5. The set of US and Canadian formats

No public set tests Canadian details, so this one is built here. To keep it from fitting this
project's own detector:

- it is written by someone who has **not read** the detector's rules, tests or training code
  (`src/`, `train/`, `tests/`, `docs/DETAILS.md`, `docs/DESIGN.md`, `docs/NAMES*.md`);
- value formats come from the issuing bodies' own published rules, not from any detector;
- 876 contexts were written for it, in 35 groups of details (24 a group, 12 for each half);
  another 189 are Presidio's own templates, written by its makers (`templates.txt`, MIT;
  21 of its 210 lines are left out: no slot, a broken slot, a value neither country has, or a
  subject outside North America). Every context is filled five times;
- the people are made up from public name lists, the way the two populations carry names
  (below);
- the share of each way of writing a detail is fixed below, before any tool is run;
- every value is random; a match with a real number is chance.

Ways a detail is written, and their share of the contexts written for this set:

| way | share |
|---|---|
| a label right before the value ("SIN: 123 456 782") | 35% |
| inside a running sentence, with a cue word somewhere in the sentence | 15% |
| a form or table row, label in another cell | 15% |
| key and value in JSON, CSV or `key=value` | 15% |
| the label after the value, or on the line before | 10% |
| no label near the value | 10% |

The shares the built set came to are in its own notes
(`bench/data/formats-us-ca/README.md`), with the count of every kind, sub-kind and look-alike.

The set has a development half and a test half. No context, no core value, no look-alike and
no person's name is in both (places, organisations, dates and other optional words may be).
Tools may be tuned on the development half; only the test half is reported.

**People.** Given names and surnames are paired at random, so nobody in the set is a particular
person. Only years of birth 1940 to 2007 are counted.

| drawn how | US | Canada |
|---|---|---|
| `common`: given name and surname by how many people carry them | 80% | 55% |
| `french`: Quebec given name by frequency, French-Canadian surname | - | 25% |
| `rare`: given name borne by 200 to 2,000 people, surname of Census rank 20,000 to 150,000 | 20% | 20% |

Sources: US Social Security Administration first names (public domain); US Census Bureau 2010
surnames (CC0); Ontario baby names (Open Government Licence - Ontario); Statistics Canada
first names, table 17-10-0147-01 (Open Government Licence - Canada); first names of children
born in Québec, Retraite Québec (CC BY 4.0); French-Canadian surnames typed for this set.
Canada's other surnames are drawn from the US Census list. Every name detail says which way
its person was drawn (`source`), so results can be split by it.

These are the lists a name detector is likely to have been built from; this project's own name
model was built from all of them but the Statistics Canada one. The `rare` people are the
fairer test of names, and the results give them apart.

Look-alikes that must stay visible: order, invoice, ticket and tracking numbers, part and model
numbers, ISBN and UPC codes, prices, amounts, measurements, version numbers, years, times,
flight numbers.

## 6. Fair play

- Each tool runs with the settings its own documentation gives first. If a tool takes a list of
  kinds, a second run asks only for the core kinds; both runs are reported.
- Where a documented setting clearly hurts a tool, the setting that helps it is used and said
  here. The small GLiNER model is asked for the labels of its card without `first name` and
  `last name`, and finds that overlap are kept: asked for both labels together with `name`, it
  hid 61% of the names of the development half of `formats-us-ca`; this way, 88%. Both choices
  were made on that development half.
- `presidio-canpii` and `presidio-canpii-core` are Presidio with canpii's recognizers added to
  the engine as canpii's readme says for an existing one (`register_all`, English), which also
  switches on Presidio's own recognizers for the SIN and the Canadian postal code. For this
  pair only, results below a score of 0.4 are dropped, because canpii's documentation asks for
  that threshold. It is applied to the whole engine, as its readme does, so it also drops
  Presidio's own finds below 0.4 (on a made-up sentence tried, Presidio's postal-code
  recognizer scored 0.3): on the development half of `formats-us-ca` that gave
  `presidio-canpii` recall 58.5% and precision 77.8% against plain Presidio's 61.4% and
  74.7%. The other Presidio rows keep every result.
- NVIDIA's GLiNER PII model is asked for the labels of its own training data and runs with the
  threshold its card gives (0.3); overlapping finds are kept, as for the small model, and
  nothing else was chosen for it on any set. Its card says it was
  trained on Nemotron-PII, which the note under `docs-nemotron-us` repeats.
- Seven detector models of RedactionBench's leaderboard are run on RedactionBench only, each
  from a local folder with the settings its own card gives; no threshold or label of theirs was
  chosen by a score. `NAME` has all the model's labels, `NAME-core` only those of a core kind
  (for a model with fixed labels, the other finds are dropped; a GLiNER model is asked only for
  the core ones).
  - `tracer` (`perplexity-ai/PII-Tracer`): its own `predict()` with its Viterbi decoder. Its
    card says to hand documents over 4,096 tokens in pieces and no more: pieces of 4,000 tokens
    with 256 in common, each find kept from the piece where it sits further from the edge.
    Its bfloat16 weights are read as float32.
  - `cobuildx-17m`, `-32m`, `-68m` (`CobuildX-AI/cbx-pii-extractor-*`): the folder's own
    `PIIExtractor` as it comes, no score cut. Its `pii.py` passes an argument (`device`) that
    the installed library's rotary embedding does not take; the detector makes the class
    accept and ignore it.
  - `privacy-filter` (`openai/privacy-filter`): token classification, decoded by a Viterbi
    search over whole BIOES spans with the default biases of its `viterbi_calibration.json`
    (all zero). Its card says a document is read whole, but the attention of the installed
    library holds a full square of the tokens in memory. So the tokens are scored in pieces of
    4,096 with 2,048 in common, which covers what a token can see (128 to each side in each of
    8 layers) and should give the scores of the whole document (checked against a whole read on
    one made-up text of 5,796 tokens only); the search then runs over the whole.
    Its bfloat16 weights are read as float32: as bfloat16 the scores of a token moved with
    the length of the text around it.
  - `gliner2-fastino` (`fastino/gliner2-privacy-filter-PII-multi`): the 42 labels and the
    threshold 0.5 of its card; long texts by the library's `extract_entities_long` with its
    defaults (384 words, 64 in common).
  - `gliner-gretel` (`gretelai/gretel-gliner-bi-large-v1.0`): the labels of the example of its
    card and its threshold 0.7; overlapping finds kept, as for the other GLiNER rows; pieces
    with 64 words in common, each find kept as for `tracer`.

  Their labels map to the kinds of section 1 as follows (`bench/kinds.py`).

  | kind | `tracer`, `privacy-filter` | `cobuildx-*` | `gliner2-fastino` |
  |---|---|---|---|
  | `name` | `private_person` | `PERSON` | `person`, `full_name`, `first_name`, `middle_name`, `last_name` |
  | `email` | `private_email` | `EMAIL` | `email` |
  | `phone` | `private_phone` | `PHONE` | `phone_number` |
  | `address` | `private_address` | `ADDRESS` | `address`, `street_address` |
  | `postal` | - | - | `postal_code` |
  | `birth_date` | - | `DATE_OF_BIRTH` | `date_of_birth` |
  | `gov_id` | - | `NATIONAL_ID`, `PASSPORT` | `government_id`, `national_id_number`, `passport_number` |
  | `licence` | - | `DRIVERS_LICENSE` | `drivers_license_number`, `license_number` |
  | `tax_id` | - | `TAX_ID` | `tax_id`, `tax_number` |
  | `health_id` | - | `PATIENT_ID` | - |
  | `card` | - | `PAYMENT_CARD` | `payment_card`, `card_number` |
  | `card_code` | - | - | `card_cvv` |
  | `bank` | `account_number` | `BANK_ACCOUNT` | `bank_account`, `account_number`, `iban` |
  | `record_id` | - | `CUSTOMER_ID`, `EMPLOYEE_ID` | `account_id`, `sensitive_account_id` |
  | `username` | - | `USERNAME` | `username` |
  | `secret` | `secret` | `SECRET` | `password`, `secret`, `api_key`, `access_token`, `recovery_code` |
  | `ip` | - | `IP_ADDRESS` | `ip_address` |
  | `unspecified` | `other_pii` | - | - |
  | `place` | - | - | `city`, `state_or_region`, `country` |
  | `date` | `private_date` | - | `card_expiry`, `sensitive_date`, `document_date`, `expiration_date`, `transaction_date` |
  | `url` | `private_url` | `URL` | - |
  | `bank_code` | - | - | `routing_number` |

  `other_pii` is a label of `tracer` only; it marks a detail to hide without saying which, and
  the model has no label for government numbers, so it counts as `unspecified` (core).
  `gliner-gretel` uses the labels of the `docs-gretel` set, mapped as that set's are.
- Versions, settings and the mapping from a tool's labels to `name` or `detail` are in the
  repository. One command reruns a tool on a set.
- The tools compared, with thanks: Cloaked Sans PII (font by Cloaked); Presidio by Microsoft
  (MIT) with spaCy's `en_core_web_lg` (MIT); `gliner-pii-small-v1.0` by Knowledgator
  (Apache 2.0); `gliner-PII` by NVIDIA (NVIDIA Open Model License); canpii (Apache 2.0),
  used with Presidio; PII-Tracer by Perplexity (MIT); `cbx-pii-extractor` by CobuildX,
  `privacy-filter` by OpenAI, `gliner2-privacy-filter-PII-multi` by Fastino and
  `gretel-gliner-bi-large-v1.0` by Gretel (all Apache 2.0). None of them is part of this
  project's font or shipped with it.
- Predictions are saved, so anyone can score them again or look at single errors.
- A font is scored as drawn: each line is shaped by HarfBuzz and a character counts as hidden
  when its glyph is a masking glyph. Fonts get one extra row, drawn in a box 80 characters wide.
- Under every table the report says what is known about which tool saw that set in training.
  This project's own font was never trained on a test part, but its makers read scores on the
  public test parts while choosing between versions. `formats-us-ca` was written after the
  model, by writers who were not allowed to read the detector's code, and only its development
  half is ever looked at while the detector is being improved. Whoever improves the detector
  may read that half item by item; of the test half only scores are read.
