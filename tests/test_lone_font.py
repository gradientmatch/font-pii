"""Names written alone (docs/NAMES.md, "Legal and business text"): the reference on the check
lines of that round, and the built font against the reference on them.

The check lines are not independent of the training lines (train/contracts.py and the made-up
text), which hold the same kinds of line.
"""
import tempfile
import unittest
from pathlib import Path

from pii_font import build, names, oracle
from pii_font.shape import font_mask
from test_font import HAS_CORETEXT, expected_mask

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


# Exactly the letters in « » are marked as names (a comma between two names may be marked or not:
# only letters are compared).
MARKED = [
    "Patient: «Ruvalcaba», «Denise» DOB: 04/11/1987",
    "| «Okonjo», «Helen» | Room 12 | 9:40 AM |",
    "FAMILY NAME, GIVEN NAME «Tessier», «Gabrielle» HEALTH NUMBER",
    "«Vandermolen», «Peter»; «Iyer», «Kavita»; «Dubois», «Chantal»",
    "Guest: «Marchetti», «Paolo» Room 214",
    "Thanks, «Denise»",
    "Dear Counsel, «Malcolm Reyes» will attend.",
    "On Tuesday, «Helen» and «Samir» signed the lease.",
    "In March, «Gabrielle» moved to Halifax.",
    "«Briscoe» shall devote his full business time to the Company.",
    "upon the termination of «Briscoe»'s employment for any reason",
    "any payment due to «Briscoe» under this Section 3",
]
NOT_MARKED = [
    "Vantor shall deliver the Products within thirty days.",
    "upon the termination of Vantor's appointment as distributor",
    "any payment due to Vantor under this Section 3",
    "Licensee shall pay the Royalty within thirty days.",
    "Executive acknowledges that he has read this Agreement.",
    'between Kestrel Biotec GmbH ("Kestrel") and the Distributor',
    'Corvane Systems, Inc. (hereinafter "Corvane") agrees as follows:',
    "Regards, Finance Team",
    "Toronto, Ontario",
    "Section 4.2, Schedule B",
    "Net 30, Freight Prepaid",
    "Governing Law, Venue and Jurisdiction",
    "Sincerely, Customer Care",
]

# Check lines that the shipped model does not meet (docs/NAMES-RESULTS.md, round 9).
NOT_YET = [
    "ACCOUNT HOLDER «BRANTLEY», «JOYCE» BRANCH 0042",
    'between the Company and «WALTER BRISCOE» ("«Briscoe»"),',
    'the services of «Annika Lindholm» (hereinafter "«Lindholm»") in connection with',
    "«Lindholm» acknowledges that she has read this Agreement.",
    "the right to use «Lindholm»'s name and likeness",
    "an agreement signed between «Lindholm» and the Company",
    "Halifax, Nova Scotia B3J 2K9",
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


def _not_yet(case):
    @unittest.expectedFailure
    def test(self):
        self.check(case)

    return test


for _number, _case in enumerate(NOT_YET):
    setattr(ReferenceTest, f"test_not_yet_met_{_number}", _not_yet(_case))


class FontTest(unittest.TestCase):
    def test_check_lines(self):
        wanted = [expected_mask(line, _MODEL) for line in LINES]
        for shaper in ("ot", "coretext") if HAS_CORETEXT else ("ot",):
            got = font_mask(LINES, PATHS["ttf"], shaper)
            bad = [(line, g, w) for line, g, w in zip(LINES, got, wanted) if g != w]
            with self.subTest(shaper=shaper):
                self.assertEqual(bad[:5], [], f"{len(bad)} mismatches")


if __name__ == "__main__":
    unittest.main()
