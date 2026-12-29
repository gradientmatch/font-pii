"""Round 7 (docs/DETAILS.md), clause numbers and ZIP spacing: the reference on hand-written cases,
and the built font against the reference on those cases and on made lines.

The reference here is the structured rules and the name model, so the font is built with it.
"""
import random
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

# R1: a paragraph number at the start of a line.
CASES["paragraph"] = [
    "6.3.2.1.  $500 for Placements involving annual salaries",
    "14.2.4.1 This Agreement will, upon written notice, end.",
    "            7.4.2.1   All kinds of communication fee income",
    "«10.1.2.3»",
    "«10.1.2.3»:8080 is the proxy",
    "«10.1.2.3»/24 is the office network",
    "«10.1.2.3», «10.1.2.4» and «10.1.2.5» are allowed",
    "«10.0.0.1» is the gateway",
    "«192.168.1.10» printer",
    "Server «10.1.2.3» is the gateway",
    "(a) «6.3.2.1» applies",
    # The narrow spaces count as spaces.
    "\u00a0\u202f6.3.2.1\u2009Fees", "6.3.2.1.\u2007Fees", "  «10.1.2.3».", "«10.1.2.3».",
    " x «10.1.2.3» y", ". 6.3.2.1 y", "• «6.3.2.1» Fees", "99.99.99.99 x",
    "«100.1.1.1» x", "«1.1.1.100» x", "«1.0.1.1» x", "1.2.3.4 «5.6.7.8» x",
]

# R4: the same form inside a flattened line, behind three spaces or a period or semicolon.
CASES["gap"] = [
    "shall be as follows:     8.1.2.1 The first day of each September",
    "Submission to BKC                            15.5.2.3    Registration Rights",
    "required in Section 15 below. 6.3.4.4 We have the right",
    "or other legal name; 9.2.7.2 as part of your identification",
    "paid for purchase orders;  10.5.1.2. promptly return",
    "apply.   6.3.2.1 through 6.3.2.4 survive",
    "x   6.3.2.1 y", "x\u00a0\u202f\u2009\u20076.3.2.1.\u00a0y", "x.\u202f6.3.2.1 y",
    "7)   6.3.2.1 y", "]; 6.3.2.1. y",
    "Host:  «10.4.5.6» is up",
    "IP Address: «24.48.12.7» (office)",
    "the following: «3.4.2.1» DISTRIBUTOR will",
    "and/or «9.2.7.3» in connection",
    "blocked. «10.0.0.1» was", "blocked. «192.168.1.10» was",
    "blocked. «10.1.2.3»", "blocked. «10.1.2.3».", "blocked. «10.1.2.3»:8080 x",
    "blocked. «10.1.2.3», then",
    "A.«5.3.1.1» Single Tones",
    "   «10.1.2.3»",
    "x,   6.3.2.1 y", "x, «10.1.2.3» y", "x!  «10.1.2.3» y", "x . «10.1.2.3»",
]

# R2: behind a section word.
CASES["section"] = [
    "pursuant to this Section 14.2.4.1.",
    "as set out in clause 13.1.2.1 of the Agreement",
    "under Sections 5.4.4.1",
    "SECTION 7.7.7.1",
    "The intersection «10.1.2.3» responded",
    "Subsection 1.1.1.1", "subsections 1.1.1.1", "Clauses 1.1.1.1", "paragraph 1.1.1.1",
    "Paragraphs 1.1.1.1", "Article 1.1.1.1", "ARTICLES 1.1.1.1", "Section (10.0.0.1)",
    "Section as amended 192.168.1.1", "Section one two three «10.1.2.3»", "Section 9 «10.1.2.3»",
    "Section10.1.2.3", "see §  5.4.4.1", "under §§ 5.4.4.1", "§5.4.4.1 applies",
    "§§5.4.4.1", "§ of 5.4.4.1", "Ésection «10.1.2.3»",
    "Version 1.2.3.4",
]

# R3: a run of clause numbers.
CASES["run"] = [
    "each of the foregoing Sections 5.4.4.1 through 5.4.4.5, the Party",
    "permitted under subsections 7.7.7.1 and 7.7.7.3 of the definition",
    "Sections 7.7.7.1, 7.7.7.2 and 7.7.7.11 (excluding Liens)",
    "Clauses 3.1.1.1-3.1.1.4 survive",
    "Section 2.1 applies to host «10.1.2.3»",
    "Section 1.1.1.1 to 1.1.1.2", "Section 1.1.1.1 or 1.1.1.2", "SECTIONS 1.1.1.1 AND 1.1.1.2",
    "Section 1.1.1.1 - 1.1.1.2", "Section 1.1.1.1 -1.1.1.2", "Section 1.1.1.1- 1.1.1.2",
    "Section 1.1.1.1–1.1.1.2", "Section 1.1.1.1 – 1.1.1.2", "Section 1.1.1.1\u20111.1.1.2",
    "6.3.2.1 through 6.3.2.4 apply", "Section 1.1.1.1 and 192.168.1.1",
    "Section 1.1.1.1, 1.1.1.2, 1.1.1.3, 1.1.1.4, 1.1.1.5",
    # Only one of the listed things stands between two of a run.
    "Section 1.1.1.1, and «1.1.1.2»", "Section 1.1.1.1  and «1.1.1.2»",
    "Section 1.1.1.1; «1.1.1.2»", "Section 1.1.1.1 . «1.1.1.2»", "Section 1.1.1.1,«1.1.1.2»",
    "Section 1.1.1.1 & «1.1.1.2»", "Section 1.1.1.1 andx «1.1.1.2»",
    # A version number starts no run.
    "Version 1.2.3.4 and «1.2.3.5»",
]

CASES["zip"] = [
    "«Irvine, CA  92614»",
    "Mountain View, California  «94043»",
    "«Louisville, KY   40202»",
    "«Mount Laurel, NJ. 08054»",
    "«Fort Lauderdale, FL.  33324»",
    "«Santa Barbara, CA, 93101, USA»",
    "«Boston, MA,  02210»",
    "CA «92614»", "CA,   «92614-1234»", "CA.   «92614»", "NEW YORK   «10001»",
    "West  Virginia 25301", "West Virginia,   «25301-1234»",
    "CA    92614", "CA,    92614", "CA.    92614", "CA.92614", "California. 94043",
    "NEW YORK. 10001", "CA., 92614", "CA,. 92614", "CA .92614", "CA , 92614", "CA.. 92614",
    "NJ. 90210", "NJ  90210", "XCA. 92614", "1CA. 92614", "CA  926145", "CA  9261",
    "IN  «46204» units",
]

CASES["narrow_zip"] = [
    "CA\u00a0\u00a0«92614»", "CA.\u202f«92614»", "CA,\u2009\u2007 «92614»",
]

# A tab is no space. CoreText draws it with the space and reads it as one, as it did before this
# round ("Known differences"), so these are for the reference and HarfBuzz.
TABS = ["CA\t92614", "«10.1.2.3»\tx", "\t«6.3.2.1» Fees"]


_DOTTED = ["6.3.2.1", "14.2.4.1", "7.7.7.11", "10.1.2.3", "10.0.0.1", "192.168.1.10",
           "99.99.99.99", "100.1.1.1", "1.2.3.400", "01.2.3.4", "1.2.3", "1.2.3.4.5", "5.4.4.1a",
           "13.31.32.99"]
_WORDS = ["Section", "sections", "SUBSECTION", "subsections", "Clause", "clauses", "paragraph",
          "Paragraphs", "Article", "articles", "§", "§§", "intersection", "version", "Ver",
          "see", "of", "the", "and", "to", "or", "through", "host", "a", "Smith", "born", "Apt",
          "PO", "Box", "Main", "Street", "SIN", "account", "x"]
_BETWEEN = [" through ", " to ", " and ", " or ", ", ", "-", " - ", "- ", " -", "–", " – ",
            " THROUGH ", " And ", "  and ", ", and ", ",", "; ", " & ", " ", "/", ". ", " to the ",
            "\u2011", "\u00a0to\u202f"]
_AHEAD = ["", "", "", " ", "  ", "            ", "\u00a0", "\u202f\u2009", "(", "• ", ". ",
          "x ", "7 ", "a@b.com ", "416-555-0199 ", "::1 "]
_BEHIND = ["", "", " ", ".", ". ", ".  ", ", ", ":8080", "/24", " Fees", ".x", " apply", "x",
           "  $500", ") ", " 416-555-0199", " Oak Street"]


def _dotted(r):
    if r.random() < 0.3:
        return ".".join(str(r.choice([0, 1, 2, 7, 10, 13, 32, 99, 100, 255, 256]))
                        for _ in range(r.choice([4, 4, 4, 3, 5])))
    return r.choice(_DOTTED)


def _clause(r):
    out = r.choice(_AHEAD)
    for _ in range(r.choice([0, 0, 1, 1, 1, 2, 3])):
        out += r.choice(_WORDS) + r.choice([" ", " ", " ", "  ", "", ": ", " (", ". ", "-", " #",
                                            "='", ".\u00a0", " 2 "])
    out += _dotted(r)
    for _ in range(r.choice([0, 0, 0, 1, 1, 2, 3])):
        out += r.choice(_BETWEEN) + _dotted(r)
    return out + r.choice(_BEHIND)


MAKERS["clause"] = _clause


def _gap(r):
    front = r.choice(["x", "see", "Host", "IP Address", "name", "orders", "7", "15", "(a)", "b]",
                      "BKC", "and/or", "Smith", "10.1.2.3", "416-555-0199", "a@b.com", "::1", ""])
    sign = r.choice(["", "", ".", ".", ";", ";", ":", ",", "..", " .", "!", ")"])
    space = "".join(r.choice([" ", " ", " ", " ", "\u00a0", "\u202f", "\u2009"])
                    for _ in range(r.choice([0, 1, 1, 2, 2, 3, 3, 4, 7])))
    out = r.choice(_AHEAD) + front + sign + space + _dotted(r)
    for _ in range(r.choice([0, 0, 0, 1, 2])):
        out += r.choice(_BETWEEN) + _dotted(r)
    return out + r.choice(_BEHIND + [" was", ", then", ". We", ".", " "])


MAKERS["gap"] = _gap


def _zip(r):
    code = r.choice(["CA", "NY", "NJ", "FL", "IN", "MA", "KY", "DC", "WV", "VA", "OR", "XX",
                     "California", "New York", "NEW YORK", "West Virginia", "new jersey",
                     "New Jersey", "Rhode Island", "Washington", "Indiana"])
    state = oracle.STATES.get(code)
    if state is None:
        state = next((s for s in oracle.STATES.values() if s[0].lower() == code.lower()),
                     ("", "90-96"))
    prefix = r.choice(oracle.zip_prefixes(state[1]))
    zip_ = prefix + "".join(r.choice("0123456789") for _ in range(r.choice([3, 3, 3, 3, 2, 4])))
    zip_ = r.choice([zip_, zip_, zip_, "90210", zip_ + "-1234", zip_ + "-12"])
    space = r.choice([" ", " ", " ", "  ", "  ", "   ", "    ", "", "\u00a0 ", "\u202f"])
    sign = r.choice(["", "", "", ",", ",", ".", ".", ".,", ",.", " ,", ";", ":", ".."])
    front = r.choice(["", "", "Irvine, ", "Irvine ", "x", "7", "(", "in ", "PIN ", "zip ",
                      "Dear John Smith, ", "412 Maple Road, ", "account ", "a@b.com "])
    behind = r.choice(["", "", "", ", USA", ".", " units", "x", " CA  92614", "-", " 5"])
    return front + code + sign + space + zip_ + behind


MAKERS["zip"] = _zip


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

    def test_tabs(self):
        for case in TABS:
            line, want = _marked(case)
            with self.subTest(line=line):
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

    def test_tabs(self):
        lines = [_marked(c)[0] for c in TABS]
        self.assertEqual(font_mask(lines, PATHS["ttf"]),
                         [expected_mask(line, _MODEL) for line in lines])

    def test_cases(self):
        for item, cases in CASES.items():
            self.check([_marked(c)[0] for c in cases], item)

    def test_made_lines(self):
        for item, make in MAKERS.items():
            r = random.Random(item)
            lines = [make(r) for _ in range(5000)]
            lines += [make(r) + r.choice([" ", ", ", "-", "; ", " and "]) + make(r)
                      for _ in range(1500)]
            self.check(lines, item)


if __name__ == "__main__":
    unittest.main()
