"""The built font against the reference for the details of round 2: extensions, ZIP codes,
cards, numbers that explain themselves and labelled values.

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


# -- lines ----------------------------------------------------------------------------------

_DIGITS = string.digits
_UPPER = string.ascii_uppercase
_CAP = _UPPER + _DIGITS
_ALNUM = string.ascii_letters + _DIGITS
_PRINTABLE = "".join(map(chr, range(33, 127)))
_VIN = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"


def _of(r, alphabet, n):
    return "".join(r.choice(alphabet) for _ in range(n))


def _d(r, n):
    return _of(r, _DIGITS, n)


def _case(r, word):
    x = r.random()
    if x < 0.6:
        return word
    if x < 0.7:
        return word.upper()
    if x < 0.82:
        return word.title()
    if x < 0.92:
        return "".join(c.upper() if r.random() < 0.5 else c for c in word)
    return word[:1].upper() + word[1:]


def _card(r):
    head = r.choice(["62" + _d(r, 2), "64" + r.choice("3456789") + _d(r, 1),
                     "30" + r.choice("012345678") + _d(r, 1), "3" + r.choice("689") + _d(r, 2),
                     "4" + _d(r, 3), "34" + _d(r, 2), "2" + _d(r, 3), "63" + _d(r, 2)])
    sizes = r.choice([[4, 4, 4, 4], [4, 6, 4], [4, 6, 4], [4, 6, 5], [4, 4, 4, 3], [4, 6, 3],
                      [4, 4, 4, 4, 2], [4, 6, 4, 3]])
    sep = r.choice(["", "-", " ", " "])
    body = sep.join([head] + [_d(r, n) for n in sizes[1:]])
    return r.choice(["", "", "x", "card "]) + body + r.choice(["", "", "a", " 12", "-5", "."])


def _phone(r):
    a, b, c = r.choice("23456789") + _d(r, 2), _d(r, 3), _d(r, 4)
    return r.choice([
        f"{a}-{b}-{c}", f"({a}) {b}-{c}", f"{a}.{b}.{c}", f"{a} {b} {c}", f"{a}{b}{c}",
        f"+1 ({a}) {b}-{c}", f"1-{a}-{b}-{c}", f"+1{a}{b}{c}", f"+1 {a} {b} {c}",
        f"{a}-{b}-{c[:3]}", f"x{a}-{b}-{c}", f"5x{a}{b}{c}", f"+44 20 {_d(r, 4)} {_d(r, 4)}",
    ])


def _extension(r):
    word = r.choice(["x", "x", "ext", "ext.", "extension", "X", "Ext", "EXT.", "Extension",
                     "eXt", "extn", "ex", "xt", "x.", "extensions"])
    before = r.choice(["", "", " ", " ", ", ", ",", "  ", ",  ", " - ", "."])
    sep = r.choice(["", "", ".", " ", " ", ": ", "#", ": #", " . ", "  ", "..", "-"])
    number = _d(r, r.choice([1, 2, 3, 4, 5, 6, 7, 8]))
    return before + word + sep + number + r.choice(["", "", "", "a", ".", "-5", " 12", ")"])


def _call(r):
    return r.choice(["", "Call ", "Tel: "]) + _phone(r) + _extension(r)


def _zip(r):
    code = r.choice(list(oracle.STATES))
    full, ranges = oracle.STATES[code]
    full = full or code
    name = r.choice([code, code, full, full.upper(), code.lower(), full.lower(), "X" + code,
                     "x" + code, "The " + code, "A" + full, full[:-1]])
    prefix = r.choice(oracle.zip_prefixes(ranges) + [_d(r, 2), _d(r, 2)])
    number = prefix + _d(r, r.choice([3, 3, 3, 3, 2, 4]))
    if r.random() < 0.3:
        number += "-" + _d(r, r.choice([4, 4, 4, 3, 5]))
    between = r.choice([" ", " ", ", ", ", ", ",", "  ", ",  ", " ,", " - ", ": "])
    front = r.choice(["", "", "Kent, ", "in ", "12 Elm St, Dover, "])
    return front + name + between + number + r.choice(["", "", ".", " USA", "x", "-1", " 12"])


def _mac(r):
    sep = r.choice([":", "-", ":"])
    hexa = _DIGITS + "abcdefABCDEF"
    out = ""
    for i in range(r.choice([6, 6, 6, 5, 7, 8])):
        if i:
            out += sep if r.random() < 0.93 else r.choice([":", "-", ".", " "])
        out += _of(r, r.choice([hexa, hexa, _DIGITS, hexa + "g"]),
                   r.choice([2, 2, 2, 2, 2, 2, 2, 1, 3]))
    front = r.choice(["", "", "MAC ", "x", "a:", "zz:", "-"])
    return front + out + r.choice(["", "", ":", "-", ".", ":z", ":1", "x"])


def _vehicle(r):
    body = _of(r, r.choice([_VIN, _VIN, _DIGITS, _DIGITS + "A"]), 12)
    if r.random() < 0.2:
        chars = list("0" * 12)
        chars[r.randrange(12)] = r.choice("ABIOQ")
        body = "".join(chars)
    number = body + _d(r, r.choice([5, 5, 5, 4, 6]))
    if r.random() < 0.1:
        number = number.lower()
    if r.random() < 0.08:
        number = number[:3] + r.choice("IOQ") + number[4:]
    front = r.choice(["", "", "x", "VIN ", "VIN: ", "vehicle identification number (VIN): "])
    return front + number + r.choice(["", "", ".", "x", "-2", " 7"])


def _formed(r):
    """Medicare and business numbers."""
    if r.random() < 0.5:
        number = (r.choice(_DIGITS) + _of(r, _UPPER, 1) + _of(r, _CAP, 1) + _d(r, 1) + "-"
                  + _of(r, _UPPER, 1) + _of(r, _CAP, 1) + _d(r, 1) + "-" + _of(r, _UPPER, 2)
                  + _d(r, 2))
        if r.random() < 0.2:
            i = r.randrange(len(number))
            number = number[:i] + r.choice("a0A- ") + number[i + 1:]
    else:
        number = (_d(r, r.choice([9, 9, 9, 8, 10])) + r.choice(["", " ", " ", "  ", "-"])
                  + r.choice(["RT", "RC", "RP", "RM", "RR", "RZ", "RX", "rt"])
                  + _d(r, r.choice([4, 4, 4, 3, 5])))
    front = r.choice(["", "", "x", "id ", "health card ", "BN ", "tax id: "])
    return front + number + r.choice(["", "", ".", "x", "-2", " 7"])


_LABELS = [(shape, label) for shape, kinds in oracle.LABELS.items()
           for labels in kinds.values() for label in labels.split(", ")]


def _label(r):
    shape, label = r.choice(_LABELS)
    out = ""
    for i, word in enumerate(label.split()):
        if i:
            if r.random() < 0.06:
                out += r.choice(["'s", "’s", "'S", "'t", "'ss"])
            out += r.choice([" "] * 6 + ["_", "-", "", "", "  ", "."])
        out += _case(r, word) if not i or r.random() > 0.15 else word.title()
    if r.random() < 0.08:
        out = r.choice(["x", "my", "a1", "_", "9", "("]) + out
    if r.random() < 0.08:
        out += r.choice(["s", "x", "1", "_", "ID", "Number", "No"])
    return shape, out


def _gap(r):
    words = oracle.GAP_WORDS.split()
    out = ""
    for _ in range(r.choice([0, 1, 1, 1, 1, 2, 2, 3, 4])):
        x = r.random()
        if x < 0.35:
            out += r.choice([" ", " ", ": ", ": ", " = ", "=", ":", "#", " # ", " - ", "(", ") ",
                             "[", "] ", '"', "'", "*", "**", ": **", "**: ", "_", "|", ", "])
        elif x < 0.85:
            word = _case(r, r.choice(words))
            if r.random() < 0.2:
                word += "."
            out += r.choice([" ", " ", " ", "-", "_", ""]) + word
        else:
            out += r.choice([". ", " .", " the", " for ", " it ", " / ", "/", ".", "?", "!", "+",
                             "$", " isnt "])
    if r.random() < 0.8 and not out.endswith((" ", ":", "=", "#")):
        out += r.choice([" ", " ", ": "])
    return out


def _value(r, shape):
    """A value of the label's shape or, one time in five, of another; often a little wrong."""
    if r.random() < 0.2:
        shape = r.choice(list(oracle.LABELS))
    if shape in ("d9", "d3", "cvv", "pin"):
        return _d(r, r.choice({"d9": [9, 9, 8, 10], "d3": [3, 3, 2, 4], "cvv": [3, 4, 2, 5],
                               "pin": [4, 5, 6, 7, 8, 3, 9]}[shape]))
    if shape in ("transit", "zip"):
        tail = 4 if shape == "zip" else 3
        number = _d(r, r.choice([5, 5, 5, 4, 6]))
        if r.random() < 0.6:
            number += "-" + _d(r, r.choice([tail, tail, tail, tail - 1, tail + 1]))
        return number
    if shape == "tax":
        return r.choice([_d(r, 2) + "-" + _d(r, 7), _d(r, 9),
                         _d(r, 3) + "-" + _d(r, 2) + "-" + _d(r, 4), _d(r, 2) + "-" + _d(r, 6),
                         _d(r, 8), _d(r, 3) + " " + _d(r, 2) + " " + _d(r, 4)])
    if shape == "passport":
        number = _of(r, _UPPER, r.choice([0, 1, 2, 3])) + _d(r, r.choice([4, 5, 6, 7, 8, 9, 10]))
        return number.lower() if r.random() < 0.1 else number
    if shape == "plate":
        if r.random() < 0.2:
            return _of(r, r.choice([_CAP, _UPPER]), r.choice([4, 5, 6, 7, 8, 9]))
        groups = [_of(r, r.choice([_CAP, _CAP, _UPPER, _DIGITS]), r.choice([1, 2, 3, 4, 5, 2, 3]))
                  for _ in range(r.choice([1, 2, 2, 2, 3, 4]))]
        return groups[0] + "".join(r.choice([" ", " ", "-", "-", "  "]) + g for g in groups[1:])
    if shape == "vin":
        return _of(r, r.choice([_VIN, _VIN, _CAP, _UPPER]), r.choice([17, 17, 17, 16, 18]))
    if shape == "id":
        parts = [_of(r, r.choice([_DIGITS, _DIGITS, _CAP, _ALNUM, _UPPER]),
                     r.choice([1, 2, 3, 4, 5, 6, 8])) for _ in range(r.choice([1, 1, 2, 2, 3, 4]))]
        seps = ["-", "-", "-", "/", ".", " ", " ", "--", "_"]
        return parts[0] + "".join(r.choice(seps) + p for p in parts[1:])
    if shape in ("word", "screen"):
        parts = [_of(r, r.choice([string.ascii_letters, string.ascii_lowercase, _ALNUM]),
                     r.choice([1, 2, 3, 4, 6])) for _ in range(r.choice([1, 1, 2, 2, 3]))]
        seps = [".", ".", "_", "-", "-", "__", "._-", "..--", "@", " "]
        return parts[0] + "".join(r.choice(seps) + p for p in parts[1:])
    alphabet = r.choice([_PRINTABLE, _ALNUM + "!@#$", string.ascii_letters,
                         string.ascii_letters + ".,;)\"'", _ALNUM])
    secret = _of(r, alphabet, r.choice([1, 4, 5, 6, 7, 8, 10, 14, 30]))
    if r.random() < 0.3:
        secret += r.choice([".", ",", ")", '"', "..", ";)", "...", "?", "!"])
    return secret


def _labelled(r):
    shape, label = _label(r)
    front = r.choice(["", "", "", "My ", "the ", "His ", "- **"])
    behind = r.choice(["", "", "", ".", ",", " and more", "-x", "x", " 12", " AB", " ab", "!"])
    return front + label + _gap(r) + _value(r, shape) + behind


def _nested(r):
    """A label inside a value, two labels, or a value of an earlier kind behind a label."""
    shape, first = _label(r)
    other_shape, second = _label(r)
    value = r.choice([
        second.replace(" ", "-") + r.choice(["-", ":", "#", "-no-", "_is_"]) + _value(r, shape),
        _value(r, shape) + "-" + second.replace(" ", ""),
        second + _gap(r) + _value(r, other_shape),
        _value(r, "id") + " " + second + " " + _value(r, other_shape),
    ])
    other = r.choice([_card(r), _call(r), _mac(r), _vehicle(r), "john.doe@ex.com", "123-45-6789",
                      "046 454 286", "192.168.0.1", "born 3/4/1990", "12 Elm Street", "K1A 0B1",
                      "Austin, TX 78701"])
    return r.choice([
        first + _gap(r) + value,
        first + _gap(r) + other,
        first + " " + second + _gap(r) + _value(r, other_shape),
        other + " " + first + _gap(r) + _value(r, shape),
        first + _gap(r) + _value(r, shape) + r.choice([" ", "-", "_", "."]) + other,
        value + " " + other,
    ])


KINDS = {"card": _card, "extension": _call, "zip": _zip, "mac": _mac, "vin": _vehicle,
         "formed": _formed, "labelled": _labelled, "nested": _nested}


def lines(r, kind, n):
    """Made lines of a kind, some with a second kind behind or a name around."""
    out = []
    for _ in range(n):
        line = KINDS[kind](r)
        x = r.random()
        if x < 0.1:
            line += r.choice([" ", ", ", "; ", " and "]) + KINDS[r.choice(list(KINDS))](r)
        elif x < 0.14:
            line = r.choice(["Sarah Johnson ", "Dear John, "]) + line
        out.append(line)
    return out


class Round2DifferentialTest(unittest.TestCase):
    def check(self, shaper):
        for kind in KINDS:
            made = lines(random.Random(kind), kind, 1500)
            got = font_mask(made, PATHS["ttf"], shaper)
            bad = [(line, g, oracle.mask(line)) for line, g in zip(made, got)
                   if g != oracle.mask(line)]
            with self.subTest(kind=kind):
                self.assertEqual(bad[:3], [], f"{len(bad)} mismatches")

    def test_ot(self):
        self.check("ot")

    @unittest.skipUnless(HAS_CORETEXT, "hb-shape has no coretext shaper")
    def test_coretext(self):
        self.check("coretext")


if __name__ == "__main__":
    unittest.main()
