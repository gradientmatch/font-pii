"""Round 5 (docs/DETAILS.md), narrow spaces and "pam_": the reference on hand-written cases, and
the built font against the reference on those cases and on made lines.

The reference here is the structured rules and the name model, so the font is built with it.
"""
import random
import tempfile
import unittest
from pathlib import Path

from fontTools.ttLib import TTFont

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


# -- cases: exactly the parts in « » are found ---------------------------------------------------

CASES = {}
MAKERS = {}

# -- narrow spaces: U+202F, U+2009 and U+2007 are read as U+00A0 is ------------------------------

CASES["narrow"] = [
    "Call «416\u202f555\u202f0199» today", "Call «416\u2009555\u20090199» today",
    "Call «416\u2007555\u20070199» today", "«412\u202fMaple Road»", "Dear «John\u2009Smith»,",
    "Dear «John\u202fSmith»,", "«J.\u2007Smith»",
]


def _narrow(r):
    text = r.choice(["Call 416 555 0199 today", "412 Maple Road", "Dear John Smith,",
                     "SIN: 046 454 286", "born 4 May 1990", "4111 1111 1111 1111", "RR 7",
                     "user: jsmith", "* @jsmith said", "J. Q. Smith"])
    return "".join(r.choice(["\u202f", "\u2009", "\u2007", "\u00a0", " "]) if c == " " else c
                   for c in text)


MAKERS["narrow"] = _narrow

# -- "pam_": a module in a log, not a Pam --------------------------------------------------------

CASES["pam"] = [
    "pam_unix(sshd:session): session opened for user deploy by (uid=0)",
    "pam_systemd(sshd:session): Failed", "pam_env(sshd:session)", "pam_limits",
    "foo.pam_unix.bar", "x = pam_unix", "«pam»", "«Pam Smith»",
    # As before this round.
    "«mary»_«jones»", "«frank»_«lloyd»", "«anna»_«kowalczyk»", "«rob»_«peter»(x)",
    # The model of names round 7 no longer takes "pdf" for a name here; up to round 6 it did.
    "invoice_«mary»_«jones».pdf",
]


def _pam(r):
    words = ["pam", "pam", "pam", "Pam", "PAM", "spam", "unix", "smith", "Smith", "anna",
             "mary", "jones", "J", "a", "x"]
    join = ["_", "_", "_", "__", " ", "-", ".", "_ ", " _", "*_", "_1", "_.", "@", ""]
    out = r.choice(["", "", "Dear ", "x = ", "J. ", "Name: ", "(", "a@b.com_", "x-", "é", "2"])
    out += r.choice(words)
    for _ in range(r.randint(1, 4)):
        out += r.choice(join) + r.choice(words)
    return out + r.choice(["", "", "(x)", ",", "_", " J. Smith", "@example.com", ".com", "_42"])


MAKERS["pam"] = _pam


# -- the WOFF2 is compressed the smallest of a few ways, and reads back the same ----------------

class Woff2Test(unittest.TestCase):
    def test_reads_back(self):
        ttf, web = TTFont(PATHS["ttf"]), TTFont(PATHS["woff2"])
        self.assertEqual(web.flavor, "woff2")
        for tag in ("GSUB", "GDEF", "cmap", "hmtx", "COLR", "CPAL"):
            self.assertEqual(web.getTableData(tag), ttf.getTableData(tag), tag)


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
            lines = [make(r) for _ in range(2000)]
            lines += [make(r) + r.choice([" ", ", ", "-", "; "]) + make(r) for _ in range(700)]
            self.check(lines, item)


if __name__ == "__main__":
    unittest.main()
