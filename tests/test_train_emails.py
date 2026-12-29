"""The e-mail lines of train/emails.py. Every e-mail, name and code here is invented."""
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from bench.score import Detail, Doc
from pii_font import names
from train import augment, data, emails, emails_test, learn

MEETING = "emails-enron-dev-meetings-whitfield-d__calendar__75.txt"
RANDOM = "emails-enron-dev-random-whitfield-d_all_documents_452"


def spanned(text, *names):
    """The (start, end) of each name, found in the order given."""
    out, at = [], 0
    for name in names:
        start = text.index(name, at)
        at = start + len(name)
        out.append((start, at))
    return out


def document(text, *names, doc_id=MEETING):
    return doc_id, text, spanned(text, *names)


def shown(line, spans):
    return [(line[s["start"]:s["end"]], s["label"]) for s in spans]


class Mailbox(unittest.TestCase):
    def test_the_mailbox_of_both_collections(self):
        self.assertEqual(emails.mailbox(MEETING), "whitfield-d")
        self.assertEqual(emails.mailbox(RANDOM), "whitfield-d")

    def test_another_form_of_id_is_an_error(self):
        for doc_id in ("posts-wnut17-3", "emails-enron-dev-other-lee-m_inbox_1",
                       "emails-enron-dev-random-lee-m", "emails-enron-dev-random-_inbox_1",
                       "emails-enron-meetings-lee-m_inbox_1"):
            with self.subTest(doc_id), self.assertRaises(ValueError):
                emails.mailbox(doc_id)

    def test_held_back_is_stable_and_by_mailbox(self):
        ids = {box: f"emails-enron-dev-random-{box}_inbox_1"
               for box in ("whitfield-d", "lee-m", "zorbek-q", "quill-a", "okafor-n", "penn-s")}
        self.assertEqual({box: emails.held_back(doc_id) for box, doc_id in ids.items()},
                         {"whitfield-d": False, "lee-m": False, "zorbek-q": True, "quill-a": False,
                          "okafor-n": True, "penn-s": True})
        self.assertEqual(emails.held_back(MEETING), emails.held_back(RANDOM))


class Lines(unittest.TestCase):
    def test_cut_at_line_breaks_with_spans_of_the_line(self):
        text = "Hello Marcus,\nSee you then.\n   \n\nDana"
        lines = emails.cut([document(text, "Marcus", "Dana")])
        self.assertEqual([(line, shown(line, spans)) for line, spans in lines],
                         [("Hello Marcus,", [("Marcus", "first_name")]),
                          ("See you then.", []),
                          ("Dana", [("Dana", "first_name")])])

    def test_a_name_over_a_line_break_keeps_its_parts(self):
        text = "I spoke with Dana \n  Whitfield today."
        lines = emails.cut([document(text, "Dana \n  Whitfield")])
        self.assertEqual([shown(line, spans) for line, spans in lines],
                         [[("Dana", "first_name")], [("Whitfield", "last_name")]])

    def test_a_piece_without_a_letter_is_no_name(self):
        text = "Marcus Lee\n -- "
        lines = emails.cut([document(text, "Marcus Lee\n --")])
        self.assertEqual([len(spans) for _, spans in lines], [2, 0])

    def test_first_and_last_names(self):
        for text, expected in (
                ("Whitfield, Dana", [("Whitfield", "last_name"), ("Dana", "first_name")]),
                ("Dana Whitfield", [("Dana", "first_name"), ("Whitfield", "last_name")]),
                ("Dana R. Whitfield", [("Dana", "first_name"), ("R", "first_name"), ("Whitfield", "last_name")]),
                ("D.Whitfield", [("D", "first_name"), ("Whitfield", "last_name")]),
                ("Dana W", [("Dana", "first_name"), ("W", "first_name")]),
                ("Zorbek", [("Zorbek", "first_name")]),
                ("Dana's", [("Dana", "first_name")])):
            with self.subTest(text):
                (line, spans), = emails.cut([(MEETING, text, [(0, len(text))])])
                self.assertEqual(shown(line, spans), expected)

    def test_the_same_line_at_most_twice_when_asked(self):
        documents = [document("Thanks,\nDana", "Dana") for _ in range(4)]
        self.assertEqual([line for line, _ in emails.cut(documents, most=2)],
                         ["Thanks,", "Dana", "Thanks,", "Dana"])
        self.assertEqual(len(emails.cut(documents)), 8)


class Draws:
    """Stands for augment.Pool: numbered names, and first a name of two words."""

    def __init__(self):
        self.count = 0

    def draw(self, rng, kind):
        self.count += 1
        if self.count == 1:
            return "Van Halver"
        return ("First" if kind == 0 else "Last") + "abcdefghijklmnop"[self.count]


class Swapped(unittest.TestCase):
    def swap(self, text, *names, pool=None):
        lines = emails.cut([document(text, *names)])
        (line, spans), = emails.swapped(lines, random.Random(1), pool or Draws())
        return line, shown(line, spans)

    def test_surname_comma_first(self):
        line, spans = self.swap("To: Whitfield, Dana <x>", "Whitfield, Dana")
        self.assertRegex(line, r"^To: Last\w, First\w <x>$")
        self.assertEqual([label for _, label in spans], ["last_name", "first_name"])
        self.assertEqual(", ".join(value for value, _ in spans), line[4:-4])

    def test_first_then_surname_and_a_middle_initial(self):
        line, _ = self.swap("cc Dana R. Whitfield/HOU/ZQX@ZQX", "Dana R. Whitfield")
        self.assertRegex(line, r"^cc First\w R\. Last\w/[A-Z_]+/([A-Z_]+)@\1$")

    def test_one_word_is_a_first_name(self):
        line, spans = self.swap("Thanks, Zorbek", "Zorbek")
        self.assertRegex(line, r"^Thanks, First\w$")
        self.assertEqual(spans, [(line[8:], "first_name")])

    def test_the_letter_case_of_each_word(self):
        line, _ = self.swap("DANA whitfield and MARCUS", "DANA whitfield", "MARCUS")
        self.assertRegex(line, r"^FIRST\w last\w and FIRST\w$")

    def test_the_same_name_the_same_within_a_line(self):
        line, spans = self.swap("Whitfield said Dana Whitfield and DANA agreed",
                                "Whitfield", "Dana Whitfield", "DANA")
        values = [value for value, _ in spans]
        self.assertEqual(values[0], values[2])
        self.assertEqual(values[1].upper(), values[3])

    def test_only_lines_with_a_name_and_a_fixed_seed(self):
        class Seeded:
            def draw(self, rng, kind):
                return rng.choice(["Alpha", "Bravo", "Delta", "Gamma", "Omega", "Sigma"])

        lines = emails.cut([document("Nothing here.\nBye, Dana", "Dana")])
        once = emails.swapped(lines, random.Random(5), Seeded())
        self.assertEqual(once, emails.swapped(lines, random.Random(5), Seeded()))
        self.assertEqual(len(once), 1)
        self.assertTrue(once[0][0].startswith("Bye, "))

    def test_with_the_real_pool(self):
        lines = emails.cut([document("Forwarded by Dana R. Whitfield on 3 May", "Dana R. Whitfield")])
        pool = augment.Pool()
        rng = random.Random(3)
        for _ in range(200):
            (line, spans), = emails.swapped(lines, rng, pool)
            self.assertRegex(line, r"^Forwarded by [A-Z][^ ]* R\. [A-Z][^ ]* on 3 May$")
            self.assertEqual([line[s["start"]:s["end"]] for s in spans],
                             [line.split()[2], "R", line.split()[4]])


def runs(line, *names):
    """The text of the code segments of an invented line."""
    spans = [{"start": a, "end": b, "label": "first_name"} for a, b in spanned(line, *names)]
    return [line[a:b] for a, b in emails.code_segments(line, spans)]


class Codes(unittest.TestCase):
    def test_the_runs_that_count(self):
        for line, names_, expected in (
                ("cc Ysolde/HOU/ZQX@ZQX", ["Ysolde"], ["HOU", "ZQX", "ZQX"]),
                # At the end of a line the oracle takes "ZQX@ZQX " as half an address, space and all.
                ("cc Ysolde/HOU/ZQX@ZQX ", ["Ysolde"], ["HOU", "ZQX", "ZQX"]),
                ("Desk/NA/Corp@Corp  ", [], ["NA", "Corp", "Corp"]),
                ("Ysolde/NA/Corp said", ["Ysolde"], ["NA", "Corp"]),
                ("Ysolde@ZQX", ["Ysolde"], ["ZQX"]),
                ("Ysolde/ZQX_DEVELOPMENT@ZQX_DEVELOPMENT", ["Ysolde"], ["ZQX_DEVELOPMENT"] * 2),
                ("<Ysolde/ZQX2>, Zorbek@orvaneXgate", ["Ysolde", "Zorbek"], ["ZQX2", "orvaneXgate"]),
                ("To: Help Desk/NA/Corp@Corp", [], ["NA", "Corp", "Corp"]),
                ("Ysolde/Zorbek@ZQX", ["Ysolde", "Zorbek"], ["ZQX"]),
                ("w/Ysolde@ZQX", ["Ysolde"], ["ZQX"]),
                ("D.Whitfield/HOU/ZQX@ZQX.", ["Whitfield"], ["HOU", "ZQX", "ZQX"])):
            with self.subTest(line):
                self.assertEqual(runs(line, *names_), expected)

    def test_what_is_left_alone(self):
        for line, names_ in (
                ("Due 10/31/2000", []), ("and/or", []), ("w/Dana", ["Dana"]), ("w/Dana", []),
                ("Ysolde /HOU/ZQX", ["Ysolde"]), ("Help Desk @ZQX", []), ("Desk@ZQX", []), ("Desk/NA/Corp", []),
                ("mail ysolde@orvane.com", ["ysolde"]), ("Desk/NA/Corp@orvane.com", []),
                ("see http://orvane.com/a/b@c", []), ("see http://orvane/Ysolde/x", ["Ysolde"]),
                ("www.orvane.com/a/b@c", []), ("orvane.com/a/b@c", []),
                ("C:/docs/Orvane/file@x", []), ("/home/orvane/notes@x", []), ("Ysolde/2000", ["Ysolde"])):
            with self.subTest(line):
                self.assertEqual(runs(line, *names_), [])


class SwappedCodes(unittest.TestCase):
    def swap(self, text, *names_, seed=1):
        lines = emails.cut([document(text, *names_)])
        (line, spans), = emails.swapped(lines, random.Random(seed), Draws())
        return line, shown(line, spans)

    def test_each_code_keeps_its_letter_form(self):
        for seed in range(100):
            line, _ = self.swap("Desk/ZQX/Corp/orvane/orvaneXgate@QQ_ZZ", seed=seed)
            _, capitals, capitalised, lower, mixed, last = line.replace("@", "/").split("/")
            for code in (capitals, last):
                self.assertTrue(code.isupper(), line)
            self.assertTrue(capitalised[0].isupper() and capitalised[1:] == capitalised[1:].lower(), line)
            self.assertEqual(lower, lower.lower())
            self.assertTrue(mixed[0].islower() and mixed != mixed.lower(), line)

    def test_the_same_code_the_same_within_a_line(self):
        for seed in range(20):
            line, _ = self.swap("Desk/Orvane/ZQX@ORVANE, Desk/zqx/NA@zqx", seed=seed)
            first, second = (part.replace("@", "/").split("/")[1:] for part in line.split(", "))
            self.assertEqual(first[0].upper(), first[2])
            self.assertEqual(first[1].lower(), second[0])
            self.assertEqual(second[0], second[2])

    def test_a_group_mailbox_gets_new_codes_and_no_name(self):
        line, spans = self.swap("To: Help Desk/HOU/ZQX@ZQX")
        self.assertRegex(line, r"^To: Help Desk/[A-Z_]+/([A-Z_]+)@\1$")
        self.assertNotIn("ZQX@ZQX", line)
        self.assertEqual(spans, [])

    def test_spans_point_at_the_new_names_after_both(self):
        for seed in range(50):
            line, spans = self.swap("A/NA/Corp@Corp; Dana Whitfield/NA@ZQX, Zorbek@ZQX", "Dana Whitfield", "Zorbek",
                                    seed=seed)
            self.assertEqual([label for _, label in spans], ["first_name", "last_name", "first_name"])
            for value, _ in spans:
                self.assertRegex(value, r"^(First|Last)\w$")
            self.assertIn(f"{spans[0][0]} {spans[1][0]}/", line)
            self.assertIn(f", {spans[2][0]}@", line)

    def test_a_fixed_seed_gives_the_same_lines(self):
        lines = emails.cut([document("Desk/NA/Corp@Corp\nDana/HOU\nnothing here", "Dana")])
        once = emails.swapped(lines, random.Random(9), Draws())
        self.assertEqual(once, emails.swapped(lines, random.Random(9), Draws()))
        self.assertEqual(len(once), 2)

    def test_the_lists_of_codes(self):
        codes = emails.KNOWN_CODES + emails.INVENTED_CODES
        self.assertGreater(len({c.lower() for c in codes}), 130)
        for code in codes:
            self.assertRegex(code, r"^[A-Za-z]\w*$")


def arrays(*words):
    """A corpus of one line per word id, the lines numbered from 0."""
    n = len(words)
    return {"word": np.array(words, np.int32), "shape": np.zeros(n, np.int8), "label": np.zeros(n, np.int8),
            "doc": np.arange(n, dtype=np.int32), "start": np.zeros(n, np.int32), "end": np.ones(n, np.int32),
            "seg": np.arange(n + 1, dtype=np.int32)}


class Add(unittest.TestCase):
    CACHE = {"vocab": ["zorbek", "the"], "lines": arrays(0, 1), "swapped": arrays(0, 0, 1, 1, 0, 0, 1, 1)}

    def test_copies_go_under_extra_with_document_numbers_of_their_own(self):
        corpus = {"vocab": ["the"], "extra": arrays(0)}
        with mock.patch.object(emails, "cache", lambda: self.CACHE):
            out = emails.add(corpus, 1, 2)
        self.assertEqual(out["vocab"], ["the", "zorbek"])
        self.assertEqual(out["extra"]["word"].tolist(), [0, 1, 0, 1, 1, 0, 0])
        self.assertEqual((out["extra"]["doc"] // 1_000_000).tolist(), [0, 150, 150, 155, 155, 155, 155])
        self.assertNotIn("sources", out)
        self.assertEqual(corpus["vocab"], ["the"])

    def test_nothing_asked_nothing_changed(self):
        corpus = {"vocab": []}
        self.assertIs(emails.add(corpus, 0, 0), corpus)


class Steps(unittest.TestCase):
    """Which runs train() makes. Run and the corpora are stand-ins: nothing is learned."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.runs = []
        test = self

        class Run:
            def __init__(self, name, limits, docs=None, min_score=3, change=None, start=None):
                self.folder = test.work / "runs" / name
                self.folder.mkdir(parents=True)
                before = start["rules"] if start else []
                self.rules = before + [[0, 0, 0, []]] * (limits.rules - len(before))
                (self.folder / "model.json").write_text(json.dumps({"rules": self.rules}))
                test.runs.append((name, limits.rules, change({})))

        def step(corpus, *args, **kwargs):
            return corpus

        for target, name, new in (
                (learn, "Run", Run), (data, "WORK", self.work),
                (learn, "guard_abbreviations", lambda model, kept: model["rules"]),
                (augment, "add", step), (augment, "add_legal", step), (augment, "add_forms", step),
                (augment, "add_blocks", step), (learn.contracts, "add", step),
                (emails, "add", lambda corpus, copies, swapped: dict(corpus, emails=(copies, swapped)))):
            patch = mock.patch.object(target, name, new)
            patch.start()
            self.addCleanup(patch.stop)

    def train(self, *argv):
        run = learn.train(learn.arguments(list(argv)))
        return run.folder.name, [(name, rules, corpus.get("emails")) for name, rules, corpus in self.runs]

    def test_without_email_rules_the_three_steps_as_before(self):
        self.assertEqual(self.train("--name", "x"),
                         ("x", [("x-first", 1050, None), ("x-second", 1074, None), ("x", 1126, None)]))

    def test_the_fourth_step_follows_the_third(self):
        folder, runs = self.train("--name", "x", "--email-rules", "60", "--emails-swapped", "3")
        self.assertEqual(folder, "x-emails")
        self.assertEqual(runs[2:], [("x", 1126, None), ("x-emails", 1186, (1, 3))])

    def test_a_start_model_runs_the_fourth_step_only(self):
        start = self.work / "start.json"
        start.write_text(json.dumps({"rules": [[0, 0, 0, []]] * 7}))
        self.assertEqual(self.train("--name", "y", "--start", str(start), "--email-rules", "60"),
                         ("y", [("y", 67, (1, 2))]))


class Measure(unittest.TestCase):
    def test_marks_line_by_line_and_scores_one_side(self):
        text = "Hello there\nZorbek and Quill"
        held = Doc("emails-enron-dev-random-zorbek-q_inbox_1", text,
                   [Detail(a, b, "name") for a, b in spanned(text, "Zorbek", "Quill")])
        other = Doc("emails-enron-dev-random-lee-m_inbox_1", "Zorbek", [Detail(0, 6, "name")])
        # "zorbek" is the only listed word, of the only class that starts as a name.
        model = {"words": ["", "zorbek"], "endings": {}, "init": [0, 1 << names.CAPITALISED], "rules": []}
        with mock.patch.object(emails.sets, "load", lambda set_id: [held, other]):
            emails_test.side.cache_clear()
            self.addCleanup(emails_test.side.cache_clear)
            out = emails_test.measure(model, held=True)
        self.assertEqual({key: out[key] for key in ("rules", "names", "hidden", "part", "missed", "right", "false")},
                         {"rules": 0, "names": 2, "hidden": 1, "part": 0, "missed": 1, "right": 1, "false": 0})
        self.assertEqual((out["recall"], out["precision"]), (0.5, 1.0))
        self.assertEqual(out["false_per_1000"], 0)


class Real(unittest.TestCase):
    def test_counts_of_both_sides(self):
        from bench.sets import MissingData

        try:
            sides = [emails.documents(held) for held in (True, False)]
        except MissingData as missing:
            self.skipTest(str(missing))
        counts = [(len(side), sum(len(spans) for _, _, spans in side),
                   len({(i.split("-")[3], emails.mailbox(i)) for i, _, _ in side})) for side in sides]
        self.assertEqual(counts, [(243, 1296, 43), (1002, 4489, 110)])


if __name__ == "__main__":
    unittest.main()
