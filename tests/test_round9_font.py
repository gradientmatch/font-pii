"""Round 9 (docs/DETAILS.md), town, state, code and country behind an address: the reference on
hand-written cases, and the built font against the reference on those cases and on made lines.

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

# The six forms of a tail, with and without a code.
CASES["forms"] = [
    "«12 Oak Street, Dunmere, IL 62704»", "«12 Oak Street, Dunmere IL»",
    "«12 Oak Street, Dunmere, IL»", "«12 Oak Street, Dunmere IL 62704»",
    "«12 Oak Street Dunmere, IL 62704»", "«12 Oak Street Dunmere, IL»",
    "«12 Oak Street, IL 62704»", "«12 Oak Street IL 62704»",
    "«12 Oak Street Suite 230 Dunmere IL 62704»",
    "«12 Oak Street, Dunmere, New Jersey 07047»", "«12 Oak Street, Dunmere, Illinois 62704»",
    "«12 Oak Street Dunmere, Illinois 62704»",
    "«12 Oak Street, New Dunmere, IL 62704»", "«12 Oak Street, Salt Lake City, UT 84101»",
    "«12 Oak Street, St. Louis, MO 63101»", "«12 Oak Street, St Louis, MO»",
    "«12 Oak Street, New St. Dunmere, IL»", "«12 OAK STREET, SALT LAKE CITY, UT 84101»",
    "«12 Oak Street, McAdam, NB»", "«12 Oak Street, O'Brien, IL»",
    "«12 Oak Street, IL Dunmere, IL 62704»", "«12 Oak Street, St., NE»",
    # A word joined to another by a hyphen is one word, and no code.
    "«12 Oak St», STATES, IL-CT", "«12 Oak Street», Dunmere, X-IL",
    "«12 Oak Street, Dunmere, IL», X-Canada",
    # The code: an optional mark, one to three spaces, five digits or a ZIP+4.
    "«12 Oak Street, IL, 62704»", "«12 Oak Street, IL. 62704»", "«12 Oak Street, IL   62704»",
    "«12 Oak Street, Dunmere, IL 62704-1234»", "«12 Oak Street, IL 62704-1234»",
    "«12 Oak Street, Dunmere, Illinois, 62704-1234»", "«12 Oak Street, Dunmere, DE 85364».",
    "«12 Oak Street, IL 62704», next", "«12 Oak Street, Dunmere, IL 62704».",
    # Country.
    "«12 Oak Street, Dunmere, IL 62704, USA»", "«12 Oak Street, Dunmere, IL, USA»",
    "«12 Oak Street, Dunmere, IL 62704-1234, USA»", "«12 Oak Street, IL 62704 U.S.A.»",
    "«12 Oak Street, Dunmere, IL 62704,  United States»",
    "«12 Oak Street, Dunmere, IL 62704, United States of America»",
    "«12 OAK STREET, DUNMERE, IL 62704, UNITED STATES OF AMERICA»",
    "«12 OAK STREET, DUNMERE, IL, UNITED STATES»", "«12 Oak Street, Dunmere, ON, Canada»",
    "«12 Oak Street, Dunmere, ON, CANADA»", "«12 Oak Street, Dunmere, IL», Canada's",
    "«12 Oak Street, Dunmere, IL», Canada-based", "«12 Oak Street, Dunmere, IL, USA»",
    # Both ends of a line.
    "Office: «12 Oak Street, Dunmere, IL»", "«12 Oak Street, Dunmere, IL» office",
    "at «12 Oak Street, Dunmere, IL» office",
]

CASES["address"] = [
    "«12 Main Street North, Dunmere, ON»", "«12 Main St. NW, Dunmere, AB»",
    "«12 Oak St., Dunmere, IL 62704»", "«12 Oak St. Dunmere, IL»", "«12 Oak Dr Dunmere IL 62704»",
    "«12 Oak Street, Apt 4, Dunmere, IL 62704»", "«12 Oak Street Unit 12B Dunmere, IL»",
    "«12 Oak Street #4, Dunmere, IL»", "«1050 Ostrel Apt 4, Dunmere, IL 62704»",
    "«PO Box 5056, Dunmere, CT 06102-5056»", "«P.O. Box 77, Dunmere, IL»",
    "«8327 rue Corwyth, Dunmere, QC»", "«12 montée de l'Église, Dunmere, QC»",
    "«9 County Road 12, Dunmere, TX 76102»", "«1 Highway 7 West, Dunmere, ON»",
    "«106 W 540 S, Dunmere, UT 84101»", "«10230 104 Street, Dunmere, AB»",
    "«4411 104 Line, Dunmere, ON»",
    "«12 Oak Street, Dunmere, IL» and «9 Cedar Road, Corwyth, NY 10001»",
    "«12 Oak Street, IL 62704» «9 Cedar Road, IL 62704»",
    "«12 Oak Street, Dunmere, IL 62704 Maple Road»",
    "«12 Oak Street», Dunmere and Corwyth",
]

CASES["floor"] = [
    "«575 Maple Avenue, 8th Floor»", "«2151 Maple Drive 2nd Floor»", "«12 Oak Street, Floor 3»",
    "«12 Oak Street, 1st floor»", "«12 Oak Street, 23RD FLOOR»", "«12 Oak Street, FLOOR 12»",
    "«12 Oak St., 3rd Floor, Dunmere, IL 62704»", "«12 Oak Street Floor 3 Dunmere IL 62704»",
    "«1420 Maple Street, 8th Floor, New Dunmere, New Jersey 07047»",
    "«12 Oak Street», 123rd Floor", "«12 Oak Street», Floor 123", "«12 Oak Street», Floor 3B",
    "«12 Oak Street», floor 3", "«12 Oak Street», 8Th Floor", "«12 Oak Street», 8 Floor",
    # A unit or a floor, not both.
    "«12 Oak Street, Apt 4», 8th Floor", "«12 Oak Street, 8th Floor», Suite 4",
    "the 8th Floor and Floor 3",
]

CASES["alone"] = [
    "Halden Group   «Dunmere, OR 97201»   Attn: Legal", "«Portland, OR 97201-0042, USA»",
    "«Dunmere, IL 62704»", "«New Dunmere, IL 62704» office", "«Salt Lake City, UT 84101»",
    "«St. Louis, MO 63101, United States»", "«DUNMERE, ON 12345, CANADA»",
    "Halden Group «Fort Dunmere Park, TX 76102»", "in Halden Group Fort «Dunmere Park City, TX 76102»",
    "Dunmere, IL", "Dunmere IL «62704»", "dunmere, IL «62704»", "Dunmere, XX 62704",
    "Dunmere, IL 6270", "Dunmere, IL 627045", "Dunmere, IL «62704»-",
    "'Dunmere, IL «62704»'", "4Dunmere, IL «62704»", "a.Dunmere, IL «62704»",
    "Customer ID «48213»", "«Customer, ID 48213» and Order ID 12345", "Dunmere, Il 62704",
]

CASES["postal"] = [
    "«12 Oak Street, Dunmere, ON» «K1A 0B1, Canada»", "«K1A 0B1, Canada»", "«K1A0B1 CANADA».",
    "«K1A 0B1»,   Canada", "«K1A 0B1», Canadas", "«K1A 0B1»; Canada", "«K1A 0B1», canada",
    "xK1A 0B1, Canada",
]

# Must stay as they are.
CASES["stay"] = [
    "We met at «12 Oak Street», Dunmere, In 2019 he left.", "«12 Oak Street», USA",
    "«12 Oak Street», Canada", "born «5 March 1980», Dunmere, IL",
    "host «10.1.2.3», Dunmere, IL", "Maple Street, Dunmere, IL", "«12 Oak Street», Dunmere",
    "«12 Oak Street», dunmere, IL", "«12 Oak Street», Dunmere, Il", "«12 Oak Street», Dunmere, XX",
    "«12 Oak Street», Dunmere, ILL", "«12 Oak Street», Dunmere, IL6",
    "«12 Oak Street», Dunmere, IL's", "«12 Oak Street», Dunmere, IL-x",
    "«12 Oak Street», Dunmere,  IL", "«12 Oak Street», Dunmere , IL",
    "«12 Oak Street», Fort New Dunmere Park, IL", "«12 Oak Street»,Dunmere, IL",
    "«12 Oak Street», Dunmere, Illinois", "«12 Oak Street», Dunmere, Illinois 6270",
    "«12 Oak Street», Dunmere, Illinois 627045", "«12 Oak Street», IL 627045",
    "«12 Oak Street», IL    62704", "«12 Oak Street Dunmere CT» 06102", "«12 Oak Street, Dunmere, IL», Canadas",
    # A broken code behind the state: no tail, and the ZIP rule still reads the state.
    "«12 Oak Street», Dunmere, IL «62704»-12", "«12 Oak Street», Dunmere IL «62704»-",
    "«12 Oak Street» Dunmere, IL, «62704»-12345", "«12 Oak Street», Dunmere, IL «62704»é",
    "«12 Oak Street», Dunmere, IL 123é", "«12 Oak Street», Dunmere, IL «62704-1234»-5",
    "«12 Oak Street, Dunmere, IL» 627045", "«12 Oak Street, Dunmere, IL» 62704x",
    # A code behind a country: it is no country there, as it may be the word in front of a code.
    "«12 Oak Street, Dunmere, IL 62704», USA 10230",
    "«12 Oak Street, Dunmere, IL», United States 10230 units",
    "«12 Oak Street, Dunmere, IL 62704, United States» of America 10230",
    "«12 Oak Street, Dunmere, IL 62704», U.S.A. 10230",
    "«12 Oak Street, Dunmere, IL 62704, U.S.A.», 10230",
    "«12 Oak Street, Dunmere, IL 62704», Canada, «10230-1234»",
    "«12 Oak Street, Dunmere, IL 62704, USA» 1023",
    "«12 Oak Street, Dunmere, IL 62704, USA» 10230-12",
    "«Dunmere, IL 62704», USA 10230", "«12 Oak Street, Dunmere, Canada 10230»",
]

_STREETS = [
    "12 Oak Street", "9 Cedar Rd", "12 Oak St.", "4 Main Street North", "7 Lakeview Dr NW",
    "1420 Maple Ave", "PO Box 5056", "P.O. Box 7", "8327 rue Corwyth", "12 montée de l'Église",
    "9 County Road 12", "1 Highway 7", "106 W 540 S", "10230 104 Street", "1050 Ostrel Apt 4",
    "12 OAK STREET", "12 Oak", "Maple Street",
]
_UNITS = ["", "", "", ", Apt 4", " Unit 12B", ", Suite 400", " #4", ", 8th Floor", " 2nd floor",
          ", Floor 3", " FLOOR 12", ", 3RD FLOOR", ", 8Th Floor", ", floor 3", " Floor 123",
          ", 101st Floor"]
_TOWNS = ["Dunmere", "Dunmere", "New Dunmere", "St. Louis", "St Corwyth", "Salt Lake City",
          "DUNMERE", "SALT LAKE CITY", "McAdam", "O'Brien", "Fort Dunmere Park Town", "Quellmar",
          "dunmere", "The Ostrel", "Ostrel-Pavrik", "IL", "Canada", "United States",
          "Brevik's"]
_CODES = ["IL", "NY", "NE", "DE", "LA", "ND", "CT", "ID", "IN", "OR", "ON", "QC", "BC", "YT",
          "IL", "IL", "XX", "Il", "il", "ILL", "IL6", "IL's", "Illinois", "New Jersey", "ILLINOIS",
          "new York", "Dunmere"]
_SEPS_TOWN = [", ", ", ", " ", ",", "  ", " , "]
_MARKS = ["", "", "", "", ",", ".", ";"]
_COUNTRIES = ["USA", "U.S.A.", "United States", "United States of America", "Canada", "CANADA",
              "UNITED STATES", "UNITED STATES OF AMERICA", "UNITED States", "usa", "Canadas",
              "U.S.A", "US", "United Kingdom", "Canada's"]


def _d(r, n):
    return "".join(r.choice("0123456789") for _ in range(n))


def _zip(r):
    """A code or a near miss."""
    kind = r.randrange(10)
    if kind < 6:
        return _d(r, 5)
    if kind < 8:
        return _d(r, 5) + "-" + _d(r, 4)
    return r.choice([_d(r, 4), _d(r, 6), _d(r, 5) + "x", "K1A 0B1", "K1A0B1",
                     # broken codes: no tail ends at the state in front of them
                     _d(r, 5) + "-", _d(r, 5) + "-" + _d(r, 2), _d(r, 5) + "-" + _d(r, 5),
                     _d(r, 5) + "-" + _d(r, 4) + "-", _d(r, 5) + "-" + _d(r, 4) + "x",
                     _d(r, 5) + "é", _d(r, 3) + "É", _d(r, 5) + "-" + _d(r, 4) + "é"])


def _country(r):
    return r.choice(["", ",", ",", " "]) + r.choice([" ", " ", " ", "  ", ""]) + r.choice(_COUNTRIES)


def _tail(r):
    out = r.choice(_SEPS_TOWN)
    if r.random() < 0.85:
        out += r.choice(_TOWNS) + r.choice(_SEPS_TOWN)
    out += r.choice(_CODES)
    if r.random() < 0.65:
        out += r.choice(_MARKS) + r.choice([" ", " ", " ", "  ", "   ", "    ", ""]) + _zip(r)
    if r.random() < 0.35:
        out += _country(r)
    return out


_END = ["", "", "", ".", ",", " office", " x", ")", " 10230", ", 10230 units", " 10230-1234",
        " 10230 Cedar Road", " 9 Cedar Road", ". 10230-12"]


def _address(r):
    front = r.choice(["", "", "", "at ", "Office: ", "born 5 March 1980, ", "host 10.1.2.3, ",
                      "Halden Group ", "x"])
    street, unit = r.choice(_STREETS), r.choice(_UNITS)
    if ("rue " in street or "montée " in street) and unit == " Unit 12B":
        unit = ""  # docs/DETAILS.md, known differences: older than this round
    return front + street + unit + _tail(r) + r.choice(_END)


def _alone(r):
    front = r.choice(["", "", "Halden Group   ", "Attn ", "4", "a.", "'", "x-", "(",
                      "born 5 March 1980, ", "host 10.1.2.3, ", "St.", "Customer "])
    return front + _tail(r).lstrip(" ,") + r.choice(_END)


def _postal(r):
    code = r.choice(["K1A 0B1", "K1A0B1", "k1a 0b1", "M5V 2T6", "K1A 0B", "xK1A 0B1"])
    return (r.choice(["", "", "Dunmere, ON ", "12 Oak Street, Dunmere, ON "]) + code
            + _country(r) + r.choice(_END))


MAKERS["address"] = _address
MAKERS["alone"] = _alone
MAKERS["postal"] = _postal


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

    def test_one_address_span(self):
        line = "12 Oak Street, Dunmere, IL 62704, USA"
        self.assertEqual(oracle.find_spans(line), [(0, len(line), "address")])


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
            lines = [make(r) for _ in range(5000)]
            lines += [make(r) + r.choice([" ", ", ", " - ", "; ", " and "]) + make(r)
                      for _ in range(1500)]
            self.check(lines, item)


class KnownDifferenceTest(unittest.TestCase):
    """docs/DETAILS.md, known differences."""

    def same(self, line):
        self.assertEqual(font_mask([line], PATHS["ttf"])[0], expected_mask(line, _MODEL))

    @unittest.expectedFailure
    def test_a_code_as_the_town_of_the_next(self):
        self.same("PO Box 5 ME, LA, NE, 62704")

    @unittest.expectedFailure
    def test_a_unit_in_a_french_street(self):  # older than this round
        self.same("8327 rue Corwyth Unit 12B, Dunmere, QC")


if __name__ == "__main__":
    unittest.main()
