"""Tests of the generators and the build of the set `formats-us-ca`."""

import collections
import contextlib
import csv
import datetime
import io
import ipaddress
import json
import random
import re
import tempfile
import types
import unittest
from pathlib import Path

from bench import kinds
from bench.make import build, canpii_corpus, checks as c, lookalikes as look
from bench.make import pretendata_sets, values as v

ROOT = Path(__file__).resolve().parents[1]
GIVEN = ("Maya Liam Olivia Noah Emma Lucas Sophie Ethan Chloe Owen Priya Mateo Hannah Caleb Nadia Julian "
         "Grace Dylan Amara Rohan Claire Marcus Elena Tobias").split()
SURNAMES = ("Chen Tremblay Gagnon Fraser Kowalski Bouchard Nguyen Macdonald Leblanc Fitzgerald Raman Alvarez "
            "Weisz Okafor Petrenko Marsh Holloway Sorensen Diallo Mehta Beaulieu Whitfield Vasquez Stein").split()

TEMPLATES = """My card {{credit_card_number}} has been lost. My name is {{person}}.
{{prefix}} {{last_name}} of {{organization}} lives at {{address}}, born {{date_of_birth}}.
Send {{first_name_female}} {{last_name}} the file at {{email}} or call {{phone_number}} about it.
ID {{ssn}}, licence {{us_driver_license}}, IP {{ip_address}}, site {{url}}.
{{name_male}} and {{name_female}} moved to {{city}}, {{state_abbr}} {{zipcode}}, {{country}} in {{year}}.
On {{day_of_week}} {{date_time}} the {{age}}-year-old {{nationality}} {{job}} left {{building_number}} {{street_name}} {{secondary_address}} {{postcode}} {{first_name_nonbinary}} {{first_name_male}} {{last_name_male}} {{last_name_female}} {{prefix_male}} {{prefix_female}} {{nation_woman}} {{nation_plural}} {{name}} {{first_name}}.
"""


def write_names(folder):
    path = Path(folder) / "names.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["Gender", "Title", "GivenName", "MiddleInitial", "Surname"])
        for i, given in enumerate(GIVEN):
            for j, surname in enumerate(SURNAMES):
                if (i + j) % 3 == 0:
                    out.writerow([("female", "male")[i % 2], ("Ms.", "Mr.")[i % 2], given, "K", surname])
    return path


def kinds_of_rule_book():
    text = (ROOT / "docs" / "BENCHMARK.md").read_text(encoding="utf-8")
    section = text.split("## 1. What counts as personal")[1].split("## 2.")[0]
    return {m[1]: m[2] for m in re.finditer(r"^\| `(\w+)` \| (\w+) \|", section, re.M)}


class CanpiiCorpus(unittest.TestCase):
    def test_english_sentences_with_their_spans(self):
        def example(language, spans):
            return types.SimpleNamespace(text="SIN 123", language=language, kind="sin",
                                         has_context=True, spans=spans)
        span = types.SimpleNamespace(entity="CA_SIN", start=4, end=7)
        rows = canpii_corpus.rows([example("fr", (span,)), example("en", (span,)),
                                   example("en", ())])
        self.assertEqual(rows, [
            {"id": "canpii-0", "text": "SIN 123", "kind": "sin", "has_context": True,
             "spans": [{"entity": "CA_SIN", "start": 4, "end": 7}]},
            {"id": "canpii-1", "text": "SIN 123", "kind": "sin", "has_context": True,
             "spans": []}])


class PretendataSets(unittest.TestCase):
    def test_a_table_is_a_csv_text_with_the_place_of_every_cell(self):
        rows = [{"a": "Ann", "b": 'x, "y"'}, {"a": "Bo", "b": 7}]
        text, cells = pretendata_sets.table_text(["a", "b"], {"a": "name", "b": "note"}, rows)
        self.assertEqual(text, 'name,note\nAnn,"x, ""y"""\nBo,7\n')
        self.assertEqual([(text[c["start"]:c["end"]], c["column"]) for c in cells],
                         [("Ann", "a"), ('x, ""y""', "b"), ("Bo", "a"), ("7", "b")])

    def test_every_column_of_a_layout_has_a_header(self):
        for name, columns in pretendata_sets.LAYOUTS.items():
            self.assertLessEqual(set(columns), set(pretendata_sets.HEADERS), name)
            self.assertLessEqual(set(columns), set(kinds.PRETENDATA), name)
            headers = [pretendata_sets.HEADERS[c] for c in columns]
            self.assertEqual(len(headers), len(set(headers)), name)

    def test_a_hundred_tables_of_twenty_rows(self):
        def generate(columns, count, seed):
            return [{c: f"{seed}-{n}" for c in columns} for n in range(count)]

        made = pretendata_sets.tables(generate)
        self.assertEqual(len(made), 100)
        self.assertEqual({t["text"].count("\n") for t in made}, {21})
        self.assertEqual(len({t["id"] for t in made}), 100)
        self.assertEqual(made, pretendata_sets.tables(generate))


class Validators(unittest.TestCase):
    """Known good and bad values, written by hand from the published rules."""

    def check(self, validator, good, bad):
        for value in good:
            self.assertTrue(validator(value), f"{validator.__name__} should accept {value!r}")
        for value in bad:
            self.assertFalse(validator(value), f"{validator.__name__} should reject {value!r}")

    def test_identity(self):
        self.check(c.is_ssn, ["123-45-6789", "123 45 6789", "123456789", "899-01-0001"],
                   ["000-45-6789", "666-45-6789", "900-45-6789", "123-00-6789", "123-45-0000",
                    "123-45 6789", "12-345-6789"])
        self.check(c.is_sin, ["046 454 286", "046-454-286", "046454286", "123 456 782"],
                   ["046 454 287", "123 456 789", "846 454 280", "123-456 782", "12345678"])
        self.check(c.is_itin, ["900-70-0000", "999-88-1234", "912 50 1234", "950940000"],
                   ["800-70-0000", "900-49-0000", "900-66-0000", "900-89-0000", "900-93-0000"])
        self.check(c.is_passport_us, ["123456789", "A12345678"], ["12345678", "AB1234567"])
        self.check(c.is_passport_ca, ["AB123456"], ["A1234567", "AB12345", "123456AB"])

    def test_licences(self):
        self.assertTrue(c.is_licence_us("A1234567", "CA"))
        self.assertTrue(c.is_licence_us("A123-456-78-901-0", "FL"))
        self.assertTrue(c.is_licence_us("A 123 456 789 012", "MI"))
        self.assertTrue(c.is_licence_us("A1234 56789 01234", "NJ"))
        self.assertTrue(c.is_licence_us("WDLABC123XYZ", "WA"))
        self.assertTrue(c.is_licence_us("S12345678", "MA"))
        self.assertTrue(c.is_licence_us("A123-4567-8901-23", "WI"))
        self.assertFalse(c.is_licence_us("12345678", "CA"))
        self.assertFalse(c.is_licence_us("A12345678", "MA"))
        self.assertTrue(c.is_licence_ca("A1234-56789-01234", "ON"))
        self.assertTrue(c.is_licence_ca("A1234-123456-12", "QC"))
        self.assertTrue(c.is_licence_ca("123456-789", "AB"))
        self.assertTrue(c.is_licence_ca("ABCDE123456789", "NS"))
        self.assertTrue(c.is_licence_ca("12345", "NB"))
        self.assertFalse(c.is_licence_ca("123456", "BC"))
        self.assertFalse(c.is_licence_ca("A1234-56789-0123", "ON"))

    def test_dates(self):
        forms = ["March 4, 1986", "Mar 4, 1986", "4 March 1986", "03/04/1986", "1986-03-04", "04-MAR-1986",
                 "3/4/86", "March 4th, 1986"]
        for text in forms:
            self.assertEqual(c.parse_date(text), datetime.date(1986, 3, 4), text)
        self.check(c.is_birth_date, forms, ["February 30, 1986", "13/04/1986", "1929-12-31", "2016-01-01",
                                            "March 4st, 1986", "1986"])

    def test_health(self):
        # 1234567897 passes the Ontario mod 10 check digit.
        self.check(c.is_health_on, ["1234-567-897-AB", "1234 567 897 AB", "1234567897AB", "1234-567-897"],
                   ["1234-567-890-AB", "1234-567-897-A", "1234-567 897", "0000-000-000"])
        self.check(c.is_health_qc, ["TREM 8512 1514", "TREM85121514", "TREM 8562 1514"],
                   ["TREM 8513 1514", "TREM 8502 3014", "TRE 8512 1514"])
        # 987654321: weighted remainders 5,6,4,3,7,5,3,3 = 36, 36 % 11 = 3, check 8.
        self.assertEqual(c.bc_check_digit("987654321"), "8")
        self.assertTrue(c.is_health_bc("9876 543 218"))
        self.assertTrue(c.is_health_bc("9876543218"))
        self.assertFalse(c.is_health_bc("9876543219"))
        self.assertFalse(c.is_health_bc("8876543218"))
        # 912345678 sums to a multiple of 11, so no check digit can complete it.
        self.assertIsNone(c.bc_check_digit("912345678"))
        self.check(c.is_health_ab, ["12345-6789", "123456789"], ["1234-56789"])
        self.check(c.is_health_ns, ["1234 567 890"], ["123456789"])
        self.check(c.is_health_nl, ["123456789012"], ["12345678901"])
        self.check(c.is_health_pe, ["12345678"], ["123456789"])
        self.check(c.is_medicare_us, ["1EG4-TE5-MK73", "1EG4TE5MK73"],
                   ["0EG4TE5MK73", "1SG4TE5MK73", "1EG4TE5MB73", "1EG4-TE5MK73"])
        self.check(c.is_health_plan_us, ["XYZ123456789", "W12345678", "123456789"], ["XY12345", "12345678"])
        self.check(c.is_mrn, ["004512", "1234567890"], ["12345", "12345678901"])

    def test_contact(self):
        self.check(c.is_phone, ["(416) 555-0199".replace("555", "362"), "416-362-0199", "+1 416 362 0199",
                                "1-416-362-0199", "4163620199", "416.362.0199 x204", "212 362 0199 ext. 92"],
                   ["416-555-0199", "416-911-0199", "416-162-0199", "111-362-0199", "416-362-019"])
        self.assertFalse(c.is_phone("416-362-0199", "US"))
        self.assertTrue(c.is_phone("416-362-0199", "CA"))
        self.check(c.is_email, ["maya.chen+shop@mail.example.ca", "m_c99@x.io"],
                   ["maya@", "maya chen@x.com", ".a@x.com"])
        self.assertTrue(c.is_zip("10001", "NY"))
        self.assertTrue(c.is_zip("02134-1000", "MA"))
        self.assertFalse(c.is_zip("10001", "CA"))
        self.check(c.is_postal_ca, ["K1A 0B1", "K1A0B1", "k1a 0b1", "H2W 1Z7"],
                   ["D1A 0B1", "W1A 0B1", "K1O 0B1", "K1A-0B1"])
        self.assertTrue(c.is_postal_ca("H2W 1Z7", "QC"))
        self.assertFalse(c.is_postal_ca("H2W 1Z7", "ON"))

    def test_money(self):
        self.check(c.is_card, ["4111111111111111", "4111 1111 1111 1111", "5555-5555-5555-4444",
                               "3782 822463 10005", "6011111111111117", "2221000000000009"],
                   ["4111111111111112", "1234567812345670", "4111 1111-1111 1111"])
        self.check(c.is_routing_us, ["021000021", "011401533"], ["021000022", "131000024"])
        self.check(c.is_transit_ca, ["12345-003", "00001-815"], ["12345-005", "1234-003"])
        self.check(c.is_bank_ca, ["1234567", "12345-003-1234567"], ["123456", "12345-999-1234567"])
        self.check(c.is_iban, ["DE89 3704 0044 0532 0130 00", "GB82WEST12345698765432",
                               "FR14 2004 1010 0505 0001 3M02 606"], ["DE88370400440532013000"])
        self.check(c.is_pin, ["1234", "123456"], ["123", "1234567"])
        self.check(c.is_cvv, ["123", "1234"], ["12"])
        self.check(c.is_bank_us, ["12345678"], ["1234567"])

    def test_records_devices_vehicles(self):
        self.check(c.is_record_id, ["EMP-004512", "C1002938", "S20231544", "123456"], ["EMPLOYEE", "12"])
        self.check(c.is_username, ["jsmith84", "maya_chen", "m.tremblay", "@maya_chen"], ["Maya Chen", "a@b"])
        self.check(c.is_password, ["Maple2019!"], ["short1", "has space 12"])
        self.check(c.is_api_key, ["key_" + "a1" * 12, "0f" * 20], ["abc", "a" * 49])
        self.check(c.is_ipv4, ["192.168.0.1", "8.8.8.8"], ["256.1.1.1", "1.2.3"])
        self.check(c.is_ipv6, ["2001:db8::1", "FE80:0000:0000:0000:0202:B3FF:FE1E:8329"], ["2001::db8::1"])
        self.check(c.is_mac, ["00:1A:2B:3C:4D:5E", "00-1a-2b-3c-4d-5e", "001a.2b3c.4d5e"],
                   ["00:1A:2B:3C:4D", "00:1A-2B:3C:4D:5E"])
        self.check(c.is_imei, ["490154203237518", "49-015420-323751-8"], ["490154203237519"])
        self.check(c.is_vin, ["1M8GDM9AXKP042788", "11111111111111111"],
                   ["1M8GDM9A1KP042788", "1M8GDM9AXKP04278", "IM8GDM9AXKP042788"])
        self.assertTrue(c.is_plate_us("7ABC123", "CA"))
        self.assertTrue(c.is_plate_ca("ABCD 123", "ON"))
        self.assertTrue(c.is_plate_ca("AB1 23C", "BC"))
        self.assertFalse(c.is_plate_ca("7ABC123", "ON"))

    def test_lookalike_check_digits(self):
        self.check(c.is_isbn13, ["9780306406157", "978-0306406157"], ["9780306406158"])
        self.check(c.is_upc, ["036000291452"], ["036000291453"])


class Generators(unittest.TestCase):
    def test_two_thousand_draws(self):
        for name, (make, valid, tags) in v.GENERATORS.items():
            with self.subTest(name):
                rng, seen = random.Random(name), set()
                for _ in range(2000):
                    value = make(rng)
                    self.assertTrue(valid(value), f"{name}: {value.text!r} {value.tags}")
                    seen.update(value.tags)
                self.assertEqual(tags - seen, set(), f"{name}: forms never drawn")

    def test_shares(self):
        rng = random.Random(1)
        for make, expected in ((v.ssn, {"dashes": .7, "spaces": .1, "plain": .2}),
                               (v.sin, {"spaces": .55, "dashes": .25, "plain": .2}),
                               (v.postal_ca, {"space": .75, "no_space": .2, "lower": .05})):
            seen = collections.Counter(make(rng).tags[0] for _ in range(20000))
            for tag, share in expected.items():
                self.assertAlmostEqual(seen[tag] / 20000, share, delta=.015, msg=f"{make.__name__} {tag}")
        extended = sum(len(v.phone_us(rng).tags) > 1 for _ in range(20000))
        self.assertAlmostEqual(extended / 20000, .125, delta=.01)

    def test_person_values_agree(self):
        rng = random.Random(2)
        person = v.Person("Élise", "R", "O'Brien-Roy", "female", "Ms.", datetime.date(1985, 12, 15))
        card = v.health_qc(rng, person, "plain").text
        self.assertEqual(card[:10], "OBRE856215")
        self.assertTrue(v.licence_ca(rng, "ON", person).text.replace("-", "").endswith("856215"))
        self.assertTrue(v.licence_us(rng, "FL", person).text.startswith("O"))
        short = person._replace(surname="Li", gender="male")
        self.assertEqual(v.health_qc(rng, short, "plain").text[:8], "LIXE8512")

    def test_names(self):
        rng = random.Random(3)
        person = v.Person("Maya", "R", "Chen", "female", "Ms.", datetime.date(1986, 3, 4))
        written = {form: v.name(rng, person, form).text for form in v.NAME_FORMS}
        self.assertEqual(written, {"full": "Maya Chen", "lastfirst": "Chen, Maya", "middle": "Maya R. Chen",
                                   "initial": "M. Chen", "upper": "MAYA CHEN", "lower": "maya chen",
                                   "first": "Maya", "last": "Chen"})
        chat = collections.Counter(v.name(rng, person, "chat").tags[0] for _ in range(5000))
        self.assertAlmostEqual(chat["lower"] / 5000, .1, delta=.02)

    def test_person_emails_and_usernames(self):
        rng = random.Random(4)
        person = v.Person("Maya", "", "Chen", "female", "Ms.", datetime.date(1986, 3, 4))
        forms = set()
        for _ in range(2000):
            made = v.email(rng, person)
            self.assertTrue(c.is_email(made.text), made.text)
            forms.add(made.tags[0])
            self.assertTrue(c.is_username(v.username(rng, person).text))
        self.assertEqual(forms, {"first.last", "firstlast", "f.last", "first_last", "lastf", "first+tag",
                                 "handle"})

    def test_lookalikes(self):
        for name, make in look.GENERATORS.items():
            with self.subTest(name):
                rng = random.Random(name)
                for _ in range(2000):
                    value = make(rng)
                    self.assertTrue(value.text and value.what)
                    if value.what == "isbn13":
                        self.assertTrue(c.is_isbn13(value.text), value.text)
                    if value.what == "upc":
                        self.assertTrue(c.is_upc(value.text), value.text)
                    if value.what == "long_number":
                        self.assertFalse(c.is_card(value.text), value.text)
        rng = random.Random(5)
        self.assertRegex(look.order_number(rng, True).text, r"^\d{9}$")
        self.assertRegex(look.ticket_number(rng, True).text, r"^\d{10}$")
        self.assertRegex(look.version(rng, True).text, r"^\d+\.\d+\.\d+\.\d+$")
        self.assertRegex(look.year_range(rng).text, r"^\d{4}-\d{4}$")
        self.assertFalse(c.luhn_ok(look.card_like_number(rng).text.replace(" ", "")))


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        folder = Path(cls.tmp.name)
        cls.names = write_names(folder)
        cls.templates = folder / "templates.txt"
        cls.templates.write_text(TEMPLATES, encoding="utf-8")
        cls.first, cls.second = folder / "first", folder / "second"
        build.build(cls.names, 7, cls.first, cls.templates)
        build.build(cls.names, 7, cls.second, cls.templates)
        cls.items = {half: [json.loads(line) for line in
                            (cls.first / f"{half}.jsonl").read_text(encoding="utf-8").split("\n") if line]
                     for half in build.HALVES}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_same_seed_same_bytes(self):
        for name in ("dev.jsonl", "test.jsonl", "README.md"):
            self.assertEqual((self.first / name).read_bytes(), (self.second / name).read_bytes(), name)

    def test_offsets_and_kinds(self):
        table = kinds_of_rule_book()
        self.assertIn("gov_id", table)
        validators = {"sin": c.is_sin, "health_on": c.is_health_on, "phone_us": c.is_phone,
                      "phone_ca": c.is_phone, "iban": c.is_iban, "card": c.is_card, "email": c.is_email}
        for item in self.items["dev"] + self.items["test"]:
            spans = sorted(item["details"] + item["visible"], key=lambda s: s["start"])
            for before, after in zip(spans, spans[1:]):
                self.assertLessEqual(before["end"], after["start"], item["id"])
            for span in spans:
                value = item["text"][span["start"]:span["end"]]
                self.assertTrue(value and value == value.strip(), (item["id"], value))
            for detail in item["details"]:
                self.assertIn(detail["kind"], table, item["id"])
                if detail["sub"] in validators:
                    value = item["text"][detail["start"]:detail["end"]]
                    self.assertTrue(validators[detail["sub"]](value), (item["id"], value))
            self.assertNotIn("{{", item["text"])

    def test_halves_share_nothing(self):
        contexts, found = {}, {}
        for half, items in self.items.items():
            contexts[half] = {item["context"] for item in items}
            found[half] = set()
            table = kinds_of_rule_book()
            for item in items:
                for span in item["details"] + item["visible"]:
                    kind = span.get("kind")
                    if kind and table[kind] != "core" and kind != "record_id":
                        continue
                    value = item["text"][span["start"]:span["end"]]
                    if kind == "name":
                        found[half].update(w.lower() for w in re.findall(r"\w{3,}", value))
                    elif kind == "birth_date":
                        found[half].add(c.parse_date(value).isoformat())
                    elif kind == "phone":
                        found[half].add(c.phone_digits(value))
                    else:
                        found[half].add(re.sub(r"[\W_]", "", value.lower()))
        self.assertEqual(contexts["dev"] & contexts["test"], set())
        self.assertEqual(found["dev"] & found["test"], set())

    def test_written_contexts_follow_the_shares(self):
        counts = collections.Counter()
        for context in build.read_contexts():
            counts[context.group, context.half, context.way] += 1
        shares = dict(zip(build.WAYS, (4, 2, 2, 2, 1, 1)))
        for group in ("sin", "health_on", "phone"):
            for half in build.HALVES:
                for way, n in shares.items():
                    self.assertEqual(counts[group, half, way], n, (group, half, way))

    def test_lookalike_items(self):
        table = kinds_of_rule_book()
        found = [i for half in self.items.values() for i in half if i['source'] == 'lookalike']
        self.assertGreaterEqual(len(found), 4 * build.FILLS)
        for item in found:
            self.assertTrue(item['visible'] or item['details'], item['id'])
            for detail in item['details']:
                self.assertEqual(table[detail['kind']], 'optional', item['id'])
                self.assertNotIn('way', detail)

    def test_every_written_item_has_its_main_detail_marked(self):
        for item in self.items["dev"] + self.items["test"]:
            marked = [d for d in item["details"] if "way" in d]
            if item["source"] == "written":
                self.assertTrue(marked, item["id"])
            else:
                self.assertFalse(marked, item["id"])

    def test_templates(self):
        filled = [i for half in self.items.values() for i in half if i["source"] == "presidio-template"]
        self.assertEqual(len(filled), 6 * build.FILLS)
        countries = collections.Counter(i["country"] for i in filled)
        self.assertLessEqual(abs(countries["US"] - countries["CA"]), 2)
        subs = {(i["country"], d["sub"]) for i in filled for d in i["details"]}
        for country, sub in (("US", "ssn"), ("CA", "sin"), ("US", "licence_us"), ("CA", "licence_ca")):
            self.assertIn((country, sub), subs)
        self.assertNotIn(("CA", "ssn"), subs)

    def test_mistakes_are_reported(self):
        missing = Path(self.tmp.name) / "no-such.csv"
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            status = build.main(["--names", str(missing), "--out", str(Path(self.tmp.name) / "x")])
        self.assertEqual(status, 2)
        self.assertIn("names file not found", errors.getvalue())
        folder = Path(self.tmp.name) / "bad"
        folder.mkdir()
        for body, message in (("{{nonsense}} {{sin}}", "unknown slot"), ("{{sin.hrad}}", "does not take"),
                              ("no slot", "has no slot"), ("{{phone}}", "no main slot"), ("{{sin}} {{name.first.chat}}", "takes only one of"), ("{{sin}} {{ name }}", "cannot be read"), ("{{sin}}\n" * 9, "1 to 8 lines")):
            (folder / "sin.txt").write_text(
                f"%% main: sin\n=== a | half=dev | way=no_label | country=CA\n{body}\n", encoding="utf-8")
            with self.assertRaisesRegex(build.BuildError, message):
                build.build(self.names, 1, Path(self.tmp.name) / "y", contexts=folder)


class Checker(unittest.TestCase):
    def run_check(self, files, show=False):
        """files: {name: text}; returns (exit status, output)."""
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                (Path(folder) / name).write_text(text, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = build.check(folder=folder, names=write_names(folder) if show else None, show=show)
            return status, out.getvalue()

    def test_every_problem_is_listed_with_file_line_and_id(self):
        bad = "\n".join([
            "%% main: sin",
            "=== a | half=dev | way=no_label | country=CA", "{{sin}} {{nonsense}}",
            "=== b | half=dev | way=sideways", "{{sin.hrad}}",
            "=== c | half=dev | way=no_label | country=CA", "no slot here",
            "=== d | half=dev | way=no_label | country=CA", "{{phone}}",
            "=== a | half=test | way=no_label | country=CA", "{{sin}}",
            "=== e | half=test | way=no_label | country=CA | colour=red", *["{{sin}}"] * 9,
            "=== f | half=test | way=no_label | country=CA", "{{sin}} {{zip}}", ""])
        other = "%% main: sin\n=== f | half=dev | way=no_label | country=CA\n{{sin}}\n"
        status, out = self.run_check({"sin.txt": bad, "z.txt": other})
        self.assertEqual(status, 1)
        for expected in ("sin.txt:3: a: unknown slot {{nonsense}}", "sin.txt:4: b: wrong header field: way",
                         "sin.txt:4: b: missing header field: country", "sin.txt:5: b: {{sin.hrad}}: slot sin does not take .hrad",
                         "sin.txt:6: c: has no slot", "sin.txt:8: d: has no main slot",
                         "sin.txt:10: a: duplicate id, first used at sin.txt:2", "e: wrong header field",
                         "e: must have 1 to 8 lines, has 9", "f: {{zip}} does not fit country=CA",
                         "z.txt:2: f: duplicate id, first used at sin.txt"):
            self.assertIn(expected, out)

    def test_way_counts_are_warnings_only(self):
        status, out = self.run_check(
            {"sin.txt": "%% main: sin\n=== a | half=dev | way=no_label | country=CA\n{{sin}}\n"})
        self.assertEqual(status, 0)
        self.assertIn("warning: sin.txt:2: group sin, dev: 0 of way label_before, wanted 4 of 12", out)

    def test_twice_the_contexts_in_the_same_shares_give_no_warning(self):
        lines = ["%% main: sin"]
        for half in build.HALVES:
            for way, share in build.WAY_SHARES.items():
                for n in range(2 * share):
                    lines += [f"=== {half}-{way}-{n} | half={half} | way={way} | country=CA", "{{sin}}"]
        status, out = self.run_check({"sin.txt": "\n".join(lines) + "\n"})
        self.assertEqual(status, 0)
        self.assertIn("48 contexts in 1 files: 0 errors, 0 warnings", out)

    def test_lookalike_rules(self):
        head = "%% main:\n=== a | half=dev | country=US | way="
        status, out = self.run_check({"lookalike.txt": head + "none\n{{price}} at {{org}}\n"}, show=True)
        self.assertEqual(status, 0, out)
        self.assertIn("visible: price=", out)
        for body, message in (("none\n{{price}} {{name}}", "personal detail"),
                              ("no_label\n{{price}}", "wrong header field: way")):
            status, out = self.run_check({"lookalike.txt": head + body + "\n"})
            self.assertEqual(status, 1)
            self.assertIn(message, out)

    def test_one_of_several_main_slots_is_enough(self):
        groups = {"passport": ("passport, passport_us, passport_ca", ["{{passport}}", "{{passport_ca}}"]),
                  "health_bc_ab": ("health_bc, health_ab", ["{{health_ab}}"]),
                  "card_code": ("cvv, pin", ["{{pin}}", "{{cvv}}"]),
                  "mac_imei": ("mac, imei", ["{{imei}}"]),
                  "ip": ("ip", ["{{ip}}", "{{ipv6}}"]),
                  "health_plan_us": ("health_plan_us", ["{{health_plan}}"]),
                  "postal": ("postal", ["{{zip}}"])}
        people = {half: build.PLACEHOLDER_PEOPLE for half in build.HALVES}
        for group, (main, bodies) in groups.items():
            country = "US" if group == "postal" else "CA"
            text = f"%% main: {main}\n" + "".join(
                f"=== {group}-{n} | half=dev | way=no_label | country={country}\n{body}\n"
                for n, body in enumerate(bodies))
            with self.subTest(group), tempfile.TemporaryDirectory() as folder:
                (Path(folder) / f"{group}.txt").write_text(text, encoding="utf-8")
                for context in build.read_contexts(folder):
                    _, details, _ = build.example(context, people)
                    self.assertEqual([d.get("way") for d in details], ["no_label"], context.body)

    def test_numbers_tie_values_together(self):
        body = ("{{cvv#1}} {{card.amex#1}} {{card.visa}} {{email#1}} {{email#1}} {{name.full#1}} "
                "{{name.full#2}} {{postal}} {{city}} {{region}}")
        context = build.Context("x", "card", ("card",), "dev", "no_label", "CA", "", body)
        people = {half: build.PLACEHOLDER_PEOPLE for half in build.HALVES}
        for seed in range(50):
            text, details, _ = build.example(context, people, seed)
            values = [text[d["start"]:d["end"]] for d in details]
            cvv, amex, visa, first, second = values[:5]
            self.assertEqual((len(cvv), len(re.sub(r"\D", "", amex)), visa[0]), (4, 15, "4"))
            self.assertEqual(first, second)
            self.assertTrue(c.is_postal_ca(values[7], values[9]), values)

    def test_the_written_files_pass(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = build.main(["--check"])
        self.assertEqual(status, 0, out.getvalue())

    def test_key_prefixes(self):
        rng = random.Random(9)
        seen = {v.api_key(rng, "prefixed").text[:4] for _ in range(300)}
        self.assertEqual(seen, set(v.KEY_PREFIXES))


class Modifiers(unittest.TestCase):
    """Slots filled one at a time, as a written context would."""

    def filled(self, body, country="CA", seeds=300, half="dev", people=None):
        """[(values of the details and look-alikes in text order, details), ...]"""
        context = build.Context("x", "g", (), half, "", country, "", body)
        people = people or {h: build.PLACEHOLDER_PEOPLE for h in build.HALVES}
        out = []
        for seed in range(seeds):
            text, details, visible = build.example(context, people, seed)
            spans = sorted(details + visible, key=lambda s: s["start"])
            out.append(([text[s["start"]:s["end"]] for s in spans], details))
        return out

    def every(self, body, pattern, country="CA", seeds=300):
        for values, _ in self.filled(body, country, seeds):
            for value in values:
                self.assertRegex(value, pattern, body)

    def test_numbered_names_are_different_people(self):
        two = {h: build.PLACEHOLDER_PEOPLE[:2] for h in build.HALVES}
        for body in ("{{name.full#1}} {{name.full#2}}", "{{name.full}} {{name.full#2}}",
                     "{{name.full#2}} {{name.full}}"):
            for (first, second), _ in self.filled(body, people=two):
                self.assertNotEqual(first.split()[0], second.split()[0])
                self.assertNotEqual(first.split()[1], second.split()[1])
        for values, _ in self.filled("{{name.full}} {{name.full#2}} {{name.full#3}} {{name.full#4}}"):
            self.assertEqual(len(set(values)), 4)

    def test_currency_follows_the_country(self):
        for country, own, other in (("US", r"USD|US\$", r"CA|C\$"), ("CA", r"CAD|CA\$|C\$", r"US")):
            found = [v for values, _ in self.filled("{{price}} {{amount}}", country, 1500) for v in values]
            self.assertFalse([v for v in found if re.search(other, v)])
            plain = sum(v.startswith("$") and v[-1].isdigit() for v in found) / len(found)
            self.assertGreater(plain, .6)
            self.assertTrue(any(re.search(rf"\d ({own})$", v) for v in found))
            self.assertTrue(any(re.match(rf"({own})\d", v) for v in found))

    def test_measurement_kinds(self):
        units = {"weight": "kg|g|lb|oz", "length": "mm|cm|m|km|in|ft|mi", "volume": "mL|L|fl oz|gal",
                 "temperature": "°C|°F", "data": "KB|MB|GB|TB", "duration": "seconds|min|minutes|hours|days",
                 "speed": "km/h|mph|m/s", "distance": "km|mi", "size": "cm|in"}
        for kind, unit in units.items():
            self.every(f"{{{{measurement.{kind}}}}}", rf"^-?\d[\d.,]* ?({unit})$")

    def test_card_expiry(self):
        seen = collections.Counter()
        for values, details in self.filled("{{card#1}} {{card_expiry#1}} {{card_expiry}}", seeds=1000):
            self.assertEqual(values[1], values[2])
            self.assertEqual((details[1]["kind"], details[1]["sub"]), ("date", "card_expiry"))
            shape = re.sub(r"\d", "9", values[1])
            seen[shape] += 1
            month = int(values[1][:2])
            self.assertTrue(1 <= month <= 12)
        self.assertEqual(set(seen), {"99/99", "99/9999", "99-99"})
        self.assertGreater(seen["99/99"], 700)
        self.assertIn("card_expiry", build.OPTIONAL_SLOTS)

    def test_bank_parts(self):
        self.every("{{bank_ca.account}}", r"^\d{7,12}$")
        self.every("{{bank_ca.full}}", r"^\d{5}-\d{3}-\d{7,12}$")
        self.every("{{transit_ca.branch}}", r"^\d{5}$")
        for values, details in self.filled("{{institution_ca}}"):
            self.assertIn(values[0], c.INSTITUTIONS)
            self.assertEqual(details[0]["kind"], "bank_code")

    def test_address_kinds(self):
        box = r"^(PO Box|P\.O\. Box) \d+$"
        for country, slot in (("US", "address"), ("CA", "address"), ("US", "address_us"), ("CA", "address_ca")):
            self.every(f"{{{{{slot}.pobox}}}}", box, country)
            self.every(f"{{{{{slot}.rural}}}}", r"^RR \d$", country)
            for values, _ in self.filled(f"{{{{{slot}.street}}}}", country):
                self.assertNotRegex(values[0], box + r"|^RR \d$")

    def test_birth_date_ages(self):
        today = datetime.date(2026, 12, 25)
        limits = {"adult": (18, 85), "child": (0, 15), "senior": (65, 120)}
        for age, (low, high) in limits.items():
            for values, _ in self.filled(f"{{{{birth_date.{age}.iso}}}}"):
                born = datetime.date.fromisoformat(values[0])
                years = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
                self.assertTrue(low <= years <= high, (age, born))
                self.assertTrue(c.is_birth_date(values[0]))
        # The age belongs to the person, wherever in the text it is asked for.
        for values, _ in self.filled("{{birth_date.iso#1}} {{birth_date.iso.senior#1}}"):
            self.assertEqual(values[0], values[1])
            self.assertLess(values[0], "1962")

    def test_two_modifiers(self):
        self.every("{{name.first.lower}}", r"^[a-z]+$")
        self.every("{{name.last.upper}}", r"^[A-Z]+$")
        self.every("{{name.lastfirst.upper}}", r"^[A-Z]+, [A-Z]+$")
        for body, listed in (("{{birth_date.adult.child}}", "adult, child, senior"),
                             ("{{name.upper.lower}}", "upper, lower"), ("{{name.chat.upper}}", "chat"),
                             ("{{birth_date.iso.slashes}}", "month_day_year"),
                             ("{{sin.upper}}", "takes no modifier"), ("{{ipv4.linklocal}}", "private, public")):
            with self.assertRaisesRegex(build.BuildError, listed):
                self.filled(body, seeds=1)
        context = build.Context("x", "g", (), "dev", "", "CA", "",
                                "{{birth_date.child}} {{birth_date.senior}}")
        with self.assertRaisesRegex(build.BuildError, "two ages"):
            build.example(context, {h: build.PLACEHOLDER_PEOPLE for h in build.HALVES})

    def test_usernames(self):
        names = {p["GivenName"].lower() for p in build.PLACEHOLDER_PEOPLE} \
            | {p["Surname"].lower() for p in build.PLACEHOLDER_PEOPLE}
        for body, pattern in (("{{username.handle}}", r"^[a-z]+([._]?[a-z]+)?\d{0,4}$"),
                              ("{{username.corp}}", r"^[a-z]{1,4}\d{3,6}$"),
                              ("{{username.handle.at}}", r"^@[a-z]"), ("{{username.at}}", r"^@[a-z]+_[a-z]+")):
            self.every(body, pattern)
        for values, _ in self.filled("{{username.handle}} {{name.full}}"):
            self.assertFalse(any(name in values[0] for name in names), values)

    def test_region_codes(self):
        for country in ("US", "CA"):
            for slot in ("licence_region", "plate_region"):
                for values, _ in self.filled(f"{{{{{slot}.code}}}} {{{{{slot}}}}}", country):
                    self.assertEqual(build.REGION_NAMES[country][values[0]], values[1])

    def test_ip_kinds(self):
        for values, _ in self.filled("{{ipv4.private}}"):
            self.assertTrue(ipaddress.ip_address(values[0]).is_private, values)
        for values, _ in self.filled("{{ipv4.public}}"):
            self.assertRegex(values[0], r"^(?!10\.|127\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)")
        for values, _ in self.filled("{{ipv6.linklocal}}"):
            self.assertTrue(values[0].lower().startswith("fe80::"), values)
            self.assertTrue(c.is_ipv6(values[0]))

    def test_one_clock_style_per_context(self):
        styles = set()
        for values, _ in self.filled("{{time}} {{time}} {{time}} {{time}}"):
            twelve = {bool(re.search(r"(?i)[ap]m$", value)) for value in values}
            self.assertEqual(len(twelve), 1, values)
            styles |= twelve
        self.assertEqual(styles, {True, False})

    def test_dotted_quad_version_only_when_asked(self):
        rng = random.Random(1)
        for hard in (None, False):
            for _ in range(3000):
                made = look.version(rng, hard)
                self.assertNotRegex(made.text, r"^\d+\.\d+\.\d+\.\d+$")
                self.assertFalse(made.hard)
        self.assertRegex(look.version(rng, True).text, r"^\d+\.\d+\.\d+\.\d+$")

    def test_nova_scotia_plate(self):
        self.assertTrue(c.is_plate_ca("ABC 123", "NS"))

    def test_a_later_date_never_precedes_a_birth(self):
        for values, _ in self.filled("{{birth_date.iso}} {{date.iso}}", seeds=2000):
            self.assertLess(values[0], values[1])


if __name__ == "__main__":
    unittest.main()
