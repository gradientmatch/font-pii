"""Finds personal names in one shaped line of text. Plain Python, no dependencies.

Everything here must be expressible as OpenType rules (docs/NAMES.md): a word list and a list of
endings give each word a class, class and shape give a starting name flag, and ordered context
rules change the flag. One rule runs over the whole line from left to right, and a change is seen
by the tokens that follow within the same rule, as in a GSUB lookup.

Data file (names_model.json):
  words    list of 0..n classes; entry c is a space-separated string of the words of class c
  endings  {ending: class} for words that are not listed; the longest ending wins
  init     list per class of a bit mask over shapes: bit s set means "starts as a name"
  rules    [from_flag, self_class or -1, self_shape or -1, [[offset, attribute, value], ...]]
"""
from __future__ import annotations

import json
from pathlib import Path

MODEL_PATH = Path(__file__).with_name("names_model.json")

# -- characters --------------------------------------------------------------

_FONT_RANGES = (
    (0x20, 0x7E), (0xA0, 0x17F), (0x2010, 0x2011), (0x2013, 0x2014), (0x2018, 0x201A),
    (0x201C, 0x201E), (0x2022, 0x2022), (0x2026, 0x2026), (0x20AC, 0x20AC), (0x2122, 0x2122),
)
IN_FONT = frozenset(chr(u) for low, high in _FONT_RANGES for u in range(low, high + 1))
LETTERS = frozenset(
    [chr(u) for u in range(0x41, 0x5B)]
    + [chr(u) for u in range(0x61, 0x7B)]
    + [chr(u) for u in range(0xC0, 0x180) if u not in (0xD7, 0xF7)]
)
DIGITS = frozenset("0123456789")
# Characters that are not tokens: rules see straight past them, as past a space. Spaces, and the
# Markdown marks * _ and backtick, so that "**Name:** X" reads like "Name: X", and the soft hyphen,
# which shapers hide and step over. The font compiler
# reads this constant.
SKIPPED = " \u00a0\u00ad*_`"


def _fold_char(c: str) -> str:
    low = c.lower()
    return low if len(low) == 1 else c


_FOLD = {ord(c): _fold_char(c) for c in LETTERS}


# Narrow no-break, thin and figure space: the font draws them with the glyph of U+00A0.
NARROW_SPACES = str.maketrans(dict.fromkeys("\u202f\u2009\u2007", "\u00a0"))


def fold(word: str) -> str:
    """Lower case, one character for one character (the font maps glyph to glyph)."""
    return word.translate(_FOLD)


# -- token kinds and shapes ----------------------------------------------------

LOWER, CAPITALISED, CAPS, ONE_CAPITAL, MIXED, NOT_A_WORD = range(6)

# K codes. Below 64 a K code is the class of a word.
BOS, EOS, NUMBER, PII = 64, 65, 66, 67
PUNCT = list(".,:;-'\"()[]{}/\\|#*@&_=<>+!?$%^`~") + ["\u2013", "\u2022", "\u2026"]
PUNCT_BASE = 68
OTHER = PUNCT_BASE + len(PUNCT)
_PUNCT_CODE = {c: PUNCT_BASE + i for i, c in enumerate(PUNCT)}
for _from, _to in (
    ("\u2019", "'"), ("\u2018", "'"), ("\u201a", "'"), ("\u201c", '"'), ("\u201d", '"'),
    ("\u201e", '"'), ("\u2014", "\u2013"), ("\u2010", "-"), ("\u2011", "-"),
):
    _PUNCT_CODE[_from] = _PUNCT_CODE[_to]

WINDOW = 3
_DOT = _PUNCT_CODE["."]
_COMMA = _PUNCT_CODE[","]
# Name words the step for a surname in front of a comma looks over (Model.apply_comma).
COMMA_NAMES = 3
# What may stand between that comma and the name behind it.
COMMA_GAPS = frozenset(("", " ", "\u00a0"))
# Tokens that make the word behind them no surname for that step: a site or organisation code of
# a directory address ("NA/Corp@Zorbek, Maria").
COMMA_NOT_BEHIND = frozenset((_PUNCT_CODE["@"], _PUNCT_CODE["/"]))
# The three steps for e-mail headers. Tokens of a directory code at most ("ET&S" is three,
# "Zorbek Communications" two).
DIRECTORY_CODE = 3
# Name words the directory step looks over in front of the surname.
DIRECTORY_GIVEN = 2
# The shapes of a word that may be a whole name.
UPPER = (CAPITALISED, CAPS, MIXED)
_SLASH, _AT, _AMP, _SEMI, _COLON = (_PUNCT_CODE[c] for c in "/@&;:")
# Classes of words the word list does not hold: 0 unknown, 1 and 2 decided by the ending.
UNLISTED = frozenset((0, 1, 2))
# Letter pairs that are abbreviations far more often than initials ("U.S. Senate"): two of them in a
# row are no evidence for the word after them.
NOT_INITIALS = (
    "US", "UK", "UN", "EU", "DC", "BC", "PO", "PS", "AM", "PM", "NY", "LA", "NW", "NE", "SW",
    "SE", "MD", "RN", "NB", "NS", "NJ", "NC", "SC", "NH", "NM", "ND", "SD", "RI", "WV", "IT",
    "HR", "VP", "AI", "TV", "PR", "QA", "ID", "OK", "SA", "BA", "MA", "BS", "MS", "ER",
)

# Attributes a rule can test on a neighbour. Each one is a set of tags in the font.
A_KIND, A_SHAPE, A_FLAG, A_KIND_SHAPE, A_SHAPE_FLAG = range(5)


def shape_of(word: str) -> int:
    folded = fold(word)
    if folded == word:
        return LOWER
    if len(word) == 1:
        return ONE_CAPITAL
    if word[0] != folded[0] and word[1:] == folded[1:]:
        return CAPITALISED
    if all(a != b for a, b in zip(word, folded)):
        return CAPS
    return MIXED


def tokenize(line: str, taken=()) -> list[list[tuple[int, int, int]]]:
    """Splits a line into segments of tokens (start, end, kind). kind is -1 for a word.

    Characters in `taken` become one PII token per unbroken run. A character outside the font
    ends the segment, because a browser starts a new shaping run there.
    """
    line = line.translate(NARROW_SPACES)
    hidden = bytearray(len(line))
    for start, end in taken:
        hidden[start:end] = b"\x01" * (end - start)
    segments, tokens = [], []
    i, n = 0, len(line)
    while i < n:
        c = line[i]
        j = i + 1
        if hidden[i]:
            while j < n and hidden[j]:
                j += 1
            tokens.append((i, j, PII))
        elif c in LETTERS:
            while j < n and line[j] in LETTERS and not hidden[j]:
                j += 1
            tokens.append((i, j, -1))
        elif c in DIGITS:
            while j < n and line[j] in DIGITS and not hidden[j]:
                j += 1
            tokens.append((i, j, NUMBER))
        elif c in SKIPPED:
            pass
        elif c in IN_FONT:
            tokens.append((i, i + 1, _PUNCT_CODE.get(c, OTHER)))
        elif tokens:
            segments.append(tokens)
            tokens = []
        i = j
    if tokens:
        segments.append(tokens)
    return segments


# -- spans -------------------------------------------------------------------

_JOINERS = frozenset((" ", "-", "'", "\u2019"))


def _plain(gap: str) -> str:
    return gap.translate(NARROW_SPACES).replace("\u00a0", " ").replace("\u2011", "-")


def join_names(line: str, words: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Joins the words tagged as names (in line order) into name spans."""
    spans: list[tuple[int, int]] = []
    last = None  # the previous name word
    for start, end in words:
        if last is not None:
            gap = _plain(line[last[1]:start])
            left_is_initial = last[1] - last[0] == 1 and shape_of(line[last[0]]) == ONE_CAPITAL
            if (
                gap in _JOINERS
                or (left_is_initial and gap in (".", ". "))
                or _is_initial_gap(gap)
            ):
                spans[-1] = (spans[-1][0], end)
                last = (start, end)
                continue
        spans.append((start, end))
        last = (start, end)
    return spans


def _is_initial_gap(gap: str) -> bool:
    """One space, a capital letter, an optional dot, one space."""
    if len(gap) not in (3, 4) or gap[0] != " " or gap[-1] != " ":
        return False
    return gap[1] in LETTERS and shape_of(gap[1]) == ONE_CAPITAL and gap[2:-1] in ("", ".")


# -- the model -----------------------------------------------------------------

class Model:
    def __init__(self, data: dict):
        self.classes = {}
        for number, words in enumerate(data["words"]):
            for word in words.split():
                self.classes[word] = number
        self.endings = data["endings"]
        self.ending_lengths = sorted({len(e) for e in self.endings}, reverse=True)
        self.init = data["init"]
        self.rules = [
            (flag, cls, shape, tuple(tuple(t) for t in tests))
            for flag, cls, shape, tests in data["rules"]
        ]

    @classmethod
    def load(cls, path=MODEL_PATH) -> "Model":
        with open(path, encoding="utf-8") as handle:
            return cls(json.load(handle))

    def word_class(self, word: str) -> int:
        word = fold(word)
        found = self.classes.get(word)
        if found is not None:
            return found
        for length in self.ending_lengths:
            if len(word) > length:
                found = self.endings.get(word[-length:])
                if found is not None:
                    return found
        return 0

    def states(self, line: str, tokens) -> tuple[list[int], list[int], list[int]]:
        """K code, shape and starting flag of every token."""
        kinds, shapes, flags = [], [], []
        for start, end, kind in tokens:
            if kind < 0:
                word = line[start:end]
                number, shape = self.word_class(word), shape_of(word)
                kinds.append(number)
                shapes.append(shape)
                flags.append(self.init[number] >> shape & 1)
            else:
                kinds.append(kind)
                shapes.append(NOT_A_WORD)
                flags.append(0)
        return kinds, shapes, flags

    def apply_rules(self, kinds, shapes, flags, rules=None) -> list[int]:
        """The flags after all rules. The three lists describe one segment."""
        kinds = [BOS] * WINDOW + kinds + [EOS] * WINDOW
        shapes = [NOT_A_WORD] * WINDOW + shapes + [NOT_A_WORD] * WINDOW
        flags = [0] * WINDOW + flags + [0] * WINDOW
        words, by_class = [], {}
        for p, kind in enumerate(kinds):
            if kind < BOS:
                words.append(p)
                by_class.setdefault(kind, []).append(p)
        for flag, cls, shape, tests in self.rules if rules is None else rules:
            for p in words if cls < 0 else by_class.get(cls, ()):
                if flags[p] != flag or (shape >= 0 and shapes[p] != shape):
                    continue
                for offset, attribute, value in tests:
                    q = p + offset
                    if attribute == A_KIND:
                        seen = kinds[q]
                    elif attribute == A_SHAPE:
                        seen = shapes[q]
                    elif attribute == A_FLAG:
                        seen = flags[q]
                    elif attribute == A_KIND_SHAPE:
                        seen = kinds[q] * 8 + shapes[q]
                    else:
                        seen = shapes[q] * 2 + flags[q]
                    if seen != value:
                        break
                else:
                    flags[p] = 1 - flag
        return flags[WINDOW:-WINDOW]

    def could_be_name(self, kind: int, shape: int) -> bool:
        """A word the list does not hold, or one of a class that starts as a name in its shape;
        never a word in lower case."""
        return (kind < BOS and shape in (CAPITALISED, CAPS, MIXED)
                and (kind in UNLISTED or bool(self.init[kind] >> shape & 1)))

    def is_name(self, kind: int, shape: int, flag: int) -> bool:
        """A word not in lower case and no single letter that is tagged or could be a name."""
        return kind < BOS and shape in UPPER and (bool(flag) or self.could_be_name(kind, shape))

    def apply_middle(self, kinds, shapes, flags) -> list[int]:
        """The surname behind a middle initial: a step after all rules, before the initials step.

        A word that could be a name (could_be_name) is one when in front of it stand a word
        tagged as a name that is no single capital letter, then one capital letter, with or
        without "." behind it. It goes from left to right, and a change is seen by the words that
        follow, as in a GSUB lookup.
        """
        def initial_after_name(c: int) -> bool:  # c is the capital letter
            return (c >= 1 and kinds[c] < BOS and shapes[c] == ONE_CAPITAL and flags[c - 1]
                    and shapes[c - 1] != ONE_CAPITAL)

        for q in range(2, len(kinds)):
            if flags[q] or not self.could_be_name(kinds[q], shapes[q]):
                continue
            if initial_after_name(q - 1) or (kinds[q - 1] == _DOT and initial_after_name(q - 2)):
                flags[q] = 1
        return flags

    def initial(self, kinds, shapes, flags, p: int, pair: str = "") -> None:
        """Initials in front of a name, at token p: the step after all rules.

        Token p is a word of one capital letter, p+1 is "." and p+2 is a word. If p+2 is a name,
        p is one too. p+2 also becomes a name, with p, if p-2 and p-1 are an initial and "."
        as well (two in a row: one alone is as often "Plan B." or a list letter), and p+2 is not
        lower case and is either not in the word list (UNLISTED) or of a class that starts as a
        name in its shape. `pair` is the text of p-2 and p: an abbreviation (NOT_INITIALS) is not
        two initials.
        """
        if not (kinds[p] < BOS and shapes[p] == ONE_CAPITAL and kinds[p + 1] == _DOT and kinds[p + 2] < BOS):
            return
        q = p + 2
        if not flags[q]:
            if not (p >= 2 and kinds[p - 1] == _DOT and kinds[p - 2] < BOS and shapes[p - 2] == ONE_CAPITAL):
                return
            if pair in NOT_INITIALS:
                return
            if not self.could_be_name(kinds[q], shapes[q]):
                return
            flags[q] = 1
        flags[p] = 1

    def apply_initials(self, kinds, shapes, flags, texts=()) -> list[int]:
        """`initial` at every token of one segment, from right to left, so that the second of
        "J. K. Smith" is a name when the first is looked at. `texts` are the tokens' own characters."""
        for p in range(len(kinds) - 3, -1, -1):
            pair = texts[p - 2] + texts[p] if texts and p >= 2 else ""
            self.initial(kinds, shapes, flags, p, pair)
        return flags

    def apply_comma(self, kinds, shapes, flags, gaps) -> list[int]:
        """The surname of "Surname, Given": a step after the initials step.

        A word that could be a name (could_be_name) is one when behind it stand ",", at most one
        space, and a word tagged as a name that is no single capital letter. Not
        - when a second such word follows that one and the surname is not in capitals: a full name
          behind a comma is someone else's ("Regards, Maria Lee", "In Gretna, Maria Lee");
        - when a word in lower case that is no name stands in front of it ("at McGill, Maria");
        - when such a word follows the name words behind the comma, of which at most COMMA_NAMES
          are looked over ("In Zorbek, Maria met him");
        - when the token in front of it is one of COMMA_NOT_BEHIND ("@Zorbek, Maria").
        `gaps(i)` is the text in front of token i. It goes from left to right, as a GSUB lookup.
        """
        n = len(kinds)

        def named(i: int) -> bool:
            return i < n and kinds[i] < BOS and flags[i]

        def lower(i: int) -> bool:  # a word in lower case that is no name
            return 0 <= i < n and kinds[i] < BOS and shapes[i] == LOWER and not flags[i]

        for q in range(n - 2):
            if flags[q] or kinds[q + 1] != _COMMA or not self.could_be_name(kinds[q], shapes[q]):
                continue
            if not named(q + 2) or shapes[q + 2] == ONE_CAPITAL:
                continue
            if not _comma_counts(gaps(q + 2)):
                continue
            if shapes[q] != CAPS and named(q + 3) and shapes[q + 3] != ONE_CAPITAL:
                continue
            behind = q + 3
            while behind < q + 2 + COMMA_NAMES and named(behind):
                behind += 1
            if lower(behind) or lower(q - 1):
                continue
            if q and kinds[q - 1] in COMMA_NOT_BEHIND:
                continue
            flags[q] = 1
        return flags

    def apply_directory(self, kinds, shapes, flags) -> list[int]:
        """A name in front of a directory address ("Ysolde Quellmar/NYC/Orvane@Orvane"): a step
        after the comma step.

        An address behind a word W is "/", a code and "/" or "@", or "/" and then a detail. A
        detail counts only where W is tagged already or a name stands in front of W. A code is one
        to DIRECTORY_CODE tokens: a word not in lower case and no single letter, then such words,
        single capital letters or "&"; its last token is a word. No "/" or "@" stands in front of
        W. W is tagged already, or it is capitalised or mixed and one of two holds: the word in
        front of it (one initial stepped over) is tagged or could be a name, and any address will
        do; or W itself could be a name and the address is a sure one, which holds a code. In a
        sure address the first token of the code is in capitals, or "@" stands behind the code, or
        "/", a second code and "@". Then up to DIRECTORY_GIVEN words in front of W that are tagged
        or could be names become names too. In front of W and of each of them, one single capital
        letter (with or without a ".") becomes part of it.
        """
        n = len(kinds)

        def word(i: int, wanted) -> bool:
            return 0 <= i < n and kinds[i] < BOS and shapes[i] in wanted

        def name(i: int) -> bool:
            return i >= 0 and self.is_name(kinds[i], shapes[i], flags[i])

        def initial(i: int) -> tuple[int, int]:
            """(the token in front of an initial that ends at i, its letter), or (i, -1)."""
            letter = i - 1 if i >= 0 and kinds[i] == _DOT else i
            return (letter - 1, letter) if word(letter, (ONE_CAPITAL,)) else (i, -1)

        def code(j: int) -> int:
            """The "/" or "@" behind the code that starts at token j, or 0."""
            if not word(j, UPPER):
                return 0
            end = j + 1
            while end < n and end < j + DIRECTORY_CODE and (
                    kinds[end] == _AMP or word(end, (*UPPER, ONE_CAPITAL))):
                end += 1
            return end if end < n and kinds[end] in (_SLASH, _AT) and kinds[end - 1] < BOS else 0

        def sure(j: int, end: int) -> bool:  # the address with the code from j to end
            if shapes[j] == CAPS or kinds[end] == _AT:
                return True
            second = code(end + 1)
            return bool(second) and kinds[second] == _AT

        for q in range(n - 2):
            if kinds[q] >= BOS or kinds[q + 1] != _SLASH or (q and kinds[q - 1] in (_SLASH, _AT)):
                continue
            detail = q + 2 < n and kinds[q + 2] == PII
            end = 0 if detail else code(q + 2)
            if not (detail or end):
                continue
            if not flags[q]:
                if shapes[q] not in (CAPITALISED, MIXED):
                    continue
                if not (name(initial(q - 1)[0])
                        or (end and self.could_be_name(kinds[q], shapes[q]) and sure(q + 2, end))):
                    continue
                flags[q] = 1
            p = q - 1
            for _ in range(DIRECTORY_GIVEN):
                p, letter = initial(p)
                if letter >= 0:
                    flags[letter] = 1
                if not name(p):
                    break
                flags[p] = 1
                p -= 1
        return flags

    def apply_directory_end(self, kinds, shapes, flags, gaps) -> list[int]:
        """The first words of a name that a line end cuts off in a list of directory addresses
        ("Dana Lee/TOR/Halden@Halden, Ysolde", the surname stands on the next line): a step after
        the directory step.

        Behind the last "," of the segment, with at most one space, stand one or two words, then
        at most one single capital letter, with or without a ".", and nothing else. The first
        word is capitalised or mixed and is tagged or could be a name; the second is tagged or
        could be a name and not in lower case, or is a single capital letter. In front of the ","
        stands a code with "/" or "@" in front of it, here any one to DIRECTORY_CODE words not in
        lower case and "&". All the words behind the "," become names.
        """
        n = len(kinds)
        comma = next((i for i in range(n - 1, -1, -1) if kinds[i] == _COMMA), -1)
        first = comma + 1
        if comma < 2 or first == n or not _comma_counts(gaps(first)):
            return flags

        def word(i: int, wanted) -> bool:
            return kinds[i] < BOS and shapes[i] in wanted

        end = n  # behind the words, the last initial taken off
        if end - first >= 3 and kinds[end - 1] == _DOT and word(end - 2, (ONE_CAPITAL,)):
            end -= 2
        elif end - first >= 2 and word(end - 1, (ONE_CAPITAL,)):
            end -= 1
        if not 1 <= end - first <= 2:
            return flags
        if not (word(first, (CAPITALISED, MIXED)) and self.is_name(kinds[first], shapes[first], flags[first])):
            return flags
        if end - first == 2 and not (word(first + 1, (ONE_CAPITAL,))
                                     or self.is_name(kinds[first + 1], shapes[first + 1], flags[first + 1])):
            return flags
        j = comma - 1
        while j >= 0 and j > comma - 1 - DIRECTORY_CODE and (
                kinds[j] == _AMP or word(j, (*UPPER, ONE_CAPITAL))):
            j -= 1
        if j < comma - 1 and j >= 0 and kinds[j] in (_SLASH, _AT):
            for i in range(first, n):
                if kinds[i] < BOS:
                    flags[i] = 1
        return flags

    def apply_list(self, kinds, shapes, flags, gaps) -> list[int]:
        """An item "Surname, Given" or "Surname, Given X." of a list with ";"
        ("To: Okonjo, Helen; Stock, Maria; Quellmar, Ysolde A."): the last step.

        ";" stands on one side of the item, and on the other ";", ":" or the start (in front) or
        the end (behind) of the segment. Surname and given name are words not in lower case and
        no single letters, with "," and at most one space between them; the given name is tagged
        or could be a name, the surname may be any such word ("Stock"). X is a single capital
        letter, with or without a ".". All of them become names.

        A given name is sure when it is tagged, or is a listed word that could be a name. An item
        whose given name is not sure (a word the list does not hold) is taken only when the item
        in front was a name (the token in front of the ";" in front of it is tagged, a "." behind
        a tagged single capital letter stepped over), or the item behind its ";" has a sure given
        name. It goes from left to right, so an item taken vouches for the next one.
        """
        n = len(kinds)

        def word(i: int, wanted=UPPER) -> bool:
            return i < n and kinds[i] < BOS and shapes[i] in wanted

        def sure(i: int) -> bool:
            return word(i) and (bool(flags[i]) or (
                kinds[i] not in UNLISTED and self.could_be_name(kinds[i], shapes[i])))

        def name_in_front(q: int) -> bool:  # of the ";" in front of the item at q
            p = q - 2
            if p >= 1 and kinds[p] == _DOT and kinds[p - 1] < BOS and shapes[p - 1] == ONE_CAPITAL:
                p -= 1
            return q >= 1 and kinds[q - 1] == _SEMI and p >= 0 and kinds[p] < BOS and bool(flags[p])

        def sure_behind(end: int) -> bool:  # the item behind the ";" at end
            return (end + 3 < n and kinds[end] == _SEMI and word(end + 1) and kinds[end + 2] == _COMMA
                    and _comma_counts(gaps(end + 3)) and sure(end + 3))

        for q in range(n - 2):
            given = q + 2
            if not (word(q) and kinds[q + 1] == _COMMA and word(given) and _comma_counts(gaps(given))):
                continue
            if not self.is_name(kinds[given], shapes[given], flags[given]):
                continue
            initial = end = given + 1
            if word(initial, (ONE_CAPITAL,)):
                end += 1
                if end < n and kinds[end] == _DOT:
                    end += 1
            before = kinds[q - 1] if q else BOS
            behind = kinds[end] if end < n else EOS
            if (before, behind) not in ((_SEMI, _SEMI), (_SEMI, EOS), (_COLON, _SEMI), (BOS, _SEMI)):
                continue
            if not (sure(given) or name_in_front(q) or sure_behind(end)):
                continue
            flags[q] = flags[given] = 1
            if end > initial:
                flags[initial] = 1
        return flags

    def name_spans(self, line: str, taken=()) -> list[tuple[int, int]]:
        spans = []
        for tokens in tokenize(line, taken):
            kinds, shapes, flags = self.states(line, tokens)
            flags = self.apply_middle(kinds, shapes, self.apply_rules(kinds, shapes, flags))
            flags = self.apply_initials(kinds, shapes, flags, [line[start:end] for start, end, _ in tokens])
            gaps = lambda i: line[tokens[i - 1][1]:tokens[i][0]]
            flags = self.apply_comma(kinds, shapes, flags, gaps)
            flags = self.apply_directory(kinds, shapes, flags)
            flags = self.apply_directory_end(kinds, shapes, flags, gaps)
            flags = self.apply_list(kinds, shapes, flags, gaps)
            words = [(start, end) for (start, end, _), f in zip(tokens, flags) if f]
            spans += join_names(line, [w for w in words if not _pam_module(line, w, taken)])
        return spans


def _comma_counts(gap: str) -> bool:
    """Whether the "," in front of this gap may stand between two parts of a name."""
    return gap.translate(NARROW_SPACES).replace("\u00ad", "") in COMMA_GAPS


def _pam_module(line: str, word: tuple[int, int], taken) -> bool:
    """"pam_unix" in a log names a module, not a Pam: neither word is a name."""
    start, end = word
    hidden = {i for a, b in taken for i in range(a, b)}
    # A shaper steps over a soft hyphen, so the "_" may stand behind one.
    seen = "".join("\0" if i in hidden else c for i, c in enumerate(line))
    before, behind = seen[:start].rstrip("\u00ad"), seen[end:].lstrip("\u00ad")
    if line[start:end] == "pam" and behind.startswith("_"):
        return True
    if not before.endswith("_"):
        return False
    before = before[:-1].rstrip("\u00ad")
    return before.endswith("pam") and not (before[-4:-3] and before[-4] in LETTERS)


_model = None


def name_spans(line: str, taken: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Name spans in one line. `taken` holds the spans the oracle already found."""
    global _model
    if _model is None:
        _model = Model.load()
    return _model.name_spans(line, taken)
