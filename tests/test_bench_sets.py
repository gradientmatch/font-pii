"""The loaders of the benchmark sets."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from bench import report, seen, sets
from bench.score import Detail, score_set

ON_DISK = ("posts-wnut17", "posts-btc", "docs-nemotron-us", "docs-gretel", "emails-enron",
           "emails-enron-dev")


def shown(doc):
    return [(doc.text[d.start:d.end], d.kind) for d in doc.details]


class Joining(unittest.TestCase):
    def test_tokens_become_text_with_entities(self):
        text, spans = sets.join_tokens([
            ('"', "O"), ("Hi", "O"), ("John", "B-person"), ("Smith", "I-person"), ("!", "O"),
            ('"', "O"), ("(", "O"), ("&amp;", "O"), (")", "O")])
        self.assertEqual(text, '"Hi John Smith!" (&)')
        self.assertEqual([(text[a:b], k) for a, b, k in spans], [("John Smith", "person")])

    def test_account_handles_are_not_names(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "f.conll"
            path.write_text("@\tB-PER\nbob\tB-PER\nand\tO\n@ann\tB-PER\nsaw\tO\nRay\tB-PER\n",
                            encoding="utf-8")
            with mock.patch.object(sets, "BTC", path):
                doc, = sets.load("posts-btc")
        self.assertEqual(doc.text, "@bob and @ann saw Ray")
        self.assertEqual(shown(doc), [("@", "other"), ("bob", "other"), ("@ann", "other"),
                                      ("Ray", "name")])


class Occurrences(unittest.TestCase):
    def test_every_whole_occurrence_and_the_longer_wins(self):
        text = "Ann Lee, Ann, Anna, 7Ann. Id 12 of 312. Ann Lee"
        entities = [{"entity": "Ann", "types": ["first_name"]},
                    {"entity": "Ann Lee", "types": ["name", "user_name"]},
                    {"entity": "12", "types": ["mystery"]},
                    {"entity": "Zed", "types": ["name"]}]
        details, missing, unmapped = sets.occurrences(text, entities)
        self.assertEqual([(text[d.start:d.end], d.kind) for d in details],
                         [("Ann Lee", "name"), ("Ann", "name"), ("12", "other"),
                          ("Ann Lee", "name")])
        self.assertEqual(missing, ["Zed"])
        self.assertEqual(unmapped, ["mystery"])


class Fixtures(unittest.TestCase):
    """The loaders of the sets that are not downloaded or built here, on tiny files."""

    def test_presidio(self):
        row = {"full_text": "Jo Ray, 12 Elm", "spans": [
            {"entity_type": "PERSON", "start_position": 0, "end_position": 2},
            {"entity_type": "PERSON", "start_position": 3, "end_position": 6},
            {"entity_type": "NEW_THING", "start_position": 8, "end_position": 14}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.json"
            path.write_text(json.dumps([row]), encoding="utf-8")
            with mock.patch.object(sets, "PRESIDIO", path):
                docs = sets.load("support-presidio")
        self.assertEqual(shown(docs[0]), [("Jo Ray", "name"), ("12 Elm", "other")])
        self.assertEqual(docs.notes["unmapped"], {"NEW_THING": 1})

    def test_fewnerd(self):
        import pyarrow
        import pyarrow.parquet

        table = pyarrow.table({
            "id": ["1"], "tokens": [["Ann", "Lee", "Bob", "in", "Rome", "."]],
            "ner_tags": [[7, 7, 7, 0, 4, 0]], "fine_ner_tags": [[50, 50, 51, 0, 20, 0]]})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.parquet"
            pyarrow.parquet.write_table(table, path)
            with mock.patch.object(sets, "FEWNERD", path):
                docs = sets.load("wiki-fewnerd")
        self.assertEqual(docs[0].text, "Ann Lee Bob in Rome.")
        self.assertEqual(shown(docs[0]), [("Ann Lee Bob", "name"), ("Rome", "place")])

    def test_formats(self):
        row = {"id": "a", "text": "SIN: 123 456 782", "way": "label",
               "details": [{"start": 5, "end": 16, "kind": "gov_id"}]}
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "dev.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
            with mock.patch.object(sets, "FORMATS", Path(folder)):
                docs = sets.load("formats-us-ca-dev")
                with self.assertRaises(sets.MissingData):
                    sets.load("formats-us-ca")
        self.assertEqual(docs[0].details, [Detail(5, 16, "gov_id")])

    def test_formats_tags(self):
        def detail(start, end, kind, **more):
            return {"start": start, "end": end, "kind": kind, **more}
        rows = [
            {"id": "a", "country": "CA", "source": "written", "text": "Jo Roy, SIN 123",
             "details": [detail(0, 6, "name", sub="name", source="french"),
                         detail(12, 15, "gov_id", sub="sin", way="label_before")]},
            {"id": "b", "country": "US", "source": "presidio-template", "text": "Al, Bo",
             "details": [detail(0, 2, "name", sub="name", way="sentence"),
                         detail(4, 6, "name", sub="name", source="rare")]}]
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "dev.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            with mock.patch.object(sets, "FORMATS", Path(folder)):
                docs = sets.load("formats-us-ca-dev")
        self.assertEqual([dict(d.tags) for doc in docs for d in doc.details], [
            {"sub": "name", "names": "CA french"},
            {"sub": "sin", "way": "label_before"},
            {"sub": "name", "way": "sentence", "names": "US other"},
            {"sub": "name", "names": "US rare"}])

    def test_missing_files_are_named(self):
        with mock.patch.object(sets, "PRESIDIO", Path("/nowhere/x.json")):
            with self.assertRaisesRegex(sets.MissingData, "/nowhere/x.json"):
                sets.load("support-presidio")
        with self.assertRaises(sets.MissingData):
            sets.load("essays-crapii")


def write_parquet(path, rows):
    import pyarrow
    import pyarrow.parquet

    pyarrow.parquet.write_table(pyarrow.Table.from_pylist(rows), path)


def pieces(text, policy, *parts):
    """An entity of RedactionBench; its parts are looked up in order in the text."""
    spans, at = [], 0
    for part in parts:
        start = text.index(part, at)
        at = start + len(part)
        spans.append({"start": start, "end": at})
    return {"policy_class": policy, "content_spans": spans}


class NewSets(unittest.TestCase):
    """RedactionBench, the Hyperbots pages and OpenPII, on small made-up rows."""

    def test_only_signs_join_two_pieces(self):
        text = "ab-(cd) ef\ngh, i jk"
        def join(*parts):
            spans = [(s["start"], s["end"]) for s in pieces(text, "x", *parts)["content_spans"]]
            return [text[a:b] for a, b in sets.join_pieces(text, spans)]
        self.assertEqual(join("ab", "cd"), ["ab-(cd"])
        self.assertEqual(join("ef", "gh"), ["ef", "gh"])  # a line break
        self.assertEqual(join("gh", "jk"), ["gh", "jk"])  # a letter
        self.assertEqual(sets.join_pieces("12.34", [(3, 5), (0, 2)]), [(0, 5)])
        self.assertEqual(sets.join_pieces("12\r34", [(0, 2), (3, 5)]), [(0, 2), (3, 5)])

    def test_redactionbench(self):
        text = "Call (555) 010-2000 at 88.0.0.1: Ann\nLee of Rome"
        row = {"document_id": "d1", "text": text, "category": "logs", "is_synthetic": True,
               "entities": [pieces(text, "mandatory", "555", "010", "2000"),
                            pieces(text, "mandatory", "88", "0", "0", "1"),
                            pieces(text, "mandatory", "Ann", "Lee"),
                            pieces(text, "contextual", "Rome"),
                            pieces(text, "contextual", ":"),
                            pieces(text, "benign", "Call")]}
        real = {**row, "document_id": "d2", "is_synthetic": False, "entities": row["entities"][3:4]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.parquet"
            write_parquet(path, [row, real])
            with mock.patch.object(sets, "REDACTIONBENCH", path):
                docs = sets.load("docs-redactionbench")
        self.assertEqual([d.id for d in docs], ["d1", "d2"])
        self.assertEqual(shown(docs[0]), [
            ("555) 010-2000", "unspecified"), ("88.0.0.1", "unspecified"),
            ("Ann", "unspecified"), ("Lee", "unspecified"), ("Rome", "other")])
        self.assertEqual(dict(docs[0].details[0].tags), {"category": "logs", "source": "synthetic"})
        self.assertEqual(dict(docs[1].details[0].tags), {"category": "logs", "source": "real"})
        self.assertEqual(docs.notes["signs_only"], 1)
        self.assertEqual(sets.KINDS["unspecified"], "core")

    def test_hyperbots(self):
        types = ("PERSON_NAME", "EMAIL", "PHONE", "ADDRESS", "DATE_OF_BIRTH", "NATIONAL_ID",
                 "PASSPORT_NUMBER", "ACCOUNT_NUMBER", "IBAN", "SOMETHING")
        text = " | ".join(f"v{i}" for i in range(len(types)))
        row = {"id": "p1", "doc_type": "payslip", "ocr_text": text,
               "pii": [{"type": t, "start": text.index(f"v{i}"), "end": text.index(f"v{i}") + 2}
                       for i, t in enumerate(types)]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "metadata.jsonl"
            path.write_text(json.dumps(row) + "\n\n", encoding="utf-8")
            with mock.patch.object(sets, "HYPERBOTS", path):
                doc, = docs = sets.load("forms-hyperbots")
        self.assertEqual([d.kind for d in doc.details], [
            "name", "email", "phone", "address", "birth_date", "gov_id", "gov_id", "bank",
            "bank", "other"])
        self.assertEqual((doc.id, dict(doc.details[0].tags)), ("p1", {"doc_type": "payslip"}))
        self.assertEqual(docs.notes["unmapped"], {"SOMETHING": 1})

    def test_openpii(self):
        labels = {"GIVENNAME": "name", "SURNAME": "name", "EMAIL": "email",
                  "TELEPHONENUM": "phone", "STREET": "address", "BUILDINGNUM": "address",
                  "ZIPCODE": "postal", "SOCIALNUM": "gov_id", "IDCARDNUM": "gov_id",
                  "PASSPORTNUM": "gov_id", "DRIVERLICENSENUM": "licence", "TAXNUM": "tax_id",
                  "CREDITCARDNUMBER": "card", "DATE": "date", "CITY": "place", "TITLE": "title",
                  "AGE": "trait", "GENDER": "trait", "SEX": "trait"}
        self.assertEqual(sets.kinds.OPENPII, labels)

        def row(uid, text, language, *mask):
            return {"uid": uid, "source_text": text, "language": language, "region": "CA",
                    "privacy_mask": [{"label": label, "start": text.index(v),
                                      "end": text.index(v) + len(v)} for label, v in mask]}

        first = row(7, "Ann Lee, a@b.ca", "en", ("GIVENNAME", "Ann"), ("SURNAME", "Lee"),
                    ("EMAIL", "a@b.ca"))
        french = row(8, "Luc", "fr", ("GIVENNAME", "Luc"))
        last = row(9, "In Rome", "en", ("CITY", "Rome"))
        last["privacy_mask"] = json.dumps(last["privacy_mask"])
        with tempfile.TemporaryDirectory() as folder:
            write_parquet(Path(folder) / "train.parquet", [first, french])
            with mock.patch.object(sets, "OPENPII", Path(folder)):
                with self.assertRaisesRegex(sets.MissingData, "validation.parquet"):
                    sets.load("mixed-openpii-en")
                write_parquet(Path(folder) / "validation.parquet", [last])
                docs = sets.load("mixed-openpii-en")
        self.assertEqual([d.id for d in docs], ["7", "9"])
        self.assertEqual(shown(docs[0]), [("Ann Lee", "name"), ("a@b.ca", "email")])
        self.assertEqual(shown(docs[1]), [("Rome", "place")])

    def test_missing_files_name_the_download(self):
        for set_id, name, download in (
                ("docs-redactionbench", "REDACTIONBENCH", "RedactionBench"),
                ("forms-hyperbots", "HYPERBOTS", "Hyperbots"),
                ("mixed-openpii-en", "OPENPII", "OpenPII")):
            with self.subTest(set_id), mock.patch.object(sets, name, Path("/nowhere")):
                with self.assertRaisesRegex(sets.MissingData, f"/nowhere.*download.*{download}"):
                    sets.load(set_id)

    def test_where_every_set_is_reported(self):
        by_scope = lambda scope: [i for i, s in sets.SETS.items() if s.scope == scope]
        self.assertEqual(by_scope("extra"), ["forms-hyperbots", "mixed-openpii-en",
                                             "formats-canpii", "mixed-pretendata",
                                             "lookalikes-pretendata"])
        self.assertEqual(by_scope("outside"), ["tech-redactionbench"])
        self.assertEqual(by_scope("whole"), ["docs-redactionbench"])
        self.assertEqual(by_scope("general"), ["posts-wnut17", "posts-btc", "wiki-fewnerd"])
        self.assertEqual(by_scope("headline"), [
            "emails-enron", "emails-enron-dev", "court-tab", "court-tab-dev", "essays-crapii",
            "support-presidio", "docs-nemotron-us", "docs-gretel",
            "formats-us-ca", "formats-us-ca-dev", "docs-redactionbench-business"])
        self.assertFalse(sets.SETS["docs-redactionbench"].names_only)


class Canpii(unittest.TestCase):
    def test_kinds_tags_and_sentences_without_identifiers(self):
        rows = [
            {"id": "canpii-0", "text": "OHIP 1234", "kind": "ohip", "has_context": True,
             "spans": [{"entity": "CA_HEALTH_NUMBER", "start": 5, "end": 9}]},
            {"id": "canpii-1", "text": "Item AB12", "kind": "passport", "has_context": False,
             "spans": [{"entity": "CA_PASSPORT", "start": 5, "end": 9}]},
            {"id": "canpii-2", "text": "Total due: 5.", "kind": "amount", "has_context": False,
             "spans": []}]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "corpus.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            with mock.patch.object(sets, "CANPII", path):
                docs = sets.load("formats-canpii")
        self.assertEqual([d.id for d in docs], ["canpii-0", "canpii-1", "canpii-2"])
        self.assertEqual([shown(d) for d in docs],
                         [[("1234", "health_id")], [("AB12", "gov_id")], []])
        self.assertEqual(dict(docs[0].details[0].tags),
                         {"sub": "CA_HEALTH_NUMBER", "context": "context word"})
        self.assertEqual(dict(docs[1].details[0].tags),
                         {"sub": "CA_PASSPORT", "context": "no context word"})

    def test_transit_and_routing_numbers_are_bank_codes(self):
        def row(number, kind, value):
            return {"id": f"canpii-{number}", "text": value, "kind": kind, "has_context": True,
                    "spans": [{"entity": "CA_BANK_ACCOUNT", "start": 0, "end": len(value)}]}

        rows = [row(0, "bank_transit", "12345-003"), row(1, "bank_routing", "000312345"),
                row(2, "bank_account", "1234567")]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "corpus.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            with mock.patch.object(sets, "CANPII", path):
                docs = sets.load("formats-canpii")
        self.assertEqual([d.details[0].kind for d in docs], ["bank_code", "bank_code", "bank"])

    def test_label_map(self):
        self.assertEqual(sets.kinds.CANPII, {
            "CA_HEALTH_NUMBER": "health_id", "CA_PASSPORT": "gov_id", "CA_SIN": "gov_id",
            "CA_BN": "tax_id", "CA_BANK_ACCOUNT": "bank", "CA_DRIVER_LICENSE": "licence"})

    def test_missing_file_says_how_to_build_it(self):
        with mock.patch.object(sets, "CANPII", Path("/nowhere/corpus.jsonl")):
            with self.assertRaisesRegex(sets.MissingData, "bench.make.canpii_corpus"):
                sets.load("formats-canpii")


class Pretendata(unittest.TestCase):
    def test_label_map(self):
        kinds = sets.kinds.PRETENDATA
        for label, kind in (("firstName", "name"), ("canadaSin", "gov_id"), ("ein", "other"),
                            ("npi", "other"), ("dob", "birth_date"), ("sessionCookie", "other"),
                            ("basicAuthUrl", "secret"),
                            ("routingNumber", "bank_code"), ("diagnosisCode", "trait"),
                            ("transactionId", "lookalike"), ("ssn_invalid", "lookalike")):
            self.assertEqual(kinds[label], kind, label)
        self.assertEqual(sets.KINDS["lookalike"], "ordinary")

    def test_text_documents_of_every_pack(self):
        entity = lambda text, value, kind: {"start": text.index(value),
                                            "end": text.index(value) + len(value), "type": kind}
        mail, prompt = "\U0001f600 Ann, id AB1", "pay 4111"
        with tempfile.TemporaryDirectory() as folder:
            for pack in sets.PRETENDATA_PACKS:
                (Path(folder) / f"text-{pack}.ndjson").write_text("", encoding="utf-8")
            (Path(folder) / "text-email.ndjson").write_text(json.dumps(
                {"pack": "email", "text": mail, "entities": [
                    entity(mail, "Ann", "firstName"), entity(mail, "AB1", "transactionId"),
                    ]}) + "\n", encoding="utf-8")
            (Path(folder) / "text-prompt.ndjson").write_text(json.dumps(
                {"pack": "prompt", "messages": [{"role": "user", "content": prompt}],
                 "entities": [entity(prompt, "4111", "creditCard")]}) + "\n", encoding="utf-8")
            with mock.patch.object(sets, "PRETENDATA", Path(folder)):
                docs = sets.load("mixed-pretendata")
        self.assertEqual([d.id for d in docs], ["pretendata-email-0", "pretendata-prompt-0"])
        self.assertEqual(shown(docs[0]), [("Ann", "name"), ("AB1", "lookalike")])
        self.assertEqual(shown(docs[1]), [("4111", "card")])
        self.assertEqual(dict(docs[0].details[0].tags),
                         {"column": "firstName", "doc_type": "email"})

    def test_tables(self):
        row = {"id": "t0", "layout": "crm", "text": "name,ref\nAnn,77\n",
               "cells": [{"start": 9, "end": 12, "column": "firstName"},
                         {"start": 13, "end": 15, "column": "orderNumber"},
                         {"start": 13, "end": 15, "column": "brandNew"}]}
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "tables.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
            with mock.patch.object(sets, "PRETENDATA", Path(folder)):
                docs = sets.load("lookalikes-pretendata")
        self.assertEqual(shown(docs[0])[:2], [("Ann", "name"), ("77", "lookalike")])
        self.assertEqual(dict(docs[0].details[1].tags), {"column": "orderNumber"})
        self.assertEqual(docs.notes["unmapped"], {"brandNew": 1})

    def test_missing_files_say_how_to_build_them(self):
        for set_id in ("mixed-pretendata", "lookalikes-pretendata"):
            with mock.patch.object(sets, "PRETENDATA", Path("/nowhere")):
                with self.assertRaisesRegex(sets.MissingData, "bench.make.pretendata_sets"):
                    sets.load(set_id)


def redaction_row(number, category):
    """A made-up RedactionBench row; the documents with an odd number have no detail."""
    text = f"Ann {number} of Rome"
    entities = [pieces(text, "mandatory", "Ann"), pieces(text, "contextual", "Rome")]
    return {"document_id": f"d{number}", "text": text, "category": category,
            "is_synthetic": True,
            "entities": entities if number % 2 == 0 else [pieces(text, "benign", "of")]}


class Parts(unittest.TestCase):
    CATEGORIES = ("logs", "legal", "emails", "files", "medical", "code")

    def load(self, set_id, categories=CATEGORIES):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.parquet"
            write_parquet(path, [redaction_row(n, c) for n, c in enumerate(categories)])
            with mock.patch.object(sets, "REDACTIONBENCH", path):
                return sets.load(set_id)

    def test_documents_are_picked_by_category_with_or_without_details(self):
        whole = self.load("docs-redactionbench")
        business = self.load("docs-redactionbench-business")
        technical = self.load("tech-redactionbench")
        self.assertEqual([d.id for d in business], ["d1", "d2", "d4"])
        self.assertEqual([d.id for d in technical], ["d0", "d3", "d5"])
        self.assertEqual(business[1], whole[2])
        self.assertEqual(business[0].details, [])

    def test_the_two_lists_share_no_category(self):
        self.assertEqual(len(sets.REDACTIONBENCH_BUSINESS), 7)
        self.assertEqual(len(sets.REDACTIONBENCH_TECH), 4)
        self.assertFalse(set(sets.REDACTIONBENCH_BUSINESS) & set(sets.REDACTIONBENCH_TECH))

    def test_a_category_of_neither_part_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "poetry"):
            self.load("tech-redactionbench", ("logs", "poetry"))


def labels(*lines):
    """A label file from (e-mail base name, start, length[, type]) tuples and raw lines."""
    return "".join((line if isinstance(line, str) else
                    "addToType {} {} {} {}".format(*(line + ("true_name",))[:4])) + "\n"
                   for line in lines)


def span(text, value, name):
    """The label of the first `value` in the e-mail `name`, whose text is `text`."""
    return name, text.index(value), len(value)


class Enron(unittest.TestCase):
    """The e-mail sets, on small made-up archives."""

    def load(self, set_id, meetings, random=None):
        """The set from two archives, each a {member without the top folder: content}."""
        with tempfile.TemporaryDirectory() as folder:
            for (_, file), members in zip(sets.ENRON_ARCHIVES, (meetings, random or {})):
                with zipfile.ZipFile(Path(folder) / file, "w") as archive:
                    for member, content in {"test/": "", **members}.items():
                        archive.writestr(f"Top-{file[:-4]}/{member}", content.encode("latin-1"))
            with mock.patch.object(sets, "ENRON", Path(folder)):
                return sets.load(set_id)

    def test_text_ids_and_order(self):
        docs = self.load("emails-enron", {
            "test/b/memo-2": "caf\xe9",
            "test/b/memo-1": "Hi,\r\nDana Whitlock\r\n",
            "test/a/memo-9": "x",
            "test/x.labels": labels(span("Hi,\nDana Whitlock\n", "Dana Whitlock", "memo-1")),
        }, {"test/a/memo-1": "y"})
        self.assertEqual([d.id for d in docs], [
            "emails-enron-meetings-memo-9", "emails-enron-meetings-memo-1",
            "emails-enron-meetings-memo-2", "emails-enron-random-memo-1"])
        self.assertEqual([d.text for d in docs], ["x", "Hi,\nDana Whitlock\n", "caf\xe9", "y"])
        self.assertEqual(shown(docs[1]), [("Dana Whitlock", "name")])
        self.assertEqual(docs[3].details, [])
        self.assertEqual(docs.notes["labels_without_file"], 0)

    def test_only_true_name_lines_count(self):
        text = "Omar, Priya and Lena"
        docs = self.load("emails-enron", {"test/a/m": text, "test/x.labels": labels(
            span(text, "Omar", "m"), span(text, "Priya", "m") + ("predicted_name",),
            "closeType m true_name", "", "addToType m 0 4 true_name extra",
            "setSpanProp m 0 4 true_name")})
        self.assertEqual(shown(docs[0]), [("Omar", "name")])

    def test_spans_are_trimmed_and_repeated_ones_are_one(self):
        text = "To:  Omar Reyes \n ok"
        docs = self.load("emails-enron", {"test/a/m": text, "test/x.labels": labels(
            ("m", 3, 14), ("m", 3, 14), ("m", 5, 10), ("m", 15, 3), ("m", 3, 0))})
        self.assertEqual(shown(docs[0]), [("Omar Reyes", "name")])

    def test_names_with_a_space_between_are_one_detail(self):
        text = "Dana Whitlock"
        docs = self.load("emails-enron", {"test/a/m": text, "test/x.labels": labels(
            span(text, "Dana", "m"), span(text, "Whitlock", "m"))})
        self.assertEqual(shown(docs[0]), [("Dana Whitlock", "name")])

    def test_the_collection_of_a_detail(self):
        files = {"test/a/m": "Omar", "test/x.labels": labels(("m", 0, 4))}
        docs = self.load("emails-enron", files, files)
        self.assertEqual([dict(d.details[0].tags) for d in docs],
                         [{"collection": "meetings"}, {"collection": "random"}])

    def test_labels_without_a_file_are_counted(self):
        docs = self.load("emails-enron", {
            "test/a/m": "Omar", "test/x.labels": labels(("gone", 0, 4), ("kept", 0, 4)),
            "train/a/kept": "Lena"},
            {"test/x.labels": labels(("m", 0, 4))})
        self.assertEqual(docs.notes["labels_without_file"], 3)
        self.assertEqual(shown(docs[0]), [])

    def test_a_span_past_the_end_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "memo-3"):
            self.load("emails-enron", {"test/a/memo-3": "Omar\r\n",
                                       "test/x.labels": labels(("memo-3", 0, 6))})

    def test_the_two_parts_of_an_archive_stay_apart(self):
        files = {"test/a/one": "Omar", "train/a/two": "Lena",
                 "test/x.labels": labels(("one", 0, 4)), "train/y.labels": labels(("two", 0, 4))}
        for set_id, name, value in (("emails-enron", "one", "Omar"),
                                    ("emails-enron-dev", "two", "Lena")):
            docs = self.load(set_id, files)
            self.assertEqual([d.id for d in docs], [f"{set_id}-meetings-{name}"])
            self.assertEqual(shown(docs[0]), [(value, "name")])
            self.assertEqual(docs.notes["labels_without_file"], 0)

    def test_an_address_is_optional_and_the_name_stays(self):
        text = "Omar Reyes <omar.reyes@example.com>"
        for set_id, part in (("emails-enron", "test"), ("emails-enron-dev", "train")):
            docs = self.load(set_id, {f"{part}/a/m": text, f"{part}/x.labels": labels(
                span(text, "Omar Reyes", "m"))})
            self.assertEqual(shown(docs[0]), [("Omar Reyes", "name"),
                                              ("omar.reyes@example.com", "other")])
            self.assertEqual(docs[0].details[1].tags, ())

    def test_every_address_also_without_a_label(self):
        docs = self.load("emails-enron", {
            "test/a/m": "To: dana+w@example.com, lena-p@mail.example.com."})
        self.assertEqual(shown(docs[0]), [("dana+w@example.com", "other"),
                                          ("lena-p@mail.example.com", "other")])

    def test_an_at_sign_without_a_dot_behind_is_no_address(self):
        docs = self.load("emails-enron", {"test/a/m": "Dana Whitlock/HOU/ECT@ECT."})
        self.assertEqual(docs[0].details, [])

    def test_a_name_marked_inside_an_address_is_not_charged(self):
        text = "Lena asked budget@example.com"
        docs = self.load("emails-enron", {"test/a/m": text, "test/x.labels": labels(
            span(text, "Lena", "m"))})
        marks = [(text.index(value), text.index(value) + len(value), "name")
                 for value in ("Lena", "asked", "budget")]
        got = score_set(docs, [marks], True)
        self.assertEqual({k: got[k] for k in ("hidden", "right", "ignored", "false")},
                         {"hidden": 1, "right": 1, "ignored": 1, "false": 1})

    def test_one_base_name_twice_in_a_part_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "memo-4.*twice"):
            self.load("emails-enron", {"test/a/memo-4": "Omar", "test/b/memo-4": "Lena"})

    def test_files_outside_the_two_parts_are_left_out(self):
        docs = self.load("emails-enron", {"test/a/m": "Omar", "notes.txt": "x",
                                          "other/a/m2": "Lena", "test/a/deep/m3": "Priya"})
        self.assertEqual([d.text for d in docs], ["Omar"])

    def test_a_missing_archive_names_the_download(self):
        for set_id in ("emails-enron", "emails-enron-dev"):
            with mock.patch.object(sets, "ENRON", Path("/nowhere")):
                with self.assertRaisesRegex(sets.MissingData,
                                            "/nowhere.*download.*Minorthird format"):
                    sets.load(set_id)

    def test_how_the_sets_are_listed_and_reported(self):
        for set_id in ("emails-enron", "emails-enron-dev"):
            self.assertTrue(sets.SETS[set_id].names_only)
            self.assertEqual(sets.SETS[set_id].licence,
                             "public record, no licence stated; not shipped")
        self.assertIn("emails-enron-dev", report._SKIP)
        self.assertNotIn("emails-enron", report._SKIP)
        self.assertIn(("collection", "collection", "By collection"), report._SPLITS)

    def test_what_is_known_about_training(self):
        self.assertEqual(seen.note("emails-enron", ["pii-font"]),
                         "Seen in training. pii-font: not used in training or tuning; its makers "
                         "read its scores, read the development part of the same collections item "
                         "by item and wrote the font's rules for e-mail headers from it.")
        self.assertEqual(seen.note("emails-enron-dev", ["pii-font", "presidio"]),
                         "Seen in training. pii-font: its makers read this part item by item and "
                         "wrote the font's rules for e-mail headers from it; not used in training; "
                         "presidio: not known.")


def mention(text, value, kind="PERSON", identifier="QUASI"):
    """A mention of TAB: the first `value` in the text."""
    start = text.index(value)
    return {"entity_type": kind, "start_offset": start, "end_offset": start + len(value),
            "span_text": value, "identifier_type": identifier}


def judgment(doc_id, text, *mentions, annotator="annotator1", checked=()):
    """One row of TAB: a document as one annotator marked it."""
    return {"doc_id": doc_id, "annotator_id": annotator, "quality_checked": list(checked),
            "text": text, "entity_mentions": list(mentions)}


class Court(unittest.TestCase):
    """The court sets, on small made-up rows."""

    def load(self, set_id, rows):
        """The set from a zip of `rows`, written as the part the set reads."""
        constant, part = (("TAB_TEST", "test") if set_id == "court-tab"
                          else ("TAB_TRAIN", "train"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / f"echr_{part}.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(f"echr_{part}.json", json.dumps(rows))
            with mock.patch.object(sets, constant, path):
                return sets.load(set_id)

    def test_an_honorific_is_a_title_and_the_name_starts_behind_it(self):
        text = "Mr Tavin Leska saw Mrs. Orvane, Judge Dr Halden and Merrow ."
        docs = self.load("court-tab", [judgment(
            "001-7", text, mention(text, "Mr Tavin Leska"), mention(text, "Mrs. Orvane"),
            mention(text, "Judge Dr Halden"), mention(text, "Merrow "))])
        self.assertEqual(shown(docs[0]), [
            ("Mr", "title"), ("Tavin Leska", "name"), ("Mrs.", "title"), ("Orvane", "name"),
            ("Judge Dr", "title"), ("Halden", "name"), ("Merrow", "name")])

    def test_initials_are_optional_and_an_honorific_alone_is_no_name(self):
        text = "Mr T.L. met X, then S. and Mr alone"
        docs = self.load("court-tab", [judgment(
            "001-7", text, mention(text, "Mr T.L."), mention(text, "X"), mention(text, "S."),
            {**mention(text, "Mr alone"), "end_offset": text.index("Mr alone") + 3})])
        self.assertEqual(shown(docs[0]), [("Mr", "title"), ("T.L.", "other"), ("X", "other"),
                                          ("S.", "other"), ("Mr", "title")])
        self.assertEqual([d.tags for d in docs[0].details], [()] * 5)

    def test_a_name_says_the_need_for_masking(self):
        text = "Tavin, Leska, Orvane"
        docs = self.load("court-tab", [judgment(
            "001-7", text, mention(text, "Tavin", identifier="DIRECT"),
            mention(text, "Leska", identifier="QUASI"),
            mention(text, "Orvane", identifier="NO_MASK"))])
        self.assertEqual([dict(d.tags) for d in docs[0].details], [
            {"identifier": "direct identifier"}, {"identifier": "quasi-identifier"},
            {"identifier": "no need to mask"}])

    def test_other_labels_are_optional_kinds(self):
        self.assertEqual(sets.kinds.TAB, {
            "PERSON": "name", "LOC": "place", "ORG": "org", "DATETIME": "date", "DEM": "trait",
            "CODE": "other", "QUANTITY": "other", "MISC": "other"})
        labels = ("LOC", "ORG", "DATETIME", "DEM", "CODE", "QUANTITY", "MISC", "THING")
        text = " | ".join(f"v{i}" for i in range(len(labels)))
        docs = self.load("court-tab", [judgment(
            "001-7", text, *[mention(text, f"v{i}", label) for i, label in enumerate(labels)])])
        self.assertEqual([d.kind for d in docs[0].details], [
            "place", "org", "date", "trait", "other", "other", "other", "other"])
        self.assertEqual([d.tags for d in docs[0].details], [()] * 8)
        self.assertEqual(docs.notes["unmapped"], {"THING": 1})

    def test_the_quality_checked_annotator_wins_else_the_first_by_id(self):
        text = "Tavin Leska"

        def row(doc_id, annotator, value, checked=()):
            return judgment(doc_id, text, mention(text, value), annotator=annotator,
                            checked=checked)

        docs = self.load("court-tab", [
            row("001-1", "annotator2", "Leska"), row("001-1", "annotator10", "Tavin"),
            row("001-2", "annotator1", "Tavin"),
            row("001-2", "annotator3", "Leska", ["annotator3"])])
        self.assertEqual([shown(d) for d in docs], [[("Tavin", "name")], [("Leska", "name")]])

    def test_dev_is_a_fifth_of_the_training_part_and_test_is_all(self):
        rows = [judgment(f"001-{n}", "Tavin") for n in (15, 11, 10, 12)]
        self.assertEqual([d.id for d in self.load("court-tab-dev", rows)],
                         ["court-tab-dev-001-10", "court-tab-dev-001-15"])
        self.assertEqual([d.id for d in self.load("court-tab", rows)],
                         [f"court-tab-001-{n}" for n in (10, 11, 12, 15)])

    def test_a_missing_file_names_the_download(self):
        for set_id, constant, file in (("court-tab", "TAB_TEST", "echr_test.zip"),
                                       ("court-tab-dev", "TAB_TRAIN", "echr_train.zip")):
            with self.subTest(set_id), \
                    mock.patch.object(sets, constant, Path("/nowhere") / file):
                with self.assertRaisesRegex(
                        sets.MissingData,
                        f"/nowhere.*download {file} of the Text Anonymization Benchmark"):
                    sets.load(set_id)

    def test_how_the_sets_are_listed_and_reported(self):
        order = list(sets.SETS)
        at = order.index("emails-enron-dev")
        self.assertEqual(order[at + 1:at + 3], ["court-tab", "court-tab-dev"])
        for set_id in ("court-tab", "court-tab-dev"):
            entry = sets.SETS[set_id]
            self.assertEqual((entry.names_only, entry.scope, entry.licence),
                             (True, "headline", "MIT"))
        self.assertIn("court-tab-dev", report._SKIP)
        self.assertNotIn("court-tab", report._SKIP)
        self.assertIn(("identifier", "need for masking", "By the annotators' need for masking"),
                      report._SPLITS)

    def test_what_is_known_about_training(self):
        self.assertEqual(
            seen.note("court-tab", ["pii-font", "presidio"]),
            "Seen in training. pii-font: trained on four fifths of the training part of the same "
            "collection, not on this test part; its makers read the development fifth of the "
            "training part item by item, and read scores on this test part, here and in another "
            "benchmark; presidio: not known.")
        self.assertEqual(
            seen.note("court-tab-dev", ["pii-font", "presidio"]),
            "Seen in training. pii-font: never trained on; its makers read this part item by "
            "item; presidio: not known.")


class OnDisk(unittest.TestCase):
    """The six sets whose files are here; a set without its files is skipped."""

    def load(self, set_id):
        try:
            return sets.load(set_id)
        except sets.MissingData as error:
            self.skipTest(str(error))

    def test_every_detail_lies_in_its_text(self):
        for set_id in ON_DISK:
            with self.subTest(set_id):
                docs = self.load(set_id)
                self.assertTrue(docs)
                self.assertEqual(len({d.id for d in docs}), len(docs))
                for doc in docs:
                    for d in doc.details:
                        self.assertTrue(0 <= d.start < d.end <= len(doc.text), (doc.id, d))
                        self.assertIn(d.kind, sets.KINDS)

    def test_sample_sizes(self):
        self.assertEqual(len(self.load("docs-nemotron-us")), 3000)
        self.assertEqual(len(self.load("docs-gretel")), 5000)

    def test_enron_sizes(self):
        self.assertEqual(len(self.load("emails-enron")), 411)
        self.assertEqual(len(self.load("emails-enron-dev")), 1245)

    def test_court_sizes(self):
        self.assertEqual(len(self.load("court-tab")), 127)
        self.assertEqual(len(self.load("court-tab-dev")), 195)

    def test_court_dev_is_the_part_the_name_model_never_trains_on(self):
        from train import legal

        docs = self.load("court-tab-dev")
        self.assertEqual([d.id for d in docs], [f"court-tab-dev-{row['doc_id']}"
                                                for row in legal.tab_documents(dev=True)])

    def test_every_listed_set_is_described(self):
        for set_id, entry in sets.SETS.items():
            self.assertTrue(entry.description and entry.licence, set_id)
        self.assertTrue(sets.SETS["posts-btc"].names_only)
        self.assertFalse(sets.SETS["docs-gretel"].names_only)


if __name__ == "__main__":
    unittest.main()
