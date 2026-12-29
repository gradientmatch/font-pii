"""Round 6 (docs/DETAILS.md), court case numbers: the reference on hand-written cases, and the built
font against the reference on those cases and on made lines.

The reference here is the structured rules and the name model, so the font is built with it.
"""
import random
import string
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


# -- cases: exactly the parts in « » are found ---------------------------------------------------

CASES = {}
MAKERS = {}

CASES["marked"] = [
    "Case No. «2:19-cv-01234-JAK»",
    "Case No.: «19-1392»",
    "CASE NO. «CV-19-00612345-0000»",
    "Case Number: «21-CV-004567»",
    "Case #: «3:21-cr-00045»",
    "Docket No. «18-1234»",
    "Docket Number: «A-1234-19T2»",
    "Docket: «18-1234»",
    "Court File No.: «CV-21-00659870-0000»",
    "Court File No. «T-1234-19»",
    "Civil Action No. «1:20-cv-00001»",
    "Index No. «652345/2019»",
    "Cause No. «2019-CI-04567»",
    "Appeal No. «20-1234»",
    'filed in Case No. «19-cv-2345» (the "Action")',
    "SUPERIOR COURT OF JUSTICE   Court File No. «CV-20-00641372»",
    "Case No. «C68910»",
    "case no. «2021 CV 000123»",
]

CASES["not"] = [
    "use case no. 3", "test case number 1024", "In case 12345 fails, retry.",
    "case study 2019-2020", "Case closed on 2021-03-04", "Case No. of the year 2019",
    "Index 2019 = 100", "price index number 104.2", "See page 12 of the docket.",
    "the cause of 2019's losses", "Civil Action Group 2020", "Appeal number one",
    "Claim No: 20-88412", "File No. 12345", "Application No. 2021-0456", "Reference No: 88213",
    "Invoice No. 20231107", "«Smith» v. «Jones», No. 19-1392 (2d Cir. 2020)",
    "docket sheet 18 pages", "lower case number 5",
]

# Behind "case" and "index", digits alone are no case number: support desks, offices,
# statistics and catalogues number theirs so.
CASES["digits_alone"] = [
    "case no. 3866983924", "Case No. 123456", "Case Number: 00123456",
    "Your support case number is 00123456.", "Case #: 88213", "CaseID: 884213", "case no 12345.",
    "Case No. 123456, then", "Index No. 652345", "price index number 10425",
    "index no. 20231107",
    # Behind the other six labels, five digits or more are one.
    "Docket No. «123456»", "Docket: «38663»", "DOCKET: «39133»", "Court File No. «12345»",
    "Cause No. «201912345»", "Civil Action No. «1234567»", "Appeal No. «201234»",
    "Criminal Action No. «884213»", "Docket No. 1234", "Docket: 2019", "Court File No. 123",
    # Anything else in the value makes it one behind "case" and "index" too.
    "Case No. «C68910»", "Case No.: «19-1392»", "Bankruptcy Case No. «18-10248-KJC»",
    "Case No. «123456A»", "Case No. «123 456 CV»", "Case No. «1:23456»", "Case No. «1234.567»",
    "Index No. «123456A»", "Index No. «652345/2019»",
]

# "use case" and "test case" are no labels.
CASES["software"] = [
    "Test Case ID: TC-0042", "Use Case ID: UC001", "test_case_id=88213",
    "TEST CASE NUMBER: 21-CV-004567", "Use-Case No. 12-4456", "Test case #: UC-IT-001",
    "tesT CasE no. 19-1392",
    "Contest Case No. «19-1392»", "End of test. Case No. «19-1392»", "Case No. «19-1392»",
    "Reuse case no. «19-1392»", "test  case no. «19-1392»", "test: case no. «19-1392»",
    # Glued, "Case" has a letter in front and is no label, as any label.
    "useCaseNo 19-1392",
]

# The other labels and endings, and the edges of the value's shape.
CASES["more"] = [
    "Criminal Action No. «21-cr-00012»", "criminal action number «21-012»",
    "caseNo «19-1392»", "case_id=«2021-CV-7»", "CaseID: «8842-13»", "Docket # «18-1234»",
    "Docket #«18-1234»", "DOCKET NUMBER «18-1234»", "court-file no «1234-5»",
    "civilaction no. «20-00001»", "Case nbr «45-12»", "Case num. «45-12»",
    "Case No. «12:2019-cv-1»", "Case No. «2019-03»", "Case No. «19-1»", "Case No. «10.234»",
    "Case No. «2021 CV 000123», Division 4", "Case No. «19-1392»; «Jones»",
    "Case No. «19-1392».", "Case No. «19-1392» and more", "Case No. CV ABC", "Case No. 19.",
    "Case No. 2019.", "Case No. 04/03/2021", "Case No. 4-3-2021", "Case No. 2021/3/4",
    "Case No. March 4, 2021", "Case No. 104.25", "Case No. 1:2", "Case No. A-1-B-2",
    "Case No. «1024-5»", "Case No. «2021-03-045»",
    # A case label inside a value is part of it.
    "Case No. «89-courtFileID 0839»", "Docket No. «89.3-caseID 0839/20.5» and",
    "caseNumber::«5309.89.3-courtFileID 0839/20.5»",
    # Earlier kinds keep what they took.
    "Case No. «12345-6789»", "Policy No: «HX-204418»", "Account No: «0048812»",
    "Case No. «416-555-0199»",
]


def _of(r, alphabet, n):
    return "".join(r.choice(alphabet) for _ in range(n))


def _d(r, low, high):
    return _of(r, string.digits, r.randint(low, high))


def _near(r, text):
    """One time in three, a little damaged."""
    if r.random() < 0.33 and text:
        at = r.randrange(len(text))
        new = r.choice("0123456789ACVRSTacv -./_:#(,;'")
        text = r.choice([text[:at] + new + text[at + 1:], text[:at] + new + text[at:],
                         text[:at] + text[at + 1:]])
    return text


def _digits(r):
    """Digits alone, or nearly: what tells "case" and "index" from the other labels."""
    return (r.choice(["", "", "", _d(r, 1, 2) + ":"]) + _d(r, 1, 9)
            + r.choice(["", "", "", ".", "." + _d(r, 1, 3), "-" + _d(r, 1, 3), "A", " CV", " 12"]))


def _value(r):
    def group():
        return r.choice([_d(r, 1, 6), _d(r, 2, 2), _of(r, string.ascii_uppercase, r.randint(1, 3)),
                         _of(r, "cvr", 2), _d(r, 4, 4), _of(r, string.ascii_uppercase, 1) + _d(r, 1, 5),
                         r.choice(["year", "Jan", "of", "2d", "19T2", "March"])])

    out = r.choice(["", "", "", _d(r, 1, 3) + ":"]) + group()
    for _ in range(r.choice([0, 0, 1, 1, 2, 3, 4])):
        out += r.choice(["-", "-", "-", " ", " ", "/", ".", ":", "  ", ", "]) + group()
    if r.random() < 0.15:  # dates and decimals
        sep = [r.choice("-/.") for _ in range(2)]
        out = r.choice([_d(r, 4, 4) + sep[0] + _d(r, 1, 2) + sep[1] + _d(r, 1, 2),
                        _d(r, 1, 2) + sep[0] + _d(r, 1, 2) + sep[1] + _d(r, 4, 4),
                        _d(r, 1, 5) + "." + _d(r, 1, 3)])
    return out


_STEMS = ["case", "Case", "CASE", "docket", "Docket", "court file", "Court File", "courtFile",
          "civil action", "Civil Action", "criminal action", "cause", "Cause", "index", "Index",
          "appeal", "Appeal", "use case", "test case", "Use-Case", "test_case", "contest case",
          "tesT CasE", "retest. case", "claim", "file", "matter", "suitcase", "Member", "policy"]
_END = ["No.", "No", "no.", "number", "Number:", "#", "#:", "ID", " No.:", "num", "nbr", "NO.", ""]
_GAP = [" ", " ", " ", ": ", ":", "  ", " = ", " is ", " of the ", ' "', " (", ""]
_FRONT = ["", "", "", "in ", "(", "x", "7 ", "a@b.com ", "account ", "password ", "Dear John Smith, ",
          "416-555-0199 ", "PIN "]
_BEHIND = ["", "", "", ".", ",", ";", " (the", " and", " 5", " 2d Cir.", " AB 12", " CV 7", "x",
           " 416-555-0199", ")", " 2021", " case no. 19-7"]


def _case(r):
    label = r.choice(_STEMS) + r.choice(["", " ", " ", "_", "-"]) + r.choice(_END)
    return r.choice(_FRONT) + label + r.choice(_GAP) + _near(r, _digits(r) if r.random() < 0.25 else _value(r)) + r.choice(_BEHIND)


MAKERS["case"] = _case


# -- the tests -----------------------------------------------------------------------------------

def _marked(text):
    """The line without « », and the mask it asks for."""
    line, want, inside = "", "", False
    for c in text:
        if c in "«»":
            inside = c == "«"
            continue
        line += c
        want += "X" if inside else "."
    return line, want


class ReferenceTest(unittest.TestCase):
    def test_cases(self):
        for item, cases in CASES.items():
            for case in cases:
                line, want = _marked(case)
                with self.subTest(item=item, line=line):
                    self.assertEqual(expected_mask(line, _MODEL), want)

    def test_kind(self):
        for case in CASES["marked"]:
            line, want = _marked(case)
            with self.subTest(line=line):
                found = [(a, b) for a, b, kind in oracle.find_spans(line) if kind == "case"]
                self.assertEqual(found, [(want.index("X"), want.rindex("X") + 1)])

    def test_earlier_kinds_stay(self):
        for line, kind in (("Case No. 12345-6789", "zip"), ("Case No. 416-555-0199", "phone"),
                           ("Policy No: HX-204418", "health"), ("Account No: 0048812", "account")):
            with self.subTest(line=line):
                self.assertEqual([k for _, _, k in oracle.find_spans(line)], [kind])


class FontTest(unittest.TestCase):
    def check(self, lines, label):
        wanted = [expected_mask(line, _MODEL) for line in lines]
        for shaper in ("ot", "coretext") if HAS_CORETEXT else ("ot",):
            got = font_mask(lines, PATHS["ttf"], shaper)
            bad = [(line, g, w) for line, g, w in zip(lines, got, wanted) if g != w]
            with self.subTest(label=label, shaper=shaper):
                self.assertEqual(sorted(bad, key=lambda b: len(b[0]))[:5], [],
                                 f"{len(bad)} mismatches")

    def test_cases(self):
        for item, cases in CASES.items():
            self.check([_marked(c)[0] for c in cases], item)

    def test_made_lines(self):
        for item, make in MAKERS.items():
            r = random.Random(item)
            lines = [make(r) for _ in range(4000)]
            lines += [make(r) + r.choice([" ", ", ", "-", "; "]) + make(r) for _ in range(1000)]
            self.check(lines, item)


if __name__ == "__main__":
    unittest.main()
