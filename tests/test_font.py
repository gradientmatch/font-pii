"""The built font must detect exactly what the reference detector detects."""
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

from fontTools.ttLib import TTFont

from pii_font import build, names
from pii_font.oracle import find_spans, luhn_ok, mask
from pii_font.shape import font_mask, shape_glyphs
from test_oracle import CASES

SEEDS = (1, 2, 3)
ALPHABET = "0123456789 -.()+@#:abSINcom"

_shapers = subprocess.run(
    ["hb-shape", "--list-shapers"], capture_output=True, text=True, check=True
).stdout.split()
HAS_CORETEXT = "coretext" in _shapers

_tmp = None
PATHS = {}


def expected_mask(line, model):
    """What the font must detect: the structured details and then the names."""
    out = list(mask(line))
    for start, end in model.name_spans(line, taken=[(a, b) for a, b, _ in find_spans(line)]):
        out[start:end] = "X" * (end - start)
    return "".join(out)


def setUpModule():
    global _tmp
    _tmp = tempfile.TemporaryDirectory()
    PATHS.update(build.build(Path(_tmp.name) / "a"))


def tearDownModule():
    _tmp.cleanup()


# -- generators ----------------------------------------------------------------

def _digits(rng, n):
    return "".join(rng.choice("0123456789") for _ in range(n))


def _with_check(rng, head, length, valid=True):
    body = head + _digits(rng, length - len(head) - 1)
    good = next(d for d in "0123456789" if luhn_ok(body + d))
    if valid:
        return body + good
    return body + rng.choice([d for d in "0123456789" if d != good])


def _nxx(rng):
    return rng.choice("23456789") + _digits(rng, 2)


def _email(rng):
    def word(chars):
        return "".join(rng.choice(chars) for _ in range(rng.randint(1, 6)))

    letters = "abcxyzABCSINcom"
    local = word(letters + "0123456789._%+-")
    domain = word(letters + "01")
    for _ in range(rng.randint(0, 3)):
        domain += rng.choice(".-") + word(letters + "01")
    tld = rng.choice([".com", ".co.uk", ".ca", ".Io", ".c", ".c0", "", ".org"])
    return f"{local}@{domain}{tld}"


def _phone(rng):
    area, exch, last = _nxx(rng), _nxx(rng), _digits(rng, 4)
    body = rng.choice([
        f"({area}) {exch}-{last}", f"({area}){exch}-{last}", f"{area}-{exch}-{last}",
        f"{area}.{exch}.{last}", f"{area} {exch} {last}", f"{area}{exch}{last}",
    ])
    return rng.choice(["", "", "1", "1 ", "1-", "1.", "+1", "+1 ", "+1-", "+1."]) + body


def _international(rng):
    text = "+" + rng.choice("23456789")
    for _ in range(rng.randint(4, 16)):
        text += rng.choice(["", "", "", " ", "-", ".", "(", ")", " (", ") ", ")-"])
        text += rng.choice("0123456789")
    return text


def _card(rng, valid=True):
    if rng.random() < 0.7:
        head = rng.choice(["4", "51", "53", "55", "22", "27", "35", "6011", "65"])
        number, sizes = _with_check(rng, head, 16, valid), (4, 4, 4, 4)
    else:
        number = _with_check(rng, rng.choice(["34", "37"]), 15, valid)
        sizes = (4, 6, 5)
    parts, at = [], 0
    for size in sizes:
        parts.append(number[at:at + size])
        at += size
    return rng.choice(["", " ", "-"]).join(parts)


def _ssn(rng):
    a, b, c = _digits(rng, 3), _digits(rng, 2), _digits(rng, 4)
    keyword = rng.choice(["SSN ", "SSN: ", "SSN#", "SSN", "SSN:", "SSN# "])
    return rng.choice([f"{a}-{b}-{c}", f"{a} {b} {c}", keyword + a + b + c])


def _sin(rng, valid=True):
    n = _with_check(rng, "", 9, valid)
    parts = (n[:3], n[3:6], n[6:])
    keyword = rng.choice(["SIN ", "SIN: ", "SIN#", "SIN", "SIN:", "SIN# "])
    return rng.choice(["-".join(parts), " ".join(parts), keyword + n])


ITEMS = (_email, _phone, _international, _card, _ssn, _sin)
NEAR = (
    lambda r: _card(r, valid=False),
    lambda r: _sin(r, valid=False),
)
_WORDS = ["", "a", "call", "ID", "No.", "x", "SIN", "SSN", "BASIN", "com", "7", "(", ")",
          "+", "-", ".", ",", ":", "#", "@"]


def _item(rng):
    return rng.choice(ITEMS + NEAR)(rng)


def _sentence(rng):
    return f"{rng.choice(_WORDS)} {_item(rng)} {rng.choice(_WORDS)}"


def _damaged(rng):
    text = _item(rng)
    for _ in range(rng.choice([1, 1, 1, 2])):
        at = rng.randrange(len(text))
        kind = rng.choice(["change", "add", "remove", "separator", "insert"])
        if kind == "change":
            text = text[:at] + rng.choice("0123456789") + text[at + 1:]
        elif kind == "add":
            text = text[:at] + rng.choice("0123456789") + text[at:]
        elif kind == "remove" and len(text) > 1:
            text = text[:at] + text[at + 1:]
        elif kind == "separator":
            seps = [i for i, c in enumerate(text) if c in " -."]
            if seps:
                at = rng.choice(seps)
                text = text[:at] + rng.choice(" -.\u00a0\u2011") + text[at + 1:]
        else:
            text = text[:at] + rng.choice(ALPHABET + "_%") + text[at:]
    return rng.choice(["", "n: ", "("]) + text + rng.choice(["", ".", ")"])


def _touching(rng):
    glue = ["", "a", "Z", "7", " ", "-", ".", "+", "(", ")", "@", "_", "#", ":",
            "SIN", "SSN", "SIN ", "SSN: ", "1", "1 "]
    return rng.choice(glue) + _item(rng) + rng.choice(glue)


def _adjacent(rng):
    parts = [_item(rng) for _ in range(rng.choice([2, 2, 3]))]
    text = parts[0]
    for part in parts[1:]:
        text += rng.choice(["", " ", "-", ".", ", ", "a", "@", "+"]) + part
    return text


def _random(rng):
    return "".join(rng.choice(ALPHABET) for _ in range(rng.randint(1, 40)))


_FRAGMENTS = [
    "SIN", "SSN", ":", "#", " ", " ", " ", "-", "-", ".", "(", ")", "+", "1", "@", "@",
    "_", "%", "a", "x", "com", ".co", "046", "454", "286", "046454286", "4111", "1111",
    "378", "3782", "822463", "10005", "416", "555", "0199", "44", "20", "7946", "33",
    "6011", "65", "22", "35", "0", "2",
]


def _soup(rng):
    """Random runs of meaningful pieces: the hardest test of overlap handling."""
    return "".join(rng.choice(_FRAGMENTS) for _ in range(rng.randint(2, 18)))


def _grouped(rng):
    """Long rows of digit groups, where candidates overlap each other."""
    sep = rng.choice([" ", "-", "."])
    sizes = rng.choice([(4,), (3,), (3, 4), (4, 6, 5), (3, 2, 4), (1, 3)])
    groups = []
    for _ in range(rng.randint(2, 10)):
        groups.append(rng.choice([
            _digits(rng, rng.choice(sizes)), "4111", "1111", "046", "454", "286", "1416",
        ]))
    return rng.choice(["", "1 ", "+", "SIN ", "SSN "]) + sep.join(groups)


def _pieces(rng, text):
    """Both halves of a text, split at a space or hyphen, or now and then anywhere."""
    breaks = [i + 1 for i, c in enumerate(text) if c in " -"]
    if not breaks or rng.random() < 0.15:
        breaks = list(range(1, len(text)))
    at = rng.choice(breaks)
    head = text[:at]
    if head.endswith(" ") and rng.random() < 0.5:
        head = head[:-1]
    return head, text[at:]


_BEFORE = ["", "", "call ", "ID: ", "No. ", "x", "7 ", "7-", "a ", "(", "+", "a@"]
_AFTER = ["", "", " ok", ".", " and more", " 7", "-7", "a", ")", " ", "  ", "-", "@"]


def _half_at_end(rng):
    return rng.choice(_BEFORE) + _pieces(rng, _item(rng))[0]


def _half_at_start(rng):
    return _pieces(rng, _item(rng))[1] + rng.choice(_AFTER)


def _half_alone(rng):
    """Text that is only a half, and sometimes a half of a half."""
    text = rng.choice(_pieces(rng, _item(rng)))
    if len(text) > 2 and rng.random() < 0.3:
        text = rng.choice(_pieces(rng, text))
    return text


def _half_damaged(rng):
    make = rng.choice([_half_at_end, _half_at_start, _half_alone])
    text = make(rng) or "1"
    at = rng.randrange(len(text))
    new = rng.choice(ALPHABET + "_%. -0123456789\u00a0\u2011")
    return rng.choice([
        text[:at] + new + text[at + 1:], text[:at] + new + text[at:],
        text[:at] + text[at + 1:], text + new, new + text,
    ])


def _edge_soup(rng):
    """Short rows of exactly the group sizes the edge rules count."""
    text = rng.choice(["", "", "+", "1 ", "+1 ", "+1", "1-", "(", "1 (", "a@", "x.y@", "z "])
    for i in range(rng.randint(1, 4)):
        if i:
            text += rng.choice([" ", " ", "-", "-", ".", ") ", ")", " (", "@"])
        text += rng.choice([
            _digits(rng, rng.choice([1, 2, 3, 4, 5, 6])), "4111", "3782", "5500", "6011",
            "416", "44", "co", "ab", "b.co", "b.c",
        ])
    return text + rng.choice(["", "", " ", "-", ".", ")", " ok", "  "])


def _date(rng):
    y, m, d = _digits(rng, 4), _digits(rng, 2), _digits(rng, 2)
    a, b = rng.choice("- "), rng.choice("- ")
    parts = rng.choice([(y, m, d), (d, m, y)])
    if rng.random() < 0.7:
        b = a
    text = parts[0] + a + parts[1] + b + parts[2]
    if rng.random() < 0.3:  # near misses: one group too long or short, or more after
        text = rng.choice([text + _digits(rng, 1), text[:-1], _digits(rng, 1) + text,
                           text + a + _digits(rng, 2), text.replace(a, ".", 1)])
    return text


def _row_start(rng):
    """Text that begins with a row of digits, or nearly does."""
    seps = ["", "", " ", " ", "-", "-", "(", ")", " (", ") ", ")-", ".", "  "]
    text = rng.choice(["", "", "", "(", "((", " ", "+", "x"])
    groups = rng.randint(1, 6)
    for i in range(groups):
        if i:
            text += rng.choice(seps) if rng.random() < 0.9 else ""
        text += _digits(rng, rng.choice([1, 1, 2, 2, 3, 3, 4, 5, 6, 9]))
    return text + rng.choice(["", "", " today", " now", ".89", "a", " x", "-", " ", ")"])


def _bare_start(rng):
    """Six to ten digits at the start: nine bare, 3-3, 2-4 and their near misses."""
    n = rng.choice([8, 9, 9, 9, 10])
    text = rng.choice([
        _digits(rng, n), f"{_digits(rng, 3)} {_digits(rng, 3)}",
        f"{_digits(rng, 2)}-{_digits(rng, 4)}",
        f"{_digits(rng, rng.randint(1, 4))}{rng.choice(' -.')}{_digits(rng, rng.randint(2, 5))}",
    ])
    return rng.choice(["", "", "", "no ", " "]) + text + rng.choice(
        ["", " today", "a", "7", " 7", "-7", ".5", " x"])


def _date_start(rng):
    return rng.choice(["", "", "", "(", "1 ", "due "]) + _date(rng) + rng.choice(
        ["", " was", " 10:30", " 4111", "-", "x", " 1234567"])


START_GENERATORS = ((_row_start, 4000), (_bare_start, 2000), (_date_start, 2000))

EDGE_GENERATORS = (
    (_half_at_end, 3000), (_half_at_start, 3000), (_half_alone, 2000),
    (_half_damaged, 4000), (_edge_soup, 4000),
)

GENERATORS = (
    (_sentence, 5000), (_damaged, 5000), (_touching, 3000), (_adjacent, 2000),
    (_random, 3000), (_soup, 4000), (_grouped, 2000),
) + EDGE_GENERATORS + START_GENERATORS


def differential_lines():
    lines = []
    for seed in SEEDS:
        rng = random.Random(seed)
        for make, count in GENERATORS:
            lines += [make(rng) for _ in range(count // len(SEEDS) + 1)]
    return lines


# -- tests ---------------------------------------------------------------------

class CasesTest(unittest.TestCase):
    def check(self, shaper):
        texts = [text for text, _ in CASES]
        got = font_mask(texts, PATHS["ttf"], shaper)
        model = names.Model.load()
        for (text, want), have in zip(CASES, got):
            names_too = expected_mask(text, model)
            want = "".join("X" if "X" in pair else "." for pair in zip(want, names_too))
            with self.subTest(text=text, shaper=shaper):
                self.assertEqual(have, want)

    def test_ot(self):
        self.check("ot")

    @unittest.skipUnless(HAS_CORETEXT, "hb-shape has no coretext shaper")
    def test_coretext(self):
        self.check("coretext")

    def test_woff2_shapes_like_the_ttf(self):
        # hb-shape cannot read WOFF2, so unpack it. The web font has no glyph names,
        # so compare glyph ids, which both files share.
        web = TTFont(PATHS["woff2"])
        web.flavor = None
        unpacked = Path(_tmp.name) / "unpacked.ttf"
        web.save(unpacked)
        texts = Path(_tmp.name) / "cases.txt"
        texts.write_text("".join(t + "\n" for t, _ in CASES), encoding="utf-8")

        def glyph_ids(font):
            return subprocess.run(
                ["hb-shape", "--no-positions", "--no-clusters", "--no-glyph-names",
                 f"--text-file={texts}", str(font)],
                capture_output=True, text=True, check=True,
            ).stdout

        self.assertEqual(glyph_ids(unpacked), glyph_ids(PATHS["ttf"]))


class DifferentialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = differential_lines()
        model = names.Model.load()
        cls.want = [expected_mask(line, model) for line in cls.lines]

    def check(self, shaper):
        got = font_mask(self.lines, PATHS["ttf"], shaper)
        bad = [(l, w, g) for l, w, g in zip(self.lines, self.want, got) if w != g]
        bad.sort(key=lambda b: len(b[0]))
        positive = sum("X" in w for w in self.want)
        print(f"\n{shaper}: {len(got)} lines, {positive} with a match, "
              f"{len(bad)} mismatches")
        self.assertEqual(len(got), len(self.lines))
        self.assertGreaterEqual(len(got), 20_000)
        self.assertEqual(len(bad), 0, "shortest mismatches (text, expected, font):\n"
                         + "\n".join(map(repr, bad[:15])))

    def test_ot(self):
        self.check("ot")

    @unittest.skipUnless(HAS_CORETEXT, "hb-shape has no coretext shaper")
    def test_coretext(self):
        self.check("coretext")


class FeatureTest(unittest.TestCase):
    SHAPERS = ["ot", "coretext"] if HAS_CORETEXT else ["ot"]

    @classmethod
    def setUpClass(cls):
        cls.lines = [text for text, _ in CASES] + differential_lines()[::10]
        cls.cmap = TTFont(PATHS["ttf"]).getBestCmap()
        cls.plain = [[cls.cmap[ord(c)] for c in line] for line in cls.lines]

    def test_ss01_turns_exactly_the_matches_into_block(self):
        model = names.Model.load()
        for shaper in self.SHAPERS:
            got = shape_glyphs(self.lines, PATHS["ttf"], shaper, features="ss01")
            for line, plain, glyphs in zip(self.lines, self.plain, got):
                want = ["block" if m == "X" else p
                        for m, p in zip(expected_mask(line, model), plain)]
                self.assertEqual(glyphs, want, f"{shaper} {line!r}")

    def test_calt_off_leaves_text_untouched(self):
        for shaper in self.SHAPERS:
            for features in ("calt=0", "calt=0,ss01"):
                got = shape_glyphs(self.lines, PATHS["ttf"], shaper, features)
                self.assertEqual(got, self.plain, f"{shaper} {features}")


class FileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.font = TTFont(PATHS["ttf"])

    def test_all_advances_are_600(self):
        for key in ("ttf", "woff2"):
            font = TTFont(PATHS[key])
            self.assertEqual({w for w, _ in font["hmtx"].metrics.values()}, {600}, key)

    def test_woff2_is_small(self):
        self.assertLess(PATHS["woff2"].stat().st_size, 200_000)
        self.assertEqual(TTFont(PATHS["woff2"])["post"].formatType, 3.0)

    def test_no_glyph_added_to_a_space(self):
        """WebKit draws a full space for every glyph of a space, also for a deleted one.

        So no substitution may turn a space into two glyphs, and no ligature may delete a
        glyph next to one.
        """
        cmap = self.font.getBestCmap()
        spaces = {cmap[c] for c in (9, 10, 32, 160) if c in cmap}

        def is_space(glyph):
            return glyph.split(".")[0] in spaces

        seen = set()
        for index, lookup in enumerate(self.font["GSUB"].table.LookupList.Lookup):
            for subtable in lookup.SubTable:
                kind = lookup.LookupType
                if kind == 7:
                    kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
                seen.add(kind)
                if kind == 2:
                    bad = [g for g in subtable.mapping if is_space(g)]
                elif kind == 4:
                    bad = [first for first, ligatures in subtable.ligatures.items()
                           for ligature in ligatures
                           if any(map(is_space, [first, *ligature.Component]))]
                else:
                    continue
                self.assertEqual(bad, [], f"lookup {index}, type {kind}")
        self.assertLessEqual({2, 4}, seen)

    def test_two_builds_give_the_same_bytes(self):
        second = build.build(Path(_tmp.name) / "b")
        for key in ("ttf", "woff2", "licence"):
            self.assertEqual(PATHS[key].read_bytes(), second[key].read_bytes(), key)

    def test_reserved_name_is_not_used(self):
        records = self.font["name"].names
        for record in records:
            if record.nameID in (1, 3, 4, 6, 16, 17):
                self.assertNotIn("plex", record.toUnicode().lower(), record.nameID)
        ids = {r.nameID for r in records}
        self.assertNotIn(7, ids)
        self.assertLessEqual({0, 13, 14}, ids)
        self.assertEqual(self.font["name"].getDebugName(1), "PII Mono")

    def test_only_calt_and_ss01(self):
        table = self.font["GSUB"].table
        self.assertEqual(
            {r.FeatureTag for r in table.FeatureList.FeatureRecord}, {"calt", "ss01"}
        )
        self.assertEqual(
            sorted(r.ScriptTag for r in table.ScriptList.ScriptRecord), ["DFLT", "latn"]
        )
        self.assertNotIn("GPOS", self.font)

    def test_licence_is_next_to_the_fonts(self):
        self.assertEqual(PATHS["licence"].read_bytes(),
                         (build.VENDOR / "LICENSE.txt").read_bytes())

    def test_colour_layers_and_palettes(self):
        layers = self.font["COLR"].ColorLayers["a.T"]
        self.assertEqual([(l.name, l.colorID) for l in layers],
                         [("block", 0), ("a", 0xFFFF)])
        self.assertEqual(self.font["CPAL"].paletteTypes, [1, 2])


if __name__ == "__main__":
    unittest.main()
