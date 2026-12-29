"""Signature and notice blocks (docs/NAMES.md, "Signature and notice blocks"): the reference on the
owner's check lines, and the built font against the reference on them and on made lines.

The check lines are not independent of the training lines (train/blocks.py), which hold the same
kinds of line.
"""
import json
import random
import tempfile
import unittest
from pathlib import Path

from pii_font import build, names, oracle
from pii_font.shape import font_mask
from test_font import HAS_CORETEXT, expected_mask
from test_names_font import random_model
from train import blocks

_tmp = None
PATHS = {}
_MODEL = None


def setUpModule():
    global _tmp, _MODEL
    _tmp = tempfile.TemporaryDirectory()
    PATHS.update(build.build(Path(_tmp.name) / "a"))
    _MODEL = names.Model.load()


def tearDownModule():
    _tmp.cleanup()


# Exactly the letters in « » are marked as names.
MARKED = [
    "By: /s/ «Russell K. Dorfmann» Name: «Russell K. Dorfmann» Title: President",
    "By: /s/ «Elaine M. Kessling»                    -----------------------------",
    "Name: «Victor A. Truscott»                 Title: Chief Financial Officer",
    "/s/ «DONALD R. PEVERELL» ------------------------- «DONALD R. PEVERELL»",
    "Name: «SUSAN L. HARGETT»       ---------------------------",
    "/s/ «Craig Tollivan» - ---------------------- ------------",
    "By: /s/ «Nina Castellan» By: /s/ «Owen Pruett» Name: «Nina Castellan» Name: «Owen Pruett» Title: CEO Title: Director",
    "By: /s/ «R.J. Colbern»                 By: /s/ «Lisa Montross»",
    "Name: «D. Sandovar»                        Name: «Philip G. Rennick»",
    "Attn: «Carl W. Varnell», General Counsel      Fax: (312) 555-0164",
    "Attention: «Joyce A. Lamarre» FAX: 617-555-0122",
    "with a copy to: «Edwin P. Marshfield», Esq.       Fulton & Baird LLP",
    "Attn: «Dana Fenwick», CFO",
    "Print Name: «Leonard F. Okoye»",
    "Witness: /s/ «Gail T. Sherrin»",
    "Name: «Marta Holbeck»   Title: Vice President     Title: Director",
    "AGREED AND ACCEPTED: /s/ «Howard Benning»",
]
NOT_MARKED = [
    "By: Ridgeline Partners GP LLC, its general partner",
    "By: ______________________________",
    "By: Name: Title:",
    "Name: ______________________   Title: ______________________",
    "Title: Executive Vice President and Chief Operating Officer",
    "Title: Senior Vice President, General Counsel and Secretary",
    "Its: General Partner",
    "Attn: Chief Financial Officer",
    "Attention: Corporate Secretary   Facsimile: (646) 555-0171",
    "IN WITNESS WHEREOF, the parties have executed this Agreement as of the Effective Date.",
    "[Signature Page Follows]",
    "AGREED AND ACCEPTED:",
    "the Licensed Mark shall remain the property of Licensor",
    "Name: Harbour Point Holdings LLC",
    "LICENSOR:                                   LICENSEE:",
    "Exhibit B. Payment Schedule",
]

# Check lines that round 8 did not meet (docs/NAMES-RESULTS.md); round 9 meets the last two.
NOT_YET = [
    "/s/ «T. Ashcombe»    NORTHERN FREIGHT LIMITED    )",
    "Attention: Chief Executive Officer Facsimile: ***",
    "4.0 TERM; GRANT OF LICENSE; USE OF MARKS",
]


def _marked(text):
    """The line without « », and the letters it asks to be marked."""
    line, want, inside = "", set(), False
    for c in text:
        if c in "«»":
            inside = c == "«"
            continue
        if inside and c.isalpha():
            want.add(len(line))
        line += c
    return line, want


LINES = [_marked(c)[0] for c in MARKED + NOT_MARKED + NOT_YET]


class ReferenceTest(unittest.TestCase):
    def check(self, case):
        line, want = _marked(case)
        taken = [(a, b) for a, b, _ in oracle.find_spans(line)]
        got = {i for a, b in _MODEL.name_spans(line, taken) for i in range(a, b) if line[i].isalpha()}
        with self.subTest(line=line):
            self.assertEqual(got, want)

    def test_check_lines(self):
        for case in MARKED + NOT_MARKED:
            self.check(case)

    @unittest.expectedFailure
    def test_not_yet_met_initial_before_company(self):
        self.check(NOT_YET[0])

    def test_office_before_fax(self):  # met since round 9
        self.check(NOT_YET[1])

    def test_heading(self):  # met since round 9
        self.check(NOT_YET[2])


class FontTest(unittest.TestCase):
    def check(self, lines):
        wanted = [expected_mask(line, _MODEL) for line in lines]
        for shaper in ("ot", "coretext") if HAS_CORETEXT else ("ot",):
            got = font_mask(lines, PATHS["ttf"], shaper)
            bad = [(line, g, w) for line, g, w in zip(lines, got, wanted) if g != w]
            with self.subTest(shaper=shaper):
                self.assertEqual(sorted(bad, key=lambda b: len(b[0]))[:5], [], f"{len(bad)} mismatches")

    def test_check_lines(self):
        self.check(LINES)

    def test_made_lines(self):
        self.check([line for _, _, line, _ in blocks.measure_lines(60, seed=5)])


# -- the surname behind a middle initial (names.Model.apply_middle) ---------------

# "ann" starts as a name in every capitalised shape, "the" never does, anything else is unlisted.
_SMALL = {"words": ["", "", "", "ann", "the"], "endings": {}, "init": [0, 0, 0, 0b10110, 0], "rules": []}


def _middle_line(rng, words):
    """Names, capital letters and words in a row, with every kind of gap."""
    def word():
        w = rng.choice(words)
        return rng.choice([w, w.title(), w.title(), w.title(), w.upper(), w[:1].upper() + w[1:-1] + w[-1:].upper()])

    out = rng.choice(["", "", "Name: ", "/s/ ", "x. ", "J. ", "U.S. "]) + word()
    for _ in range(rng.randint(1, 5)):
        out += rng.choice([" "] * 6 + ["  ", "", "-", ", ", "\u00a0", " \u4e2d", " 7 "])
        if rng.random() < 0.6:
            out += rng.choice("ABJQZ\u00c9a") + rng.choice(["", ".", ".", ". ", " .", ",", ".."])
            out += rng.choice([" "] * 6 + ["", "  ", "-", " a@b.ca ", "\u4e2d"])
        out += word()
    return out


class MiddleInitialTest(unittest.TestCase):
    def test_the_step(self):
        model = names.Model(_SMALL)
        for line, want in (("Ann B. Zorbek", ["Ann B. Zorbek"]), ("Ann B Zorbek", ["Ann B Zorbek"]),
                           ("ANN B. ZORBEK here", ["ANN B. ZORBEK"]),
                           ("Ann B. Zorbek C. Quell", ["Ann B. Zorbek C. Quell"]),
                           ("Ann B. McZorbek", ["Ann B. McZorbek"]), ("Ann B. zorbek", ["Ann"]),
                           ("Ann B. The", ["Ann"]), ("Ann, B. Zorbek", ["Ann"]),
                           ("The B. Zorbek", []), ("Ann B.. Zorbek", ["Ann"]), ("Ann Zorbek", ["Ann"]),
                           ("Ann B. J. Zorbek", ["Ann B. J. Zorbek"]), ("Ann B. C. Zorbek", ["Ann"])):  # "BC" is no pair of initials
            with self.subTest(line=line):
                self.assertEqual([line[a:b] for a, b in model.name_spans(line)], want)

    def check(self, path, model, ttf, seed):
        rng = random.Random(seed)
        words = sorted(model.classes) + ["zed", "lisson", "bann", "kowalski", "smithson"]
        lines = [_middle_line(rng, words) for _ in range(4000)]
        wanted = [expected_mask(line, model) for line in lines]
        got = font_mask(lines, ttf, "ot")
        bad = [(line, g, w) for line, g, w in zip(lines, got, wanted) if g != w]
        self.assertEqual(sorted(bad, key=lambda b: len(b[0]))[:5], [], f"{path}: {len(bad)} mismatches")

    def test_font_as_the_reference(self):
        self.check("shipped", _MODEL, PATHS["ttf"], 1)
        for number, data in enumerate((_SMALL, random_model(1), random_model(2))):
            with self.subTest(model=number):
                path = Path(_tmp.name) / f"middle{number}.json"
                path.write_text(json.dumps(data), encoding="utf-8")
                ttf = build.build(Path(_tmp.name) / f"middle{number}", model_path=path)["ttf"]
                self.check(path.name, names.Model.load(path), ttf, number)


if __name__ == "__main__":
    unittest.main()
