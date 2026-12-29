"""Form pages (docs/NAMES.md, "Form pages"): the reference on the owner's check lines, and the
built font against the reference on them and on made lines.

The check lines are not independent of the training lines (train/forms.py), which hold the same
kinds of line.
"""
import tempfile
import unittest
from pathlib import Path

from pii_font import build, names, oracle
from pii_font.shape import font_mask
from test_font import HAS_CORETEXT, expected_mask
from train import forms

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
    "Applicant Name: «Daniel Okafor»    Date of Birth: 1979-11-02",
    "Insured: «Karen Whitfield»  Policy No: HX-204418",
    "Account Holder: «Priya Raman»   Phone: (416) 555-0142",
    "Employee: «Marcus Bell»   Department: Finance   Start Date: 2021-06-01",
    "First Name: «Olivia»   Last Name: «Tremblay»   Middle Initial: R",
    "Borrower Name: «Nguyen, Thomas»",
    "Emergency Contact ........ «Angela Morris»",
    "Physician: Dr. «Alan Greene»  NPI: 1234567893",
    "«Stephanie Lavoie» | 1988-07-21 | Ottawa, ON | Active",
    "Spouse Name: «Maria Delgado»  Occupation: Teacher",
    "Reference 1: «Kevin Sharma»   Relationship: Friend   Phone: 604-555-0199",
    "Printed Name: «Joanne Fraser»   Date: 2026-01-04",
    "Bill To: «Hannah Clarke»   Invoice No: 10442",
    "Pay to the order of «Victor Osei»   $1,250.00",
    "Customer Name   «Gregory Sanders»",
    "«DENISE WALKER»",
]
NOT_MARKED = [
    "Employer: Northfield Logistics Inc.   Position: Dispatcher",
    "Bank Name: First National Bank   Branch: Main Street",
    "PATIENT INTAKE FORM",
    "SECTION 3: EMPLOYMENT DETAILS",
    "Marital Status: Single   Gender: Female",
    "SIN: 046 454 286",
    "Sex: M   Date of Birth: 1990-05-14",
    "City: Hamilton   Province: ON   Postal Code: L8P 4R5",
    "Date: 2026-01-04   Reference No: 88213",
    "Account Type: Savings   Currency: CAD",
    "Occupation: Software Engineer   Employer: Maple Leaf Foods",
    "Company Name: Jasper Holdings Ltd.   Contact Phone: 905-555-0117",
    "Plan: Gold Family   Coverage: Dental",
    "Nationality: Canadian   Country of Birth: India",
]


# Check lines that the model of names round 7 does not meet (docs/NAMES-RESULTS.md). Each is an
# expected failure of its own, so that a later model that meets one is noticed.
NOT_YET = [
    "CLAIMANT NAME: «ROBERT HARRINGTON»",
    "CLAIMANT NAME: «ROBERT HARRINGTON»   CLAIM NO: 20-88412",
    "0048812   «Natalie Brooks»   Chequing   2,410.00",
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
    def test_not_yet_met_claimant_name(self):
        self.check(NOT_YET[0])

    @unittest.expectedFailure
    def test_not_yet_met_claimant_name_and_number(self):
        self.check(NOT_YET[1])

    @unittest.expectedFailure
    def test_not_yet_met_account_row(self):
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
        lines = [c[3] for c in forms.measure_lines(120, seed=5)]
        # Without tabs: the model ends a segment there and CoreText's font does not (docs/NAMES.md).
        self.check([line for line in lines if set(line) <= names.IN_FONT])


if __name__ == "__main__":
    unittest.main()
