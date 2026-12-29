"""Round 10, toll-free numbers, trade words, codes by shape, long numbers, card expiry, the last
four digits and a spaced social security number: the reference on hand-written cases, and the
built font against the reference on those cases and on made lines.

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

# -- cases: exactly the parts in « » are found, with the kind of their group ----------------------

CASES = {}
KINDS = {}


def _group(name, kind, cases):
    CASES[name] = cases
    KINDS[name] = kind


# A toll-free number is a company's: no mark. The "found" cases are numbers like any other.
_group("toll-free", "phone", [
    "Call 1-800-555-0142 for help", "Support: (800) 555-0142", "+1 833 555 0142",
    "+1-844-555-0142, ext. 7", "1.855.555.0142", "866-555-0142 x310", "| 877-555-0142 |",
    "Hotline (888) 555-0142.", "Halden line: 1 (877) 555-0142", "phone: 800.555.0142",
    "«416-555-0142»", "Office: «(905) 555-0142»", "«+1 801 555 0142»", "«880-555-0142»",
    "«807-555-0142»",
    "800-555-0142 or «416-555-0142»", "«(416) 555-0142», toll-free 1-888-555-0142",
    "«+44 800 555 0142»",
    # Decided by the digits: every form the phone rule accepts.
    "call 8005550142", "call 18005550142", "call +18005550142", "(800)555-0142",
    "800 555 0142", "1-800-555-0142", "1.800.555.0142", "1 800 555 0142", "+1 800 555 0142",
    "+1.800.555.0142", "+1 (833) 555-0142", "1(844)555-0142", "8555550142 ext. 22",
    "(866)555-0142 x310",
    # A country code is no area code.
    "«+855 23 555 012»", "«+86 662 555 0142»",
])

# Behind a trade word the next value stays visible.
_group("trade words", "number", [
    "order 447120399", "Order number 447120399", "ORDER #447120399", "Invoice: 447120399",
    "invoice no. 447120399", "ticket_id=447120399", "PO 447120399", "Purchase | 447120399 |",
    "Part No. ZT482197K", "serial number is K4829175", "tracking # 4471203995512",
    "Project code: RX-204-88157", "Receipt of 447120399",
    "Model: AB482917K", "Flight K4829175", "exp 1712345678", "\"order_id\": \"447120399\"",
    "Waybill as 447120399", "Order number: not given",
    # The trade word speaks for one value only, and only across the gap of a label.
    "order for «447120399»", "order 12, «447120399»", "border «447120399»",
    "Orders «447120399»", "ordered «447120399»", "order placed «447120399»",
    "invoiced «4471203995»",
    # Every trade word speaks, also one that is the value of the word in front.
    "Ref order 447120399", "Booking ref: 4471-203-9958", "invoice ref 123456789",
    "purchase order number 730155208841", "work order 4471203995", "PO reference 4471203995",
    "claim file 4471203995", "order ID ref: K4829175",
    "shipment tracking no. 4471203995512", "case reference number RX-204-88157",
    "invoice sent «4471203995»", "order placed «730155208841»",
    # A code that starts with a trade prefix.
    "see INV-204-88157", "INV2048815 filed", "PO-4471-203-9958", "TKT-482-91755",
    "COVID19-482-91755", "SKU-RX-204-88157", "our ref REF2048815",
])

# The four shapes of a code.
_group("token", "code", [
    "see «K4829175» now", "«K482917»", "«ABC482917503888»", "«RX204881577»", "«AB482917K»",
    "(«K4829175»)", "| «K4829175» |", "«K4829175», then",
    "K48291", "ABCD482917", "k4829175", "K4829175PQ", "K4829175-", "#K4829175", "a_K4829175",
    "docs/K4829175", "K4829175.pdf", "K4829175/2", "x.K4829175", "K4829175_v2", "K4829175000001x",
])
_group("groups", "code", [
    "«RX-204-88157»", "«M-482917-K»", "see «2024-CV-AB-48291».", "«AB1-48291755»",
    "«Q-4829-1755-AA-07»", "ID «HX4-20488-157»", "«4471-AB-99581»",
    "RX-20-48", "RX-204-881-57-AA-BB-9", "RXABCDE1-48291755", "RX-482917558",
    "rx-204-88157", "RX--204-88157", "RX-204-88157-", "RX-204-88157/2", "#RX-204-88157",
])
_group("digits", "code", [
    "no «4471-203-9958»", "x «48-291755-07»", "x «447120-3995-12-7-4»", "see «12-3456-7890»",
    "x 4471-203-99", "x 44-71-20-39", "x 4471-2039958", "x 1-2345-67890",
    "x 4471-203-9958-1-2-3", "a4471-203-9958", "x 4471-203-9958.5", "x 4471-203-9958a",
])
_group("pairs", "code", [
    "«ZT 48 21 97 K»", "«ZT 482197 K»", "NI: «ZT 48 21 97 K»",
    # Glued, it is a token; half glued, only a token in front is one.
    "«ZT482197K».", "«ZT482197» K", "ZT 482197K", "ZT 48 21 97K",
    "ZT 4821 97 K", "Z 482197 K", "ZT 48 21 97", "zt 482197 k", "ZTA 482197 K",
    "ZT  482197 K",
])

# A bare run of 9 to 19 digits.
_group("number", "number", [
    "id «447120399» ok", "«4471203995» x", "x «1234567890123456789».", "Policy «447120399»,",
    "(«447120399»)", "| «447120399» |", "\"id\": «447120399»", "see «447120399»: done",
    "uid=«447120399»;", "x «447120399» - «447120400»",
    "x 44712039", "x 12345678901234567890", "$447120399", "#447120399", "1.447120399",
    "1,447120399", "x 447120399.5", "x 447120399,5", "x 447120399-2", "x 447120399/2",
    "a447120399", "447120399a ok", "x_447120399", "x 447120399_", "-447120399 ok",
])

# A card's expiry behind a label.
_group("expiry", "expiry", [
    "Exp: «09/27»", "EXP «01/2030»", "Expires «09 / 2027»", "Expiry: «12/28»",
    "Expiration: «12 /2028»", "Exp date: «03/ 29»", "expiry_date=«07/31»", "Exp. «12/28»",
    "Exp. Date | «12/28» |", "Valid Thru «11/30»", "VALID THROUGH: «11/30»",
    "valid until «11/30».", "Good thru: «11/30»", "expDate: «04/31»", "card expires is «04/31»",
    "Exp: 13/27", "Exp: 00/27", "Exp: 9/27", "Exp: 09/2", "Exp: 09/275", "Exp: 09/27/2027",
    "Exp: 09  /27", "Exp: 09-27", "Due: 09/27", "Expected 09/27", "Exp: March 2027",
])

# No code stands in front of a colon and a digit: that is a time.
_group("in front of a time", "code", [
    "Logged 2025-03-14T09:30:00 by the gateway", "2025-03-14T09:30:00Z", "at 2025-03-14T09:30",
    "| 2025-03-14T09:30:00.512+05:00 |", "K4829175:3", "RX-204-88157:9", "ZT 48 21 97 K:5",
    "ZT 482197 K:05", "KQ482917A:3", "see K4829175:4471-203-9958a:1",
    "see «AB-12345»: 22 items",
    # "Ref" is a trade word, which keeps the value behind it visible with or without the colon.
    "Ref AB-12345: 22 items", "«K4829175»:", "«K4829175»:x", "«RX-204-88157»: see below",
    "«K4829175»;3", "«K4829175»::3", "«K4829175».:3", "«K4829175» :3", "«ZT 48 21 97 K»: 5",
    "x «4471-203-9958»:", "x 4471-203-9958:1", "K4829175:«4471-203-9958»",
])
# At the start of the text the line edge rule covers a row of digits, as it did before.
_group("row in front of a time", "edge", [
    "«4471-203-9958»:1",
])
# A bare number is no code, and may stand in front of one.
_group("number in front of a time", "number", [
    "x «447120399»:30", "«4471203995»:5 ok",
])

# What is masked behind a toll-free number stays masked: it is no extension of it.
_group("behind a toll-free number", "edge", [
    "call 800-555-0142«.5@ending»", "see +1844-555-0142«.5@ending»", "x 800-555-0142 x5«.5@ending»",
    "x 800-555-0142 ext.5«.5@ending»", "x 800-555-0142, ext. 5:«end@x»",
    # A word of an extension without its digits is not one.
    "call 800-555-0142«ext42X@»",
])

# The last four digits behind "ending" or "last four".
_group("tail", "tail", [
    "card ending «4821»", "Visa ending in «4821».", "ending with «4821»", "Ending: «4821»",
    "ending in ****«4821»", "ending in **** **** **** «4821»", "ends here, ending #«4821»",
    "the last four digits are «4821»", "Last 4 digits: «4821»", "last four is «4821»",
    "LAST 4: «4821»", "last four of «4821»", "SSN last four: «4821»", "| Last 4 | «4821» |",
    "year ending 2027", "fiscal years ending 2027", "the period ending 2027",
    "quarter ending 2027", "for the month ending 2027", "weeks ending 2027",
    "card ending 48215", "card ending 482", "card ending 4821-7", "card ending 4821x",
    "pending 4821", "spending 4821", "ending on 4821",
])

# What the reference found before stays as it is.
_group("found before", "account", [
    "account «ending 4821»",
])
_group("found before, member", "id", [
    "Member: «K4829175».",
])

# A social security number with spaced hyphens.
_group("spaced ssn", "ssn", [
    "«123 - 45 - 6789»", "SSN: «123 - 45 - 6789»", "no «123 - 45 - 6789» ok",
    "order «123 - 45 - 6789»", "(«123 - 45 - 6789»).", "| «123 - 45 - 6789» |",
    "x123 - 45 - 6789", "123 - 45 - 67890", "123  - 45 - 6789", "123 - 45 -6789",
    "12 - 345 - 6789", "123 - 456 - 789",
])

# Where the reference was narrowed, or widened, so that the font can draw it.
CHANGED = [
    # Trade words and labels fold ASCII case only.
    ("\u017fku K4829175", [("K4829175", "code")]),
    # No possessive "'s" between the words of a label.
    ("valid's thru 09/27", []),
    ("exp's date 09/27", []),
    # A label of which something is already taken is no label.
    ("@ending 4821", [("@ending", "handle")]),
    # A trade word that is taken as a secret says nothing about the value behind it.
    ("pwd: order# K4829175", [("order#", "secret"), ("K4829175", "code")]),
    ("pwd: order# KQ-204-88157", [("order#", "secret"), ("KQ-204-88157", "code")]),
    # A dot before a label's hump is a word break.
    ("exp.dAte 09/27", [("09/27", "expiry")]),
]

# A group of nine or more digits and a capital: no code. Already so in the reference.
_group("long group", "code", [
    "x 209-401694692-ZNTG2-9H56KA40", "x 9325-9801143738-R8-NW-97550",
    "x KT-7023-558389-174655509-R8", "x 93-9801143738-R8",
])


# -- made lines ----------------------------------------------------------------------------------

_CAPS = "ABCDEFGHJKLMNPRSTVWXYZ"


def _d(r, n):
    return "".join(r.choice("0123456789") for _ in range(n))


def _c(r, n):
    return "".join(r.choice(_CAPS) for _ in range(n))


def _token(r):
    return _c(r, r.choice([0, 1, 1, 2, 3, 4])) + _d(r, r.choice([5, 6, 7, 9, 12, 13])) + \
        _c(r, r.choice([0, 0, 0, 1, 2]))


def _group_of(r, digits_only):
    size = r.choice([1, 2, 2, 3, 4, 4, 5, 6, 7, 8, 9, 10, 11])
    if digits_only or r.random() < 0.6:
        return _d(r, size)
    return "".join(r.choice("0123456789" + _CAPS) for _ in range(size))


def _groups(r):
    digits_only = r.random() < 0.5
    count = r.choice([1, 2, 2, 3, 3, 4, 5, 6])
    out = "-".join(_group_of(r, digits_only) for _ in range(count))
    if r.random() < 0.05:
        out = out.replace("-", "--", 1)
    return out


def _pairs(r):
    middle = r.choice([_d(r, 6), f"{_d(r, 2)} {_d(r, 2)} {_d(r, 2)}", _d(r, 5),
                       f"{_d(r, 4)} {_d(r, 2)}"])
    return r.choice([_c(r, 2), _c(r, 2), "PO", _c(r, 1)]) + r.choice([" ", " ", " ", ""]) + \
        middle + r.choice([" ", " ", " ", ""]) + _c(r, r.choice([1, 1, 1, 0, 2]))


def _number(r):
    return _d(r, r.choice([8, 9, 9, 10, 11, 15, 19, 20]))


def _toll(r):
    area = r.choice(["800", "833", "844", "855", "866", "877", "888", "880", "801", "808", "416"])
    exch, last = "555", _d(r, 4)
    body = r.choice([f"({area}) {exch}-{last}", f"({area}){exch}-{last}", f"{area}-{exch}-{last}",
                     f"{area}.{exch}.{last}", f"{area} {exch} {last}", f"{area}{exch}{last}"])
    front = r.choice(["", "", "", "1", "1 ", "1-", "1.", "+1", "+1 ", "+1-", "+44 ", "+8"])
    ext = r.choice(["", "", "", ", ext. 22", " x310", "x7", ", extension 4051", " ext:9"])
    return front + body + ext


def _expiry(r):
    label = r.choice(["Exp", "exp", "EXP", "Expires", "Expiry", "Expiration", "Exp date",
                      "expiry_date", "expDate", "Exp. date", "Exp.date", "Valid Thru",
                      "valid through", "Valid until", "Good thru", "expired", "exPires",
                      "Expiration Date"])
    gap = r.choice([": ", " ", ". ", " | ", "=", " is ", ' "', " no. ", " number: ", " of ",
                    "", ":  "])
    month = r.choice([f"0{r.randrange(10)}", f"1{r.randrange(5)}", "09", "12", "9"])
    slash = r.choice(["/", "/", " / ", " /", "/ ", "-", "  /"])
    year = r.choice([_d(r, 2), _d(r, 4), _d(r, 3), _d(r, 1)])
    return label + gap + month + slash + year + r.choice(["", "", "/27", "7", "x", "."])


def _tail(r):
    label = r.choice(["ending in", "ending with", "ending", "Ending", "ENDING IN", "endingIn",
                      "last four digits", "last 4 digits", "last four", "Last 4", "last4",
                      "lastFour", "last4digits", "pending", "year ending", "years ending",
                      "period ending", "quarter ending", "month ending", "months ending",
                      "week ending", "weeks ending", "lightyear ending", "account ending"])
    gap = r.choice([" ", ": ", " **** ", " ****", " #", " no. ", " of ", " are ", "-", ". ",
                    " is ", " | "])
    return label + gap + r.choice([_d(r, 4), _d(r, 4), _d(r, 4), _d(r, 3), _d(r, 5)]) + \
        r.choice(["", "", "", ".", "-7", "x", "-"])


def _spaced(r):
    dash = lambda: r.choice([" - ", " - ", " - ", " -", "- ", "-"])
    return _d(r, r.choice([3, 3, 3, 2])) + dash() + _d(r, r.choice([2, 2, 2, 3])) + dash() + \
        _d(r, r.choice([4, 4, 4, 3, 5]))


def _trade(r):
    word = r.choice(oracle.TRADE_WORDS.split() + ["order", "ref", "PO", "exp", "border",
                                                  "ordered", "noted", "x"])
    word = r.choice([word, word.upper(), word.title(), "pre-" + word, "x" + word, word + "s"])
    gap = r.choice([" ", " ", ": ", ". ", " no. ", " number ", " #", "=", " | ", "_id: ",
                    " of the ", " - ", " no.: ", " num. ", " code is ", " id5 ", " . ",
                    ". . ", " of. ", "", " as such "])
    return word + gap


_PREFIXED = ["INV", "ORD", "PO", "TKT", "SKU", "REF", "ISO", "COVID", "FORM", "QU", "SO", "XINV",
             "INVX"]


def _prefixed(r):
    return r.choice(_PREFIXED) + r.choice(["", "-", " "]) + _groups(r)


def _stamp(r):
    stamp = f"20{_d(r, 2)}-{_d(r, 2)}-{_d(r, 2)}{r.choice(['T', 'T', ' ', '-'])}{_d(r, 2)}"
    return stamp + r.choice(["", ":30", ":30:00", ":30:00Z", ": 30", "h30"])


def _other(r):
    """What the font found before round 10."""
    return r.choice([
        "416-555-0142", "(905) 555-0142", "4111 1111 1111 1111", "123-45-6789",
        "046 454 286", "leska@orvane.com", "account 4471203995", "Member: K4829175",
        "password: Qx7!mzPaL9", "pwd: order#", "@ending", "192.168.10.24", "MRN-304417",
        "Passport no. XK4821937", "12 Oak Street, Dunmere, IL 62704", "born 4 March 1986",
        "Tavin Merrow", "zip 62704", "+44 20 555 0142", "VIN 1HGCM82633A004352",
        "routing 123456789", "plate QMR-4821", "docket 2:21-cv-04417", "2026-12-28",
        "Customer ID 48213 and 48214", "tax id 12-3456789",
    ])


_SHAPED = (_token, _groups, _groups, _pairs, _number, _toll, _expiry, _tail, _spaced, _prefixed,
           _stamp, _other)
_FRONT = ["", "", "", "see ", "x ", "(", "| ", '"', "#", "$", ",", ".", "/", "_", "-", "a",
          "=", ": ", "~", "\u00e9"]
_BACK = ["", "", "", " ok", ".", ",", ")", " |", ";", ":", "-", "_", "/", "a", "-7", ".5",
         ",5", "/2", ".pdf", "/x", "\u00e9", " ", "- ",
         # A colon and a digit: a time, not a code.
         ":3", ":30", ":30:00", ":00Z", ":5 ok", ":x", ": 22 items", ";3", "::3", ".:3", ":-3"]


def _one(r):
    front = r.choice(_FRONT)
    return front + r.choice(_SHAPED)(r) + r.choice(_BACK)


def _plain(r):
    """One thing with something round it, or nothing at all: the line edges."""
    return _one(r)


def _blocked(r):
    return r.choice(["", "see ", "| "]) + _trade(r) + r.choice(_FRONT[:8]) + \
        r.choice(_SHAPED)(r) + r.choice(_BACK)


def _joined(r):
    out = r.choice([_one, _blocked])(r)
    for _ in range(r.choice([1, 1, 2, 3])):
        out += r.choice([" ", " ", ", ", " | ", " and ", "; ", " - ", " or ", ""])
        out += r.choice([_one, _one, _blocked, _other])(r)
    return out


MAKERS = {"plain": _plain, "blocked": _blocked, "joined": _joined}


# -- the tests -----------------------------------------------------------------------------------

def _marked(text):
    """The line without « », and the parts it asks for."""
    line, spans, start = "", [], None
    for c in text:
        if c == "«":
            start = len(line)
        elif c == "»":
            spans.append((start, len(line)))
        else:
            line += c
    return line, spans


class ReferenceTest(unittest.TestCase):
    def test_cases(self):
        for item, cases in CASES.items():
            for case in cases:
                line, spans = _marked(case)
                with self.subTest(item=item, line=line):
                    self.assertEqual(oracle.find_spans(line),
                                     [(a, b, KINDS[item]) for a, b in spans])

    def test_changed_edges(self):
        for line, values in CHANGED:
            with self.subTest(line=line):
                self.assertEqual([(line[a:b], k) for a, b, k in oracle.find_spans(line)], values)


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
        self.check([line for line, _ in CHANGED], "changed")

    def test_made_lines(self):
        for item, make in MAKERS.items():
            r = random.Random(item)
            self.check([make(r) for _ in range(4000)], item)


if __name__ == "__main__":
    unittest.main()
