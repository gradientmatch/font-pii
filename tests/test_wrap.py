"""A detail split by a line wrap: each line is shaped by itself, as a browser does it."""
import random
import re
import unittest
from collections import Counter

from pii_font import oracle
from pii_font.shape import font_mask
import test_font
from test_font import HAS_CORETEXT, PATHS, _digits, _nxx, _with_check

setUpModule = test_font.setUpModule
tearDownModule = test_font.tearDownModule

PER_FORMAT = 60
# Words only: a digit in front of an item would be a different question.
CONTEXTS = [("Please use ", " today"), ("call ", " and ask"), ("Ref: ", "."),
            ("The new one is ", " now"), ("", " is mine"), ("I sent ", "")]


def _fill(rng, template):
    return re.sub("d", lambda _: _digits(rng, 1), template)


def _grouped(number, sizes, sep):
    parts, at = [], 0
    for size in sizes:
        parts.append(number[at:at + size])
        at += size
    return sep.join(parts)


def _formats():
    """(name, kind, make) for every format that has a space or hyphen to wrap at."""
    out = []
    bodies = ["(A) E-L", "(A)E-L", "A-E-L", "A.E.L", "A E L", "AEL"]
    for prefix in ["", "1", "1 ", "1-", "1.", "+1", "+1 ", "+1-", "+1."]:
        for body in bodies:
            name = prefix + body
            if " " not in name and "-" not in name:
                continue

            def make(rng, name=name):
                parts = {"A": _nxx(rng), "E": _nxx(rng), "L": _digits(rng, 4)}
                return re.sub("[AEL]", lambda m: parts[m.group()], name)

            out.append((name, "phone", make))
    for template in [
        "+44 20 dddd dddd", "+44 (0)20 dddd dddd", "+44 20-dddd-dddd", "+33 1 dd dd dd dd",
        "+49 30 dddddd", "+52 555 234 5678", "+61 4dd ddd ddd", "+64 21 555 dddd",
        "+81 3-dddd-dddd", "+91 ddddd ddddd",
    ]:
        out.append((template, "international", lambda r, t=template: _fill(r, t)))
    for sep in " -":
        out.append((sep.join(["cccc"] * 4), "card", lambda r, s=sep: _grouped(
            _with_check(r, r.choice(["4", "51", "55", "22", "27", "35", "6011", "65"]), 16),
            (4, 4, 4, 4), s)))
        out.append((sep.join(["34cc", "c" * 6, "c" * 5]), "card", lambda r, s=sep: _grouped(
            _with_check(r, r.choice(["34", "37"]), 15), (4, 6, 5), s)))
        out.append((sep.join(["ddd", "dd", "dddd"]), "ssn",
                    lambda r, s=sep: _fill(r, s.join(["ddd", "dd", "dddd"]))))
        out.append((sep.join(["sss"] * 3), "sin", lambda r, s=sep: _grouped(
            _with_check(r, "", 9), (3, 3, 3), s)))
    for word in ("SSN", "SIN"):
        for mark in (" ", ": ", "# "):
            out.append((f"{word}{mark}ddddddddd", word.lower(),
                        lambda r, w=word, m=mark: w + m + _with_check(r, "", 9)))

    def word(rng):
        return "".join(rng.choice("abcdemnorst") for _ in range(rng.randint(2, 6)))

    for name in ["w-w@w.com", "w-w-w@w.com", "w@w-w.com", "w@w-w.w.com", "w-w@w-w.w.ca",
                 "w.w@w-w.co.uk"]:
        out.append((name, "email",
                    lambda r, n=name: re.sub(r"w(?![a-z])", lambda _: word(r), n)
                    if "uk" not in n else
                    f"{word(r)}.{word(r)}@{word(r)}-{word(r)}.co.uk"))
    return out


def wrap_cases():
    """One entry for every place a line can break inside every item."""
    rng = random.Random(7)
    cases, items = [], 0
    for name, kind, make in _formats():
        for _ in range(PER_FORMAT):
            item = make(rng)
            items += 1
            before, after = rng.choice(CONTEXTS)
            breaks = [i for i, c in enumerate(item) if c in " -"]
            for number, at in enumerate(breaks, 1):
                head, tail = item[:at + 1], item[at + 1:]
                heads = [head, head[:-1]] if item[at] == " " else [head]
                for first in heads:
                    cases.append((name, kind, number, item, at,
                                  before + first, tail + after, len(before), len(first)))
    return items, cases


def _shown(item, at, head_mask, tail_mask):
    """The item as a reader sees it: '#' where masked, and '|' where the line broke."""
    masks = head_mask.ljust(at + 1, "X") + tail_mask
    return "".join(
        "#" if m == "X" else ("d" if c.isdigit() else c) for c, m in zip(item, masks)
    )[:at + 1] + "|" + "".join(
        "#" if m == "X" else ("d" if c.isdigit() else c)
        for c, m in zip(item[at + 1:], tail_mask)
    ), masks


def _country_code(kind, item):
    """The characters of a leading country code, which does not count as a group."""
    if kind == "international":
        return range(*re.match(r"\+([0-9]+)", item).span(1))
    if kind == "phone" and re.match(r"\+?1(?![0-9]{9}$)", item):
        start = item.index("1")
        return range(start, start + 1)
    return range(0)


def _leaks(kind, item, at, masks):
    """True if more stays readable than the design's goal allows."""
    readable = {i for i, m in enumerate(masks) if m != "X"}
    if kind != "email":
        if item.startswith(("SIN", "SSN")):  # one group, but it is the whole number
            return any(item[i].isdigit() for i in readable)
        code = _country_code(kind, item)
        groups = [range(*g.span()) for g in re.finditer("[0-9]+", item)]
        # "1416..." with no separator: the 1 is part of the group, but not counted.
        return sum(any(i in readable and i not in code for i in g) for g in groups) > 1
    sign = item.index("@")
    first = item.find("-", 0, sign)
    piece = set(range(first + 1))
    rest = set(range(at + 1, len(item))) if at > sign else set()
    return not (readable <= piece or readable <= rest)


# What the design's rules cannot cover: (format, which break) -> what is left to read.
# 'd' is a readable digit, 'w' a readable word, '#' a masked stretch, '|' the line break.
# The test fails if a gap appears that is not listed, and also if a listed one is gone.
KNOWN_GAPS = {
    # A tail of pairs, French style: too few digits for the long row. The design
    # accepts three pairs; two pairs (the next break) are left for the same reason.
    ("+33 1 dd dd dd dd", 3): ["#|dd dd dd"],
    ("+33 1 dd dd dd dd", 4): ["#|dd dd"],
    # The hyphenated first pieces of an email's local part.
    ("w-w-w@w.com", 2): ["w-w-|#"],
}


def _as_listed(key, at, masks, shown):
    """A gap that shows no more than a listed one, under that one's name.

    This is for a listed gap that leaves the whole first piece readable and hides the rest.
    The name model can hide words of that first piece, which shows less.
    """
    for listed in KNOWN_GAPS.get(key, ()):
        head, tail = listed.split("|")
        if "#" not in head and tail == "#" and all(m == "X" for m in masks[at + 1:]):
            return listed
    return shown


# -- birth dates, addresses, postal codes and cards that fail the checksum ----------

DETAILS = [
    "born 1986-03-04", "born March 4, 1986", "born 4 March 1986", "born on 4th of March 1986",
    "DOB: 04/03/1986", "date of birth: Mar. 4 1986",
    "12 Oak Street", "1420 N Main St, Apt 4", "9 County Road 12", "P.O. Box 123",
    "K1A 0B1", "4111 1111 1111 1112", "4111-1111-1111-1112",
]


def detail_splits(shaper):
    """item -> what is left to read after each break: '#' is a masked stretch."""
    cases = []
    for item in DETAILS:
        for at, c in enumerate(item):
            if c in " -":
                head = item[:at + 1]
                for first in [head, head[:-1]] if c == " " else [head]:
                    cases.append((item, at, first, item[at + 1:]))
    masks = font_mask([line for case in cases for line in case[2:]], PATHS["ttf"], shaper)
    out = {}
    for index, (item, at, first, tail) in enumerate(cases):
        shown = []
        for text, mask_ in ((first.ljust(at + 1), masks[2 * index].ljust(at + 1, ".")),  # a space the break took
                            (tail, masks[2 * index + 1])):
            seen = "".join("#" if m == "X" else c for c, m in zip(text, mask_))
            shown.append(re.sub("#+", "#", seen))
        # With or without the space the line was broken at, it reads the same.
        out.setdefault((item, at), set()).add("|".join([shown[0].rstrip(" "), shown[1]]))
    return {key: sorted(value) for key, value in out.items()}


DETAIL_SPLITS = {
    # -- birth dates --
    # Broken between the cue and the date: the second line has no cue, so nothing says that
    # this is a birth date. A line is shaped by itself, so no rule can change this.
    ("born 1986-03-04", 4): ["born|1986-03-04"],
    ("born March 4, 1986", 4): ["born|March 4, 1986"],
    ("born 4 March 1986", 4): ["born|4 March 1986"],
    ("born on 4th of March 1986", 4): ["born|on 4th of March 1986"],
    ("born on 4th of March 1986", 7): ["born on|4th of March 1986"],
    ("DOB: 04/03/1986", 4): ["DOB:|04/03/1986"],
    ("date of birth: Mar. 4 1986", 14): ["date of birth:|Mar. 4 1986"],
    # Broken inside the date: what stands on the cue's line is masked. The rest is readable,
    # for the same reason as above.
    ("born 1986-03-04", 9): ["born #|03-04"],
    ("born 1986-03-04", 12): ["born #|04"],
    ("born March 4, 1986", 10): ["born #|4, 1986"],
    ("born March 4, 1986", 13): ["born #,|1986"],
    ("born 4 March 1986", 6): ["born #|March 1986"],
    ("born 4 March 1986", 12): ["born #|1986"],
    ("born on 4th of March 1986", 11): ["born on #|of March 1986"],
    ("born on 4th of March 1986", 14): ["born on #|March 1986"],
    ("born on 4th of March 1986", 20): ["born on #|1986"],
    ("date of birth: Mar. 4 1986", 19): ["date of birth: #|4 1986"],
    ("date of birth: Mar. 4 1986", 21): ["date of birth: #|1986"],
    # Broken before the cue: nothing is lost.
    ("date of birth: Mar. 4 1986", 4): ["date|of birth: #"],
    ("date of birth: Mar. 4 1986", 7): ["date of|birth: #"],
    # -- addresses and postal codes --
    # There are no line edge rules for these: an address needs its number and its street type
    # on one line, a postal code needs both halves. Holding on to a number and a word at the
    # end of every line would mask ordinary text.
    ("12 Oak Street", 2): ["12|Oak Street"],
    ("12 Oak Street", 6): ["12 Oak|Street"],
    ("1420 N Main St, Apt 4", 4): ["1420|N Main St, Apt 4"],
    ("1420 N Main St, Apt 4", 6): ["1420 N|Main St, Apt 4"],
    ("1420 N Main St, Apt 4", 11): ["1420 N Main|St, Apt 4"],
    ("1420 N Main St, Apt 4", 15): ["#,|Apt 4"],  # the unit has no street beside it
    ("1420 N Main St, Apt 4", 19): ["#, Apt|4"],
    ("9 County Road 12", 1): ["9|County Road 12"],
    ("9 County Road 12", 8): ["9 County|Road 12"],
    ("9 County Road 12", 13): ["#|12"],  # "9 County Road" is an address without the 12
    ("P.O. Box 123", 4): ["P.O.|Box 123"],
    ("P.O. Box 123", 8): ["P.O. Box|123"],
    ("K1A 0B1", 3): ["K1A|0B1"],
    # -- grouped cards that fail the checksum: the line edge rules for cards cover them --
    ("4111 1111 1111 1112", 4): ["4111|#"],
    ("4111 1111 1111 1112", 9): ["#|#"],
    ("4111 1111 1111 1112", 14): ["#|1112"],
    ("4111-1111-1111-1112", 4): ["4111-|#"],
    ("4111-1111-1111-1112", 9): ["#|#"],
    ("4111-1111-1111-1112", 14): ["#|1112"],
}


class DetailWrapTest(unittest.TestCase):
    """The start of a detail stays masked only where its own line shows what it is."""

    def check(self, shaper):
        found = detail_splits(shaper)
        print(f"\n{shaper} detail wrap: {len(found)} breaks")
        self.assertEqual(found, DETAIL_SPLITS)

    def test_ot(self):
        self.check("ot")

    @unittest.skipUnless(HAS_CORETEXT, "hb-shape has no coretext shaper")
    def test_coretext(self):
        self.check("coretext")


class WrapTest(unittest.TestCase):
    def check(self, shaper):
        items, cases = wrap_cases()
        self.assertGreaterEqual(items, 3000)
        lines = [line for case in cases for line in case[5:7]]
        masks = font_mask(lines, PATHS["ttf"], shaper)
        gaps, totals, leaking = {}, Counter(), Counter()
        for index, (name, kind, number, item, at, _, _, start, length) in enumerate(cases):
            if kind == "phone" and oracle._toll_free(item):
                continue  # left visible, wrapped or not
            head_mask = masks[2 * index][start:start + length]
            tail_mask = masks[2 * index + 1][:len(item) - at - 1]
            shown, whole = _shown(item, at, head_mask, tail_mask)
            totals[kind] += 1
            if _leaks(kind, item, at, whole):
                leaking[kind] += 1
                shown = re.sub("#+", "#", shown)
                if kind == "email":
                    shown = re.sub("[a-z]+", "w", shown)
                key = (name, number)
                gaps.setdefault(key, set()).add(_as_listed(key, at, whole, shown))
        print(f"\n{shaper} wrap: {items} items, {len(cases)} splits; leaking / splits: "
              + ", ".join(f"{k} {leaking[k]}/{totals[k]}" for k in totals))
        found = {key: sorted(value) for key, value in gaps.items()}
        self.assertEqual(found, KNOWN_GAPS)

    def test_ot(self):
        self.check("ot")

    @unittest.skipUnless(HAS_CORETEXT, "hb-shape has no coretext shaper")
    def test_coretext(self):
        self.check("coretext")


if __name__ == "__main__":
    unittest.main()
