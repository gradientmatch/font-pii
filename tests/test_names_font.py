"""The built font must find exactly the names that names.py finds.

Every line must give `oracle.find_spans` plus `names.name_spans`, in both shapers. The lines here
need no data/. With data/ present, a further run uses training text, never the test file.
"""
import json
import random
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from pii_font import build, names
from pii_font.oracle import find_spans
from pii_font.shape import font_mask, shape_glyphs
from test_font import HAS_CORETEXT, ITEMS, NEAR, expected_mask

ROOT = Path(__file__).resolve().parent.parent
TRAIN = ROOT / "data" / "nemotron-pii" / "train-00000-of-00001.parquet"
SHAPERS = ["ot", "coretext"] if HAS_CORETEXT else ["ot"]
SEEDS = (11, 12, 13)
# hb-shape's CoreText shaper fails on a line of about 10,000 characters or more, with any font.
CORETEXT_LINE = 8_000
# CoreText drops the glyph of a soft hyphen, so the shared lines leave it out. It has its own test.
SOFT_HYPHEN = "\u00ad"
# Characters outside the font that a shaper passes on as one missing glyph each.
OUTSIDE = ["中", "α", "😀", "→", "Ǝ"]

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


# -- generators ----------------------------------------------------------------

def _letters(rng, low=1, high=9):
    common = "abcdefghijklmnopqrstuvwxyz" * 8
    every = [c for c in sorted(names.LETTERS) if names.fold(c) == c]
    alphabet = common + "".join(every)
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))


class Words:
    """Words to build lines from, sorted by how the model sees them."""

    def __init__(self, model):
        self.listed = sorted(model.classes) or ["a"]
        self.endings = sorted(model.endings) or ["son"]
        starts_as_name = {k for k, mask in enumerate(model.init) if mask}
        self.names = [w for w in self.listed if model.classes[w] in starts_as_name] or self.listed
        by_class = {}
        for word in self.listed:
            by_class.setdefault(model.classes[word], []).append(word)
        self.classes = list(by_class.values())

    def word(self, rng):
        kind = rng.randrange(10)
        if kind < 3:
            word = rng.choice(self.names)
        elif kind < 6:
            word = rng.choice(rng.choice(self.classes))  # every class as often as any other
        elif kind == 6:
            word = rng.choice(self.listed)
        elif kind == 7:
            word = _letters(rng, 0, 6) + rng.choice(self.endings)
        elif kind == 8:
            word = rng.choice([
                "Dear", "Mr", "Mrs", "Dr", "Patient", "Name", "Sincerely", "Regards", "Hi", "the",
                "and", "of", "to", "my", "is", "Street", "Inc", "Contact", "Client", "Signed",
            ])
        else:
            word = _letters(rng)
        return word

    def shaped(self, rng, word=None):
        word = word or self.word(rng)
        roll = rng.random()
        if roll < 0.45:
            return word[:1].upper() + word[1:]
        if roll < 0.65:
            return word
        if roll < 0.8:
            return word.upper()
        if roll < 0.87:
            return word[:1].upper()
        if roll < 0.95:
            return "".join(c.upper() if rng.random() < 0.4 else c for c in word)
        return word[:1].upper() + word[1:]


# Every punctuation character the model names, and the rest of the font's.
_PUNCT = list(names.PUNCT) + sorted(
    c for c in names.IN_FONT
    if c not in names.LETTERS and c not in names.DIGITS and c != SOFT_HYPHEN)
_JOINS = [" ", " ", " ", "-", "'", "\u2019", "\u00a0", "\u2011", "\u2010", ". ", ".", "  ",
          " - ", ", ", "_", "*", "`", ""]


def _sentence(rng, w):
    out = w.shaped(rng)
    for _ in range(rng.randint(0, 12)):
        between = rng.choice([" "] * 12 + [", ", ". ", ": ", " - ", "; ", " (", ") "])
        out += between + w.shaped(rng)
    return out + rng.choice(["", ".", ",", ":", "!", "?"])


def _punctuated(rng, w):
    out = ""
    for _ in range(rng.randint(1, 8)):
        out += rng.choice(["", "", " ", " "]) + rng.choice(_PUNCT)
        out += rng.choice(["", "", " "]) + rng.choice([w.shaped(rng), w.shaped(rng), "", "7"])
    return out + rng.choice(["", rng.choice(_PUNCT)])


def _joined(rng, w):
    out = rng.choice(["", "", "Dear ", "Name: ", "I am ", "7 ", "- "]) + w.shaped(rng)
    for _ in range(rng.randint(1, 4)):
        out += rng.choice(_JOINS) + w.shaped(rng, rng.choice(w.names))
    return out + rng.choice(["", ",", ".", " said", "'s"])


def _initials(rng, w):
    def initial():
        letter = rng.choice("ABCDEFGHJKLMNOPQRSTUVWZÉÀÇØabz")
        return letter + rng.choice(["", ".", ".", "..", " .", "-"])

    out = rng.choice(["", "Dear ", "Mr. ", "Signed: ", "x", "7"])
    out += rng.choice([w.shaped(rng, rng.choice(w.names)), initial(), "J"])
    for _ in range(rng.randint(1, 4)):
        out += rng.choice([" ", " ", "", ". ", "  ", "-", "\u00a0"])
        out += rng.choice([initial(), initial(), w.shaped(rng, rng.choice(w.names))])
    return out + rng.choice(["", ".", " Smith", " and"])


def _capitalised(rng):
    # Not str.title(): it turns a capital dotted I into two characters.
    word = _letters(rng, 2, 9)
    return word[:1].upper() + word[1:]


def _initial_run(rng):
    """One to three initials, mostly well formed, or an abbreviation that looks like two."""
    if rng.random() < 0.2:
        pair = rng.choice(names.NOT_INITIALS)
        if rng.random() < 0.3:  # the other way round, or with one letter more
            pair = rng.choice([pair[::-1], "J" + pair, pair + "K"])
        out = rng.choice(["", "", " ", " ", "  "]).join(c + "." for c in pair)
        return out if rng.random() < 0.9 else out[:-1]
    out = ""
    for n in range(rng.choice([1, 2, 2, 2, 3, 3])):
        if n:
            out += rng.choice([" "] * 6 + [""] * 4 + ["  ", "\u00a0", "-"])
        letter = rng.choice("ABCDEFGHIJKLMNPRSTUÉØ" * 6 + "abj")
        out += letter + rng.choice(["."] * 12 + ["", " .", "..", ","])
    return out


def _after_initials(rng, w):
    return rng.choice([
        w.shaped(rng), w.shaped(rng, rng.choice(w.names)),
        _capitalised(rng), _capitalised(rng), _letters(rng, 2, 9).upper(),
        "Mc" + _capitalised(rng), _letters(rng), "Nobody", "Introduction", "J", "7",
        "4111 1111 1111 1111", "a@b.ca", "(416) 555-0199",
    ])


def _many_initials(rng, w):
    out = rng.choice(["", "", "cc: ", "Dear ", "U.S. ", "the U.S. ", "Plan ", "Section ",
                      "A. Introduction ", "Signed: ", "I. ", "7 ", "中"])
    for n in range(rng.randint(1, 3)):
        if n:
            out += rng.choice([" and ", ", ", " ", ". ", "; "])
        out += _initial_run(rng)
        out += rng.choice([" "] * 6 + ["", "", "  ", "\u00a0", " \u4e2d", " _", "*"])
        out += _after_initials(rng, w)
    return out + rng.choice(["", ".", ",", " agreed", " said."])


def _next_to_details(rng, w):
    parts = [rng.choice(ITEMS + NEAR)(rng)]
    for _ in range(rng.randint(1, 4)):
        parts.insert(rng.randint(0, len(parts)), rng.choice([
            w.shaped(rng), w.shaped(rng, rng.choice(w.names)), "J.", "Patient:", "7",
        ]))
    out = parts[0]
    for part in parts[1:]:
        out += rng.choice([" ", " ", " ", "", ", ", " - ", "-", ". ", ": ", "'"]) + part
    return out


def _form(rng, w):
    label = rng.choice(["Name", "Full name", "Patient", "From", "To", "Contact", "Client",
                        "Employee", "Dear", "Attn", "Signature", "Applicant Name", "DOB"])
    value = " ".join(w.shaped(rng, rng.choice(w.names)) for _ in range(rng.randint(1, 3)))
    if rng.random() < 0.3:
        value = value.upper()
    return label + rng.choice([": ", " ", ":", " - ", ", "]) + value + rng.choice(
        ["", ",", " ID 4471", " <a@b.ca>"])


def _random(rng, w):
    alphabet = sorted(names.IN_FONT - {SOFT_HYPHEN}) + OUTSIDE * 8 + [" "] * 60
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 50)))


def _small_random(rng, w):
    """Few characters, so that they meet each other often."""
    alphabet = "AaBbJjSsÉé" + " " * 5 + ".,'-\u2019:()@7" + "中"
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 30)))


def _short(rng, w):
    return rng.choice(["", " ", "  "]) if rng.random() < 0.05 else rng.choice([
        rng.choice(_PUNCT), _letters(rng, 1, 3), w.shaped(rng), w.shaped(rng)[:rng.randint(1, 3)],
        rng.choice(OUTSIDE), str(rng.randrange(100)),
    ])


def _broken(rng, w):
    """A character outside the font, where nothing may cross it."""
    text = _joined(rng, w) if rng.random() < 0.5 else _form(rng, w)
    for _ in range(rng.randint(1, 3)):
        at = rng.randrange(len(text) + 1)
        text = text[:at] + rng.choice(OUTSIDE) + text[at + rng.randint(0, 1):]
    return text


# -- the forms of e-mail headers: a directory address, and a list with ";"

_CODES = (
    "NYC", "HOU", "Orvane", "ET&S", "Zorbek Communications", "Halden Gas", "NA", "A&B", "Corp",
    "EES", "ORVANE", "McZ", "s", "A", "nyc", "A B C", "Gas Ltd Co Inc", "&", "ET &", "7", "",
)
_HEADS = ("", "", "To: ", "cc: ", "Cc: ", "Attention: ", "By ", "Forwarded by ", "x ", "7 ",
          "; ", "/", "@", "& ", ": ", "\u4e2d")
_COMMAS = (", ",) * 8 + (",", ",  ", ", *", "* , ", " , ", ",\u00a0", ",\u00a0 ", "; ", " ")
_GAPS = (" ",) * 12 + ("", "  ", "\u00a0", "-", "'", " & ", ". ", " \u4e2d", " *")


def _detail(rng):
    return rng.choice(["a@b.ca", "Orvane@Orvane.com", "(416) 555-0199", "416-555-0199",
                       "078-05-1120", "Corp@Corp"])


def _word(rng, w):
    """A word of a header: a name, any word of the model, or one it does not hold."""
    word = rng.choice([rng.choice(w.names), w.word(rng),
                       rng.choice(["zorbek", "quellmar", "ysolde", "okonjo", "legal", "stock"])])
    if rng.random() < 0.7:
        return word[:1].upper() + word[1:]
    return w.shaped(rng, word)


def _single(rng):
    return rng.choice("ABJKQRSÉaj") + rng.choice([".", ".", "", "", " .", ".."])


def _given(rng, w):
    """One to three words and single letters."""
    parts = [_word(rng, w)]
    for _ in range(rng.choice([0, 0, 1, 1, 1, 2, 3])):
        parts.append(rng.choice([_word(rng, w), _single(rng), _single(rng)]))
    if rng.random() < 0.2:
        parts.insert(0, _single(rng))
    out = parts[0]
    for part in parts[1:]:
        out += rng.choice(_GAPS) + part
    return out


def _code(rng, w):
    if rng.random() < 0.6:
        return rng.choice(_CODES)
    out = _word(rng, w)
    for _ in range(rng.choice([0, 0, 1, 2, 3])):
        out += rng.choice([" ", " ", "&", " & ", "."]) + rng.choice([_word(rng, w), "A", "B", "&"])
    return out


def _given_name(rng, w):
    """Half sure (a listed word of a name class), half unsure (a word the list does not hold)."""
    if rng.random() < 0.5:
        word = rng.choice(w.names)
    else:
        word = rng.choice(["zorbek", "quellmar", "ysolde", "zhiyong", _letters(rng, 3, 8)])
    word = word[:1].upper() + word[1:]
    return word if rng.random() < 0.85 else word.upper()


def _lone_address(rng, w):
    """A word with nothing in front of it, before each kind of address."""
    def code():
        word = _word(rng, w)
        capital = word[:1].upper() + word[1:]  # not title(), see _capitalised
        return rng.choice([word.upper(), capital, capital + " Gas",
                           "ET&S", "NYC", "Legal", "nyc"])

    lone = rng.choice([_given_name(rng, w), _word(rng, w)])
    if rng.random() < 0.2:
        lone = _single(rng) + " " + lone
    shape = rng.choice(["/{}/{}", "/{}@{}", "/{}/{}@{}", "/{}/{}/{}@{}", "/{}/{}/{}"])
    return lone + shape.format(*(code() for _ in range(shape.count("{}"))))


def _detail_address(rng, w):
    """A detail right behind the "/": behind a lone word, a tagged word and a two-word name."""
    lone = _given_name(rng, w)
    tagged = rng.choice(w.names)
    tagged = tagged[:1].upper() + tagged[1:]
    front = rng.choice([lone, tagged, _given_name(rng, w), _single(rng)])
    name = rng.choice([lone, tagged, front + rng.choice(_GAPS) + lone])
    return name + rng.choice(["/"] * 8 + [" /", "/ ", "@"]) + _detail(rng)


def _address(rng, w):
    slash = rng.choice(["/"] * 10 + [" / ", "/ ", "@", "//", "\\", "-"])
    if rng.random() < 0.1:
        return slash + _detail(rng)
    out = slash + _code(rng, w)
    for _ in range(rng.choice([0, 1, 1, 1, 2])):
        out += rng.choice(["/", "@", "/", "@", " @ ", " "]) + rng.choice([_code(rng, w), _detail(rng)])
    return out


def _random_directory_line(rng, w):
    """Names in front of directory addresses, and what comes close to them."""
    out = rng.choice(_HEADS)
    for n in range(rng.randint(1, 3)):
        if n:
            out += rng.choice(_COMMAS + (" on ", ": "))
        roll = rng.random()
        if roll < 0.2:
            out += _detail_address(rng, w)
        elif roll < 0.4:
            out += _lone_address(rng, w)
        else:
            out += _given(rng, w) + _address(rng, w)
    return out + rng.choice(["", "", ",", ";", " on 03/14/2019", " \u4e2d", "/"])


def _random_directory_end_line(rng, w):
    """A list of addresses that the line end cuts off inside a name."""
    out = rng.choice(_HEADS)
    if rng.random() < 0.7:
        out += _given(rng, w)
    out += _address(rng, w) + rng.choice(_COMMAS)
    if rng.random() < 0.2:
        out += _given(rng, w) + _address(rng, w) + rng.choice(_COMMAS)
    out += rng.choice([_given(rng, w)] * 6 + [_detail(rng), ""])
    return out + rng.choice([""] * 12 + [".", ",", " ", "  ", ";", "\u4e2d", " x", " 7", "/", " *"])


def _random_list_line(rng, w):
    """Items "Surname, Given" with ";", ":" and what breaks them around."""
    out = rng.choice(_HEADS)
    for n in range(rng.randint(1, 4)):
        if n:
            out += rng.choice(["; "] * 8 + [";", " ; ", ";  ", ": ", ", ", " ", ". "])
        out += rng.choice([_word(rng, w)] * 8 + [_single(rng), _given(rng, w)])
        out += rng.choice(_COMMAS)
        out += rng.choice([_given_name(rng, w)] * 14 + [
            _word(rng, w), _word(rng, w), _single(rng), _given(rng, w), _detail(rng)])
        if rng.random() < 0.4:
            out += rng.choice([" ", " ", "", "  "]) + _single(rng)
        if rng.random() < 0.05:
            out += _address(rng, w)
    return out + rng.choice(["", "", "", ";", ":", ".", ",", " x", "\u4e2d", " "])


def _cut(rng, make, w, count):
    """`count` made lines, a third of them with a line end at any point."""
    lines = []
    while len(lines) < count:
        line = make(rng, w)
        if rng.random() < 0.33 and line:
            at = rng.randrange(len(line) + 1)
            lines += [line[:at], line[at:]]
        else:
            lines.append(line)
    return lines


HEADER_MAKERS = (_random_directory_line, _random_directory_end_line, _random_list_line)


GENERATORS = (
    (_sentence, 8000), (_punctuated, 2500), (_joined, 3500), (_initials, 2500),
    (_next_to_details, 2500), (_form, 2500), (_random, 1500), (_small_random, 2000),
    (_short, 1000), (_broken, 1000),
    (_many_initials, 4000),
    (_random_directory_line, 3000), (_random_directory_end_line, 2000), (_random_list_line, 2000),
)


def name_lines(model, share=1.0, seeds=SEEDS):
    w = Words(model)
    lines = []
    for seed in seeds:
        rng = random.Random(seed)
        for make, count in GENERATORS:
            lines += [make(rng, w) for _ in range(int(count * share) // len(seeds) + 1)]
    return lines


def long_lines(model, length):
    w = Words(model)
    rng = random.Random(21)
    lines = []
    for make in (_sentence, _joined, _initials, _next_to_details, _form, _many_initials,
                 *HEADER_MAKERS):
        line = ""
        while len(line) < length:
            line += make(rng, w) + " "
        lines.append(line[:length])
    # Nothing but name words, so that every rule that can act does.
    lines.append(("Dear Mr. John A. Smith, " * (length // 10))[:length])
    return lines


# -- comparing -----------------------------------------------------------------

def expected(line, model, shaper):
    """CoreText shapes what is on each side of a character outside the font on its own, as a
    browser does when it takes that character from another font. So the structured rules see a
    line edge there."""
    if shaper != "coretext":
        return expected_mask(line, model)
    out, piece = "", ""
    for char in line:
        if char in names.IN_FONT:
            piece += char
        else:
            out += expected_mask(piece, model) + "."
            piece = ""
    return out + expected_mask(piece, model)

def mismatches(lines, want, font, shaper):
    got = font_mask(lines, font, shaper)
    bad = [(line, w, g) for line, w, g in zip(lines, want, got) if w != g]
    bad.sort(key=lambda b: len(b[0]))
    return bad


class Compare(unittest.TestCase):
    def check(self, lines, font, model, label):
        for shaper in SHAPERS:
            want = [expected(line, model, shaper) for line in lines]
            marked = sum("X" in w for w in want)
            with self.subTest(shaper=shaper):
                bad = mismatches(lines, want, font, shaper)
                print(f"\n{label}, {shaper}: {len(lines)} lines, {marked} with a match, "
                      f"{len(bad)} mismatches")
                self.assertEqual(len(bad), 0, "shortest mismatches (text, model, font):\n"
                                 + "\n".join(map(repr, bad[:10])))


class NameDifferentialTest(Compare):
    def test_made_lines(self):
        lines = name_lines(MODEL)
        self.assertGreaterEqual(len(lines), 20_000)
        self.check(lines, PATHS["ttf"], MODEL, "names")

    def test_very_long_lines(self):
        for shaper, length in (("ot", 60_000), ("coretext", CORETEXT_LINE)):
            if shaper not in SHAPERS:
                continue
            lines = long_lines(MODEL, length)
            want = [expected(line, MODEL, shaper) for line in lines]
            with self.subTest(shaper=shaper):
                self.assertEqual(
                    [i for i, (w, g) in enumerate(zip(want, font_mask(lines, PATHS["ttf"], shaper)))
                     if w != g], [])

    @unittest.skipUnless(TRAIN.exists(), "no data/")
    def test_training_text(self):
        try:
            import pyarrow.parquet as parquet
        except ImportError as error:
            self.skipTest(str(error))
        texts = parquet.ParquetFile(TRAIN).read_row_group(0, columns=["text"])["text"].to_pylist()
        rng = random.Random(5)
        lines = []
        for text in texts[:700]:
            for line in text.splitlines():
                line = line.replace("\t", " ").replace(SOFT_HYPHEN, "")
                # Only characters that reach the font as one glyph each.
                line = "".join(c for c in line if c in names.IN_FONT or c in OUTSIDE)
                while line:  # half of it wrapped, as a browser would
                    cut = rng.randint(30, 100) if rng.random() < 0.5 else CORETEXT_LINE
                    lines.append(line[:cut])
                    line = line[cut:]
        self.check(lines, PATHS["ttf"], MODEL, "training text")


# -- initials in front of a name -------------------------------------------------

INITIAL_LINES = (
    "J. K. Smith", "cc: J. K. Rowling", "J.K. Smith", "J. Smith", "J.Smith", "J. R. R. Tolkien",
    "J.R.R. Tolkien", "J.R.R.Tolkien", "A. B. Zorbek", "cc: J. K. Zorbek", "J.K. ZORBEK",
    "A. B. McZorbek", "J. Zorbek", "cc: J. Zorbek", "j. k. Zorbek", "J. K. zorbek",
    "J K Zorbek", "Jo. K. Zorbek", "J. K, Zorbek", "J. K. 4 Zorbek", "J. K. \u4e2d Zorbek",
    "J. K.  Zorbek", "J.  K. Zorbek", "U.S. J. K. Smith", "the U.S. Zorbek report",
    "U.S.A. Today", "A. Introduction", "B. Scope and Purpose", "Plan B. Nobody agreed",
    "Plan B. Zorbek", "Appendix A. B. Zorbek", "J. K. 416-555-0199", "J. K. a@b.ca",
    "J. K. Smith, 123 Main Street", "J. K. Smith SSN 078-05-1120",
    "E. coli was found. I. agreed.", "John Q. Smith", "John J. K. Smith", "J. K.",
    "Signed by J. K. L. M. N. Zorbek today", "É. Ø. Zorbek", "J. K. *Zorbek*", "J. K. A.",
    "J. K. A. B.", "Smith J. K. Zorbek",
)


ABBREVIATION_PHRASES = (
    "the U.S. Embassy", "U.S. Senate", "U.S. Army", "U.S. Marshals", "U.S. Census Bureau",
    "the U.K. Parliament", "D.C. Metro", "B.C. Wildfire", "P.O. Drawer", "P.S. Thanksgiving",
    "L.A. Lakers", "N.Y. Yankees", "R.S.V.P. Regrets",
)


def _wraps(lines):
    """The lines, and both sides of a wrap at each space, as lines of their own."""
    out = []
    for line in lines:
        out.append(line)
        for at, char in enumerate(line):
            if char == " ":
                out += [line[:at], line[at + 1:], line[:at + 1]]
    return out


class InitialsTest(Compare):
    def test_abbreviations_are_no_initials(self):
        """Every excluded pair in front of an unlisted word, and next to it the same letters in
        the other order, after a third initial, and in front of a name."""
        lines = list(ABBREVIATION_PHRASES)
        for a, b in names.NOT_INITIALS:
            for gap in ("", " "):
                pair = f"{a}.{gap}{b}."
                lines += [f"the {pair} Zorbek", f"{pair} ZORBEK today", f"{b}.{gap}{a}. Zorbek",
                          f"J.{gap}{pair} Zorbek", f"{pair}{gap}K. Zorbek", f"{pair} Smith",
                          f"{a}. {b} Zorbek", f"{a}{b}. Zorbek", f"{a.lower()}.{b}. Zorbek"]
        lines = _wraps(lines)
        self.check(lines, PATHS["ttf"], MODEL, "abbreviations")
        # Nothing is hidden, unless the words after the letters are a name by themselves (the
        # model says so of "Census Bureau"): then the letters are initials in front of a name.
        phrases = [x for x in ABBREVIATION_PHRASES
                   if not MODEL.name_spans(re.split(r"\. ", x)[-1])]
        self.assertGreaterEqual(len(phrases), len(ABBREVIATION_PHRASES) - 2)
        for shaper in SHAPERS:
            with self.subTest(shaper=shaper):
                got = font_mask(phrases, PATHS["ttf"], shaper)
                self.assertEqual([x for x, m in zip(phrases, got) if "X" in m], [])

    def test_initials_and_every_wrap_of_them(self):
        """The whole lines, and both sides of a wrap at each space, as lines of their own."""
        self.check(_wraps(INITIAL_LINES), PATHS["ttf"], MODEL, "initials")

    def test_initials_are_hidden_with_the_name(self):
        for line, hidden in (("J. K. Smith", "J. K. Smith"), ("cc: J. K. Rowling", "J. K. Rowling")):
            want = "".join("X" if i >= line.index(hidden) else "." for i in range(len(line)))
            for shaper in SHAPERS:
                with self.subTest(line=line, shaper=shaper):
                    self.assertEqual(font_mask([line], PATHS["ttf"], shaper), [want])


# -- the surname in front of a comma ---------------------------------------------

COMMA_LINES = (
    "Okonjo, Helen", "| Okonjo, Helen | Room 12 |", "OKONJO, HELEN", "Okonjo,Helen",
    "Okonjo , Helen", "Okonjo,  Helen", "Okonjo,\u00a0Helen", "Okonjo,\u00a0 Helen",
    "**Okonjo**, Helen", "Okonjo, **Helen**", "Okonjo,_Helen_",
    "Okonjo, *Helen", "Okonjo,* Helen", "In Zorbek, Maria met him", "Zorbek, Maria Elena met him",
    "Zorbek, Maria Elena Sofia met him", "Zorbek, Maria Elena Sofia Lucia met him",
    "Zorbek, Maria J. Smith met him", "Zorbek, J. Smith", "Zorbek, J Smith",
    "Zorbek, Maria, Lisson, Peter", "Zorbek, Lisson, Peter", "Zorbek, Maria 7 met",
    "Zorbek, Maria.", "Zorbek; Maria", "Zorbek. Maria", "zorbek, Maria", "Smith, John",
    "Zorbek, \u4e2d Maria", "Zorbek, pam_Maria", "Zorbek, a@b.ca Maria",
    "Halifax, Nova Scotia B3J 2K9", "Regards, Maria Lee", "ZORBEK, MARIA ELENA", "Zorbek, Maria Elena",
    "at Zorbek, Maria", "At Zorbek, Maria", "met Zorbek, Maria.", "7 Zorbek, Maria", "Zorbek, Maria J Smith",
    "To: Dana Whitfield/HOU/ZQX@ZQX, Marcus Lee/NA/Corp@Corp",
    "Whitfield/HOU/ZQX@ZQX, Maria Lee/NA/Corp", "cc: Priya Venkat/NA/Corp@Zorbek, Maria",
    "cc: Dana Whitfield/HOU/ZQX, Maria Lee/NA/Corp", "To: Zorbek, Maria", "(Zorbek, Maria)",
    "cc: Corp@Carter, Maria", "cc: Corp/Smith, Maria", "Corp@ Zorbek, Maria", "HOU / Zorbek, Maria",
    "Corp@**Zorbek**, Maria", "Corp@\u00a0ZORBEK, MARIA", "Corp@\u4e2dZorbek, Maria",
    "Zorbek, Maria @", "a@b.ca/Zorbek, Maria",
)


def _random_comma_line(rng, model):
    words = sorted(model.classes) + ["zed", "lisson", "bann", "kowalski", "smithson", "Q"]
    out = rng.choice(["", "", "ann ", "x. ", "7 "])
    for _ in range(rng.randint(1, 3)):
        for i in range(rng.randint(2, 6)):
            word = rng.choice(words)
            if i == 0:  # an address or a code path in front of the word
                out += rng.choice([""] * 6 + ["@", "@ ", "/", "/ ", "Corp@", "Corp@ ", "HOU/"])
            out += rng.choice([word, word.title(), word.title(), word.title(), word.upper(),
                               word[:1].upper(), word[:-1] + word[-1:].upper()])
            out += rng.choice([", "] * 4 + [","] if i == 0 else [" "] * 6 + [
                ", ", ",", "  ", ",  ", ",* ", " , ", ". ", "-", "'", " 7 ", "中"])
    return out


class CommaTest(Compare):
    def test_lines_and_every_wrap_of_them(self):
        self.check(_wraps(COMMA_LINES), PATHS["ttf"], MODEL, "surname comma")

    def test_made_lines(self):
        rng = random.Random(8)
        w = Words(MODEL)
        lines = []
        for _ in range(3000):
            first = w.shaped(rng, rng.choice(w.names))
            lines.append(w.shaped(rng) + rng.choice([", ", ",", ",  ", ", *", "*, "]) + first
                         + rng.choice(["", " ", " said", " Lee", ", ", " J. ", " and"])
                         + rng.choice(["", " " + w.shaped(rng)]))
            lines.append(_random_comma_line(rng, MODEL))
        self.check(lines, PATHS["ttf"], MODEL, "surname comma, made")

    def test_soft_hyphens(self):
        lines = [t.replace("|", SOFT_HYPHEN) for t in (
            "Okon|jo, Helen", "Okonjo|, Helen", "Okonjo,| Helen", "Okonjo, |Helen",
            "Okonjo,| |Helen", "Okonjo, | Helen", "Okonjo,|  Helen", "Okonjo,| * Helen")]
        self.assertEqual(mismatches(lines, [expected_mask(x, MODEL) for x in lines],
                                    PATHS["ttf"], "ot"), [])


# -- the steps for e-mail headers ------------------------------------------------

DIRECTORY_LINES = (
    "To: Ysolde Quellmar/NYC/Orvane@Orvane, Dana R. Lee/TOR/Halden",
    "Forwarded by Kazimir Haverkamp/CHI/Halden on 03/14/2019 10:02 AM",
    "cc: Marcus Whitfield/Orvane@Orvane, Chris Holland/NYC/Orvane@ORVANE",
    "Dana Lee/ET&S/Zorbek@ZORBEK, Mary Theresa Okonjo/Zorbek Communications@Zorbek Communications",
    "Quellmar/NYC/Orvane@Orvane, Helen J Okonjo/NYC/Orvane",
    "By /s/ Jane Parker          By /s/ Ysolde Quellmar",
    "Assembler Option for Productname/MVS and Web/WAP services",
    "offering services in a MVNO/ESP/SP model", "the Seller/Buyer/Agent and/or its c/o address",
    "Trading Floor/TOR/Orvane@Orvane, Legal/NYC/Orvane",
    "Rates for Mon/Wed/Fri and Win/Mac/Linux builds",
    "Q. Dana R Theresa Quellmar/NYC/Orvane", "J. K. Legal/NYC/Orvane", "J K Quellmar/NYC/Orvane",
    "U. S. Quellmar/NYC/Orvane", "Dana U.S. Legal/NYC/Orvane", "Ysolde Quellmar/a@b.ca",
    "Ysolde Quellmar/(416) 555-0199 x", "Quellmar/A B C/Orvane", "Quellmar/A B C D/Orvane",
    "Quellmar/ET&/Orvane", "Quellmar/A/Orvane", "Quellmar/s/Orvane", "x@Quellmar/NYC/Orvane",
    "x / Quellmar/NYC/Orvane", "pam_Quellmar/NYC/Orvane", "Quellmar\u4e2d/NYC/Orvane",
    "Quellmar/NYC\u4e2d/Orvane", "Chromium/118.0.0.0", "CriOS/124.0.0.0 Mobile/15E148",
    "Safari/537.36 Edg/122.0.0.0", "Zorbek/416-555-0199",
    "Kubernetes/Docker/Linux and Python/Java/Go", "Excel/Word/PowerPoint or Visa/Mastercard/Amex",
    "Quellmar/NYC/Orvane", "Quellmar/Legal/Orvane",
    "Quellmar/Legal/Orvane@Orvane, Dana Lee/TOR/Halden",
    "Quellmar/Orvane@Halden, Dana Lee/TOR/Halden",
    "Quellmar/Zorbek Communications@Zorbek Communications, Dana Lee/TOR/Halden",
    "Ysolde Quellmar/Legal/Orvane", "Y. Quellmar/Legal/Orvane", "Quellmar/Legal@Orvane",
    "Quellmar/Legal/Halden Gas Co@x", "Quellmar/Legal/A B C D@x", "Quellmar/Legal/Orvane/NYC@x",
    "Quellmar/Big Legal Co/ET & S@x", "Quellmar/legal/Orvane@x",
    "To: Dana Lee/TOR/Halden@Halden, Kazimir Haverkamp/Orvane@Orvane",
    "To: Kazimir Haverkamp/Orvane@Orvane, Dana Lee/TOR/Halden@Halden",
    "Kazimir Haverkamp/Orvane@Orvane", "Kazimir Haverkamp/Orvane@OrvaneXGate",
    "Kazimir Haverkamp/Orvane@Orvane, Ysolde Quellmar/Orvane@Orvane", "Quellmar/Orvane@Orvane",
    "Kazimir J. Haverkamp/416-555-0199", "Lee/a@b.ca", "x/Lee/a@b.ca", "Dana HAVERKAMP/a@b.ca",
)

DIRECTORY_END_LINES = (
    "To: Dana Lee/TOR/Halden@Halden, Ysolde", "cc: Kazimir Haverkamp/CHI/Halden, Dana R.",
    "Marcus Whitfield/NYC/Orvane@Orvane, Mary Theresa", "Dana Lee/TOR/Halden@Halden, thanks",
    "Dana Lee/TOR/Halden@Halden, Legal", "Thanks, Dana", "x/NYC, Ysolde", "x@ET&S, Ysolde B",
    "x/Zorbek Gas, Ysolde B.", "x/a@b.ca, Ysolde", "a@b.ca, Ysolde", "NYC, Ysolde",
    "x/NYC, Ysolde Maria", "x/NYC, Ysolde Maria C.", "x/NYC, Ysolde B C", "x/NYC, Ysolde B C.",
    "x/NYC, Ysolde Maria Dana", "x/NYC, Ysolde B. Maria", "x/NYC, Ysolde.", "x/NYC,  Ysolde",
    "x/NYC, *Ysolde", "x/NYC, Ysolde, ", "x/NYC, Ysolde\u4e2d and", "x/NYC, U.S. Ysolde",
    "x/NYC, Ysolde U.S.", "x/A B C, Ysolde", "x/A B C D, Ysolde", "x/&, Ysolde",
    "Dana Lee/TOR/Halden@Halden, Zorbek/dana.lee@example.com, Ysolde",
)

LIST_LINES = (
    "To: Okonjo, Helen; Stock, Maria; Quellmar, Ysolde A.; Day, Dana",
    "Cc: Haverkamp, Kazimir; Tavish, Brimley J", "Attention: Quellmar, Ysolde; Okonjo, Helen",
    "offices in Chicago, Illinois; Boston, Massachusetts; Gretna, Louisiana",
    "Dana Lee; Director, Sales; Zorbek Inc.",
    "Customer end users; Install, maintain or support Customer", "Sincerely, Maria",
    "parties: Zorbek, Inc.; Orvane, LLC; Halden, Ltd", "WHEREAS, Licensor; WHEREAS, Licensee; and",
    "Stock, Ysolde;", "; Stock, Ysolde", "; Stock, Ysolde B", "; Stock, Ysolde B.",
    "; Stock, Ysolde.", "; Stock, Ysolde B. C", "Stock, Ysolde", "x Stock, Ysolde;",
    "; Stock,  Ysolde", "; Stock,* Ysolde", "; Stock,Ysolde", "; S, Ysolde", "; Stock, ysolde",
    ";Stock, Ysolde U.S.;", "Stock, Ysolde\u4e2d; Day, Dana", "; Stock, Ysolde\u4e2d",
    "Apples, Oranges; Pears, Plums",
    "Indemnified Parties: Affiliates, Subsidiaries; Officers, Directors; Employees, Agents",
    "Products: Widgets, Gadgets; Zorbek, Orvane", "Section 2; Zorbek, Orvane; Halden",
    "To: Wei, Xiaoling; Stock, Maria; Quellmar, Ysolde A.; Day, Dana",
    "Cc: Okonjo, Helen; Quellmar, Ysolde; Haverkamp, Kazimir; Tavish, Brimley",
    "To: Quellmar, Ysolde; Haverkamp, Kazimir", "Cc: Okonjo, Helen J.; Quellmar, Ysolde",
    "Cc: Okonjo, Helen J; Quellmar, Ysolde", "Quellmar, Ysolde; Okonjo, Helen",
    "Quellmar, Ysolde B.; Okonjo, Helen", "x Quellmar, Ysolde; Okonjo, Helen",
    "Quellmar, Ysolde; Okonjo,  Helen", "Quellmar, Ysolde; Okonjo, Helen x",
    "Helen; Quellmar, Ysolde; Haverkamp, Kazimir", "U.S.; Quellmar, Ysolde",
    "Dana R.; Quellmar, Ysolde B.; Haverkamp, Kazimir;",
)


class HeaderTest(Compare):
    def lines_and_made_lines(self, fixed, make, label):
        self.check(_wraps(fixed), PATHS["ttf"], MODEL, label)
        lines = _cut(random.Random(9), make, Words(MODEL), 8000)
        self.check(lines, PATHS["ttf"], MODEL, label + ", made")

    def test_directory_addresses(self):
        self.lines_and_made_lines(DIRECTORY_LINES, _random_directory_line, "directory")

    def test_line_end_in_a_list_of_addresses(self):
        self.lines_and_made_lines(DIRECTORY_END_LINES, _random_directory_end_line, "directory end")

    def test_lists_with_semicolons(self):
        self.lines_and_made_lines(LIST_LINES, _random_list_line, "list")

    def test_soft_hyphens(self):
        lines = [t.replace("|", SOFT_HYPHEN) for t in (
            "Quell|mar/NYC/Orvane", "Quellmar|/NYC/Orvane", "Quellmar/|NYC|/Orvane",
            "Dana| R.| Lee/NYC/Orvane", "x/NYC,| Ysolde", "x/NYC,| | Ysolde", "x/NYC, Ysolde|",
            "x/NYC, Ysolde B|.", "; Stock|, Ysolde|;", "; Stock,|  Ysolde", "|Stock, Ysolde;")]
        self.assertEqual(mismatches(lines, [expected_mask(x, MODEL) for x in lines],
                                    PATHS["ttf"], "ot"), [])


# -- a model made at random ----------------------------------------------------

def random_model(seed):
    """Uses everything the model format allows, more than a trained model does."""
    rng = random.Random(seed)
    classes = 6
    vocabulary = ["a", "b", "ab", "ann", "anna", "bo", "jo", "smith", "dear", "mr", "é", "zoë",
                  "o", "neil", "kim", "lee", "sam", "the", "x", "annabel", "an"]
    lists = [[] for _ in range(classes)]
    for word in vocabulary:
        lists[rng.randrange(classes)].append(word)
    endings = {e: rng.randrange(classes) for e in
               ("ez", "son", "ski", "nn", "an", "th", "ith", "mith", "é", "oë", "ll", "ell")
               if len(e) >= 2}
    init = [rng.getrandbits(5) for _ in range(classes)]
    codes = [names.NUMBER, names.PII, names.BOS, names.EOS,
             names.PUNCT_BASE + names.PUNCT.index("."), names.PUNCT_BASE + names.PUNCT.index(","),
             names.PUNCT_BASE + names.PUNCT.index("-"), names.OTHER, *range(classes)]

    def a_tag():
        kind = rng.choice(codes)
        if kind < classes:
            return kind, rng.randrange(5), rng.randrange(2)
        return kind, names.NOT_A_WORD, 0

    def a_test():
        offset = rng.choice([-3, -2, -1, -1, 1, 1, 2, 3])
        attribute = rng.randrange(5)
        kind, shape, flag = a_tag()
        value = {names.A_KIND: kind, names.A_SHAPE: shape, names.A_FLAG: flag,
                 names.A_KIND_SHAPE: kind * 8 + shape, names.A_SHAPE_FLAG: shape * 2 + flag}
        return [offset, attribute, value[attribute]]

    rules = [[rng.randrange(2), rng.choice([-1, -1, *range(classes)]),
              rng.choice([-1, -1, -1, 0, 1, 2, 3, 4]),
              [a_test() for _ in range(rng.choice([0, 1, 1, 2, 2, 3]))]]
             for _ in range(150)]
    # A rule with no test at all would undo much of the work before it.
    rules = [r for r in rules if r[3] or r[1] >= 0 and r[2] >= 0]
    return {"words": [" ".join(x) for x in lists], "endings": endings, "init": init,
            "rules": rules}


def _random_model_line(rng, model):
    words = sorted(model.classes) + ["zed", "lisson", "bann", "kowalski", "smithson", "Q", "j"]
    out = ""
    for _ in range(rng.randint(1, 10)):
        word = rng.choice(words)
        out += rng.choice([word, word.title(), word.title(), word.upper(), word[:1].upper(),
                           word[:-1] + word[-1:].upper()])
        out += rng.choice([" "] * 8 + ["", ". ", ".", ", ", "-", "'", " 7 ", " a@b.ca ", "中",
                                       " ? ", "  ", " J. ", " J ", "7", "a@b.ca"])
    return out


def _random_initials_line(rng, model):
    words = sorted(model.classes) + ["zed", "lisson", "bann", "kowalski", "smithson"]
    out = rng.choice(["", "", "ann ", "x. ", "U.S. ", "7 "])
    for _ in range(rng.randint(1, 4)):
        out += _initial_run(rng) + rng.choice([" "] * 5 + ["", "  ", " 7 ", ", "])
        word = rng.choice(words)
        out += rng.choice([word, word.title(), word.title(), word.upper(),
                           word[:-1] + word[-1:].upper(), "A", "J"])
        out += rng.choice([" "] * 6 + [". ", ", ", ".", "-", "'", "中"])
    return out


class RandomModelTest(Compare):
    def test_random_models(self):
        for seed in (1, 2, 3):
            with self.subTest(seed=seed):
                path = Path(_tmp.name) / f"model{seed}.json"
                path.write_text(json.dumps(random_model(seed)), encoding="utf-8")
                font = build.build(Path(_tmp.name) / f"random{seed}", model_path=path)["ttf"]
                model = names.Model.load(path)
                rng = random.Random(seed)
                lines = [_random_model_line(rng, model) for _ in range(3000)]
                lines += [_random_initials_line(rng, model) for _ in range(3000)]
                lines += [_random_comma_line(rng, model) for _ in range(3000)]
                for make in HEADER_MAKERS:
                    lines += _cut(rng, make, Words(model), 3000)
                self.check(lines, font, model, f"random model {seed}")


# -- what the rest of the font must still do -------------------------------------

class NameFeatureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = name_lines(MODEL, share=0.08)
        cls.cmap = build.TTFont(PATHS["ttf"]).getBestCmap()
        cls.plain = [[cls.cmap.get(ord(c), ".notdef") for c in line] for line in cls.lines]

    def test_ss01_turns_exactly_the_matches_into_block(self):
        for shaper in SHAPERS:
            want_masks = [expected(line, MODEL, shaper) for line in self.lines]
            got = shape_glyphs(self.lines, PATHS["ttf"], shaper, features="ss01")
            for line, mask, plain, glyphs in zip(self.lines, want_masks, self.plain, got):
                want = ["block" if m == "X" else p for m, p in zip(mask, plain)]
                self.assertEqual(glyphs, want, f"{shaper} {line!r}")

    def test_highlight_is_the_same_letter(self):
        for shaper in SHAPERS:
            got = shape_glyphs(self.lines, PATHS["ttf"], shaper)
            for line, plain, glyphs in zip(self.lines, self.plain, got):
                self.assertEqual([g.removesuffix(".T") for g in glyphs], plain,
                                 f"{shaper} {line!r}")

    def test_calt_off_leaves_text_untouched(self):
        for shaper in SHAPERS:
            for features in ("calt=0", "calt=0,ss01"):
                self.assertEqual(shape_glyphs(self.lines, PATHS["ttf"], shaper, features),
                                 self.plain, f"{shaper} {features}")

    def test_one_cluster_and_one_cell_per_character(self):
        """Selection and the caret work character by character."""
        path = Path(_tmp.name) / "clusters.txt"
        path.write_text("".join(line + "\n" for line in self.lines), encoding="utf-8")
        for shaper in SHAPERS:
            out = subprocess.run(
                ["hb-shape", f"--shaper={shaper}", "--output-format=json",
                 f"--text-file={path}", str(PATHS["ttf"])],
                capture_output=True, encoding="utf-8", check=True).stdout
            rows = out.split("\n")[: len(self.lines)]
            for line, row in zip(self.lines, rows):
                glyphs = json.loads(row) if row.strip() else []
                self.assertEqual([g["cl"] for g in glyphs], list(range(len(line))),
                                 f"{shaper} {line!r}")
                self.assertEqual({(g["ax"], g["ay"], g["dx"], g["dy"]) for g in glyphs} - {(600, 0, 0, 0)},
                                 set(), f"{shaper} {line!r}")


class SoftHyphenTest(unittest.TestCase):
    """A shaper hides the soft hyphen and steps over it; the model skips it. CoreText drops its
    glyph, so only HarfBuzz can be compared glyph by glyph."""

    def test_in_and_between_words(self):
        lines = [t.replace("|", SOFT_HYPHEN) for t in (
            "Dear Mary|Smith, ok", "Trem|blay", "Dear John |Smith", "J.| Smith", "J|. Smith",
            "John A|. Smith", "John A.| Smith", "|Dear Ann", "John|-Paul", "John-|Paul",
            "U|.S. Zorbek", "U.|S. Zorbek", "U.S|. Zorbek", "x|U.S. Zorbek", "12|34", "Dear Ann|", "Ann || Lee", "Trem|J. Smith", "Trem|J.Smith", "J.|K. Smith",
            "J. K|. Smith", "x|J. K. Zorbek", "J. K.| Zorbek", "J.| K. Zorbek", "J|. K. Zorbek")]
        rng = random.Random(9)
        initials = [line for line in INITIAL_LINES for _ in range(20)]
        for line in name_lines(MODEL, share=0.1) + initials:
            for _ in range(rng.randint(1, 3)):
                at = rng.randrange(len(line) + 1)
                line = line[:at] + SOFT_HYPHEN + line[at:]
            # The structured rules also step over a soft hyphen, and the oracle does not, so
            # only lines without structured details compare.
            if not find_spans(line) and not find_spans(line.replace(SOFT_HYPHEN, "")):
                lines.append(line)
        bad = mismatches(lines, [expected_mask(line, MODEL) for line in lines], PATHS["ttf"], "ot")
        self.assertEqual(bad[:10], [])


if __name__ == "__main__":
    unittest.main()
