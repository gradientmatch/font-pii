"""Round 3 (docs/DETAILS.md): the reference on hand-written cases, and the built font against the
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


# -- 1: health numbers ---------------------------------------------------------------------------

MATCHES["health"] = [
    "«5129 855 200»", "«9313-732-472»", "card «5129 855 200 VU» ok", "«9313-732-472-GV»",
    "«9313-732-472 VU»", "«5129 855 200»-VU.", "«7766244995KN»", "«8327590827EZ», thanks",
    "3455550,«9599-145-258»,x", "«5129 855 200» VUX", "«5129 855 200» V",
    "«TREM 8553 0412»", "«BELA62560917»", "NAME «ABCD 0101 0100» ok", "«ABCD99123199»",
]
NOT["health"] = [
    "0800 123 456 7", "1234 567 8901", "2024 123 456 78", "0129 855 200",
    "5 5129 855 200", "5129 855 200 5", "5129 855 200-5", "1234-5129 855 200",
    "5129 855-200", "x5129 855 200", "5129 855 200x", "7766244995K", "7766244995KNX",
    "07766244995KN", "ABCD 1234 5678", "MSCU12345678", "ABCD12001234", "ABCD12013200",
    "ABCD 01010100", "ABCD0101 0100", "abcd 0101 0100", "ABCDE01010100", "ABC 0101 0100",
    "ABCD 0101 01000",
]


def _health(r):
    sep = r.choice(" -")
    kind = r.randrange(4)
    if kind == 0:
        text = r.choice("0123456789") + _d(r, 3) + sep + _d(r, 3) + r.choice([sep] * 6 + [" ", "-", ""]) + _d(r, r.choice([3, 3, 3, 2, 4]))
        if r.random() < 0.5:
            text += r.choice([sep, " ", " ", "-", ""]) + _of(r, _UPPER, r.choice([2, 2, 2, 1, 3]))
    elif kind == 1:
        text = _d(r, r.choice([10, 10, 10, 9, 11])) + _of(r, _UPPER, r.choice([2, 2, 2, 1, 3]))
    else:
        space = r.choice([" ", " ", "", ""])
        month = r.choice([f"{r.randint(1, 12):02}", f"{r.randint(51, 62):02}", _d(r, 2), "00",
                          "13", "50", "63"])
        day = r.choice([f"{r.randint(1, 31):02}", f"{r.randint(1, 31):02}", _d(r, 2), "00", "32"])
        digits = _d(r, 2) + month + day + _d(r, 2)
        text = (_of(r, _UPPER, r.choice([4, 4, 4, 3, 5])) + space + digits[:4]
                + r.choice([space] * 8 + [" ", ""]) + digits[4:])
    return _around(r, text)


MAKERS["health"] = _health


# -- 2: Medicare without dashes ------------------------------------------------------------------

_MBI = "".join(c for c in _UPPER if c not in "SLOIBZ")

MATCHES["medicare"] = [
    "«1EG4TE5MK73»", "mbi: «8KX6EX9CG17».", '{"mbi": "«3H23CE5TW03»"}', "«1EG4-TE5-MK73»",
    "«9TD4FC0RX14»",
]
NOT["medicare"] = [
    "1EG4TE5MK7", "1SG4TE5MK73", "1EG4TE5MK733", "x1EG4TE5MK73", "0EG4TE5MK73", "1EG4TE5MK7A",
    "1eg4te5mk73", "1EG4TE5ZK73", "11G4TE5MK73",
]


def _medicare(r):
    def letter():
        return r.choice(_MBI if r.random() < 0.95 else _UPPER)

    def either():
        return letter() if r.random() < 0.5 else r.choice(_DIGITS)

    text = (r.choice("123456789" * 3 + "0") + letter() + either() + r.choice(_DIGITS) + letter()
            + either() + r.choice(_DIGITS) + letter() + letter() + _d(r, r.choice([2, 2, 2, 1, 3])))
    return _around(r, text)


MAKERS["medicare"] = _medicare


# -- 3: driver's licences ------------------------------------------------------------------------

MATCHES["licence"] = [
    "«A1234-12345-12345»", "DL «A1234 12345 12345».", "«M12345678901234»",
    "«A1234-123456-12»-12 x", "«TREM 8553 0412» 123 456 ok", "«B12345678901234» ok", "(«C8960-74885-75419»)",
]
NOT["licence"] = [
    "A1234-1234-12345", "A1234567890123", "A12345678901", "AB123456789012", "A123456789012345",
    "A1234-12345 12345", "A1234 123456 12", "a12345678901234", "A1234-12345-123456",
    "A1234-123456-1", "xA1234-12345-12345",
]


def _licence(r):
    kind = r.randrange(3)
    sep = r.choice(["-", "-", " ", ""])
    n = lambda k: _d(r, k + r.choice([0] * 10 + [-1, 1]))
    if kind == 0:
        text = r.choice([sep + n(5) + sep + n(5), sep + n(6) + sep + n(2), n(8), n(10)])
        text = n(4) + text
    elif kind == 1:
        text = _d(r, r.choice([14, 12, 14, 12, 13, 11, 15]))
    else:
        text = n(4) + r.choice("- ") + n(5) + r.choice("- ") + n(5)
    return _around(r, _of(r, _UPPER, r.choice([1] * 8 + [0, 2])) + text)


MAKERS["licence"] = _licence


# -- 4: IMEI -------------------------------------------------------------------------------------

def _checked(body):
    """The body with its Luhn check digit."""
    return next(body + d for d in _DIGITS if oracle.luhn_ok(body + d))


_IMEI = _checked("35332607012345")

MATCHES["imei"] = [
    "«86-428194-863718-7»", "IMEI «01-200791-158136-2».", "«%s»" % _IMEI,
    "«%s» ok" % _checked("01200791158136"), "«%s»" % _checked("86015593282332"),
    "IMEI: «123456789012345»", "imei # «12-345678-901234-5»", '{"imei": "«000000000000001»"}',
    "IMEI number is «%s»" % _checked("99000000000000"),
]
NOT["imei"] = [
    "86-428194-863718", "86-428194-863718-78", "x86-428194-863718-7", "86 428194 863718 7",
    _IMEI[:-1] + str((int(_IMEI[-1]) + 1) % 10), _checked("99000000000000"),
    _checked("36000000000000"), _IMEI + "1", "x" + _IMEI, "IMEI 12345678901234",
    "IMEI 1234567890123456",
]


def _imei(r):
    body = r.choice(["01", "35", "86", "35", "34", "37", "36", "02", "85"]) + _d(r, 12)
    text = _checked(body)
    if r.random() < 0.3:
        text = body + r.choice(_DIGITS)
    if r.random() < 0.3:
        text = f"{text[:2]}-{text[2:8]}-{text[8:14]}-{text[14:]}"
    if r.random() < 0.1:
        text += _d(r, 1)
    if r.random() < 0.05:
        text = _checked("35" + _d(r, 13))  # sixteen digits: a card or nothing
    front = r.choice(["", "", "", "IMEI: ", "IMEI ", "imei # ", "IMEI number is ", "4"])
    return _around(r, front + text)


MAKERS["imei"] = _imei


# -- 5: birth dates, day - month name - year ----------------------------------------------------

MATCHES["birth"] = [
    "DOB: «13-FEB-2000»", "born «13-Feb-2000» in", "dob «13-feb-00»", "Date of birth: «3-Feb-2000».",
    "born «03/Sept/1998»", "birthday «7-september-2001», ok", "born on «17-MAY-1943»",
]
NOT["birth"] = [
    "DOB: 13-FEB/2000", "DOB: 13-FeB-2000", "DOB: 13-Febr-2000", "DOB: 32-Feb-2000",
    "DOB: 13-Feb-200", "DOB: 13-Feb-2000a", "opened 13-Feb-2000", "DOB: 13.Feb.2000",
    "DOB: 13-Feb-20000",
]


def _birth_dmy(r):
    months = (oracle.MONTHS_LONG + " " + oracle.MONTHS_SHORT).split()
    month = r.choice(months)
    month = r.choice([month, month.title(), month.upper(), month.title(), month + "x", "Fbe"])
    sep = r.choice("--//")
    day = r.choice([str(r.randint(1, 31)), f"{r.randint(1, 9):02}", _d(r, 2), _d(r, 1), _d(r, 3)])
    year = _d(r, r.choice([4, 4, 2, 2, 3, 1, 5]))
    text = day + sep + month + r.choice([sep] * 8 + ["-", "/", ".", " "]) + year
    cue = r.choice(["born ", "DOB: ", "date of birth is ", "birthday, ", "bday=", "the day "])
    return _around(r, cue + r.choice(["", "", "on ", "x "]) + text)


MAKERS["birth"] = _birth_dmy


# -- 6: labels ------------------------------------------------------------------------------------

MATCHES["labels"] = [
    "member no. «4471203»", "member # «4471203»", "Member ID: «MB83856383»", "memberNo «4471203»",
    "Employee no.        «7307975»", "Emp # «EID29329814».", "Emp. no. «4471203»",
    "staff nbr «14531050»", "payroll num «14531050»", "badge «A1234»", "badge no. «12345»",
    "Loyalty customer no: «164760331»", "CUST ID «AC73534»", "Cust. #«4471203»",
    "STUDENT NO.        «41192066»", "client # «9458965»", "membership no «5872116»",
    "hospital number «417183»", "Hosp. no. «4471203»", "patient no: «3529904»",
    "subscriber number «81755507573»", "health no «4471203»", "Health Services Number «814562153»",
    "carecard number is «9141047827»", "care card # «9141047827»", "Chart: «226808370»",
    "chart # «97922507»", "chart number, which is «417183»", "HCN: «404044025»", "HSN «404044025»",
    "PHIN: «759 635 781»", "MCP #: «827335364449»", "NAM: «TREM 8553 0412»", "ULI: «404044025»",
    "ohip «4471203»", "dl «4471203»", "Dl «4471203»", "mrn «4471203»", "phn «4471203»",
    "mbi «4471203»", "PID|mrn=«4415123»|dob=2002", '"dl_number": "«094241463»"',
    "dl_no «12345678»", "dl no «12345678»", "ramq: «4471203»", "MRN «4471203»", "PPT «AB123456»",
    "Operator license no. «24574900»", "operator licence «24574900»", "licence no «24574900»",
    "License #: «24574900»", "certificate no. «4471203»", "DL# «12345678»", "dob x DL «12345678»",
    "Student ID: «XQ65L53»", "account «TZ42E68»", "member id «WDLABCD456XY»",
    "passport «AB123456»",
]
NOT["labels"] = [
    "order number 046454286", "invoice no. 20231107", "item no. 4471", "page no. 12",
    "room no. 4410", "unit number 12", "flight no. AC1182", "staff of 4000", "member since 2019",
    "student of the year 2021", "chart 3 of 12", "chart 4471203", "badge of honor",
    "client meeting 2024", "health and safety 2025", "memberno 4471203",
    "member noted 4471203", "member's no 4471203", "nam 12345", "ppt AB123456", "tracking #1Z999AA10123456784", "account TZXXE6X", "account AB1CX",
    "account TZ4XXXXXXXXXXXXX9", "born HOSPITAL_id = QRWIWXYZ", "account TZ42E6x", "account A1B2",
]
MATCHES["logins"] = [
    "User: «d.nowlin48»", "User: «l.ryczek»", "user=«ppauli49»", '"user": "«c.manela»"',
    "User: «emilie_martel»", '{"user": "«marmey49»"}', "user=«n.fordahl»", "logon «jbrown75»",
    "gamertag: «jmompoint63»", "handle = «maya»", "screen name: «maya»", "Pass: «Maple1808»",
    "pass = «hunter22»", "pw «hunter22»", "token: «284357e319f5»", "Bearer «d270f4048e49»",
    "secret «hunter22!»", "Client secret         «84a2be74d171»",
    "Temporary password: «jTzNwaPbpfVSnrfL»", "temp password «aAaAaaAaaaAAaaaA»",
    "password «abcdEfghij»", "token «x-abcdEfghijk»",
    "Temporary password: «aAaAaaAaaaAAaaaA»", "token: «kQzPwLmNoRtYs»", "password «AbCdefghij»",
    "password «abcdefghiJ»", "password «ABcdefghij»", "password «aBCDEFGHIJ»", "3-digit code «941»",
    "4-digit code is «1044»", "card code: «123»", "logon  «emp.smith»",
    "username: «hosp.ward»", "DL no. «12345678»", "- **Badge number«TZ42E68»é",
]
NOT["logins"] = [
    "User: Lisa Buck", '"user": "Javen Picard"', "user = JPicard9",
    "user d.nowlin48", "user guide: 2", "users: 12345", "pass 123456", "pass the salt",
    "password abcdefghijkl", "password ABCDEFGHIJKL", "password abcdEfghi",
    "password abcd-Efghij", "token of appreciation", "6-digit code 123456",
    "verification code 123456", "logon Monday", "x3-digit code 123",
    "Password Complexity", "Password Expiration", "API Key Authentication",
    "Temporary Password Notification", "password Abcdefghij", "token x-Abcdefghij",
    
]


def _labels3(r):
    """A new label of this round, a gap or an ending, and a value."""
    conditional = [label for _, kinds in oracle.CONDITIONAL.values()
                   for names in kinds.values() for label in names.split(", ")]
    new = conditional * 2 + [
        "nam", "mcp", "uli", "hsn", "hcn", "phin", "mbi", "phn", "mrn", "ppt", "dl", "badge",
        "operator license", "operator licence", "logon", "gamertag", "handle", "screen name",
        "pw", "token", "bearer", "secret", "client secret", "temporary password",
        "temp password", "3-digit code", "4-digit code", "card code", "account", "password",
    ]
    label = r.choice(new)
    word = r.choice([label, label.title(), label.upper(), label.title().replace(" ", ""),
                     label.replace(" ", ""), label.replace(" ", "_")])
    if r.random() < 0.1:
        word += r.choice([".", "s", "x", "'s", ". "])
    ending = r.choice(["", "", " no", " no.", " num", " nbr", " number", " id", " ID#", " #",
                       "#", "No", "ID", "_id", "-no", ".no", "no", " noted", " numbers", " idx",
                       "  no", ". no.", " nu"])
    gap = r.choice(["", " ", " ", ": ", ":", " = ", "=", " - ", ' "', '": "', "') : ", "*: ",
                    "   : ", " is ", " # ", "]: ", "** = "])
    value = r.choice([
        _d(r, r.choice([2, 3, 4, 5, 7, 9, 15])),
        _of(r, _UPPER + _DIGITS, r.choice([4, 5, 6, 7, 10, 16, 17])),
        _of(r, _UPPER, r.choice([2, 4])) + _d(r, 2) + _of(r, _UPPER, r.choice([1, 8])) + _d(r, 1),
        _of(r, string.ascii_letters, r.choice([5, 8, 9, 10, 11, 14])),
        _of(r, string.ascii_lowercase, r.choice([9, 10, 12])),
        _of(r, string.ascii_letters + "-_.!", r.choice([6, 12, 16])),
        "TZ42E68", "d.nowlin48", "maya",
    ])
    front = r.choice(["", "", "", "my ", "x", "the ", '{"', "- **"])
    behind = r.choice(["", "", "", ".", ",", "x", " ok", "-12", " AB1", "é"])
    return front + _near(r, word + ending + gap + value) + behind


MAKERS["labels"] = _labels3


# -- 7: account handles --------------------------------------------------------------------------

MATCHES["handle"] = [
    "«@maya_chen»", "it's «@devon_breen».", "(«@colgo»)", "[«@abc»]", '"«@abc»"', "'«@abc»'",
    "Instagram: «@loretta_burgess66»", "«@maya.chen» ok", "«@a.b.c»", "«@a1_»!",
    "«@example.com.au»", "«@maya.community»", "see «@Maya_Chen», then",
]
NOT["handle"] = [
    "maya@ 5pm", "@ 5pm", "@2x", "a@b", "@ab", "@a.b", "x@maya", "7@maya", "-@maya", "@@maya",
    "@_maya", "see @example.com", "mail @Example.CO.UK now", "@acme.org", "@maya.io.",
    "@a..bc", "#@maya",
]


def _handle(r):
    body = r.choice("abMZ7_") + "".join(
        r.choice(["a", "b", "z", "Q", "3", "_", ".", ".", ".com", ".net", ".Ca", ".co", ".uk",
                  ".community", ".org", ".us", "..", "-"]) for _ in range(r.choice(range(7))))
    front = r.choice(["", "", " ", " ", "(", "[", '"', "'", "x", "a ", "7", "-", ": ", "é", "."])
    behind = r.choice(["", "", ".", ". ", ",", ")", " ok", "é", "@b.com", ".com", "-x", "..com",
                       " 416-555-0199"])
    lead = r.choice(["", "", "", "password: ", "user: ", "pw ", "call 416-555-0199 ", "see "])
    return lead + front + "@" + body + behind


MAKERS["handle"] = _handle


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
                    # A long number and a code by its shape came in round 10.
                    self.assertEqual([s for s in oracle.find_spans(line)
                                      if s[2] not in ("edge", "phone", "number", "code")], [])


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
