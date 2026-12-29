"""Round 8 (docs/DETAILS.md), numbers and codes behind labels: the reference on hand-written cases,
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

CASES["code"] = [
    "«MRN-304417»", "«MED51830772»", "«EMP660213»", "«CUST70441298»", "«CUS-52261»",
    "«CID-660213»", "«ACCT-7720451938»", "«CERT-51830772»", "«LIC-K7720451»", "«HPBN-30441772»",
    "«BIO-6630441772»", "«POL660213»", "«EMP_51830»", "«EMP-A660213»", "ref («EMP660213»).",
    "x-«MRN-304417» y", "AB-«MRN-304417»", "file_«MRN-304417»", "«EMP660213»-«CUS-52261»",
    "«MED123456789012»", "see «MRN-304417»: ok", "«EMP660213» «CID-660213»",
    "MEDI9917", "CERT-2024", "BIO-204", "POLICY55120", "«LIC-AB77204»", "xEMP660213y",
    "EMP660213y", "1EMP660213", "EMP1234567890123", "emp660213x", "EMP--660213", "EMP 660213",
    "EMP-_660213", "EMP_A660213", "«MRN-30441»", "MRN-«4417720x»",
]
# An address of mail goes first.
CASES["code_email"] = ["«CUST70441298@example.com»", "«EMP660213.ab@example.org»"]

CASES["plural"] = [
    "Employee IDs: «K-30412»", "Policy numbers «HX-510338»", "License plates «4KLM882»",
    "api keys: «nZ1bY4sH8cUj»", "Customer Numbers «C-5183»", "SSNs «123456789»",
    "MRNs «A304417»", "Policy nos «518-3044»", "member nos «51830»", "patient IDs: «P-51830»",
    "employee numbers «E5183»", "Plates: «4KLM882»", "badge numbers «7183x»",
    "Account numbers are «0518-3077»", "vehicle identifiers «1HGCM82633A004352»",
    "the policy of employees 2019", "order numbers 046454286",
]

CASES["list"] = [
    # An item that ends in a label's word.
    "«EMP-731215», «K89047-EMPLOYEES», «51-342412» and «51/107979», ok",
    "Account Numbers: «N51830772041», «B30441772066»",
    "Member IDs «K51830772»; «K51830773»",
    "«MRN-304417», «G6630441»",
    "Employee IDs «EMP660213» and «R7720451»",
    "License plates «4KLM882» and «9PRT306»",
    "Employee ID: «K-30412», 2025-01-09",
    "«MRN-304417», 250GB",
    "Customer ID: «C-51830», Riverton",
    "Plate: «4KLM882», 2021 KIA",
    "Employee ID: «K-30412». «K-30413» is free",
    "Member ID «K51830», and «K51831», or «K51832» & «K51833» / «K51834» or «K51835»",
    "«MRN-304417», «EMP660213», «66304417», «51-830.77/20419»",
    "Member ID «K51830», 1234, K51832",
    "Member ID «K51830»,K51832", "Member ID «K51830» , K51832", "Member ID «K51830»  and K51832",
    "Member ID «K51830» and  K51832", "Member ID «K51830», And K51832",
    "Passport «X5183077», «Y5183078» and «Z5183079»",
    "VIN «1HGCM82633A004352», «1HGCM82633A004353»",
    "Tax ID «51-8307720», «518307720», «518-30-7720»",
    "SSN «123456789» and «987654321», 12345678",
    "Plate «4KLM882», «AB-1234», 9PRT 306",
    "Plate «4KLM882», «9PRT306», «M518-307», UNKNOWN",
    "Plate «4KLM882», K1, A1, A1",
    "Plate «4KLM882», «AB-1201», «AB-1202», «AB-1203», «AB-1204», «AB-1205», «AB-1206», «AB-1207»",
    "PIN «5183», 5184", "zip «51830», 51831",
    "SSN «123456789», «123456781», «123456782», «123456783», «123456784», «123456785», "
    "«123456786», «123456787»",
    "Member ID «K51830», «K51831», «K51832», «K51833», «K51834», «K51835», «K51836», «K51837», "
    "«K51838»",
    "Account «51830772» and «416-555-0199»", "«EMP660213», «CUS-52261», «K5183077»",
    "Unique ID: «KV3-PN518R-T2», «A51830»", "Customer «T770441», «T770442»",
]

CASES["role"] = [
    "employee «K-660213-D»", "Customer: «T770441-Rb»", "Patient «00518307»",
    "Clients «R5183077» and «R5183078»", "the customer with ID «BN-51830»",
    "a member with the identifier «66304417»", "STUDENT «S5183»", "subscribers «518307»",
    "user with identifier «AB1234»", "employee id «K-30412»", "Employee ID 5180",
    "customerID «K5183»", "member «5183071x»", "member #«T5183»", "patient: «A.5183»",
    "Customers 2022-2023 satisfaction report", "the member 401k plan", "client 365 portal",
    "student 1098-T form", "Customer: «Mara Ellingsen»", "patient D3 levels",
    "Employee of the Year 2023", "client k5183", "member 51830", "member A518",
    "member 5183a0772", "memberships 518307", "cusTomer 518307", "xemployee K5183",
    "with the ident 66304417", "with ID: ACCT«8181/Riverton»", "employeeID«41-832320»", "employeeNumber «E5183»",
    # A capital "S" behind a small letter starts the next part of a word: no plural.
    "employee id«S8U/41729»", "Our employee id«S8U/41729»,27-601550", "employee IDS: «K-30412»",
    # A year is not enough.
    "member FY2025 dues", "client CY2024 results", "customer R1904 opened", "member «A20-2025»",
    "customer «R7044» opened a ticket", "customer «R19044»", "employee «K-660213-D»",
    "member «FY20251»", "member «A2025-7044»", "member «202512»",
    # A numbered company is no value.
    "Client: 1048822 Ontario Inc. agrees", "the Customer, 2318855 Canada Ltd., shall",
    "Member 0734411 B.C. Ltd.", "Patient «00518307» was admitted",
    "customer «4471203», Halifax branch", "member «72345678901» Ontario",
    "member «5183071x» Ontario", "employee id «1048822» Ontario", "member «447128», «1048822» Ontario",
    "member «4471203»", "WITHtheId «72745595»", "with theId «66304417»", "with_the ID «66304417»",
]

CASES["plate"] = [
    "License Plate: «M518-3077-204-6»", "plate «66-304417-52»", "License plate «KR51830772»",
    "plate «AB 1234»", "plate A-1", "plate «AB12-CD»", "plate «1-ABC234»",
    "plate «ABCD-123456»", "plate «AB1-CD-EF-GH-IJ»", "plate «AB1-CD»-EFGHIJKL",
    "plate «AB12-CD34».", "plate «KR51830772»-1", "plate «KR518»",
    # With a hyphen, at least five letters and digits.
    "See Plate 12-B for the layout", "the base plate BP-4 shall be steel", "plate AB-12",
    "plate 1-2-3-4", "plate AB-1-2", "plate «1-2-3-4-X»", "plate «1-2-3-4-5»", "plate «AB-123»",
    "License plate: «AB-1234»", "plate «A-1234»", "plate «1-ABC23»", "plate «AB 12»",
    "plate «4KLM882», AB-12", "plate «4KLM882», «AB-123», «C-5183»", "plate 12-AB-cdefg",
    # A list of a fixed shape ends at the gap behind a label inside an item.
    "Plate: «A8BO1» and «B1-D-SMU-QI8QS-DL» / A5QVORLSTO",
    # A label inside a value.
    "plate «CUST-9953»", "plate «ZNKH-PW6»", "plate «J8-CSFG»-E7DL9LB", "plate DL-B0KFFJ-FX76D", "plate «2JE-4M-6V1PW»-2RMO", "plates «AB1-9953», «EMP-8127»",
    "plate «4KLM882», «AB1-CD-EF-GH», «M518-3077-204-6»", "plate «4KLM882», AB1 CD2, 9PRT306",
    "plate 4 of 12", "License Plate: UNKNOWN", "plate AB-CD", "plate ABCDE-1234",
    "plate A1-BCDEFGH", "plate AB1-CDx", "plate «KR518307720»", "plate KR5183077204x",
    "plate AB1 CDEFG",
]

CASES["label"] = [
    "Biometric Identifier: «R66304417720»", "Device ID: «7c1e4f9a2b6d8e05»",
    "Unique ID: «KV3-PN518R-T2»", "unique identifiers «ABC-DEF-1»", "biometric id «51830772»",
    "device identifier «1234-5678»", "Device ID: none", "Unique ID 2023",
    "device identifier pending", "Device ID: AB-123", "Device ID: abcdefgh-ij",
    "Vehicle ID «1HGCM82633A004352»", "vehicle id 518307",
]

CASES["tax"] = [
    "Tax ID: «51830772041»", "TIN «51830772»", "Tax ID «518307720»", "Tax ID «5183077204»",
    "EIN «51-8307720»", "ITIN «518-30-7720»", "Tax ID 7720451", "Tax ID «518307720412»",
    "TIN 51830772x",
]

CASES["such"] = [
    "an API key such as «nZ1bY4sH8cUjtR9wQxV3»", "a password, such as «Cedar#7741»,",
    "passwords such as these", "account numbers such as «51830772»",
]

_DIGITS = "0123456789"
_UP = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_PREFIXES = "MRN MED EMP CUST CUS CID ACCT CERT LIC HPBN BIO POL".split()


def _d(r, n):
    return "".join(r.choice(_DIGITS) for _ in range(n))


def _chars(r, pool, n):
    return "".join(r.choice(pool) for _ in range(n))


def _code(r):
    head = r.choice(_PREFIXES + ["MEDI", "PO", "Emp", "XEMP"])
    sep = r.choice(["", "", "-", "-", "_", "-A", "-K", "-AB", "_B", " ", "--", "."])
    digits = _d(r, r.choice([3, 4, 5, 5, 6, 8, 10, 11, 12, 13, 14]))
    front = r.choice(["", "", "", "x", "7", "-", "_", "(", "no ", "MRN ", "a@b.com "])
    back = r.choice(["", "", "", "x", "A", ".", ",", "-", "-AB", "@example.com", " 4"])
    return front + head + sep + digits + back


_SEPS = [", ", ", ", "; ", " and ", " or ", ", and ", ", or ", " & ", " / ", " ", ",", ". ",
         " And ", "  and ", " - ", "/", ", and  ", " and, "]


def _token(r):
    kind = r.randrange(9)
    if kind == 0:
        return "K" + _d(r, r.choice([3, 4, 5, 6]))
    if kind == 1:
        return _d(r, r.choice([4, 5, 6, 8, 9, 10]))
    if kind == 2:
        return r.choice(["and", "or", "250GB", "2025-01-09", "Riverton", "none", "A1", "and2"])
    if kind == 3:
        return _chars(r, _UP, 2) + "-" + _d(r, r.choice([4, 5])) + r.choice(["", ".7", "/22", "x"])
    if kind == 4:
        return r.choice(_PREFIXES) + r.choice(["", "-"]) + _d(r, r.choice([4, 5, 6]))
    if kind == 5:
        return r.choice(["416-555-0199", "a@b.com", "4111111111111111", "123-45-6789",
                         "1HGCM82633A004352", "M5V 2T6"])
    if kind == 6:
        return _d(r, 2) + r.choice("-./") + _d(r, r.choice([4, 5, 7])) + r.choice(["", "-AB"])
    if kind == 7:
        return r.choice("abKZ") + _d(r, 2) + r.choice("-./") + _d(r, 5)
    return _chars(r, _UP + _DIGITS, r.choice([5, 6, 7, 8]))


_LIST_LABELS = ["Employee ID:", "Member IDs", "Account Numbers:", "account", "customer number",
                "Customer", "patients", "Unique ID:", "Device IDs", "mrn", "Policy no.",
                "Passport numbers", "VIN", "License plates", "plate", "Tax ID", "SSNs", "SIN",
                "routing", "badge", "employee with ID", "x", "", "password", "PIN", "zip"]


def _plate(r):
    kind = r.randrange(7)
    if kind == 0:
        return _chars(r, _UP + _DIGITS, r.choice([4, 5, 6, 8, 9, 10, 11]))
    if kind == 1:
        return (_chars(r, _UP + _DIGITS, r.choice([1, 2, 3, 4, 5])) + " "
                + _chars(r, _UP + _DIGITS, r.choice([1, 2, 3, 4, 5])))
    if kind == 2:
        return r.choice(["UNKNOWN", "4 of 12", "AB-CD", "none", "ab-1234", "AB1-cd"])
    sizes = [r.choice([1, 1, 2, 3, 4, 5])]
    sizes += [r.choice([1, 2, 3, 4, 5, 6, 7]) for _ in range(r.choice([1, 1, 2, 3, 4]))]
    pool = r.choice([_UP + _DIGITS, _DIGITS, _UP, _UP * 3 + _DIGITS])
    return "-".join(_chars(r, pool, n) for n in sizes) + r.choice(["", "", "", "x", "-", "-x"])


def _value_of(r, label):
    if "plate" in label.lower():
        return _plate(r) if r.random() < 0.7 else _token(r)
    if "Passport" in label:
        return r.choice(["X", "", "XY", "XYZ"]) + _d(r, r.choice([4, 5, 7, 9, 10]))
    if label == "VIN":
        return r.choice(["1HGCM82633A00435", "2FTRX18W1XCA0123"]) + r.choice(["2", "22", ""])
    if label in ("Tax ID",):
        return r.choice([_d(r, r.choice([7, 8, 9, 10, 11, 12])), _d(r, 2) + "-" + _d(r, 7),
                         _d(r, 3) + "-" + _d(r, 2) + "-" + _d(r, 4)])
    if label in ("SSNs", "SIN", "routing"):
        return _d(r, r.choice([8, 9, 9, 9, 10]))
    return _token(r)


def _list(r):
    label = r.choice(_LIST_LABELS)
    out = r.choice(["", "", "x ", "(", "call 416-555-0199, "]) + label + r.choice([" ", " ", ": "])
    out += _value_of(r, label)
    for _ in range(r.choice([0, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8])):
        out += r.choice(_SEPS) + (_value_of(r, label) if r.random() < 0.8 else _token(r))
    return out + r.choice(["", "", ".", ",", " and more", " x", ")"])


_ROLES = ["employee", "Employee", "EMPLOYEES", "customer", "Customers", "client", "clients",
          "member", "members", "patient", "patients", "student", "students", "subscriber",
          "subscribers", "with id", "with the ID", "with identifier", "with the identifier",
          "With ID", "employeeID", "customerId", "membership", "with_id", "employee id",
          "customer number", "patient no.", "member #"]
_GAPS = [" ", " ", " ", ": ", "", " is ", " - ", " (", " #", ", ", " such as ", "'s ", "=", " the "]


def _role_value(r):
    kind = r.randrange(5)
    if kind == 0:
        year = r.choice(["", "", "19", "20"])
        return (r.choice(["A", "B", "K", "R", "a", "z", "FY", "CY"]) + r.choice(["", "-"]) + year
                + _d(r, r.choice([2, 3, 4, 5, 6])))
    if kind == 1:
        return (_d(r, r.choice([3, 4, 5, 6, 7, 8, 10, 11]))
                + r.choice(["", "", "", "a", "-A", ".2", "/7", " Ontario Inc.", " B.C. Ltd.",
                            " was", " X", " ID", " MRN-304417"]))
    if kind == 2:
        return r.choice(["401k", "365", "1098-T", "D3", "2022-2023", "Mara Ellingsen", "2023",
                         "K-660213-D", "T770441-Rb", "A1B2", "Room 12"])
    if kind == 3:
        return (r.choice(_UP) + _chars(r, _UP + _DIGITS, 2) + r.choice("-./ ")
                + _d(r, r.choice([3, 4, 5])))
    return _d(r, 2) + r.choice("-./ ") + _d(r, r.choice([4, 6]))


def _role(r):
    out = r.choice(["", "", "the ", "a ", "x", "Our "]) + r.choice(_ROLES) + r.choice(_GAPS)
    out += _role_value(r)
    for _ in range(r.choice([0, 0, 0, 1, 2])):
        out += r.choice(_SEPS) + _role_value(r)
    return out + r.choice(["", "", ".", " report", ", ok", " plan"])


def _plates(r):
    label = r.choice(["plate", "Plate:", "License Plate:", "license plates", "PLATE #", "plate is"])
    out = label + " " + _plate(r)
    for _ in range(r.choice([0, 0, 0, 1, 2])):
        out += r.choice(_SEPS) + _plate(r)
    return out + r.choice(["", "", ".", " x", ", 2021 KIA"])


_LABELS = ["biometric identifier", "Biometric ID:", "unique identifier", "Unique IDs",
           "device identifier", "Device ID:", "vehicle id", "Vehicle IDs:", "tax id", "TIN",
           "EINs", "api keys", "password such as", "secret keys", "policy nos.", "transit nos",
           "employee ids", "license numbers", "identifiers", "ssn", "mrns", "account ids"]


def _label(r):
    label = r.choice(_LABELS)
    kind = r.randrange(4)
    if kind == 0:
        value = "-".join(_chars(r, _UP + "abcdef" + _DIGITS * 2, r.choice([1, 2, 4, 6, 8]))
                         for _ in range(r.choice([1, 1, 2, 3])))
    elif kind == 1:
        value = _d(r, r.choice([3, 5, 7, 8, 9, 10, 11, 12, 15]))
    elif kind == 2:
        value = r.choice(["1HGCM82633A004352", "none", "pending", "2023", "nZ1bY4sH8cUj",
                          "Cedar#7741", "51-8307720", "518-30-7720", "such", "these"])
    else:
        value = _token(r)
    out = r.choice(["", "", "a ", "x"]) + label + r.choice(_GAPS) + value
    for _ in range(r.choice([0, 0, 0, 1, 2])):
        out += r.choice(_SEPS) + _token(r)
    return out + r.choice(["", ".", " ok"])


def _codes(r):
    out = _code(r)
    for _ in range(r.choice([0, 1, 1, 2, 3, 5, 8])):
        out += r.choice(_SEPS) + (_code(r) if r.random() < 0.3 else _token(r))
    return out


MAKERS["code"] = _code
MAKERS["codes"] = _codes
MAKERS["list"] = _list
MAKERS["role"] = _role
MAKERS["plates"] = _plates
MAKERS["label"] = _label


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

    def test_kinds(self):
        for code, kind in (("MRN-304417", "health"), ("MED51830772", "health"),
                           ("HPBN-30441772", "health"), ("POL660213", "health"),
                           ("EMP660213", "id"), ("CUST70441298", "id"), ("CUS-52261", "id"),
                           ("CID-660213", "id"), ("BIO-6630441772", "id"),
                           ("ACCT-7720451938", "account"), ("CERT-51830772", "licence"),
                           ("LIC-K7720451", "licence")):
            with self.subTest(code=code):
                self.assertEqual(oracle.find_spans(code), [(0, len(code), kind)])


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
            lines += [make(r) + r.choice([" ", ", ", "-", "; ", " and "]) + make(r)
                      for _ in range(1500)]
            self.check(lines, item)


if __name__ == "__main__":
    unittest.main()
