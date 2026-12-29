# Written contexts

One text file per group (`sin.txt`, `health_on.txt`, ...). People review them line by line.

## Format

```
%% group: sin
%% main: sin

=== sin-01 | half=dev | way=label_before | country=CA
Hi, payroll asked me to send this over again.
SIN: {{sin}}
```

- `%%` starts a comment line. `%% group:` and `%% main:` come before the first context. `main`
  lists the slots that are the detail the group is about (commas between them). A context needs
  only one of them.
- `===` starts a context: an id that is unique across all files, `half=dev|test`, `way=...`,
  `country=US|CA`, and optionally `region=XX` (a state or province code; it fixes the city,
  province and postal code, for example `region=ON` for an OHIP card).
- The lines up to the next `===` are the text, 1 to 8 lines. Blank lines at either end are cut.
- Each context is filled five times.

## Ways (of the main detail)

| way | meaning | per half, out of 12 |
|---|---|---|
| `label_before` | a label right before the value | 4 |
| `sentence` | inside a running sentence, with a cue word somewhere in it | 2 |
| `form_row` | a form or table row, label in another cell | 2 |
| `key_value` | JSON, CSV or `key=value` | 2 |
| `label_after` | the label after the value, or on the line before | 1 |
| `no_label` | no label near the value | 1 |

## Slots

`{{slot}}`, `{{slot.modifier}}`, `{{slot#2}}`. The country of the context decides `phone`,
`address`, `passport`, `licence`, `postal`, `bank` and `plate`.

**About a person** (`#2` is a second person; without a number it is person 1):
`name`, `title`, `birth_date`, `email`, `username`, `health_qc`.
`licence` and `licence_region` with the same number share a state or province.

- `name` alone mixes "Maya Chen", "Maya R. Chen" and "M. Chen". Modifiers: `.full`,
  `.lastfirst`, `.middle`, `.initial`, `.upper` (forms), `.lower`, `.chat` (lower case one time
  in ten), `.first`, `.last` (use after `{{title}}`).
- `birth_date` and `date` take `.iso`, `.slashes`, `.short`, `.month_day_year`, `.mon_day_year`,
  `.day_month_year`, `.dd_mon_yyyy`, `.ordinal`. Use `.iso` in CSV, or quote the slot: other
  forms have commas. `price` and `amount` can hold commas too: quote them in CSV.
- `birth_date.adult` (18 to 85 today), `.child` (under 16; 11 to 15 in practice), `.senior` (65+), also with a form
  (`{{birth_date.adult.iso}}`). The age belongs to the person.
- `name.first`, `name.last` and the other forms take `.lower` or `.upper` (not `.chat`).
- `username.at` writes `@maya_chen`.
- `username.handle` is a nickname not built from the person's name; `username.corp` is a staff
  login such as `kx40291`. Both can take `.at`.
- One slot takes at most one modifier of each kind; `--check` names the allowed ones.

**Identity and health:** `sin` `ssn` `itin` `passport` `passport_us` `passport_ca` `licence`
`licence_us` `licence_ca` `licence_region` `health_on` `health_bc` `health_ab` `health_sk`
`health_mb` `health_nb` `health_ns` `health_nl` `health_pe` `medicare_us` `health_plan` `mrn`

**Contact:** `phone` `phone_us` `phone_ca` `address` `address_us` `address_ca` `postal` `zip`
`postal_ca` `city` `region` `region_name` `country`

**Money:** `card` (`card.visa`, `.mastercard`, `.amex`, `.discover`) `cvv` (4 digits when the
card of the same number is American Express) `pin` `bank` `bank_us` `bank_ca` `routing_us`
`transit_ca`

**Records, logins, devices, vehicles:** `customer_id` `employee_id` `student_id` `member_id`
`password` `api_key` `ip` `ipv4` `ipv6` `mac` `imei` `vin` `plate` `plate_us` `plate_ca`
`plate_region`

**Optional details:** `org` `date` `url` `ein` `business_number` (and `title`, the places above)

**Look-alikes (stay visible):** `order_number` `invoice_number` `ticket_number`
`tracking_number` `card_like_number` `part_number` `model_number` `isbn` `upc` `price` `amount`
`measurement` `version` `year` `year_range` `time` `flight_number`. `.hard` asks for the shape
that looks like a personal detail, `.plain` for one that does not. A four-part all-digit version
comes only with `version.hard`.

**Narrower forms:**

- `measurement.weight`, `.length` (also distances), `.volume`, `.temperature`, `.data`, `.duration`,
  `.speed`, `.distance` (km or mi between places), `.size` (cm or in, of an object); plain
  `measurement` picks any unit. Use the one the sentence calls for.
- `price` and `amount` use the currency of the context's country (mostly `$`).
- `card_expiry` is the expiry of the card of the same number (`07/29`; optional, kind `date`).
- `bank_ca.account` is the account number alone, `bank_ca.full` is transit-institution-account.
- `transit_ca.branch` is the 5-digit branch number; `institution_ca` the 3-digit institution.
- `address.street` (never a box or route), `address.pobox`, `address.rural` (`RR 2`); also on
  `address_us` and `address_ca`.
- `licence_region` and `plate_region` give the name (Ontario); `.code` gives the two letters (ON).
- `ipv4.private`, `ipv4.public`, `ipv6.linklocal` (starts `fe80::`).
- All `time` slots of one context use the same clock, 12-hour or 24-hour.

You need not use every slot, or every slot of `%% main:`.

## Numbers: one value twice, two people, things that fit together

A number after `#` ties slots together. A slot with a number is the same value each time it
recurs; without a number each use draws a new one. `name`, `title` and `birth_date` always
belong to a person: the same number is the same person, though the form of writing may differ.

The same value twice:

```
Order {{order_number#1}} shipped. Quote {{order_number#1}} if you write to us.
```

A second person (with their own email address):

```
{{name#1}} <{{email#1}}> wrote on behalf of {{name#2}}, born {{birth_date#2}}.
```

A card and its matching security code (`cvv` follows the card of the same number, so an
American Express card gets 4 digits):

```
Card {{card.amex#1}}, security code {{cvv#1}}
```

An address block (city, region and postal code of one number fit together; use `#2` on all of
them for a second address):

```
{{address}}
{{city}}, {{region}} {{postal}}
```

`licence_region` fits `licence` of the same number, and `plate_region` fits `plate`. They are not
tied to the city of an address unless the header gives `region=`.

## Groups

`sin`, `health_on`, `phone` (written), and: `ssn`, `itin`, `passport`, `licence_us`, `licence_ca`,
`birth_date`, `name`, `health_qc`, `health_bc_ab`, `health_other` (sk, mb, nb, ns, nl, pe),
`medicare_us`, `health_plan_us`, `mrn`, `email`, `address_us`, `address_ca`, `postal` (zip and
postal_ca), `card`, `card_code`, `bank_us`, `bank_ca`, `customer_id`, `employee_id`,
`student_member_id`, `username`, `password`, `api_key`, `ip`, `mac_imei`, `vin`, `plate`,
`lookalike`. One file per group, named after it.

A group may cover several sub-kinds. Name them all after `%% main:`; each context holds at least
one of them:

| group | `%% main:` |
|---|---|
| `passport` | `passport, passport_us, passport_ca` |
| `health_bc_ab` | `health_bc, health_ab` |
| `health_other` | `health_sk, health_mb, health_nb, health_ns, health_nl, health_pe` |
| `postal` | `postal, zip, postal_ca` |
| `card_code` | `cvv, pin` |
| `student_member_id` | `student_id, member_id` |
| `ip` | `ip, ipv4, ipv6` |
| `mac_imei` | `mac, imei` |
| `plate` | `plate, plate_us, plate_ca` |

The `lookalike` group holds no personal detail at all. It has `%% main:` with nothing after it,
every context says `way=none`, and only look-alikes and optional details may be slots.

## Check your file

```
PYTHONPATH=. .venv/bin/python -m bench.make.build --check bench/make/contexts/mine.txt
PYTHONPATH=. .venv/bin/python -m bench.make.build --check bench/make/contexts/mine.txt --show
```

The first lists every problem (errors end with exit code 1; a way count off its share is a
warning). `--show` also prints one filled example of every context, with placeholder people
unless `--names PATH` is given.

## What makes a good context

- It is something a person really writes or a system really prints.
- **Every name, number, address, date, place and organisation is a slot.** Words typed straight
  into the text are scored as ordinary text, so a typed name would punish a tool for hiding it.
- About a third have two to five details of different kinds; about a third hold a look-alike.
- The `way` is true of the main detail as written.
- No context says much the same as another, in either half.

Good:

```
=== x-01 | half=dev | way=label_before | country=CA
Missed you at the desk. Callback number: {{phone}}

=== x-02 | half=dev | way=sentence | country=CA
The pharmacy says my health card was refused, although the one I showed reads {{health_on}}.

=== x-03 | half=dev | way=key_value | country=US
{"order": "{{order_number}}", "email": "{{email}}", "total": "{{price}}"}
```

Bad:

```
=== x-04 | half=dev | way=label_before | country=US
Hi Dana, SSN: {{ssn}}
```
A typed name: use `{{name.first}}`.

```
=== x-05 | half=dev | way=no_label | country=CA
My SIN is {{sin}}
```
The label is right there, so this is `label_before`.

```
=== x-06 | half=dev | way=sentence | country=US
The value {{ssn}} is a social security number that should be hidden.
```
Nobody writes this; it describes the test instead of being a text.
