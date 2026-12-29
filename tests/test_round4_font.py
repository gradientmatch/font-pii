"""Round 4 (docs/DETAILS.md): the reference on hand-written cases, and the built font against the
reference on those cases and on made lines.

The font here is built without the name model, so that only these rules are compared.
"""
import random
import string
import tempfile
import unittest
from pathlib import Path

from pii_font import build, oracle
from pii_font.shape import font_mask
from test_font import HAS_CORETEXT

_tmp = None
PATHS = {}


def setUpModule():
    global _tmp
    _tmp = tempfile.TemporaryDirectory()
    PATHS.update(build.build(Path(_tmp.name) / "a", model_path=None))


def tearDownModule():
    _tmp.cleanup()


# -- cases: MATCHES[item] holds lines in which exactly the parts in « » are found ---------------

MATCHES = {}
NOT = {}
MAKERS = {}

_DIGITS = string.digits
_UPPER = string.ascii_uppercase


def _of(r, alphabet, n):
    return "".join(r.choice(alphabet) for _ in range(n))


def _d(r, n):
    return _of(r, _DIGITS, n)


def _near(r, text):
    """One time in three, a little damaged."""
    if r.random() < 0.33 and text:
        at = r.randrange(len(text))
        new = r.choice("0123456789ABRSTZabx -./_:#@'")
        text = r.choice([text[:at] + new + text[at + 1:], text[:at] + new + text[at:],
                         text[:at] + text[at + 1:]])
    return text


_FRONT = ["", "", "", "", "HCN: ", "card ", "x", "7 ", "7-", "12 ", "(", ", ", "é", "A ", "AB",
          "416-555-0199 ", "046 454 286 ", "a@b.com ", "1HGCM82633A004352 ", "123456782RT0001 "]
_BEHIND = ["", "", "", ".", ",", " and", "x", " 5", "-5", " AB", "-AB", " 416-555-0199",
           " 1HGCM82633A004352", ")", " 5 Elm Street", " ok"]


def _around(r, text):
    return r.choice(_FRONT) + _near(r, text) + r.choice(_BEHIND)


# -- 1: SIN and SSN behind their label ----------------------------------------------------------

MATCHES["sin"] = [
    "SIN                  «046454286»", '"sin": "«046454286»"', "Correct SIN is «046454286»",
    "sin # «046454286»", "SOCIAL SECURITY NO.     «536904399»",
    "Social Security Number: «536904399»", "Applicant SS#: «536904399»", '"ssn": "«536904399»"',
    "my social is «536904399»", "Social insurance no. «046454287»", "SIN:«046454287»",
    "SSN«123456789»", "ss number «536904399»", "social #«536904399»", "Social: «536904399»",
]
NOT["sin"] = ["social security code 746657605","SocialInsurance# 41735",
    "sin 2024", "Social Security office 536904399", "SIN CITY 123456789", "ss 536904399",
    "social 536904399", "social media 536904399", "BASIN 046454286", "SIN 0464542861",
    "class# 536904399", "sins 046454286",
]


def _sin(r):
    label = r.choice(["SIN", "sin", "Sin", "SSN", "ssn", "social security", "Social Insurance",
                      "SOCIAL SECURITY", "ss", "SS", "social", "Social", "BASIN", "sinn"])
    gap = r.choice([" ", "  ", "", ": ", " #", "#", " is ", " number ", " no. ", "# is ", '": "',
                    " ID ", " Number: ", " office ", " = ", " city "])
    value = _d(r, r.choice([9] * 8 + [8, 10]))
    return r.choice(["", "my ", "x", "Applicant ", '"']) + _near(r, label + gap) + value + r.choice(
        ["", "", ".", " ok", "x", "-5"])


MAKERS["sin"] = _sin

# -- 2: MAC address in dotted groups -------------------------------------------------------------

MATCHES["mac"] = ["«0a1b.2c3d.4e5f»", "MAC «0A1B.2C3D.4E5F».", "(«aaaa.bbbb.ccc1»)",
                  "«1111.2222.333f», ok", "«000a.0000.0000»"]
NOT["mac"] = [
    "1234.5678.9012", "face.cafe.beef", "0a1b.2c3d.4e5f.6a7b", "0a1B.2c3d.4e5f",
    "0a1b.2c3d.4e5", "0a1b.2c3d.4e5ff", "x0a1b.2c3d.4e5f", "1.0a1b.2c3d.4e5f",
    "0a1b.2c3d.4e5f.1", "0a1g.2c3d.4e5f", "FACE.CAFE.BEEF",
]


def _mac(r):
    alphabet = r.choice(["0123456789abcdef", "0123456789ABCDEF", "0123456789", "abcdef",
                         "0123456789abcdefABCDEF", "0123456789abcdefg"])
    text = ".".join(_of(r, alphabet, r.choice([4] * 10 + [3, 5])) for _ in range(
        r.choice([3] * 6 + [2, 4])))
    return r.choice(["", "", "x", "1.", "a.", ".", "mac ", "(", "7-"]) + _near(r, text) + r.choice(
        ["", "", ".", ".1", ".a", ".g", "-", " ok", "0", "z"])


MAKERS["mac"] = _mac

# -- 3: health care ------------------------------------------------------------------------------

MATCHES["care"] = ["Alberta Health Care number: «12345-6789»", "health care no. «123456789»",
                   "Healthcare # «AB12345»"]
NOT["care"] = ["health care 123456789", "health care plan 2025"]

# -- 4: five digits, hyphen, four ----------------------------------------------------------------

MATCHES["zip4"] = ["«12345-6789»", "AHCIP «12345-6789».", "(«00000-0000»)", "x «99999-9999» y"]
NOT["zip4"] = [
    "12345-67890", "1-12345-6789", "12345-6789-1", "A12345-6789", "12345-6789A", "-12345-6789",
    "12345-6789-", "123456-7890", "1234-56789",
]


def _zip4(r):
    text = _d(r, r.choice([5] * 8 + [4, 6])) + r.choice(["-"] * 8 + [" "]) + _d(
        r, r.choice([4] * 8 + [3, 5]))
    return r.choice(["", "", "x", "1-", "-", "zip: ", "CA ", "account ", "DL ", "7 ", "("]
                    ) + _near(r, text) + r.choice(
        ["", "", "-1", "-", "A", " AB", " ok", ".", " AB12345", " Elm Street"])


MAKERS["zip4"] = _zip4

# -- 5: rural routes -----------------------------------------------------------------------------

# A business number or health card that holds "RR" stays whole.
MATCHES["rr"] = ["«123456789 RR0001»", "«5VL4-YD9-RR41»","«RR 7»", "«RR #7»", "«R.R. 7»", "«RR7»", "Box at «RR 123», thanks",
                 "«RR #45»"]
NOT["rr"] = ["RR#7", "RR # 7", "RR", "ERR 7", "RR 1234", "rr 7", "R.R 7", "RR 7a", "RR#", "Rr 7"]


def _rr(r):
    text = (r.choice(["RR", "RR", "R.R.", "R.R.", "rr", "R.R", "RRR", "R R"])
            + r.choice(["", " ", " ", "#", " #", " # ", "  "]) + _d(r, r.choice([1, 2, 3, 3, 4])))
    return r.choice(["", "", "E", "x", "1", " ", "(", "account "]) + _near(r, text) + r.choice(
        ["", "", "a", " ", "-2", ".", ", AB", " 416-555-0199"])


MAKERS["rr"] = _rr

# -- 6: French street addresses ------------------------------------------------------------------

MATCHES["french"] = ["«5 rue St. Jean»", "«8357 avenue St. Jean»",
    "«8327 rue Belvédère»", "«9075 chemin Papineau»", "«3598 rue des Pins Ouest»",
    "«9192 avenue Laurier E»", "«7174 boulevard Papineau E»", "«4939 boulevard Saint-Jean Est»",
    "«12 Rue de la Gare»", "«5 rang Saint-Joseph»", "«450 côte des Neiges»", "«10 boul. Gouin»",
    "«10 av. du Parc»", "«77 place d'Youville»", "«33 montée de l'Église»", "«2 route du Lac Nord»",
    "«1250 rue 3e Avenue»", "«18 rue 10e Rang»", "«4-1200 rue Ontario», Montréal", "«88 rue Jean Talon Ouest»",
]
NOT["french"] = [
    "2 avenues", "3 place settings", "1998 route planning", "12 rue", "5 chemin de fer",
    "rue Belvédère", "12 rues Cartier", "2 place de la", "12 boul Gouin",
]


def _french(r):
    house = r.choice([_d(r, r.choice([1, 2, 4, 5])), _d(r, 1) + "-" + _d(r, 4), _d(r, 3) + "A"])
    kind = r.choice(["rue", "Rue", "chemin", "avenue", "boulevard", "boul.", "av.", "côte",
                     "rang", "montée", "place", "route", "RUE", "rues", "boul", "Chemin"])
    link = r.choice(["", "", "", "de ", "du ", "des ", "de la ", "de l'", "d'", "de l’", "d’",
                     "le ", "de la l'", "De "])
    name = " ".join(r.choice(["Pins", "Belvédère", "Saint-Denis", "Église", "Gare", "fer",
                              "Laurier", "Est", "Nord", "O'Brien", "Lac", "3e", "10e"])
                    for _ in range(r.choice([1, 1, 1, 2, 3, 4])))
    if r.random() < 0.1:
        name = r.choice(["3e Avenue", "10e Rang", "2e rue", "1er Rang"])
    tail = r.choice(["", "", " Est", " Ouest", " Nord", " Sud", " E", " O", " N", " S", " est",
                     ", Apt 4", " Est, app. 2", ", Montréal", ".", " 5"])
    return r.choice(["", "", "at ", "x", "(", "born 2001 "]) + _near(
        r, f"{house} {kind} {link}{name}{tail}")


MAKERS["french"] = _french

# -- 7: numbered streets and rural street types --------------------------------------------------

MATCHES["numbered"] = [
    "«10230 104 Street NW»", "«3424 104 Lane»", "«27-2927 104 Trail W»", "«8357 Bloor Line»",
    "«3170 Concession 5»", "«4400 Ridge Sideroad»", "«55 12 Ave»", "«6032 Robson Line SW»", "«4411 Fifth Line»",
    "«5993 Tenth Sideroad»", "«12 Concession Line»", "«12-4411 Fifth Line»", "«10230 104 Line»", "«7 8 St. NW», Apt",
]
NOT["numbered"] = [
    "12 24 hours", "0412 104 Street", "2 Line", "the 3rd Line of defence",
    "24 Hour Crisis Line", "the 50 Yard Line", "Our 3 Product Line managers",
    "Call 1 800 Help Line", "100 Assembly Line workers were hired", "993 Tenth Sideroad",
    "12 County Line", "123456 Bloor Line", "104 Street",
    "10230 1044 Street", "05 8 Ave", "3 Concession", "10 104 street",
]


def _numbered(r):
    house = r.choice([_d(r, r.choice([1, 2, 4, 5])), "0" + _d(r, 3), _d(r, 2) + "-" + _d(r, 4),
                      "0" + _d(r, 1) + "-" + _d(r, 3), "1" + _d(r, 3), "7 1/2", "12B"])
    middle = r.choice([_d(r, r.choice([1, 2, 3, 3, 4])), "Bloor", "Old Mill", "104",
                       "Concession", ""])
    kind = r.choice(["Street", "St", "Ave", "Trail", "Line", "LINE", "Sideroad", "Concession",
                     "hours", "street", "Concession 5", "Concession 12"])
    tail = r.choice(["", "", " NW", " W", " East", " Est", ".", ", Apt 4", " 5"])
    return r.choice(["", "", "at ", "x", "(", "5 ", "0 ", "born "]) + _near(
        r, " ".join(x for x in (house, middle, kind) if x) + tail)


MAKERS["numbered"] = _numbered

# -- 8: version numbers --------------------------------------------------------------------------

MATCHES["ip"] = [
    "server «10.0.0.12»", "from «192.168.1.20» port 22", "ip=«34.26.192.171»",
    "update the DNS to «8.8.8.8»", "version 2 of «10.0.0.1»", "the version on your new "
    "server «10.0.0.1»", "conversion «10.0.0.1»",
]
NOT["ip"] = [
    "Changelog 13.16.26.36", "Software update available: 16.0.9.163",
    "builds older than 13.10.3.40", "v13.16.26.36", "version 1.2.3.4", '"version": "1.2.3.4"',
    "Firmware: 2.4.0.1", "Release #10.1.2.3", "VER. 1.2.3.4", "patch level (7.0.1.2)",
]


def _ip(r):
    word = r.choice(["version", "Version", "VERSIONS", "ver", "build", "Builds", "release",
                     "firmware", "update", "changelog", "patch", "server", "versions2", "e-ver",
                     "conversion"])
    gap = r.choice([" ", " ", ": ", " #", "=", '": "', " - ", "  ", " (", ". ", " 2 ", ", ",
                    "     "])
    mid = "".join(r.choice(["the", "is", "DNS", "older", "than", "e-mail", "à"]) + r.choice(
        [" ", " ", ": ", ", "]) for _ in range(r.choice([0, 0, 1, 2, 3])))
    text = ".".join(str(r.randrange(r.choice([10, 100, 256]))) for _ in range(4))
    return r.choice(["", "", "our ", "7 ", "(", "x"]) + word + gap + mid + text + r.choice(
        ["", "", ".", ")", " ok", ", 10.0.0.1"])


MAKERS["ip"] = _ip

# -- 9: ten digits behind a ticket word ----------------------------------------------------------

MATCHES["ticket"] = [
    "call «4165550199»", "Ticket «416-555-0199»", "Ticket holder «4165550199»",
    "file a complaint at «4165550199»", "sticket «4165550199»", "ref: (416) 555-0199"
    .replace("(416) 555-0199", "«(416) 555-0199»"), "claim «1 4165550199»",
]
NOT["ticket"] = [
    "Ticket 3866983924", "Claim 8978596970", "PARKING CITATION 6796249891",
    "Dossier 4832199805", "WORK ORDER 8303896588", "ticket #3866983924", "case no. 3866983924",
    "Invoice number: 3866983924", "REF:3866983924", "confirmation # 3866983924",
    "booking no 3866983924", "tracking 3866983924", "file number 3866983924",
    "reference3866983924", "Order#: 3866983924",
]


def _ticket(r):
    word = r.choice(["ticket", "Claim", "ORDER", "citation", "dossier", "case", "invoice",
                     "reference", "ref", "confirmation", "booking", "tracking", "file",
                     "Profile", "tickets", "call", "border"])
    gap = r.choice([" ", "", "#", " #", ": ", " no ", " no. ", " number ", " Number: ", " #: ",
                    "  ", "    ", " nom ", " is ", "no", "-", ": no "])
    value = r.choice([r.choice("23456789") + _d(r, 2) + r.choice("23456789") + _d(r, 6)] * 5
                     + [_d(r, 10), "416-555-0199", "1 4165550199", _d(r, 9), _d(r, 11)])
    return r.choice(["", "", "my ", "x", "7 ", "("]) + word + gap + value + r.choice(
        ["", "", ".", " ok", " ext. 22", "x307", "-5"])


MAKERS["ticket"] = _ticket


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
    def test_matches(self):
        for item, cases in MATCHES.items():
            for case in cases:
                line, want = _marked(case)
                with self.subTest(item=item, line=line):
                    self.assertEqual(oracle.mask(line), want)

    def test_not_matched(self):
        for item, cases in NOT.items():
            for line in cases:
                with self.subTest(item=item, line=line):
                    # Half a detail at a line edge, and a phone number, are older rules.
                    # A phone number behind a ticket word is what item 9 is about.
                    older = ("edge",) if item == "ticket" else ("edge", "phone")
                    older += ("number", "code")  # by shape alone, since round 10
                    self.assertEqual([s for s in oracle.find_spans(line) if s[2] not in older], [])


class FontTest(unittest.TestCase):
    def shapers(self):
        return ("ot", "coretext") if HAS_CORETEXT else ("ot",)

    def check(self, lines, label):
        for shaper in self.shapers():
            got = font_mask(lines, PATHS["ttf"], shaper)
            bad = [(line, g, oracle.mask(line)) for line, g in zip(lines, got)
                   if g != oracle.mask(line)]
            with self.subTest(label=label, shaper=shaper):
                self.assertEqual(sorted(bad, key=lambda b: len(b[0]))[:5], [],
                                 f"{len(bad)} mismatches")

    def test_cases(self):
        for item in MATCHES:
            self.check([_marked(c)[0] for c in MATCHES[item]] + NOT.get(item, []), item)

    def test_made_lines(self):
        for item, make in MAKERS.items():
            r = random.Random(item)
            lines = [make(r) for _ in range(3000)]
            lines += [make(r) + r.choice([" ", ", ", "-", "; "]) + make(r) for _ in range(1000)]
            self.check(lines, item)


if __name__ == "__main__":
    unittest.main()
