"""Legal and business lines (docs/NAMES.md, "Legal and business text"): the reference on the
owner's check lines, and the built font against the reference on them and on made lines.

The check lines are not independent of the training templates, which hold the same kinds of line.
"""
import random
import tempfile
import unittest
from pathlib import Path

from pii_font import build, names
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


# Exactly the parts in « » are found.
MARKED = [
    "Dear Ms «Kowalczyk»,",
    "represented by Mr «Tavin Brevik», a lawyer",
    "Mr «Smith» and Mrs «Jones»",
    "the Honourable Justice «Wagner»",
    "Justice «Abella» wrote for the majority.",
    "Mr. Justice «Binnie» agreed.",
    "Sincerely, Dr. «Patel»",
    "Name: «Ansbert Gadicke» Title: Managing Director",
    "By: /s/ «John Smith»",
    "Attn: «Jane Doe», General Counsel",
    "Tenant: «Priya Raman»",
    'between Acme Corp. and «John Smith» (the "Executive")',
    "«Smith» v. «Jones»",
]
NOT_MARKED = [
    "ACME PRODUCTS CORPORATION",
    "REYNOLDS TOBACCO COMPANY",
    "The Distributor shall pay the Licensor",
    "DISTRIBUTOR:",
    "By:",
    "Title: Chief Executive Officer",
    "Attention: General Counsel",
    "IN WITNESS WHEREOF, the parties have executed this Agreement",
    "Landlord: 1234567 Ontario Inc.",
    "Mr Chairman",
    "Mr President",
]

# A check line that the model of names round 7 lost (docs/NAMES-RESULTS.md); earlier models marked
# "Abella". An expected failure, so that a later model that meets it is noticed.
NOT_YET = "Justice «Abella» wrote"

_WORDS = (
    "Mr Mr. Mrs Ms Dr Dr. Justice Honourable the Name: Title: By: /s/ Attn: Tenant: Landlord: v. "
    "Dear and between Acme Corp. Inc. COMPANY Distributor shall pay Smith Jones Patel SMITH "
    "Kowalczyk Abella Wagner John Jane Doe Chairman President General Counsel ( ) \" , . : J. Q."
).split()


def _made(r: random.Random) -> str:
    out = r.choice(_WORDS)
    for _ in range(r.randint(1, 8)):
        out += r.choice([" ", " ", " ", "", "  ", ", ", "-"]) + r.choice(_WORDS)
    return out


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
    def check(self, case):
        line, want = _marked(case)
        with self.subTest(line=line):
            self.assertEqual(expected_mask(line, _MODEL), want)

    def test_check_lines(self):
        for case in MARKED + NOT_MARKED:
            self.check(case)

    @unittest.expectedFailure
    def test_not_yet_met_justice_wrote(self):
        self.check(NOT_YET)


class FontTest(unittest.TestCase):
    def check(self, lines):
        wanted = [expected_mask(line, _MODEL) for line in lines]
        for shaper in ("ot", "coretext") if HAS_CORETEXT else ("ot",):
            got = font_mask(lines, PATHS["ttf"], shaper)
            bad = [(line, g, w) for line, g, w in zip(lines, got, wanted) if g != w]
            with self.subTest(shaper=shaper):
                self.assertEqual(sorted(bad, key=lambda b: len(b[0]))[:5], [], f"{len(bad)} mismatches")

    def test_check_lines(self):
        self.check([_marked(c)[0] for c in MARKED + NOT_MARKED + [NOT_YET]])

    def test_made_lines(self):
        r = random.Random("legal")
        self.check([_made(r) for _ in range(3000)])


if __name__ == "__main__":
    unittest.main()
