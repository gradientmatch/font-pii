"""The built font against the reference for birth dates, IP addresses, street addresses,
postal codes and grouped card numbers."""
import random
import string
import tempfile
import unittest
from pathlib import Path

from pii_font import build, names, oracle
from pii_font.shape import font_mask
from test_font import HAS_CORETEXT, ITEMS, _card, expected_mask
from test_names_font import Words
from test_oracle import MORE, NOT_MORE, _split_marks

_tmp = None
PATHS = {}
MODEL = None


def setUpModule():
    global _tmp, MODEL
    _tmp = tempfile.TemporaryDirectory()
    PATHS.update(build.build(Path(_tmp.name) / "a"))
    MODEL = names.Model.load()


def tearDownModule():
    _tmp.cleanup()


def _digits(rng, n):
    return "".join(rng.choice("0123456789") for _ in range(n))


def _case(rng, word):
    roll = rng.random()
    if roll < 0.55:
        return word
    if roll < 0.75:
        return word.lower()
    if roll < 0.85:
        return word.upper()
    if roll < 0.92:
        return word[:1].upper() + word[1:]
    return "".join(c.upper() if rng.random() < 0.5 else c.lower() for c in word)


def _sep(rng, usual=" "):
    if rng.random() < 0.85:
        return usual
    return rng.choice(["", " ", "  ", "-", ".", ". ", ", ", "/", "_", "'", ":"])


# -- birth dates ---------------------------------------------------------------

_CUES = ["born", "birth", "birthdate", "birthday", "dateofbirth", "dob", "d.o.b", "d.o.b.",
         "bday", "date of birth", "date_of_birth", "birth-date", "D.O.B."]
_NOT_CUES = ["borne", "births", "dobs", "newborn", "d.o.c", "d o b", "bd", "stubborn"]
_MONTHS = (oracle.MONTHS_LONG + " " + oracle.MONTHS_SHORT).split()
_FILL = ["is", "on", "the", "of", "my", "a", "very", "cold", "day", "date", "was", "-", "(", "x",
         "Ann", "Lee", "O'Neil", "Côté", "to", "T"]


def _day(rng):
    day = rng.choice([str(rng.randint(1, 31)), f"0{rng.randint(1, 9)}", _digits(rng, 1),
                      _digits(rng, 2), _digits(rng, 3)])
    if rng.random() < 0.25:
        day += rng.choice(["st", "nd", "rd", "th", "TH", "x", "tha"])
    return day


def _month_number(rng):
    return rng.choice([str(rng.randint(1, 12)), f"{rng.randint(1, 12):02d}",
                       str(rng.randint(13, 31)), "00", "0", _digits(rng, 2)])


def _year(rng):
    return rng.choice([_digits(rng, 4)] * 4 + [_digits(rng, 2), _digits(rng, 3),
                                               _digits(rng, 5), _digits(rng, 1)])


def _date(rng):
    kind = rng.randrange(6)
    s = rng.choice("-/.")
    s2 = s if rng.random() < 0.85 else rng.choice("-/. ")
    month = _case(rng, rng.choice(_MONTHS))
    dot = rng.choice(["", "", "."])
    comma = rng.choice(["", "", ",", ", "])
    if kind == 0:
        text = _year(rng) + s + _month_number(rng) + s2 + _day(rng)
    elif kind == 1:
        text = _month_number(rng) + s + _day(rng) + s2 + _year(rng)
    elif kind == 2:
        text = month + dot + _sep(rng) + _day(rng)
        if rng.random() < 0.6:
            text += comma + " " + _year(rng)
    elif kind == 3:
        text = _day(rng) + rng.choice([" ", " of ", " "]) + month + dot
        if rng.random() < 0.6:
            text += comma + " " + _year(rng)
    elif kind == 4:
        text = month + dot + rng.choice(["", " ", "-"])
    else:
        text = rng.choice([_year(rng), _day(rng), _digits(rng, 4) + s + _digits(rng, 1) + s])
    if rng.random() < 0.1:
        text += rng.choice(["T10:00", "T1", "Tx", "a", "-1", "/2", ".5", ":00"])
    return text


def _birth(rng):
    cue = _case(rng, rng.choice(_CUES if rng.random() < 0.88 else _NOT_CUES))
    between = "".join(
        rng.choice([" ", " ", ": ", " ", "-", "  ", ", ", ". ", "? ", "; "]) + rng.choice(_FILL)
        for _ in range(rng.choice([0, 0, 1, 1, 2, 3, 4, 5, 6, 7])))
    gap = rng.choice([" ", " ", ": ", " - ", "=", ":", "", ". ", ".", " (", "\u00a0"])
    text = cue + between + gap + _date(rng)
    if rng.random() < 0.15:
        text += rng.choice([" and ", ", ", " or ", " "]) + _date(rng)
    return text


def _birth_cut(rng):
    """A birth date that the text ends in the middle of."""
    text = _birth(rng)
    return text[:rng.randint(max(1, len(text) - 8), len(text))]


# -- IP addresses --------------------------------------------------------------

def _octet(rng):
    return rng.choice([str(rng.randint(0, 255))] * 8
                      + [str(rng.randint(256, 999)), f"0{rng.randint(0, 99)}", _digits(rng, 4),
                         "0", "255", "250", "199", "200", "260"])


def _ipv4(rng):
    parts = [_octet(rng) for _ in range(rng.choice([4] * 10 + [3, 5]))]
    text = ".".join(parts)
    if rng.random() < 0.15:
        at = rng.randrange(len(text))
        text = text[:at] + rng.choice("., -:a") + text[at + 1:]
    return text


def _group(rng):
    alphabet = "0123456789abcdefABCDEF"
    if rng.random() < 0.06:
        alphabet += "gxzé"
    length = rng.choice([1, 2, 3, 4, 4, 4, 4]) if rng.random() < 0.95 else rng.choice([5, 6])
    text = "".join(rng.choice(alphabet) for _ in range(length))
    if rng.random() < 0.15:
        text = "".join(rng.choice("abcdef") for _ in range(length))  # no digit at all
    return text


def _ipv6(rng):
    if rng.random() < 0.45:
        groups = [_group(rng) for _ in range(rng.choice([8] * 8 + [7, 9, 6]))]
        return ":".join(groups)
    left = [_group(rng) for _ in range(rng.randint(0, 5))]
    right = [_group(rng) for _ in range(rng.randint(0, 5))]
    text = ":".join(left) + "::" + ":".join(right)
    if rng.random() < 0.1:  # an IPv4 tail, or nearly one
        text += "".join("." + _octet(rng) for _ in range(rng.choice([1, 2, 3, 3, 3, 4])))
    if rng.random() < 0.08:
        text = text.replace(":", "::", 1) if "::" not in text else text + rng.choice([":", "::1"])
    return text


# -- postal codes --------------------------------------------------------------

def _postal(rng):
    def letter(allowed):
        c = rng.choice(allowed if rng.random() < 0.88 else string.ascii_uppercase + "é")
        return c.lower() if rng.random() < 0.3 else c

    text = (letter(oracle._P1) + _digits(rng, 1) + letter(oracle._P2)
            + rng.choice([" ", " ", "", "", "-", "  "])
            + _digits(rng, 1) + letter(oracle._P2) + _digits(rng, 1))
    if rng.random() < 0.3:
        text = text.upper()
    if rng.random() < 0.08:
        text = text[:rng.randrange(1, len(text))]
    return text


# -- addresses -----------------------------------------------------------------

_TYPES = oracle.STREET_TYPES.split()
_SHORT = oracle.STREET_SHORT.split()
_DIRS = oracle.DIRECTIONS.split()
_NAMES = ["Main", "Oak", "King", "Elm", "24th", "1st", "3RD", "2nd", "St.", "Côté", "O'Neil",
          "Saint-Jean", "of", "the", "Gate", "Sun", "Highway", "North", "West", "Park", "May",
          "J", "A", "McGill", "de", "La", "5", "12b", "Ann", "Bay", "County", "Apt", "Box", "PO",
          "Unit", "born", "March", "Stop", "Streetcar", "St", "Ave"]


def _house(rng):
    number = _digits(rng, rng.choice([1, 2, 2, 3, 3, 4, 5, 6, 7]))
    roll = rng.random()
    if roll < 0.04:
        number += "-" + _digits(rng, rng.randint(1, 4))
    elif roll < 0.07:
        number += "/" + _digits(rng, rng.randint(1, 3))
    elif roll < 0.10:
        number += " 1/2"
    elif roll < 0.14:
        number += rng.choice(["A", "b", "B", "th", "st", "x1", "AB"])
    elif roll < 0.18:
        number = rng.choice(["$", "#", "1.", "1,", "2-", "3/", "4:", "v", "v ", "(", "-"]) + number
    return number + rng.choice([" "] * 10 + [", ", ",", "  ", "-", ""])


def _direction(rng):
    word = rng.choice(_DIRS)
    if rng.random() < 0.1:
        word = _case(rng, word)
    return word + rng.choice(["", "", "", "."])


def _type(rng):
    word = rng.choice(_TYPES if rng.random() < 0.4 else _SHORT + ["Street", "Road", "Drive"])
    return _case(rng, word) if rng.random() < 0.35 else word


def _name(rng):
    word = rng.choice(_NAMES)
    return _case(rng, word) if rng.random() < 0.12 else word


def _unit(rng):
    word = _case(rng, rng.choice("apt apartment unit suite ste floor".split()).capitalize())
    number = rng.choice([_digits(rng, rng.randint(1, 7)), _digits(rng, 2) + rng.choice("AbC"),
                         rng.choice("ABCab"), "12BC"])
    mark = rng.choice([" ", " ", " ", ". ", " #", " # ", "-"])
    return rng.choice([
        f", {word}{mark}{number}", f" {word}{mark}{number}", f", #{number}", f" # {number}",
        f". {word}{mark}{number}", f"., #{number}",
    ])


def _street(rng):
    kind = rng.randrange(10)
    if kind < 5:
        parts = [_direction(rng)] if rng.random() < 0.2 else []
        parts += [_name(rng) for _ in range(rng.choice([1, 1, 1, 2, 2, 3, 4, 5]))]
        text = _house(rng) + " ".join(parts) + _sep(rng) + _type(rng)
    elif kind == 5:
        road = rng.choice(oracle.ROADS)
        if rng.random() < 0.3:
            road = _case(rng, road)
        lead = _direction(rng) + " " if rng.random() < 0.2 else ""
        text = _house(rng) + lead + road + _sep(rng) + _digits(rng, rng.choice([1, 2, 3, 4, 5]))
    elif kind == 6:
        text = (_house(rng) + _direction(rng) + " " + _digits(rng, rng.randint(1, 7))
                + _sep(rng) + _type(rng))
    elif kind == 7:
        text = (_house(rng) + rng.choice("NSEWnX") + " " + _digits(rng, rng.randint(1, 6))
                + _sep(rng) + rng.choice("NSEWsX"))
    elif kind == 8:
        head = _case(rng, rng.choice(["PO", "P.O.", "Po", "P.O", "PO."]))
        text = (rng.choice(["", "", "x", "1 ", "12, ", "XP"]) + head + _sep(rng)
                + _case(rng, "Box") + _sep(rng) + _digits(rng, rng.randint(1, 7)))
    else:
        text = _house(rng) + _name(rng) + " " + _type(rng)
    if rng.random() < 0.3:
        text += rng.choice([" ", " ", ". ", ", "]) + _direction(rng)
    if rng.random() < 0.35:
        text += _unit(rng)
    if rng.random() < 0.2:
        text += rng.choice([", Ottawa", ", ON " + _postal(rng), "-based", "'s", " 5", ", TX 78701",
                            " Apt", ",", ".", "s", "2"])
    return text


def _unit_only(rng):
    """A house number, name words and a unit, with no street type, and near misses."""
    words = [_name(rng) for _ in range(rng.choice([0, 1, 1, 1, 2, 2, 3, 4, 4, 5]))]
    if rng.random() < 0.2:
        words.insert(0, _direction(rng))
    text = _house(rng) + " ".join(words)
    if rng.random() < 0.15:  # behind a road, a numbered street or another unit
        text = rng.choice(["1 Road ", "7 Highway ", "1 N ", "1 N. ", "4 North ", "5 Elm Apt ",
                           "3 Elm Ste ", "9 Oak St. "]) + text
        if rng.random() < 0.5:
            words = text.split(" ")
            words.insert(3, rng.choice(["Ave", "St", "Elm Dr", "Rd"]))
            text = " ".join(words)
    word = rng.choice(["Apt", "Apartment", "Suite", "Ste"] * 4 + ["Unit", "Floor"])
    if rng.random() < 0.15:
        word = _case(rng, word)
    number = _digits(rng, rng.choice([1, 1, 2, 3, 4, 5, 6, 7]))
    number += rng.choice([""] * 12 + ["A", "b", "BC", "th", "st", "-B", "B's", "'s", "x", "é",
                                      "B2", ".5", "/2", "-12"])
    text += (rng.choice([" ", " ", " ", ", ", ", ", ",", ". ", "., ", "  "]) + word
             + rng.choice([" ", " ", " ", ". ", " #", " # ", ". #", ".", "#", "-", "  "])
             + rng.choice([number] * 9 + ["B", ""]))
    if rng.random() < 0.25:
        text += rng.choice([" ", ", "]) + rng.choice(
            ["N", "Oak St", "Apt 2", "Elm Ste 9", "born", "K1A 0B1", "5 Elm Apt 3", "#4"])
    return text


# -- mixing --------------------------------------------------------------------

def _grouped_card(rng):
    text = _card(rng, valid=rng.random() < 0.3)
    if rng.random() < 0.4:
        text += rng.choice([" 1", " 12/25", "-9", " 123", " x", "  5", ".5", "1", " ", "-"])
    return text


NEW = {
    "birth": _birth, "birth_cut": _birth_cut, "ipv4": _ipv4, "ipv6": _ipv6, "postal": _postal,
    "street": _street, "unit_only": _unit_only, "card": _grouped_card,
}
_AROUND = ["", "", "", "at ", "IP: ", "call ", "Ann Lee, ", "Dear John, ", "(", "x", "a", "7 ",
           "no. ", ": ", "born ", "é", "$", "#", "v", "1.", "-", "_"]
_AFTER = ["", "", "", ".", " ok", ", thanks", ")", " Mary Smith", " 5", "x", "-1", ".5", ":",
          "é", "/", "'", " ", "  ", "T", ".x", ":1", ". 2"]


def _any(rng):
    return rng.choice(list(NEW.values()) + list(ITEMS))(rng)


def _around(make):
    def line(rng):
        return rng.choice(_AROUND) + make(rng) + rng.choice(_AFTER)
    return line


def _beside(rng):
    parts = [_any(rng) for _ in range(rng.choice([2, 2, 3]))]
    text = parts[0]
    for part in parts[1:]:
        text += rng.choice(["", " ", " ", ", ", ". ", "-", "/", ": ", " born ", " at ", " #"])
        text += part
    return text


def _damaged(rng):
    text = rng.choice(list(NEW.values()))(rng)
    for _ in range(rng.choice([1, 1, 2])):
        if not text:
            break
        at = rng.randrange(len(text))
        new = rng.choice("0123456789 -./:,#'’()abTNSdobé\u00a0\u2011!?;$_")
        text = rng.choice([text[:at] + new + text[at + 1:], text[:at] + new + text[at:],
                           text[:at] + text[at + 1:]])
    return text


def _cut(rng):
    """Text that begins or ends in the middle of a detail."""
    text = rng.choice(_AROUND) + rng.choice(list(NEW.values()))(rng) + rng.choice(_AFTER)
    at = rng.randint(0, len(text))
    return text[:at] if rng.random() < 0.6 else text[at:]


_PIECES = [
    "born", "dob", "D.O.B.", "March", "Mar", "May", "4", "04", "12", "31", "1986", "th", "of",
    "st", "St", "St.", "Street", "Road", "Ave", "N", "N.", "West", "Main", "Highway", "PO",
    "P.O.", "Box", "Apt", "Unit", "#", ",", ".", ":", "::", "/", "-", " ", " ", " ", " ", " ",
    " ", " ", " ", "1", "2", "255", "192", "168", "fe80", "db8", "K1A", "0B1", "'", "the", "A",
    "T", ";", "?", "4111", "1111", "Ann", "Lee",
]


def _soup(rng):
    """Random runs of meaningful pieces: the hardest test of overlap handling."""
    return "".join(rng.choice(_PIECES) for _ in range(rng.randint(2, 18)))


GENERATORS = tuple((_around(make), 1500) for make in NEW.values()) + (
    (_birth, 1500), (_street, 3000), (_unit_only, 3000), (_ipv6, 1000), (_beside, 3000), (_damaged, 4000),
    (_cut, 3000), (_soup, 4000),
)


def named_lines(seed=11, count=3000):
    """Details among the words and names that the name model knows."""
    rng, words = random.Random(seed), Words(MODEL)
    lines = []
    for _ in range(count):
        text = words.shaped(rng)
        for _ in range(rng.randint(1, 6)):
            between = rng.choice([" "] * 8 + [", ", ". ", ": ", " - ", "; ", " (", "-", "'"])
            text += between + (_any(rng) if rng.random() < 0.35 else words.shaped(rng))
        lines.append(text)
    return lines


def detail_lines(seed=7, scale=1):
    rng = random.Random(seed)
    return [make(rng) for make, count in GENERATORS for _ in range(int(count * scale))]


def plain(text):
    return _split_marks(text)[0] if "«" in text else text


class Compare(unittest.TestCase):
    def check(self, lines, label):
        want = [expected_mask(line, MODEL) for line in lines]
        for shaper in ("ot", "coretext"):
            if shaper == "coretext" and not HAS_CORETEXT:
                continue
            with self.subTest(shaper=shaper):
                got = font_mask(lines, PATHS["ttf"], shaper)
                bad = [(line, g, w) for line, g, w in zip(lines, got, want) if g != w]
                found = sum("X" in w for w in want)
                print(f"\n{label}, {shaper}: {len(lines)} lines, {found} with a match, "
                      f"{len(bad)} mismatches")
                shown = "".join(f"\n{line!r}\n got  {g}\n want {w}"
                                for line, g, w in sorted(bad, key=lambda b: len(b[0]))[:10])
                self.assertFalse(bad, f"{len(bad)} mismatches{shown}")


class DetailCasesTest(Compare):
    def test_cases(self):
        lines = [plain(t) for group in MORE.values() for t in group] + NOT_MORE
        self.check(lines, "cases")


class DetailDifferentialTest(Compare):
    def test_made_lines(self):
        lines = [line for line in detail_lines() if "\n" not in line]
        self.assertGreaterEqual(len(lines), 15_000)
        self.check(lines, "details")

    def test_among_names(self):
        self.check(named_lines(), "details among names")


if __name__ == "__main__":
    unittest.main()
