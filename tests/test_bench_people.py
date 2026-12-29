"""Tests of the table of made-up people and of the third-party templates."""

import collections
import contextlib
import csv
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

from bench.make import build, people

ROOT = Path(__file__).resolve().parents[1]
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def word(prefix, i):
    """A made-up name: Prefix plus three letters that stand for i."""
    return prefix + LETTERS[i // 676 % 26] + LETTERS[i // 26 % 26] + LETTERS[i % 26]


def put(path, text, encoding="utf-8"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)


def make_lists(folder):
    """Tiny lists in the formats of the real ones.  Names starting Com are frequent, Rar are
    between 200 and 2,000 in total, Few are rarer than that."""
    folder = Path(folder)
    given = [(word("Com", i), "FM"[i % 2], 100000) for i in range(40)] \
        + [(word("Rar", i), "FM"[i % 2], 500) for i in range(40)] \
        + [(word("Few", i), "FM"[i % 2], 50) for i in range(40)] \
        + [("Unknown", "F", 900000), ("Baby", "M", 900000), ("Infant", "F", 900000), ("Jo", "F", 100000),
           ("Q", "M", 900000)]
    for year in (1939, 1980, 2008):
        rows = [f"{name},{sex},{count if year == 1980 else 900000}" for name, sex, count in given
                if year == 1980 or name.startswith("Few")]
        put(folder / "ssa-first-names" / f"yob{year}.txt", "\r\n".join(rows) + "\r\n")
    surnames = ["name,rank,count,prop100k"]
    surnames += [f"{word('TOP', i).upper()},{i + 1},{100000 - i},1" for i in range(200)]
    surnames += [f"{word('DEEP', i).upper()},{20000 + i * 400},150,0" for i in range(300)]
    surnames += [f"{word('PAST', i).upper()},{150001 + i},100,0" for i in range(50)]
    surnames += [f"{n},{r},90000,1" for r, n in enumerate(
        ("OBRIEN", "MCDONALD", "MACDONALD", "MACIAS", "MACK", "DELACRUZ", "VANDYKE", "STPIERRE", "LI", "X"), 300)]
    surnames.append("ALL OTHER NAMES,0,29312001,1")
    put(folder / "census-2010-surnames" / "Names_2010Census.csv", "\r\n".join(surnames) + "\r\n")
    for sex, name in (("F", "female"), ("M", "male")):
        rows = ["Year/Année,Name/Nom,Frequency/Fréquence"]
        rows += [f"1960,{n.upper()},{count}" for n, s, count in given if s == sex]
        put(folder / "ontario-first-names" / f"{name}.csv", "\r\n".join(rows) + "\r\n", "utf-8-sig")
    rows = ["name,sex,year,count"] + [f"{word('Late', i).upper()},{('Female', 'Male')[i % 2]},1995,90000"
                                      for i in range(10)] + ["TOOLATE,Female,2010,9000000", "J,Male,1995,900000"]
    put(folder / "statcan-first-names" / "first-names.csv", "\r\n".join(rows) + "\r\n", "utf-8-sig")
    for stem, sex in (("filles", "F"), ("garcons", "M")):
        rows = ["PRENOMS,A_1980,A_2007,A_2008"]
        rows += [f"{word('QUE' + sex, i).upper()},900,<5,." for i in range(30)]
        rows += [f"MARIE {sex}VE,5000,.,.", "A ANNE,900000,.,.", "ADELE P.,900000,.,.", "X,900000,.,.",
                 f"LATE{sex},.,.,900000"]
        put(folder / "quebec-first-names" / f"{stem}.csv", "\r\n".join(rows) + "\r\n", "utf-8-sig")
    return folder


class People(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.data = make_lists(cls.tmp.name)
        cls.rows = people.generate(cls.data, seed=3, per_country=2000)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def of(self, country, source):
        return [r for r in self.rows if (r["Country"], r["Source"]) == (country, source)]

    def test_shares(self):
        counts = collections.Counter((r["Country"], r["Source"]) for r in self.rows)
        self.assertEqual(counts, {("US", "common"): 1600, ("US", "rare"): 400,
                                  ("CA", "common"): 1100, ("CA", "french"): 500, ("CA", "rare"): 400})
        self.assertEqual(list(self.rows[0]), ["Number", "Gender", "Title", "GivenName", "MiddleInitial",
                                              "Surname", "Country", "Source"])
        self.assertEqual([r["Number"] for r in self.rows], list(range(1, 4001)))

    def test_determinism(self):
        again = people.generate(self.data, seed=3, per_country=2000)
        self.assertEqual(self.rows, again)
        self.assertNotEqual(self.rows, people.generate(self.data, seed=4, per_country=2000))
        first, second = Path(self.tmp.name) / "a.csv", Path(self.tmp.name) / "b.csv"
        people.write(self.rows, first)
        people.write(again, second)
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_where_each_source_draws(self):
        for country in ("US", "CA"):
            common = self.of(country, "common")
            prefixes = ("Com", "Rar", "Few", "Jo") if country == "US" else ("Com", "Rar", "Few", "Jo", "Late")
            self.assertTrue(all(r["GivenName"].startswith(prefixes) for r in common))
            often = sum(r["GivenName"].startswith(("Com", "Late")) for r in common) / len(common)
            self.assertGreater(often, .9, "by frequency")
            for r in self.of(country, "rare"):
                self.assertRegex(r["GivenName"], "^Rar", "200 to 2,000 in total")
                self.assertRegex(r["Surname"], "^Deep", "ranks 20,000 to 150,000")
        for r in self.of("CA", "french"):
            self.assertRegex(r["GivenName"], "^(Que|Marie-)")
            self.assertIn(r["Surname"], people.FRENCH_SURNAMES)
        weights = collections.Counter(r["Surname"] in people.FRENCH_SURNAMES[:20] for r in self.of("CA", "french"))
        self.assertGreater(weights[True] / 500, 2 * 20 / len(people.FRENCH_SURNAMES))

    def test_no_non_names(self):
        for r in self.rows:
            for part in (r["GivenName"], r["Surname"]):
                self.assertNotIn(part, ("Unknown", "Baby", "Infant", "All Other Names", "Toolate", "Latef"))
                self.assertGreater(len(part), 1, part)
            self.assertNotRegex(r["GivenName"], r"(^| )\w( |$)|\.")

    def test_titles_and_initials(self):
        titles = collections.Counter((r["Gender"], r["Title"]) for r in self.rows)
        self.assertEqual({t for g, t in titles if g == "male"}, {"Mr.", "Dr."})
        self.assertEqual({t for g, t in titles if g == "female"}, {"Ms.", "Mrs.", "Dr."})
        doctors = sum(n for (_, t), n in titles.items() if t == "Dr.") / len(self.rows)
        self.assertAlmostEqual(doctors, .04, delta=.015)
        self.assertTrue(all(re.fullmatch("[A-Z]", r["MiddleInitial"]) for r in self.rows))
        initials = collections.Counter(r["MiddleInitial"] for r in self.of("US", "common"))
        self.assertEqual(initials.most_common(1)[0][0], "C")  # most fixture names start with C

    def test_writing_surnames(self):
        rng = people.random.Random(1)
        written = {name: collections.Counter(people.write_surname(name, rng) for _ in range(1000))
                   for name in ("OBRIEN", "MCDONALD", "MACDONALD", "MACIAS", "MACK", "DELACRUZ", "VANDYKE",
                                "STPIERRE", "SMITH")}
        self.assertAlmostEqual(written["OBRIEN"]["O'Brien"], 900, delta=40)
        self.assertEqual(written["OBRIEN"]["O'Brien"] + written["OBRIEN"]["Obrien"], 1000)
        for capitals, name in (("MCDONALD", "McDonald"), ("MACDONALD", "MacDonald"), ("MACIAS", "Macias"),
                               ("MACK", "Mack"), ("DELACRUZ", "De La Cruz"), ("VANDYKE", "Van Dyke"),
                               ("STPIERRE", "St. Pierre"), ("SMITH", "Smith")):
            self.assertEqual(list(written[capitals]), [name])
        self.assertEqual(people.write_given("MARY-ANN"), "Mary-Ann")
        self.assertEqual(people.write_given("D'ARCY"), "D'Arcy")
        self.assertEqual(people.write_given("JEAN PIERRE"), "Jean-Pierre")

    def test_double_surnames(self):
        rows = people.generate(self.data, seed=5, per_country=20000)
        common = [r["Surname"] for r in rows if (r["Country"], r["Source"]) == ("US", "common")]
        # Spaces also come from De La Cruz and its like, which the fixture draws too.
        particles = ("De La Cruz", "Van Dyke", "St. Pierre")
        hyphen = sum("-" in s for s in common) / len(common)
        spaced = sum(" " in s and s not in particles for s in common) / len(common)
        self.assertAlmostEqual(hyphen, .015, delta=.005)
        self.assertAlmostEqual(spaced, .015, delta=.006)


class Halves(unittest.TestCase):
    def test_every_part_of_a_name_is_in_the_half(self):
        singles = [word("Name", i) for i in range(200)]
        by_half = {half: [s for s in singles if build.name_half(s, s) == half] for half in build.HALVES}
        dev, test = by_half["dev"], by_half["test"]
        self.assertEqual(build.name_half(dev[0], dev[1]), "dev")
        self.assertIsNone(build.name_half(dev[0], test[0]))
        self.assertIsNone(build.name_half(dev[0], f"{dev[1]} {test[0]}"))
        self.assertIsNone(build.name_half(f"{dev[0]}-{test[0]}", dev[1]))
        self.assertEqual(build.name_half(dev[0], f"De La {dev[1]}"), "dev")
        # Accents and apostrophes do not make a different name.
        self.assertEqual(build.name_half("Côté", "Côté"), build.name_half("Cote", "Cote"))
        self.assertEqual(build.name_half("O'Brien", "O'Brien"), build.name_half("Obrien", "Obrien"))

    def test_people_of_a_country_and_source_in_the_items(self):
        with tempfile.TemporaryDirectory() as folder:
            data = make_lists(folder)
            names = Path(folder) / "people.csv"
            people.write(people.generate(data, seed=1, per_country=2000), names)
            with open(names, encoding="utf-8", newline="") as f:
                table = {(r["GivenName"] + " " + r["Surname"], r["Country"], r["Source"]) for r in csv.DictReader(f)}
            pools = build.read_names(names)
            for half in build.HALVES:
                for country in ("US", "CA"):
                    self.assertTrue(all(r["Country"] == country for r in pools[half, country]))
            written = {half: {r["GivenName"] + "|" + r["Surname"] for c in ("US", "CA") for r in pools[half, c]}
                       for half in build.HALVES}
            self.assertFalse(written["dev"] & written["test"])
            contexts = Path(folder) / "contexts"
            put(contexts / "name.txt", "%% main: name\n"
                "=== a | half=dev | way=no_label | country=US\n{{name.full}}\n"
                "=== b | half=test | way=no_label | country=CA\n{{name.full}}\n")
            items = build.build(names, 1, Path(folder) / "out", contexts=contexts)
            for half, country in (("dev", "US"), ("test", "CA")):
                for item in items[half]:
                    detail = item["details"][0]
                    self.assertIn((item["text"], country, detail["source"]), table)
            readme = (Path(folder) / "out" / "README.md").read_text(encoding="utf-8")
            for text in (
                    'first names: US Social Security Administration, "Popular Baby Names" national data (public domain)',
                    "surnames: US Census Bureau, 2010 Census surnames (CC0)",
                    'Ontario baby names 1913 to 2025: "Contains information licensed under the Open Government '
                    'Licence - Ontario"',
                    'Statistics Canada, table 17-10-0147-01, first names: "Contains information licensed under the '
                    'Open Government Licence - Canada" (Statistics Canada Open Licence)',
                    "first names of children born in Québec, Retraite Québec (CC BY 4.0)",
                    "French-Canadian surnames: a list typed for this set from common knowledge",
                    "Given names and surnames are paired at random, so every person is made up.",
                    "| `common` | 80% | 55% |", "| `french` | - | 25% |", "| `rare` | 20% | 20% |"):
                self.assertIn(text, readme)
            for text in ("world", "FakeName", "Fake Name"):
                self.assertNotIn(text.lower(), readme.lower())

    def test_too_few_of_a_source_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            names = Path(folder) / "people.csv"
            rows = people.generate(make_lists(folder), seed=1, per_country=2000)
            few = [r for r in rows if r["Source"] != "french"] + [r for r in rows if r["Source"] == "french"][:8]
            people.write(few, names)
            with self.assertRaisesRegex(build.BuildError, "french"):
                build.read_names(names)


TEMPLATES = r"""My card {{credit_card_number}} is lost. I am {{person}}.
How do I check my balance?
The corner of {street_name} and {street_name}
The {{nationality}} Border Force detained {{name_female}}.
Where is {{starship}}?
{{name}}\n{{building_number}} {{street_name}} St.\n{{city}} {{state_abbr}} {{zipcode}}
{{organization}} office\, {{phone_number}}
Send it to {{iban}} please.
Here is my SSN: {{ssn}}
His Social Security number is {{ssn}}
"""


class Templates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "templates.txt"
        self.path.write_text(TEMPLATES, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_skipped_templates_are_reported_with_a_reason(self):
        contexts, skipped = build.read_templates(self.path)
        self.assertEqual([c.id for c in contexts], ["tpl-0001", "tpl-0006", "tpl-0007", "tpl-0009", "tpl-0010"])
        self.assertEqual([c.half for c in contexts], ["dev", "test", "dev", "test", "dev"])
        self.assertEqual([c.country for c in contexts], ["", "", "", "US", "US"])
        reasons = dict((line, reason) for line, reason, _ in skipped)
        self.assertEqual(sorted(reasons), [2, 3, 4, 5, 8])
        self.assertIn("not a US or Canadian value", reasons[8])
        self.assertIn("no slot", reasons[2])
        self.assertIn("cannot be read", reasons[3])
        self.assertIn("not North American", reasons[4])
        self.assertIn("unknown slot {{starship}}", reasons[5])

    def test_text_and_items(self):
        contexts, _ = build.read_templates(self.path)
        self.assertEqual(contexts[1].body.count("\n"), 2)
        self.assertNotIn("\\", contexts[1].body + contexts[2].body)
        names = Path(self.tmp.name) / "people.csv"
        people.write(people.generate(make_lists(self.tmp.name), seed=1, per_country=2000), names)
        empty = Path(self.tmp.name) / "none"
        empty.mkdir()
        items = build.build(names, 1, Path(self.tmp.name) / "out", self.path, contexts=empty)
        every = items["dev"] + items["test"]
        self.assertEqual({i["source"] for i in every}, {"presidio-template"})
        self.assertFalse(any("way" in d for i in every for d in i["details"]))
        for half in build.HALVES:
            counts = collections.Counter(i["country"] for i in items[half]
                                         if i["context"] not in ("tpl-0009", "tpl-0010"))
            self.assertLessEqual(abs(counts["US"] - counts["CA"]), 1)
        for item in every:
            if item["context"] in ("tpl-0009", "tpl-0010"):
                self.assertEqual(item["country"], "US")
                self.assertEqual([d["sub"] for d in item["details"]], ["ssn"])
        self.assertFalse({i["context"] for i in items["dev"]} & {i["context"] for i in items["test"]})
        for item in [i for i in items["test"] if i["context"] == "tpl-0006"]:  # "{{street_name}} St." takes the name without its own type
            street = [d for d in item["details"] if d["sub"] == "street_name"][0]
            self.assertNotRegex(item["text"][street["start"]:street["end"]], r" (St|Ave|Road|Drive|Line)$")

    def test_every_mapped_slot_can_be_filled(self):
        pools = {half: build.PLACEHOLDER_PEOPLE for half in build.HALVES}
        for slot in build.TEMPLATE_SLOTS:
            for country in ("US", "CA"):
                context = build.Context("t", "template", (), "dev", "", country, "", f"{{{{{slot}}}}}",
                                        "presidio-template")
                fill = build.Fill(people.random.Random(slot), "dev", country, "", pools)
                text, details, _ = build.assemble(build.filled_template(context, fill), context)
                self.assertTrue(text and details, slot)

    def test_the_command_takes_the_templates_by_default(self):
        self.assertEqual(build.DEFAULT_TEMPLATES, ROOT / "data" / "presidio-research" / "templates.txt")
        self.assertEqual(build.DEFAULT_NAMES, ROOT / "bench" / "make" / "people.csv")


@unittest.skipUnless(build.DEFAULT_NAMES.is_file(), "people.csv not made yet")
class RealTable(unittest.TestCase):
    def test_every_half_and_country_has_plenty_of_every_source(self):
        pools = build.read_names(build.DEFAULT_NAMES)
        for half in build.HALVES:
            for country, sources in (("US", ("common", "rare")),
                                     ("CA", ("common", "french", "rare"))):
                counts = collections.Counter(r["Source"] for r in pools[half, country])
                for source in sources:
                    self.assertGreaterEqual(counts[source], 80, (half, country, source))


if __name__ == "__main__":
    unittest.main()
