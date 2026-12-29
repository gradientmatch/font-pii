# formats-us-ca

Written contexts filled with made-up US and Canadian values, with look-alikes that must stay
visible. It is the set of section 5 of `docs/BENCHMARK.md`. No value is a real person's; a match
with a real number is chance.

Made by `python -m bench.make.build --seed 20261225` from 876 written contexts and
189 templates, each filled 5 times. The same seed, contexts and names give the same
bytes. Do not edit these files by hand.

Templates: Presidio research, `templates.txt` (MIT, Microsoft); 21 of its lines are left
out (no slot, a broken slot, a value neither country has, or a subject outside North America). Lines
that name a social security number are filled for the US only. Their items have `source`
`presidio-template`.

`dev.jsonl`: 2665 items. `test.jsonl`: 2660 items. Tools may be
tuned on the development half; only the test half is reported. No context and no core value or
look-alike is in both halves (places, organisations, dates and other optional words may be).

One JSON object per line: `id`, `text`, `details` (`start`, `end`, `kind`, `sub`, and `way` on the
detail the context is about), `visible` (`start`, `end`, `what`, `hard`), `context`, `source`,
`country`. Offsets count characters.

| items by source | dev | test |
|---|---|---|
| `lookalike` | 150 | 150 |
| `presidio-template` | 475 | 470 |
| `written` | 2040 | 2040 |

## People

Given names and surnames are paired at random, so every person is made up. The table of people is
`people.csv`, from `python -m bench.make.people`. Only years of birth 1940 to 2007 are counted in
the name lists. Canada's non-French surnames are drawn from the US Census
list.

| source | US | Canada |
|---|---|---|
| `common` | 80% | 55% |
| `french` | - | 25% |
| `rare` | 20% | 20% |

`common`: given name and surname by frequency. `rare`: given name evenly from names borne by 200 to
2,000 people, surname evenly from Census ranks 20,000 to 150,000. `french`: Quebec given name by
frequency, French-Canadian surname.

A person is in a half only if every word of both names belongs to it, so the halves share no name.
Each name detail says its `source`.

Name sources:

- first names: US Social Security Administration, "Popular Baby Names" national data (public domain);
- surnames: US Census Bureau, 2010 Census surnames (CC0);
- Ontario baby names 1913 to 2025: "Contains information licensed under the Open Government Licence - Ontario";
- Statistics Canada, table 17-10-0147-01, first names: "Contains information licensed under the Open Government Licence - Canada" (Statistics Canada Open Licence);
- first names of children born in Québec, Retraite Québec (CC BY 4.0);
- French-Canadian surnames: a list typed for this set from common knowledge.

| people of the table usable | dev | test |
|---|---|---|
| `CA common` | 545 | 550 |
| `CA french` | 247 | 185 |
| `CA rare` | 202 | 196 |
| `US common` | 752 | 834 |
| `US rare` | 220 | 208 |

| name details | dev | test |
|---|---|---|
| `CA common` | 332 | 351 |
| `CA french` | 147 | 116 |
| `CA rare` | 139 | 109 |
| `US common` | 359 | 403 |
| `US rare` | 113 | 101 |

## Details by kind

| kind | dev | test |
|---|---|---|
| `address` | 365 | 380 |
| `bank` | 120 | 120 |
| `bank_code` | 40 | 10 |
| `birth_date` | 185 | 145 |
| `card` | 140 | 110 |
| `card_code` | 65 | 60 |
| `date` | 435 | 370 |
| `device` | 60 | 70 |
| `email` | 110 | 200 |
| `gov_id` | 255 | 255 |
| `health_id` | 430 | 425 |
| `ip` | 105 | 115 |
| `licence` | 120 | 130 |
| `name` | 1090 | 1080 |
| `org` | 155 | 120 |
| `other` | 15 | 10 |
| `phone` | 165 | 235 |
| `place` | 630 | 590 |
| `postal` | 300 | 255 |
| `record_id` | 255 | 210 |
| `secret` | 120 | 130 |
| `title` | 40 | 45 |
| `trait` | 30 | 25 |
| `url` | 25 | 25 |
| `username` | 95 | 100 |
| `vehicle` | 150 | 145 |

## Details by sub-kind

| sub-kind | dev | test |
|---|---|---|
| `address_ca` | 142 | 128 |
| `address_us` | 128 | 112 |
| `age` | 20 | 30 |
| `api_key` | 60 | 60 |
| `bank_ca` | 60 | 60 |
| `bank_us` | 60 | 60 |
| `birth_date` | 185 | 145 |
| `building_number` | 30 | 45 |
| `business_number` | 5 | 10 |
| `card` | 140 | 110 |
| `card_expiry` | 15 | 10 |
| `city` | 325 | 350 |
| `country` | 60 | 65 |
| `customer_id` | 80 | 65 |
| `cvv` | 35 | 30 |
| `date` | 375 | 310 |
| `day_of_week` | 10 | 0 |
| `ein` | 10 | 0 |
| `email` | 110 | 200 |
| `employee_id` | 95 | 70 |
| `health_ab` | 30 | 30 |
| `health_bc` | 30 | 30 |
| `health_mb` | 10 | 10 |
| `health_nb` | 10 | 10 |
| `health_nl` | 10 | 10 |
| `health_ns` | 10 | 10 |
| `health_on` | 60 | 60 |
| `health_pe` | 10 | 10 |
| `health_plan_us` | 60 | 60 |
| `health_qc` | 60 | 60 |
| `health_sk` | 10 | 10 |
| `imei` | 30 | 35 |
| `ipv4` | 95 | 85 |
| `ipv6` | 10 | 30 |
| `itin` | 60 | 60 |
| `job` | 10 | 10 |
| `licence_ca` | 60 | 68 |
| `licence_us` | 60 | 62 |
| `mac` | 30 | 35 |
| `medicare_us` | 60 | 60 |
| `member_id` | 40 | 45 |
| `mrn` | 70 | 65 |
| `name` | 1090 | 1080 |
| `nation_plural` | 5 | 0 |
| `nation_woman` | 0 | 5 |
| `nationality` | 15 | 10 |
| `org` | 155 | 120 |
| `passport_ca` | 25 | 35 |
| `passport_us` | 35 | 30 |
| `password` | 60 | 70 |
| `phone_ca` | 98 | 137 |
| `phone_us` | 67 | 98 |
| `pin` | 30 | 30 |
| `plate_ca` | 40 | 40 |
| `plate_us` | 40 | 45 |
| `postal_ca` | 153 | 130 |
| `region` | 215 | 150 |
| `region_name` | 30 | 25 |
| `routing_us` | 20 | 5 |
| `secondary_address` | 15 | 30 |
| `sin` | 65 | 60 |
| `ssn` | 70 | 70 |
| `street_name` | 50 | 65 |
| `student_id` | 40 | 30 |
| `title` | 40 | 45 |
| `transit_ca` | 20 | 5 |
| `url` | 25 | 25 |
| `username` | 95 | 100 |
| `vin` | 70 | 60 |
| `year` | 15 | 20 |
| `zip` | 147 | 125 |

## Main details by way of writing

| way | dev | test |
|---|---|---|
| `form_row` | 370 | 350 |
| `key_value` | 365 | 360 |
| `label_after` | 175 | 170 |
| `label_before` | 695 | 710 |
| `no_label` | 185 | 170 |
| `sentence` | 350 | 345 |

## Look-alikes

| what | dev | test |
|---|---|---|
| `amount` | 140 | 65 |
| `flight_number` | 25 | 45 |
| `invoice_number` | 30 | 52 |
| `invoice_number (hard)` | 25 | 38 |
| `isbn13` | 15 | 10 |
| `long_number (hard)` | 15 | 20 |
| `measurement` | 15 | 20 |
| `model_number` | 45 | 85 |
| `order_number` | 26 | 26 |
| `order_number (hard)` | 79 | 84 |
| `part_number` | 65 | 75 |
| `price` | 295 | 265 |
| `ticket_number` | 51 | 41 |
| `ticket_number (hard)` | 54 | 49 |
| `time` | 165 | 185 |
| `tracking_number` | 11 | 11 |
| `tracking_number (hard)` | 14 | 19 |
| `upc` | 15 | 10 |
| `version` | 65 | 85 |
| `version (hard)` | 25 | 40 |
| `year` | 65 | 50 |
| `year_range (hard)` | 5 | 15 |
