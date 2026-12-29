"""OpenType rules for birth dates, IP addresses, street addresses and postal codes.

oracle.py defines what these rules must find. They run after the number rules and before the
line edge rules, in this order:

1. Letters and digits become marks, so that the rules can skip them.
2. IPv6: a carrier glyph behind every run of letters and digits, rules over carriers and colons.
3. A carrier behind every word and every number. A word carrier learns the word's shape and its
   list (street type, month, cue word ...); a number carrier learns its length and range.
4. IPv4, birth dates and addresses are rules over carriers, spaces and punctuation. Behind the
   addresses come the town, state, code and country, on the carriers that are left.
5. Accepted carriers lead back to the letters and digits they stand for, which become detected
   glyphs. Everything else is put back as it was.
6. Postal codes are plain rules on the letters, and so is "Canada" behind one.

A rule that matches also marks the place as unsafe to break a line at, so no rule here reaches
across a space unless there is a candidate.
"""
import string

from pii_font import oracle

# -- words ---------------------------------------------------------------------

_DIR_SHORT = "n s e w ne nw se sw"
_ROAD1 = "highway hwy route road rd cr fm sr concession"


def _word_lists() -> dict[str, set[str]]:
    """List name -> words in small letters."""
    lists = {
        "cue": "born birth birthdate birthday dateofbirth dob bday",
        "d": "d", "o": "o", "b": "b", "p": "p", "t": "t",
        "month_long": oracle.MONTHS_LONG,
        "month_short": " ".join(sorted(set(oracle.MONTHS_SHORT.split())
                                       - set(oracle.MONTHS_LONG.split()))),
        "ord": "st nd rd th",
        "of": "of",
        "the": "the",
        "type_long": oracle.STREET_TYPES.lower(),
        "type_line": oracle.LONG_NUMBER_TYPES.lower(),
        "concession": "concession", "line": "line",
        "type_short": " ".join(sorted(set(oracle.STREET_SHORT.lower().split())
                                      - set(oracle.STREET_TYPES.lower().split()))),
        "st": "st",
        "dir_short": _DIR_SHORT,
        "dir_long": "north south east west",
        "nsew": "n s e w",
        "road1": _ROAD1,
        "county": "county", "state": "state", "us": "us",
        "road": "road", "route": "route", "highway": "highway",
        "unit": oracle.UNIT_WORDS,
        "unit_only": oracle.UNIT_ONLY_WORDS,
        "po": "po",
        "version": oracle.VERSION_WORDS,
        "section": oracle.SECTION_WORDS,
        "clause_join": oracle.CLAUSE_WORDS,
        "floor": "floor",
        "box": "box",
        "letter": " ".join(string.ascii_lowercase),
        "fr_type": oracle.FRENCH_TYPES,
        "fr_short": oracle.FRENCH_SHORT,
        "fr_link": "de du des la",
        "fr_dir": oracle.FRENCH_DIRECTIONS.lower(),
    }
    # The types that are none behind some words, and those words.
    for i, (kinds, words) in enumerate(oracle.NOT_A_STREET):
        lists[f"blocked{i}"] = kinds.lower()
        lists[f"blocker{i}"] = words.lower()
    return {name: set(words.split()) for name, words in lists.items()}


LISTS = _word_lists()
# Words in the same lists share one class. Class 0 is every other word.
_SIGNATURES = sorted(
    {tuple(n for n in LISTS if w in LISTS[n]) for words in LISTS.values() for w in words}
)
# Lists added since round 7. Their classes come last, so that the older glyphs keep their names, and
# their glyphs go to the end of the glyph order (late_glyphs).
_LATE_LISTS = {"section", "clause_join", "floor"}
CLASSES = [()] + sorted(_SIGNATURES, key=lambda s: (bool(_LATE_LISTS & set(s)), s))
# lower, capitalised or all capitals, mixed with a first capital, mixed with a first small letter
SHAPES = "LKMO"


def _word(c: int, shape: str) -> str:
    return f"dc.w{c}.{shape}"


def _words(*lists, shapes=SHAPES, reach=False) -> list[str]:
    """The word carriers of the classes that are in any of the lists."""
    return [(f"dc.r.w{c}.{s}" if reach else _word(c, s))
            for c, signature in enumerate(CLASSES) if set(lists) & set(signature)
            for s in shapes]


ALL_WORDS = [_word(c, s) for c in range(len(CLASSES)) for s in SHAPES]
_MONTH_SHAPES = "LK"
MONTH_REACH = _words("month_long", "month_short", shapes=_MONTH_SHAPES, reach=True)

# -- numbers -------------------------------------------------------------------

# one, two, three to nine, zero; two digits: 01-09, 10-12, 13-31, 32-99, 00; three: 100-255, other
NUMBER_KINDS = "one two m z z2 t2 d h zz v3 n3 n4 n5 n6 long ng jn".split()
_MONTH = ["one", "two", "m", "z2", "t2"]
_DAY = _MONTH + ["d"]
_TWO = ["z2", "t2", "d", "h", "zz"]
_UP_TO_TWO = ["one", "two", "m", "z"] + _TWO
_OCTET = ["one", "two", "m", "z", "t2", "d", "h", "v3"]
_UP_TO_FOUR = _UP_TO_TWO + ["v3", "n3", "n4"]
_UP_TO_SIX = _UP_TO_FOUR + ["n5", "n6"]


def _n(kinds, reach=False) -> list[str]:
    return [f"dc.r.n.{k}" if reach else f"dc.n.{k}" for k in kinds]


def _any_n(kinds) -> list[str]:
    return _n(kinds) + _n(kinds, reach=True)


ALL_NUMBERS = _n(NUMBER_KINDS)

# -- other glyphs --------------------------------------------------------------

_JOINERS = ["quotesingle", "quoteright", "hyphen"]
_V = _JOINERS + ["period", "comma"]  # punctuation turned into a mark
_W = ["space", "comma", "hyphen", "period", "slash", "numbersign", "colon", "quotesingle",
      "quoteright"]  # accepted
_HN = ["space", "hyphen", "slash"]  # inside a house number, not yet accepted
_OK = ["dc.ok", "dc.oka", "dc.oks", "dc.okd", "dc.okm", "dc.okt", "dc.oku"]
# Round 9. The last carrier of an address that ends in a number (dc.ok also ends a date), of a
# tail that is complete, and of a tail whose code is still to be taken.
_OK_END, _OK_TAIL, _OK_CODE = "dc.okx", "dc.okc", "dc.okq"
_OK += [_OK_END, _OK_TAIL, _OK_CODE]
# The carriers that an address can end in.
_ENDINGS = ["dc.oka", "dc.oks", "dc.okt", "dc.oku", _OK_END]
# The number in front of an ordinal and "Floor": skipped like dc.z, but the floor rules see it.
_FLOOR_NUMBER = "dc.zf"
# What a word carrier becomes behind the address rules: two capitals, a state or province code,
# one of those with a ZIP code behind it, another word with one behind it, and the words of the
# countries. The last one is the "U" of "U.S.A.".
_CAPS, _STATE, _STATE_CODE, _WORD_CODE = "dc.cc", "dc.st", "dc.stc", "dc.cw"
_COUNTRY_WORDS = {"Canada": "dc.cy", "CANADA": "dc.cy", "USA": "dc.cy", "United": "dc.cu",
                  "UNITED": "dc.cuc", "States": "dc.cs", "STATES": "dc.csc", "America": "dc.ca",
                  "AMERICA": "dc.cac"}
_USA = "dc.cd"
_TAIL_WORDS = [_CAPS, _STATE, _STATE_CODE, _WORD_CODE, *dict.fromkeys(_COUNTRY_WORDS.values()),
               _USA]
_ROUND9 = [_OK_END, _OK_TAIL, _OK_CODE, _FLOOR_NUMBER, *_TAIL_WORDS]
GAPS = [f"dc.g{k}" for k in range(6)]
_GAP_START = "dc.gs"  # behind "D.O.B.": the space after it does not end the sentence
# A space carries the marker in its own glyph: WebKit draws a full space for every glyph of a
# space character, also for one that is deleted again, so a space never gets a glyph added.
_SPACE_GAPS = [f"space.g{k}" for k in range(6)]
_UNIT_AHEAD = "dc.ut"  # a unit word with its number behind it: enough without a street type
_GROUPS = ["dc.g.new", "dc.g.d", "dc.g.h", "dc.g.x"]
# Clause numbers. The third dot of a dotted four that is no address carries the mark; a space
# in front of a paragraph number carries one while the start of the line is looked for.
_CLAUSE_DOT, _LEAD_SPACE = "period.cl.x", "space.cl.x"
# A part of a paragraph number: 1 to 99.
_PART = ["one", "two", "m", "t2", "d", "h"]


def new_glyphs() -> list[str]:
    """Every glyph these rules add, besides the letter marks and the detected glyphs."""
    out = ["dc.w0", "dc.wf", "dc.wg", "dc.wfu", "dc.wgu", "dc.n0", "dc.z", "dc.zl", "dc.hn", "colon.x",
           "space.hm", "space.hz", _CLAUSE_DOT,
           _LEAD_SPACE]
    out += [_FLOOR_NUMBER, *_TAIL_WORDS]
    out += ALL_WORDS + MONTH_REACH + _any_n(NUMBER_KINDS) + _OK + GAPS + _SPACE_GAPS + [_GAP_START, _UNIT_AHEAD] + _GROUPS
    out += [f"{g}.v" for g in _V] + [f"{g}.w" for g in _W] + [f"{g}.hw" for g in _HN]
    out += [f"{g}.hn" for g in _HN]
    return out


def late_glyphs() -> list[str]:
    """The glyphs of new_glyphs() that go to the end of the glyph order. A glyph ID added in the
    middle moves all those behind it, and HarfBuzz's speed moves with them (two unused glyphs
    there cost 6% on lines with several details)."""
    return [_CLAUSE_DOT, _LEAD_SPACE] + [_word(c, s) for c, signature in enumerate(CLASSES)
                                         if _LATE_LISTS & set(signature) for s in SHAPES] + _ROUND9


# -- fea helpers ---------------------------------------------------------------

def _cls(glyphs) -> str:
    return "[" + " ".join(glyphs) + "]"


class _Fea:
    def __init__(self, prefix="d", extension=True):
        self.extension = " useExtension" if extension else ""
        self.prefix = prefix
        self.helpers: dict[str, list[str]] = {}  # lookups used by rules only
        self.calt: list[str] = []
        self.count = 0
        self.flag = "0"  # the flag of a lookup that names none

    def single(self, mapping) -> str:
        """A helper lookup that replaces glyphs one for one."""
        rules = [f"sub {a} by {b};" for a, b in mapping]
        return self._helper(rules)

    def multiple(self, mapping) -> str:
        rules = [f"sub {a} by {' '.join(b)};" for a, b in mapping]
        return self._helper(rules)

    def _helper(self, rules) -> str:
        for name, existing in self.helpers.items():
            if existing == rules:
                return name
        name = f"{self.prefix}h{len(self.helpers)}"
        self.helpers[name] = rules
        return name

    def lookup(self, rules, flag=None) -> str:
        """A lookup that the feature runs. Returns its name."""
        self.count += 1
        name = f"{self.prefix}etail{self.count}"
        # Always set: feaLib carries a flag over to the lookups that follow.
        head = [f"lookupflag {flag or self.flag};"]
        body = "\n".join("    " + r for r in head + rules)
        self.calt.append(f"  lookup {name}{self.extension} {{\n{body}\n  }} {name};")
        return name

    def text(self) -> list[str]:
        return [f"lookup {name} {{ {' '.join(rules)} }} {name};"
                for name, rules in self.helpers.items()]


def _rule(atoms, lookups, back=(), ahead=()) -> str:
    """`atoms` are the input glyphs; each gets its lookup, or none."""
    marked = [f"{a}' lookup {l}" if l else f"{a}'" for a, l in zip(atoms, lookups)]
    return f"sub {' '.join([*back, *marked, *ahead])};"


def _ignore(atoms, back=(), ahead=()) -> str:
    # Only the first atom is input: the glyphs behind it can still start a match.
    words = [*back, atoms[0] + "'", *atoms[1:], *ahead]
    return f"ignore sub {' '.join(words)};"


# What a helper glyph becomes when it is done with: one glyph for a helper behind its character,
# one for a helper in front of it. remove_helpers() then takes it out of the line. No rule deletes
# a glyph: Microsoft Word does not apply such a rule, and the OpenType specification does not allow
# it. Both are marks (label_rules.marks), so that the lookups in between can skip them, as they
# would a glyph that is gone.
REMOVED, REMOVED_FRONT = "dc.rm", "dc.rf"
# The longest run of them at one glyph that remove_helpers() clears. The longest seen in 34,000
# lines is 4.
_LONGEST_RUN = 16


def remove_helpers(fea, hosts, front=False) -> None:
    """Removes every REMOVED glyph by merging it into the glyph in front of it, or with `front`
    every REMOVED_FRONT glyph into the glyph behind it. `hosts` is every glyph that can stand
    there. A helper was split from its neighbour, so the two are of one character and every
    character keeps a cluster of its own. A space is never a host (label_rules.py).

    Both lookups skip nothing: first a run of removed glyphs becomes one, then that one goes."""
    gone = REMOVED_FRONT if front else REMOVED
    fea.lookup([f"sub {' '.join([gone] * n)} by {gone};" for n in range(_LONGEST_RUN, 1, -1)],
               "0")
    fea.lookup([f"sub {f'{gone} {g}' if front else f'{g} {gone}'} by {g};" for g in hosts], "0")


class _Builder:
    def __init__(self, letters: dict[str, str], others: list[str]):
        """`letters`: glyph -> letter. `others`: the glyphs that are no letter or digit."""
        self.fea = _Fea()
        self.letters = letters
        self.others = others
        self.digits = "zero one two three four five six seven eight nine".split()
        self.upper = [g for g, c in letters.items() if oracle._fold(c) != c]
        self.lower = [g for g in letters if g not in set(self.upper)]
        self.ascii = [g for g, c in letters.items() if c in string.ascii_letters]
        self.marks_nm = [f"{g}.nm" for g in letters]
        self.marks_ni = [f"{g}.ni" for g in letters]
        self.marks_a = [f"{d}.a" for d in self.digits]

    # -- 1: marks ----------------------------------------------------------

    def start(self):
        self.fea.lookup([f"sub {g} by {g}.nm;" for g in self.letters]
                        + [f"sub {d} by {d}.a;" for d in self.digits])

    def _finish_accepted(self, extra=()):
        """Marks in front of an accepted glyph are accepted too, from right to left."""
        ok = _cls(["@DACC", *_OK, *[f"{g}.w" for g in _W]])
        rules = [f"rsub @DNM' {ok} by @DNN;", f"rsub @DNI' {ok} by @DNN;",
                 f"rsub @DA' {ok} by @DB;"]
        rules += [f"rsub {g}.v' {ok} by {g}.w;" for g in _V]
        # dc.z stands where a carrier was and is skipped.
        self.fea.lookup(rules + list(extra), "UseMarkFilteringSet @DKEPT")

    # -- 2: IPv6 -----------------------------------------------------------

    def ipv6(self):
        fea = self.fea
        run = _cls(["@DNM", "@DA"])  # letters and digits
        add = fea.multiple([(g, [g, "dc.g.new"]) for g in self.marks_nm + self.marks_a])
        fea.lookup([f"ignore sub {run}' {run};", f"sub {run}' lookup {add};"])

        hexes = _cls([f"{g}.nm" for g, c in self.letters.items() if c in "abcdefABCDEF"]
                     + self.marks_a)
        rules = [f"sub {' '.join([run] * 5)} dc.g.new' by dc.g.x;"]
        for k in (4, 3, 2, 1):
            rules.append(f"sub {' '.join([hexes] * k)} dc.g.new' by dc.g.h;")
            rules.append(f"sub {' '.join([run] * k)} dc.g.new' by dc.g.x;")
        fea.lookup(rules)
        fea.lookup([f"sub @DA {' '.join([hexes] * k)} dc.g.h' by dc.g.d;" for k in (3, 2, 1)]
                   + ["sub @DA dc.g.h' by dc.g.d;"])

        # A digit anywhere in the run counts for all its groups.
        fea.lookup(["sub dc.g.d colon' by colon.x;", "sub colon.x colon' by colon.x;",
                    "sub colon.x dc.g.h' by dc.g.d;"], "IgnoreMarks")
        fea.lookup(["rsub colon' [dc.g.d colon.x] by colon.x;",
                    "rsub dc.g.h' colon.x by dc.g.d;"], "IgnoreMarks")

        # "::ffff:192.168.1.1" ends in an IPv4 address: leave it to the IPv4 rules.
        part = "[dc.g.d dc.g.h dc.g.x]"
        fea.lookup([f"sub [dc.g.d dc.g.h]' lookup {fea.single([('dc.g.d', 'dc.g.x'), ('dc.g.h', 'dc.g.x')])} "
                    f"period {part} period {part} period {part};"], "IgnoreMarks")

        colon = "[colon colon.x]"
        around = _cls(["dc.g.d", "dc.g.h", "dc.g.x", "colon", "colon.x"])
        ok = fea.single([("dc.g.d", "dc.ok")])
        col = fea.single([("colon", "colon.w"), ("colon.x", "colon.w")])

        def groups(n):
            out = []
            for i in range(n):
                out += ([colon] if i else []) + ["dc.g.d"]
            return out

        shapes = [groups(8)]
        shapes += [groups(a) + [colon, colon] + groups(b)
                   for a in range(8) for b in range(8) if 2 <= a + b <= 7]
        rules = []
        for atoms in sorted(shapes, key=len, reverse=True):
            rules.append(_ignore(atoms, back=[around]))
            rules.append(_ignore(atoms, ahead=[around]))
            rules.append(_rule(atoms, [ok if a == "dc.g.d" else col for a in atoms]))
        fea.lookup(rules, "IgnoreMarks")
        self._finish_accepted()
        fea.lookup(["sub [dc.g.d dc.g.h dc.g.x] by dc.z;", "sub colon.x by colon;"])

    # -- 3: carriers -------------------------------------------------------

    def carriers(self):
        fea = self.fea
        lm = "@DNM"
        first = fea.single([(f"{g}.nm", f"{g}.ni") for g in self.letters])
        before = "[@DNM @DNI]"  # a letter that this lookup has already been at is .ni
        fea.lookup([f"ignore sub {before} {lm}';",
                    f"ignore sub {before} {_cls(_JOINERS)} {lm}';",
                    f"sub {lm}' lookup {first};"])
        letter = "[@DNM @DNI]"
        add = fea.multiple([(g, [g, "dc.w0"]) for g in self.marks_nm + self.marks_ni])
        fea.lookup([f"ignore sub {letter}' {letter};", f"sub {letter}' lookup {add};"])
        add_number = fea.multiple([(g, [g, "dc.n0"]) for g in self.marks_a])
        fea.lookup(["ignore sub @DA' @DA;", f"sub @DA' lookup {add_number};"])

        d = {name: f"{name}.a" for name in self.digits}

        def digits(spec):
            return "@DA" if spec is None else _cls([d[n] for n in spec.split()])

        any_ = None
        rules = [f"sub {' '.join(['@DA'] * n)} dc.n0' by dc.n.{kind};"
                 for n, kind in ((7, "long"), (6, "n6"), (5, "n5"), (4, "n4"))]
        for spec, kind in (
            (["one", any_, any_], "v3"), (["two", "zero one two three four", any_], "v3"),
            (["two", "five", "zero one two three four five"], "v3"), ([any_] * 3, "n3"),
            (["zero", "zero"], "zz"),
            (["zero", "one two three four five six seven eight nine"], "z2"),
            (["one", "zero one two"], "t2"),
            (["one", "three four five six seven eight nine"], "d"), (["two", any_], "d"),
            (["three", "zero one"], "d"), ([any_, any_], "h"),
            (["one"], "one"), (["two"], "two"), (["zero"], "z"), ([any_], "m"),
        ):
            rules.append(f"sub {' '.join(map(digits, spec))} dc.n0' by dc.n.{kind};")
        fea.lookup(rules)

    def shapes(self):
        fea = self.fea
        upper_ni = _cls(f"{g}.ni" for g in self.upper)
        lower_ni = _cls(f"{g}.ni" for g in self.lower)
        upper_nm = _cls(f"{g}.nm" for g in self.upper)
        lower_nm = _cls(f"{g}.nm" for g in self.lower)
        lower = _cls([f"{g}.nm" for g in self.lower] + [f"{g}.ni" for g in self.lower])
        fea.lookup([f"sub {upper_ni} dc.w0' by dc.wf;", f"sub {lower_ni} dc.w0' by dc.wg;"],
                   "UseMarkFilteringSet @DNI")
        fea.lookup([f"sub {upper_nm} dc.wf' by dc.wfu;", f"sub {upper_nm} dc.wg' by dc.wgu;"],
                   f"UseMarkFilteringSet {upper_nm}")
        fea.lookup([
            f"sub {lower_nm} dc.wfu' by {_word(0, 'M')};",
            f"sub dc.wfu' by {_word(0, 'K')};",
            f"sub dc.wf' by {_word(0, 'K')};",
            f"sub dc.wgu' by {_word(0, 'O')};",
            f"sub dc.wg' by {_word(0, 'L')};",
        ], f"UseMarkFilteringSet {lower}")

    def word_list(self):
        fea = self.fea
        folded: dict[str, list[str]] = {}
        for glyph, char in self.letters.items():
            folded.setdefault(oracle._fold(char), []).append(glyph)
        pending = _cls(_word(0, s) for s in SHAPES)
        rules = []
        words = {w for members in LISTS.values() for w in members}
        for word in sorted(words, key=lambda w: (-len(w), w)):
            c = CLASSES.index(tuple(n for n in LISTS if word in LISTS[n]))
            back = [_cls(f"{g}.ni" for g in folded[word[0]])]
            back += [_cls(f"{g}.nm" for g in folded[x]) for x in word[1:]]
            to = fea.single([(_word(0, s), _word(c, s)) for s in SHAPES])
            rules.append(f"sub {' '.join(back)} {pending}' lookup {to};")
        fea.lookup(rules)

    # -- 4: IPv4 -----------------------------------------------------------

    def paragraph_numbers(self):
        """"6.3.2.1 Fees": a space or ". " behind, and nothing but spaces in front. The dotted
        four is marked first; then the mark is taken off where anything else stands in front,
        and put back behind three spaces or a period or semicolon and spaces."""
        fea = self.fea
        part = _cls(_n(_PART))
        dot = fea.single([("period", _CLAUSE_DOT)])
        atoms = [part, "period", part, "period", part, "period", part]
        lookups = [None] * 5 + [dot, None]
        fea.lookup([_rule(atoms, lookups, ahead=["space"]),
                    _rule(atoms, lookups, ahead=["period", "space"])], "IgnoreMarks")
        # From the right: every space in front of one.
        ahead = f"{part} period {part} period {part} {_CLAUSE_DOT}"
        fea.lookup([f"rsub space' {ahead} by {_LEAD_SPACE};",
                    f"rsub space' {_LEAD_SPACE} by {_LEAD_SPACE};"], "IgnoreMarks")
        # From the left: a marked space behind anything is an ordinary one again, and so is the
        # dot of a dotted four behind anything. At the start of the line neither is.
        space = fea.single([(_LEAD_SPACE, "space")])
        plain = fea.single([(_CLAUSE_DOT, "period")])
        fea.lookup([f"sub @DANY {_LEAD_SPACE}' lookup {space};",
                    f"sub @DANY {part}' period' {part}' period' {part}' "
                    f"{_CLAUSE_DOT}' lookup {plain} {part}';"], "IgnoreMarks")
        fea.lookup([f"sub {_LEAD_SPACE} by space;"])
        # Inside a flattened line: three spaces, or a period or semicolon and spaces, in front.
        stop = "[period semicolon]"
        fea.lookup([_rule(atoms, lookups, back=back, ahead=ahead)
                    for back in (["space"] * 3, [stop, "space"], [stop, "space", "space"])
                    for ahead in (["space"], ["period", "space"])], "IgnoreMarks")

    def ipv4(self):
        self.paragraph_numbers()
        fea = self.fea
        octet = _cls(_n(_OCTET))
        atoms = [octet, "period", octet, "period", octet, "period", octet]
        ok = fea.single([(n, "dc.ok") for n in _n(_OCTET)])
        dot = fea.single([("period", "period.w")])
        numbers = _cls(ALL_NUMBERS)
        near = _cls(ALL_WORDS + ALL_NUMBERS)
        # "version 1.2.3.4": the word, at most two others, and no digit between.
        sign = _cls(["space", "colon", "numbersign", "equal", "parenleft", "quotedbl",
                     "quotesingle", "period", "comma", "hyphen"])
        word = _cls(ALL_WORDS)
        clause = fea.single([("period", _CLAUSE_DOT)])
        # A dotted four that is no address: its third dot is marked.
        tag = [None] * 5 + [clause, None]

        def behind(cue, fewest=1):
            """The backtracks of a cue, at most two other words and the signs."""
            out = []
            for between in ([], [1], [2], [1, 1], [1, 2], [2, 1], [2, 2]):
                back = [cue]
                for size in between:
                    back += [sign] * size + [word]
                out += [back + [sign] * n for n in range(fewest, 5)]
            return out

        rules = [
            _ignore(atoms, back=[near]),
            _ignore(atoms, back=[numbers, "period"]),
            _ignore(atoms, ahead=[near]),
            _ignore(atoms, ahead=["period", numbers]),
        ]
        # A run: behind a marked one, one of these and the next is marked too.
        dash, join = "[hyphen endash]", _cls(_words("clause_join"))
        joins = [["space", join, "space"], ["comma", "space"], [dash], ["space", dash],
                 [dash, "space"], ["space", dash, "space"]]
        rules += [_rule(atoms, tag, back=[_CLAUSE_DOT, octet, *between]) for between in joins]
        section = _cls([*_words("section"), "section"])  # the second is the glyph of "§"
        rules += [_rule(atoms, tag, back=back) for back in behind(section)]
        rules.append(_rule(atoms, tag, back=["section"]))  # "§" straight in front
        rules += [_ignore([octet], back=back) for back in behind(_cls(_words("version")))]
        rules.append(_rule(atoms, [dot if a == "period" else ok for a in atoms]))
        fea.lookup(rules, "IgnoreMarks")
        self._finish_accepted()
        fea.lookup([f"sub {_CLAUSE_DOT} by period;"])

    # -- 4: birth dates ----------------------------------------------------

    def birth(self):
        self._cues()
        self._reach()
        self._dates()
        # Numbers and months that are no birth date are ordinary again.
        self.fea.lookup(
            [f"sub {a} by {a.replace('dc.r.', 'dc.')};" for a in _n(NUMBER_KINDS, reach=True)]
            + [f"sub {a} by {a.replace('dc.r.', 'dc.')};" for a in MONTH_REACH])

    def _cues(self):
        fea = self.fea
        d, o, b = (_cls(_words(x)) for x in "dob")
        behind = fea.multiple([("period", ["period", _GAP_START])])
        cues = _words("cue", "b")
        after = fea.multiple([(w, [w, GAPS[0]]) for w in cues])
        dob = [d, "period", o, "period", b]
        fea.lookup([
            _rule(["period"], [behind], back=dob),
            f"ignore sub {d} period {o} period {b}' period;",
            _rule([b], [after], back=dob[:-1]),
            f"sub {_cls(_words('cue'))}' lookup {after};",
        ], "IgnoreMarks")

    def _reach(self):
        """A marker is passed on from glyph to glyph behind a cue, and counts the words."""
        fea = self.fea
        months = _words("month_long", "month_short", shapes=_MONTH_SHAPES)
        other_words = [w for w in ALL_WORDS if w not in set(months)]
        passing = [g for g in self.others if g != "space"]
        space_on = [fea.single([("space", to)]) for to in _SPACE_GAPS]
        pass_on = [fea.multiple([(g, [g, marker]) for g in passing]) for marker in GAPS]
        step = [fea.multiple([(w, [w, marker]) for w in other_words]) for marker in GAPS]
        month = [fea.multiple([(w, [f"dc.r.{w[3:]}", marker]) for w in months])
                 for marker in GAPS]
        last_month = fea.single([(w, f"dc.r.{w[3:]}") for w in months])
        number = fea.single([(f"dc.n.{k}", f"dc.r.n.{k}") for k in NUMBER_KINDS])
        stop = _cls(["period", "exclam", "question", "semicolon"])
        rules = [f"ignore sub {stop} {_cls(GAPS)} space';",
                 f"sub {_GAP_START} space' lookup {space_on[0]};"]
        for k, marker in enumerate([_GAP_START] + GAPS):
            count = max(k - 1, 0)
            if k:
                marker = _cls([marker, _SPACE_GAPS[count]])
            rules.append(f"sub {marker} space' lookup {space_on[count]};")
            rules.append(f"sub {marker} {_cls(passing)}' lookup {pass_on[count]};")
            rules.append(f"sub {marker} {_cls(ALL_NUMBERS)}' lookup {number};")
            if count < 5:
                rules.append(f"sub {marker} {_cls(months)}' lookup {month[count + 1]};")
                rules.append(f"sub {marker} {_cls(other_words)}' lookup {step[count + 1]};")
            else:
                rules.append(f"sub {marker} {_cls(months)}' lookup {last_month};")
        fea.lookup(rules, "IgnoreMarks")
        fea.lookup([f"sub {_cls(GAPS + [_GAP_START])} by dc.z;",
                    f"sub {_cls(_SPACE_GAPS)} by space;"])

    def _dates(self):
        fea = self.fea
        day = _cls(_any_n(_DAY))
        month = _cls(_any_n(_MONTH))
        only_day = _cls(_any_n(["d"]))
        year = _cls(_n(["n4"] + _TWO))
        year4 = _cls(_n(["n4"]))
        long_months = _words("month_long", shapes=_MONTH_SHAPES, reach=True)
        short_months = _words("month_short", shapes=_MONTH_SHAPES, reach=True)
        plain_long = _words("month_long", shapes=_MONTH_SHAPES)
        plain_short = _words("month_short", shapes=_MONTH_SHAPES)
        ordinal = _cls(_words("ord"))
        of = _cls(_words("of"))
        words = _cls(ALL_WORDS)
        anything = "@DANY"

        numbers = _any_n(NUMBER_KINDS)
        ok = fea.single([(g, "dc.ok") for g in numbers + ALL_WORDS + MONTH_REACH])
        okd = fea.single([(g, "dc.okd") for g in numbers + ALL_WORDS + MONTH_REACH])
        okm = fea.single([(g, "dc.okm") for g in plain_short])
        w = fea.single([(g, f"{g}.w") for g in _W])

        def accept(atoms, last, back=()):
            """Every atom is masked; `last` is the lookup of the final one."""
            seps = {"space", "period", "slash", "hyphen", "comma"}
            lookups = [w if a.strip("[]").split()[0] in seps else ok for a in atoms]
            lookups[-1] = last
            return _rule(atoms, lookups, back=back)

        # Month first: "March 4", "Mar. 4th".
        month_first = []
        for heads in ([_cls(long_months), "space"], [_cls(short_months), "space"],
                      [_cls(short_months), "period", "space"]):
            month_first.append(accept([*heads, day, ordinal], okd))
            month_first.append(_ignore([*heads, day], ahead=[words]))
            month_first.append(accept([*heads, day], okd))
        fea.lookup(month_first, "IgnoreMarks")

        # A month at the very end of the text.
        short, any_month = _cls(short_months), _cls(long_months + short_months)
        gap = "[space hyphen]"
        rules = []
        for atoms in ([short, "period", gap], [short, "period"], [any_month, gap], [any_month]):
            rules.append(_ignore(atoms, ahead=[anything]))
            rules.append(accept(atoms, ok if atoms[-1] == any_month else w))
        fea.lookup(rules, "IgnoreMarks")

        # Numbers: 1986-03-04, 04/03/1986.
        rules = []
        t = _cls(_words("t", shapes="K"))
        for sep in ("hyphen", "slash", "period"):
            iso = [_cls(_n(["n4"], reach=True)), sep, month, sep, day]
            rules.append(_rule(iso, [w if a == sep else ok for a in iso],
                               ahead=[t, _cls(ALL_NUMBERS)]))
            rules.append(_ignore(iso, ahead=[words]))
            rules.append(accept(iso, ok))
            for one, two in ((_cls(_n(_MONTH, reach=True)), day),
                             (_cls(_n(["d"], reach=True)), month)):
                dmy = [one, sep, two, sep, year]
                rules.append(_rule(dmy, [w if a == sep else ok for a in dmy],
                                   ahead=[t, _cls(ALL_NUMBERS)]))
                rules.append(_ignore(dmy, ahead=[words]))
                rules.append(accept(dmy, ok))
        fea.lookup(rules, "IgnoreMarks")

        # Day, month name, year: 13-FEB-2000.
        rules = []
        name = _cls(plain_long + plain_short)
        for sep in ("hyphen", "slash"):
            atoms = [_cls(_n(_DAY, reach=True)), sep, name, sep, year]
            rules.append(_ignore(atoms, ahead=[words]))
            rules.append(accept(atoms, ok))
        fea.lookup(rules, "IgnoreMarks")

        # A numeric date, or a day, that the end of the text cuts off.
        first = _cls(_n(_UP_TO_TWO, reach=True))
        next_ = _cls(_n(_UP_TO_TWO))
        full_year = _cls(_n(["n4"], reach=True))
        bodies = [[first], [first, ordinal], [first, "space", of], [first, ordinal, "space", of]]
        for sep in ("hyphen", "slash"):
            bodies += [[full_year, sep], [full_year, sep, next_], [full_year, sep, next_, sep],
                       [first, sep], [first, sep, next_], [first, sep, next_, sep]]
        bodies += [[full_year, "period", next_], [first, "period", next_]]
        tails = [body + tail for body in bodies for tail in ([], ["space"], ["hyphen"])]
        rules = []
        for atoms in sorted(tails, key=len, reverse=True):
            rules.append(_ignore(atoms, ahead=[anything]))
            if atoms[0] == first and set(atoms[1:]) <= {"space", "hyphen"}:
                rules.append(_ignore(atoms, back=["less"]))  # "<3" is a heart
            last = w if atoms[-1] in ("space", "hyphen", "slash") else ok
            rules.append(accept(atoms, last))
        fea.lookup(rules, "IgnoreMarks")

        # Day first: "4 March", "4th of March".
        rules = []
        first = _cls(_n(_DAY, reach=True))
        for suffix in ([ordinal, "space", of], [ordinal], ["space", of], []):
            head = [first, *suffix, "space"]
            rules.append(accept([*head, _cls(plain_short)], okm))
            rules.append(accept([*head, _cls(plain_long)], okd))
        fea.lookup(rules, "IgnoreMarks")

        # A year behind the day or the month.
        rules = []
        for head, start in (([], "dc.okd"), ([], "dc.okm"), (["period"], "dc.okm")):
            for comma in (["comma"], []):
                atoms = [*head, *comma, "space", year4]
                rules.append(_ignore(atoms, back=[start], ahead=[words]))
                rules.append(accept(atoms, ok, back=[start]))
        fea.lookup(rules, "IgnoreMarks")
        self._finish_accepted()

    # -- 4: addresses ------------------------------------------------------

    def prepare_addresses(self):
        fea = self.fea
        capital = _words(*LISTS, shapes="KM") + [_word(0, "K"), _word(0, "M")]
        capital = sorted(set(capital))
        small = [w for w in ALL_WORDS if w not in set(capital)]
        join = _cls(_JOINERS)
        inherit_k = fea.single([(w, _word(0, "K")) for w in ALL_WORDS])
        inherit_l = fea.single([(w, _word(0, "L")) for w in ALL_WORDS])
        words = _cls(ALL_WORDS)
        # Words joined by an apostrophe or a hyphen are one name word. A letter behind a number
        # or a unit word stays on its own: "12A's", "Apt B-2".
        unit = _cls(_words("unit", shapes="KL"))
        letter = _cls(_words("letter"))
        box = _cls(_words("box", shapes="KL"))
        po = _cls(_words("po", shapes="KL"))
        # (in front, the first word, behind the joiner): words that stay on their own.
        apart = [([_cls(ALL_NUMBERS)], letter, [words])]
        # "x-PO Box 1": the hyphen is no part of the box.
        apart.append(([], words, [po, "space", box]))
        for k in "KL":
            p_, o_ = _cls(_words("p", shapes=k)), _cls(_words("o", shapes=k))
            apart.append(([], words, [p_, "period", o_, "period", "space", box]))

        # Words joined by an apostrophe or a hyphen are one name word. The second word takes
        # the shape of the first, then the first goes.
        def stay(marked):
            # "d'Youville", "l'Église": a small letter in front stays a word of its own.
            elided = _cls(_words("letter", shapes="L"))
            marks = ["", ""]
            marks[marked // 2] = "'"
            out = [f"ignore sub {elided}{marks[0]} [quotesingle quoteright] {words}{marks[1]};"]
            for front, first, behind in apart:
                atoms = [*front, first, join, *behind]
                at = len(front) if marked == 0 else len(front) + 2
                atoms[at] += "'"
                out.append(f"ignore sub {' '.join(atoms)};")
            return out

        fea.lookup(stay(2) + [f"sub {_cls(capital)} {join} {words}' lookup {inherit_k};",
                              f"sub {_cls(small)} {join} {words}' lookup {inherit_l};"],
                   "IgnoreMarks")
        gone = fea.single([(w, "dc.z") for w in ALL_WORDS])
        mark = fea.single([(j, f"{j}.v") for j in _JOINERS])
        # A capital letter on its own may also be a unit ("Apt A's"): it leaves a mark.
        single = fea.single([(w, "dc.zl") for w in _words("letter", shapes="K")])
        capital_letter = _cls(_words("letter", shapes="K"))
        fea.lookup(stay(0) + [f"sub {capital_letter}' lookup {single} {join}' lookup {mark} {words};",
                              f"sub {words}' lookup {gone} {join}' lookup {mark} {words};"],
                   "IgnoreMarks")
        # A word or number that runs into the next one is no street type or whole number.
        plain = fea.single([(w, _word(0, w[-1])) for w in ALL_WORDS])
        fea.lookup([f"sub {words}' lookup {plain} {_cls(ALL_NUMBERS)};"], "IgnoreMarks")
        ordinal_floor = self._tag_floors()
        # "24th" is one word, and so is "St." in front of a name.
        ordinal = _cls(_words("ord"))
        number_gone = fea.single([(n, "dc.z") for n in ALL_NUMBERS])
        # Not a type, though "st" and "rd" are. A two-letter word cannot have shape M, so this
        # carrier says that the word was an ordinal.
        ordinal_word = _word(CLASSES.index(("ord",)), "M")
        as_name = fea.single([(w, ordinal_word) for w in _words("ord")])
        ordinal_floor(as_name)
        fea.lookup([f"sub {_cls(ALL_NUMBERS)}' lookup {number_gone} "
                    f"{ordinal}' lookup {as_name};"], "IgnoreMarks")
        # "Supreme Court" and "Food Drive" are no streets.
        plain_word = fea.single([(w, _word(0, "K")) for w in _words(*LISTS, shapes="K")])
        rules = [f"sub {_cls(_words(f'blocker{i}', shapes='K'))} space "
                 f"{_cls(_words(f'blocked{i}', shapes='K'))}' lookup {plain_word};"
                 for i in range(len(oracle.NOT_A_STREET))]
        fea.lookup(rules, "IgnoreMarks")
        dot = fea.single([("period", "period.v")])
        fea.lookup([f"sub {_cls(_words('st', shapes='K'))} period' lookup {dot} space;"],
                   "IgnoreMarks")
        self._tag_units()
        words = _cls(ALL_WORDS + [_UNIT_AHEAD])
        joined = fea.single([(n, "dc.n.jn") for n in _n(_UP_TO_FOUR)])
        # Not where the word is an ordinal, "4-2nd", which is no joined word.
        floor = _cls(_words("floor", shapes="K"))
        fea.lookup([f"ignore sub {floor} space {_cls(_n(_UP_TO_TWO))}' {join} {words};",
                    f"ignore sub {_cls(_n(_UP_TO_FOUR))}' {join} {ordinal_word};",
                    f"sub {_cls(_n(_UP_TO_FOUR))}' lookup {joined} {join} {words};"],
                   "IgnoreMarks")
        glued = fea.single([(n, "dc.n.ng") for n in _n(_UP_TO_SIX)])
        fea.lookup([f"sub {_cls(_n(_UP_TO_SIX))}' lookup {glued} {words};"], "IgnoreMarks")

    def _tag_floors(self):
        """For "8th Floor", one or two digits and an ordinal in small letters or in capitals.
        Returns what adds the lookups, given the one that renames the ordinal."""
        fea = self.fea
        number = _cls(_n(_UP_TO_TWO))
        ordinal = _cls(_words("ord", shapes="LK"))
        floor = _cls(_words("floor", shapes="LK"))
        apart = fea.single([(n, _FLOOR_NUMBER) for n in _n(_UP_TO_TWO)])

        def add(as_name):
            fea.lookup([f"sub {number}' lookup {apart} {ordinal}' lookup {as_name} space {floor};"],
                       "IgnoreMarks")
            # "8Th" is neither: a capital and then a small letter.
            first = _cls(f"{g}.ni" for g in self.upper)
            second = _cls(f"{g}.nm" for g in self.lower)
            gone = fea.single([(_FLOOR_NUMBER, "dc.z")])
            name = _word(CLASSES.index(("ord",)), "M")
            fea.lookup([f"sub {_FLOOR_NUMBER}' lookup {gone} {first} {second} {name};"],
                       f"UseMarkFilteringSet {_cls([_FLOOR_NUMBER, first[1:-1], second[1:-1]])}")

        return add

    def _tag_units(self):
        """Marks "Apt", "Suite" ... where a number of 1-5 digits and at most a letter follows."""
        fea = self.fea
        unit = _words("unit_only", shapes="K")
        tag = fea.single([(w, _UNIT_AHEAD) for w in unit])
        number = _cls(_n([*_UP_TO_FOUR, "n5"]))
        letter = _cls(_words("letter"))
        words = _cls(ALL_WORDS)
        rules = []
        for head in ([_cls(unit), "space"], [_cls(unit), "period", "space"]):
            for sign in ([], ["numbersign"], ["numbersign", "space"]):
                atoms = [*head, *sign, number]
                lookups = [tag] + [None] * (len(atoms) - 1)
                rules.append(_rule([*atoms, letter], [*lookups, None]))
                rules.append(_ignore(atoms, ahead=[words]))
                rules.append(_rule(atoms, lookups))
        fea.lookup(rules, "IgnoreMarks")
        # A comma in front of the unit, and the dot of "St." in front of that comma, are
        # skipped like other marks: the rules then need only a space in front of the unit.
        comma = fea.single([("comma", "comma.v")])
        dot = fea.single([("period", "period.v")])
        st = _cls(_words("st", shapes="K"))
        fea.lookup([f"sub {st} period' lookup {dot} comma' lookup {comma} space {_UNIT_AHEAD};",
                    f"sub comma' lookup {comma} space {_UNIT_AHEAD};"], "IgnoreMarks")

    def _first_words(self):
        """Name words that may come first, and all of them."""
        first = sorted({*_words(*LISTS, shapes="KM"), _word(0, "K"), _word(0, "M")})
        return first, sorted({*first, *_words("of", "the", shapes="L")})

    def house_numbers(self):
        """Tags the space behind what can be a house number."""
        fea = self.fea
        number = _cls(_n(_UP_TO_SIX))
        one, two = "dc.n.one", "dc.n.two"
        letter = _cls(_words("letter"))
        first, _ = self._first_words()
        # A French street word may be small.
        ahead = [_cls(first + _words("fr_type", "fr_short", shapes="L"))]
        # Or a number and a street type, "10230 104 Street".
        numbered = [_cls(_n([k for k in _UP_TO_FOUR if k != "n4"])), "space",
                    _cls(_words("type_long", "type_line", "type_short", "st", shapes="K"))]
        inner = fea.single([("space", "space.hm"), ("hyphen", "hyphen.hn"), ("slash", "slash.hn")])
        last = fea.single([("space", "space.hn")])
        forms = [
            [number, "space", one, "slash", two],
            [number, "[hyphen slash]", number],
            ["dc.n.ng", letter],
            [number],
        ]
        rules = []
        for form in forms:
            atoms = [*form, "space"]
            lookups = [inner if a in ("space", "slash", "[hyphen slash]") else None for a in atoms]
            lookups[-1] = last
            for before in ([_cls(ALL_WORDS + ["dollar"])],
                           [_cls(ALL_NUMBERS + ["dc.n.ng"]),
                            "[hyphen slash period comma colon]"]):
                rules += [_ignore(atoms, back=before, ahead=a) for a in (ahead, numbered)]
            rules += [_rule(atoms, lookups, ahead=a) for a in (ahead, numbered)]
        fea.lookup(rules, "IgnoreMarks")

    def _line_types(self):
        """"Line" and "Sideroad" become street types behind four or five digits, and "Line"
        behind "Concession" too. Up to five name words may stand between."""
        fea = self.fea
        street = _word(CLASSES.index(("type_long",)), "K")
        promote = fea.single([(w, street) for w in _words("type_line", shapes="K")])
        line = _cls(_words("type_line", shapes="K"))
        long_number = _cls(_n(["n4", "n5"]))
        # Any words, spaces and dots: the street rules look at what they are. No other house
        # number stands between ("4411 Oak 24 Help Line"), but the last space may be behind a
        # street's own number ("4411 104 Line").
        between = _cls(ALL_WORDS + ALL_NUMBERS + ["space", "period"])
        rules = [f"sub {_cls(_words('concession', shapes='K'))} space {_cls(_words('line', shapes='K'))}' lookup {promote};",
                 f"sub {long_number} space.hn {line}' lookup {promote};"]
        rules += [f"sub {' '.join([long_number, 'space.hn', *[between] * count, "[space space.hn space.hz]"])} "
                  f"{line}' lookup {promote};" for count in range(12)]
        fea.lookup(rules, "IgnoreMarks")

    def addresses(self):
        fea = self.fea
        self._line_types()
        first, names = self._first_words()
        first_, name = _cls(first), _cls(names)
        types_long = _words("type_long", shapes="K")
        types_short = _words("type_short", "st", shapes="K")
        types_short = [t for t in types_short if t not in set(types_long)]
        dirs_short = _words("dir_short", shapes="K")
        dirs_long = _words("dir_long", shapes="K")
        ends = _words("type_long", "type_short", "st", "dir_short", "dir_long", shapes="K")
        words = _cls(ALL_WORDS)
        number = _cls(_n([*_UP_TO_SIX, "jn"]))  # "jn" has a word joined to it
        short_number = _cls(_n(_UP_TO_FOUR))
        nsew = _cls(_words("nsew", shapes="K"))
        join = _cls(_JOINERS)

        ok = fea.single([(g, "dc.ok") for g in ALL_WORDS + ALL_NUMBERS + ["dc.zl", _UNIT_AHEAD]])
        okx = fea.single([(g, _OK_END) for g in ALL_WORDS + ALL_NUMBERS + ["dc.zl", _UNIT_AHEAD]])
        oka = fea.single([(g, "dc.oka") for g in types_short + dirs_short])
        # Also any last name word in front of a unit: it stands where a type would.
        oks = fea.single([(g, "dc.oks") for g in ALL_WORDS + ALL_NUMBERS])
        oke = fea.single([(t, "dc.oka") for t in types_short]
                         + [(t, "dc.oks") for t in types_long])
        # A space behind a number may carry the house number tag already.
        tagged = {"space": "[space space.hn]"}
        w = fea.single([(g, f"{g}.w") for g in _W]
                       + [("space.hn", "space.w"), ("space.hz", "space.w")])
        start = fea.single([("space.hn", "space.hw")])

        def accept(atoms, last, ahead=()):
            """The first atom is the tagged space behind the house number."""
            lookups = [start] + [w if a.startswith("[space") or a in (
                                     "space", "period", "[quotesingle quoteright]") else ok
                                 for a in atoms[1:]]
            lookups[-1] = last
            return _rule([atoms[0]] + [tagged.get(a, a) for a in atoms[1:]], lookups,
                         ahead=ahead)

        # Before the others: a unit behind the street is then added like any other.
        self._numbered_streets(accept, types_long + types_short, oke)
        leading = [[], [_cls(dirs_short), "space"], [_cls(dirs_short), "period", "space"],
                   [_cls(dirs_long), "space"]]
        single_road = _cls(_words("road1", shapes="K"))
        phrases = [[single_road]]
        for a, b in (("county", "road"), ("state", "road"), ("state", "route"),
                     ("state", "highway"), ("us", "highway"), ("us", "route"),
                     ("county", "highway")):
            phrases.append([_cls(_words(a, shapes="K")), "space", _cls(_words(b, shapes="K"))])

        # A unit is enough without a street type: the name words in front of it, however
        # they end. Never shorter than a match with a type, so these come first.
        grid = ["space.hn", nsew, "space",
                _cls(_n([k for k in _UP_TO_SIX if k not in ("one", "two", "m", "z", "n6")])),
                "space"]
        ahead = ["space", _UNIT_AHEAD]

        def names_before_unit(first_word, counts=(4, 3, 2, 1)):
            """The atoms of one to four name words, longest first."""
            out = []
            for count in counts:
                atoms = [first_word]
                for _ in range(count - 1):
                    atoms += ["space", first_]
                out.append(atoms)
            return out

        dotted = [_cls(dirs_short), "period", "space"]
        # A direction without a dot is a word like the others, but one more than four.
        unit_starts = [[*direction, *atoms]
                       for direction, counts in ((dotted, (4, 3, 2, 1)),
                                                 ([_cls(dirs_short), "space"], (4,)),
                                                 ([], (4, 3, 2, 1)))
                       for atoms in names_before_unit(first_, counts)]
        rules = []
        # A number in a numbered street can be the house number: "1 N 5 Ave Elm Apt 4".
        for direction in leading[1:]:
            head = ["space.hn", *direction, number, "space"]
            for atoms in names_before_unit(_cls(types_long + types_short)):
                rules.append(accept([*head, *atoms], oks, ahead))
        # So can the number of a grid address: "1 N 40 S King, Apt 4".
        rules += [accept([*grid, *atoms], oks, ahead) for atoms in names_before_unit(nsew)]
        rules += [accept(["space.hn", *atoms], oks, ahead) for atoms in unit_starts]
        # Numbered roads first, then numbered streets and grid addresses, then names.
        for direction in leading:
            for phrase in phrases:
                atoms = ["space.hn", *direction, *phrase, "space", short_number]
                rules.append(accept(atoms, oks))
        for direction in leading[1:]:
            numbered = ["space.hn", *direction, number, "space", _cls(types_long + types_short)]
            # The number can be the house number of a second address: "1 N 5 Ave Trce".
            for count in (4, 3, 2, 1):
                longer = numbered + ["space", name] * (count - 1)
                rules.append(accept([*longer, "space", _cls(types_long + types_short)], oke))
            # Or the house number of a numbered road: "7 NE 6 Rd 5".
            road = _cls(t for t in _words("road1", shapes="K")
                        if t in set(types_long + types_short))
            rules.append(accept(["space.hn", *direction, number, "space", road, "space",
                                 short_number], oks))
            rules.append(accept(numbered, oke))
        # The grid number can be the house number of a street: "1 N 648 S Elm St".
        for count in (4, 3, 2, 1):
            atoms = [*grid, nsew, *["space", name] * (count - 1), "space",
                     _cls(types_long + types_short)]
            rules.append(accept(atoms, oke))
        rules.append(accept([*grid, nsew], oka))
        sized = []
        # "8327 rue Belvédère", "12 montée de l'Église", "1250 rue 3e Avenue".
        link = _cls(_words("fr_link", shapes="L"))
        letter = _cls(_words("letter", shapes="L"))
        quote = "[quotesingle quoteright]"
        ordinal_word = _word(CLASSES.index(("ord",)), "M")
        capital = _cls([w for w in first if w != ordinal_word])  # "rue 2nd" is no name
        names_ = [[capital], [capital, "space", capital],
                  [capital, "space", capital, "space", capital],
                  ["dc.n.ng", letter, "space", _cls(_words("fr_type", shapes="K"))]]
        for head in ([_cls(_words("fr_type", shapes="LK"))],
                     [_cls(_words("fr_short", shapes="LK")), "period"]):
            for links in range(3):
                for elided in ([], [letter, quote]):
                    for named in names_:
                        atoms = ["space.hn", *head, "space", *[link, "space"] * links, *elided,
                                 *named]
                        words_ = sum(a not in ("space", "period", quote) for a in atoms[2:])
                        sized.append((words_, atoms, oks))
        for direction in leading:
            for count in (1, 2, 3, 4):
                atoms = ["space.hn", *direction, first_]
                for _ in range(count - 1):
                    atoms += ["space", name]
                atoms += ["space", _cls(types_long + types_short)]
                sized.append((count + bool(direction), atoms, oke))
        for _, atoms, last in sorted(sized, key=lambda s: -s[0]):
            rules.append(accept(atoms, last))
        fea.lookup(rules, "IgnoreMarks")

        # A road number can be a house number too: "1 Road 5 Elm St".
        rules = []
        for atoms in unit_starts:
            atoms = ["dc.oks", "space.hn", *atoms]
            lookups = [None, w] + [w if a in ("space", "period") else ok for a in atoms[2:]]
            lookups[-1] = oks
            rules.append(_rule([tagged.get(a, a) for a in atoms], lookups, ahead=ahead))
        for count in (4, 3, 2, 1):
            atoms = ["dc.oks", "space.hn", first_]
            for _ in range(count - 1):
                atoms += ["space", name]
            atoms += ["space", _cls(types_long + types_short)]
            lookups = [None, w] + [w if a == "space" else ok for a in atoms[2:]]
            lookups[-1] = oke
            rules.append(_rule([tagged.get(a, a) for a in atoms], lookups))
        fea.lookup(rules, "IgnoreMarks")

        # "PO Box 123". A letter or digit in front of "PO" makes it something else.
        box = _cls(_words("box", shapes="KL"))
        rules = []
        heads = [[_cls(_words("po", shapes="KL"))]]
        heads += [[_cls(_words("p", shapes=s)), "period", _cls(_words("o", shapes=s)), "period"]
                  for s in "KL"]
        for head in heads:
            atoms = [*head, "space", box, "space", number]
            rules.append(_ignore(atoms, back=[_cls(ALL_NUMBERS + ["dc.n.ng"])]))
            lookups = [w if a in ("space", "period") else ok for a in atoms]
            lookups[-1] = okx
            rules.append(_rule(atoms, lookups))
        fea.lookup(rules, "IgnoreMarks")

        # The direction behind the street.
        # Its own carriers: only one direction follows.
        french = [d for d in _words("fr_dir", shapes="K") if d not in set(dirs_short)]
        dirs_long = dirs_long + french
        dir_ok = fea.single([(g, "dc.okt") for g in dirs_short]
                            + [(g, "dc.oku") for g in dirs_long])
        dirs = _cls(dirs_short + dirs_long)
        space = tagged["space"]
        rules = [f"sub dc.oka period' lookup {w} {space}' lookup {w} {dirs}' lookup {dir_ok};",
                 f"sub [dc.oka dc.oks] {space}' lookup {w} {dirs}' lookup {dir_ok};"]
        fea.lookup(rules, "IgnoreMarks")

        # The unit.
        unit = _cls([*_words("unit", shapes="KL"), _UNIT_AHEAD])
        any_number = _cls(_n([*_UP_TO_SIX, "jn"]))
        glued = ["dc.n.ng", _cls(_words("letter"))]
        heads = heads_of_unit = [[unit, "space"], [unit, "period", "space"]]
        tails = []
        for head in heads:
            for sign in ([], ["numbersign"], ["numbersign", "space"]):
                tails += [[*head, *sign, any_number], [*head, *sign, *glued]]
            tails.append([*head, _cls(_words("letter", shapes="K"))])
        # "Floor 3": a floor is a unit too.
        short = _cls(_n([*_UP_TO_TWO]))
        tails.append([_cls(_words("floor", shapes="K")), "space", short])
        for sign in (["numbersign"], ["numbersign", "space"]):
            tails += [[*sign, any_number], [*sign, *glued]]
        rules = []
        for dot in (["period"], []):
            for comma in (["comma"], []):
                for tail in tails:
                    atoms = [*dot, *comma, "space", *tail]
                    lookups = [w if a in ("space", "period", "comma", "numbersign") else ok
                               for a in atoms]
                    lookups[-1] = okx
                    back = ["[dc.oka dc.okt]"] if dot else ["[dc.oka dc.oks dc.okt dc.oku]"]
                    rules.append(_rule([tagged.get(a, a) for a in atoms], lookups, back=back))
        fea.lookup(rules, "IgnoreMarks")

        # The letter of a unit that a word is joined to.
        rules = []
        for dot in (["period"], []):
            for comma in (["comma"], []):
                for head in heads_of_unit:
                    atoms = [*dot, *comma, "space", *head, "dc.zl"]
                    lookups = [w if a in ("space", "period", "comma") else ok for a in atoms]
                    lookups[-1] = okx
                    back = ["[dc.oka dc.okt]"] if dot else ["[dc.oka dc.oks dc.okt dc.oku]"]
                    rules.append(_rule([tagged.get(a, a) for a in atoms], lookups, back=back))
        fea.lookup(rules, "UseMarkFilteringSet [dc.zl]")

        # "8th Floor". Behind the other units, so that an address has one or the other.
        rules = []
        floor = _cls(_words("floor", shapes="LK"))
        for dot in (["period"], []):
            for comma in (["comma"], []):
                atoms = [*dot, *comma, "space", _FLOOR_NUMBER, ordinal_word, "space", floor]
                lookups = [w if a in ("space", "period", "comma") else
                           None if a == _FLOOR_NUMBER else ok for a in atoms]
                lookups[-1] = okx
                back = ["[dc.oka dc.okt]"] if dot else ["[dc.oka dc.oks dc.okt dc.oku]"]
                rules.append(_rule([tagged.get(a, a) for a in atoms], lookups, back=back))
        fea.lookup(rules, f"UseMarkFilteringSet [{_FLOOR_NUMBER}]")

    def _numbered_streets(self, accept, types, last):
        """"10230 104 Street". No house number with a leading zero: its space is set apart
        first, and the rules do not take it."""
        fea = self.fea
        zero = self.marks_a[0]
        numbers = _cls(ALL_NUMBERS)
        apart = fea.single([("space.hn", "space.hz")])
        rules = []
        for behind in reversed(range(6)):  # the whole number first: "0480" has two zeros
            body = [zero, *["@DA"] * behind, numbers]
            rules += [f"ignore sub @DA {' '.join(body)} space.hn';",
                      f"sub {' '.join(body)} space.hn' lookup {apart};"]
        fea.lookup(rules, "UseMarkFilteringSet @DA")
        short = _cls(_n([k for k in _UP_TO_FOUR if k != "n4"]))
        fea.lookup([accept(["space.hn", short, "[space space.hn space.hz]", _cls(types)], last)],
                   "IgnoreMarks")
        fea.lookup(["sub space.hz by space.hn;"])  # still a house number for the other rules

    # -- 4: town, state, code and country ----------------------------------

    def tails(self):
        """The town, state and code behind an address or on their own, and the country.

        The word carriers are free to say more now: which word is a state, which has a ZIP code
        behind it, and which is a word of a country. Every rule that takes something starts at
        the end of an address or at a state with its code."""
        fea = self.fea
        glyph = {c: g for g, c in self.letters.items()}

        def spelled(word):
            return [f"{glyph[word[0]]}.ni", *(f"{glyph[c]}.nm" for c in word[1:])]

        first, _ = self._first_words()
        ordinal_word = _word(CLASSES.index(("ord",)), "M")
        capital = [w for w in first if w != ordinal_word]
        town = _cls(capital + _TAIL_WORDS)
        in_capitals = [_word(c, "K") for c in range(len(CLASSES))]
        numbers = _cls(ALL_NUMBERS + ["dc.n.ng", "dc.n.jn"])
        space = "[space space.hn space.hz]"
        mark = "[period comma]"
        w = fea.single([(g, f"{g}.w") for g in ("comma", "period")]
                       + [(g, "space.w") for g in ("space", "space.hn", "space.hz")])
        ok = fea.single([(g, "dc.ok") for g in [*ALL_WORDS, *_TAIL_WORDS, _UNIT_AHEAD]])
        ending = fea.single([(g, _OK_TAIL) for g in [_STATE, "dc.n.n5"]])
        coded = fea.single([(g, _OK_CODE) for g in [_STATE_CODE, _WORD_CODE]])

        # "Rd.," and "N. Dunmere": the dot of a short type or direction is skipped from here on.
        # So is that of a town that is "St." alone ("St." in front of a space is skipped already).
        dot = fea.single([("period", "period.v")])
        saint = _cls(_words("st", shapes="K"))
        fea.lookup([f"sub [dc.oka dc.okt] period' lookup {dot} [space space.hn comma];",
                    f"sub {saint} period' lookup {dot} comma;"], "IgnoreMarks")

        # Two capitals alone, "IL" and not "Il"; then those that are a code.
        upper_ni = _cls(f"{g}.ni" for g in self.upper)
        upper_nm = _cls(f"{g}.nm" for g in self.upper)
        caps = fea.single([(g, _CAPS) for g in in_capitals])
        # Not behind a hyphen or apostrophe that joined it to a word in front: "X-IL" is one
        # word. (A dc.z stands behind every carrier, so the letter behind one looks like a first.)
        joined = _cls(f"{j}.v" for j in _JOINERS)
        fea.lookup([f"ignore sub {joined} {upper_ni} {upper_nm} {_cls(in_capitals)}';",
                    f"sub {upper_ni} {upper_nm} {_cls(in_capitals)}' lookup {caps};"])
        codes: dict[str, list[str]] = {}
        for code in [*oracle.STATES, *oracle._PROVINCES.split()]:
            codes.setdefault(code[0], []).append(f"{glyph[code[1]]}.nm")
        state = fea.single([(_CAPS, _STATE)])
        fea.lookup([f"sub {glyph[c]}.ni {_cls(seconds)} {_CAPS}' lookup {state};"
                    for c, seconds in sorted(codes.items())])

        # The words of the countries. "Canada's" is one word and not this one: its carrier
        # stands behind the "s".
        carriers = _cls(in_capitals + [_CAPS])
        rules = []
        for word, to in _COUNTRY_WORDS.items():
            one = fea.single([(g, to) for g in in_capitals + [_CAPS]])
            rules.append(f"ignore sub {joined} {' '.join(spelled(word))} {carriers}';")
            rules.append(f"sub {' '.join(spelled(word))} {carriers}' lookup {one};")
        u, s_, a = (f"{glyph[c]}.ni" for c in "USA")
        usa = fea.single([(g, _USA) for g in in_capitals])
        letters = _cls(in_capitals)
        fea.lookup(rules)
        # A dc.z stands behind every carrier: only the letters are looked at here.
        fea.lookup([f"ignore sub {joined} {u} {letters}' period {s_};",
                    f"sub {u} {letters}' lookup {usa} period {s_} {letters} period "
                    f"{a} {letters} period;"],
                   f"UseMarkFilteringSet [@DNI @DNM {joined[1:-1]}]")
        word = fea.single([(g, _word(0, "K"))
                           for g in [*_COUNTRY_WORDS.values(), _USA, _STATE]])
        countries = _cls([*dict.fromkeys(_COUNTRY_WORDS.values())])
        fea.lookup([f"sub [{_STATE} {countries[1:-1]}]' lookup {word} {numbers};",
                    f"sub {_USA}' lookup {word} period {letters} period {letters} period "
                    f"{_cls(ALL_WORDS + ALL_NUMBERS + _TAIL_WORDS)};"], "IgnoreMarks")

        # Which words have a code behind them: five digits with no hyphen, or a ZIP+4.
        digit_t = _cls(f"{d}.T" for d in self.digits)
        zip4 = [digit_t] * 5 + ["hyphen.T"] + [digit_t] * 4
        before = _cls(capital + _TAIL_WORDS + [_UNIT_AHEAD])
        gaps = [[*p, *[space] * n] for p in ([mark], []) for n in (1, 2, 3)]
        to_code = fea.single(
            [(g, _STATE_CODE if g == _STATE else _WORD_CODE)
             for g in [*capital, *_TAIL_WORDS, _UNIT_AHEAD]])
        # So is one with a letter outside ASCII glued to the code, which states() does not mind.
        foreign = _cls(f"{g}.ni" for g, c in self.letters.items() if not c.isascii())
        fea.lookup([f"sub {_STATE}' lookup {word} {' '.join(gap)} dc.n.ng {foreign};"
                    for gap in gaps], f"UseMarkFilteringSet {foreign}")
        rules = []
        for gap in gaps:
            broken = [*gap, "dc.n.n5", "[hyphen hyphen.hn]"]
            # A state with a broken code behind it is left to the ZIP rule of states().
            rules.append(f"sub {_STATE}' lookup {word} {' '.join(broken)};")
            rules.append(f"ignore sub {before}' {' '.join(broken)};")
            rules.append(f"sub {before}' lookup {to_code} {' '.join(gap)} dc.n.n5;")
            rules.append(f"ignore sub {before}' {' '.join([*gap, *zip4])} @DTANY;")
            rules.append(f"sub {before}' lookup {to_code} {' '.join([*gap, *zip4])};")
        fea.lookup(rules, "IgnoreMarks")

        # The tail of an address. Those with a code first, as they reach the furthest.
        end = _cls(_ENDINGS)
        with_code, without = [], []

        def names_(count):
            return [town] + [space, town] * (count - 1)

        with_code += [[space, _STATE_CODE], ["comma", space, _STATE_CODE]]
        for count in (1, 2, 3):
            named = names_(count)
            with_code.append([space, *named, space, _STATE_CODE])
            for head, state_, out in (([], _STATE_CODE, with_code), ([], _STATE, without)):
                out.append(["comma", space, *named, "comma", space, state_])
                out.append(["comma", space, *named, space, state_])
                out.append([space, *named, "comma", space, state_])
            last = f"[{_WORD_CODE} {_STATE_CODE}]"
            for more in ([last], [town, space, last]):
                with_code.append(["comma", space, *named, "comma", space, *more])
                with_code.append([space, *named, "comma", space, *more])
        rules = []
        for group, to in ((with_code, coded), (without, ending)):
            for atoms in sorted(group, key=len, reverse=True):
                lookups = [w if a in ("comma", space) else ok for a in atoms]
                lookups[-1] = to
                rules.append(_rule([end, *atoms], [None, *lookups]))
        fea.lookup(rules, "IgnoreMarks")

        # A town, a state and a code without a street.
        rules = [f"ignore sub [{numbers[1:-1]} period hyphen quotesingle quoteright] {town}';"]
        for count in (3, 2, 1):
            atoms = [*names_(count), "comma", space, _STATE_CODE]
            lookups = [w if a in ("comma", space) else ok for a in atoms]
            lookups[-1] = coded
            rules.append(_rule(atoms, lookups))
        fea.lookup(rules, "IgnoreMarks")

        # The code, and the mark and spaces in front of it. A ZIP+4 is taken already.
        rules = []
        for gap in gaps:
            for behind, to in (("dc.n.n5", ending), (digit_t, None)):
                atoms = [_OK_CODE, *gap, behind]
                lookups = [None, *[w] * len(gap), to]
                if to is None:
                    rules.append(_rule(atoms[:-1], lookups[:-1], ahead=[behind]))
                else:
                    rules.append(_rule(atoms, lookups))
        fea.lookup(rules, "IgnoreMarks")

        # The country.
        of_small, of_capital = (_cls(_words("of", shapes=s)) for s in "LK")
        united = ["dc.cu", space, "dc.cs"]
        united_c = ["dc.cuc", space, "dc.csc"]
        forms = [
            [*united, space, of_small, space, "dc.ca"],
            [*united_c, space, f"[{of_capital[1:-1]} {_CAPS}]", space, "dc.cac"],
            [_USA, "period", letters, "period", letters, "period"],
            united, united_c, ["dc.cy"],
        ]
        coded_ends = [[_OK_TAIL]] + [
            [_OK_CODE, *p, *["space.w"] * n, *zip4]
            for p in (["[period.w comma.w]"], []) for n in (1, 2, 3)]
        rules = []
        for behind in coded_ends:
            for comma in (["comma"], []):
                for spaces in (2, 1):
                    for form in forms:
                        atoms = [*comma, *[space] * spaces, *form]
                        lookups = [w if a in ("comma", "period", space) else ok for a in atoms]
                        rules.append(_rule([*behind, *atoms], [None] * len(behind) + lookups))
        fea.lookup(rules, "IgnoreMarks")

    # -- 5: clean up -------------------------------------------------------

    def finish(self):
        fea = self.fea
        hw = _cls([f"{g}.hw" for g in _HN])
        ok = _cls(["@DACC", *_OK])
        rules = [f"rsub @DNM' {hw} by @DNN;", f"rsub @DNI' {hw} by @DNN;",
                 f"rsub @DA' {hw} by @DB;"]
        self._finish_accepted([
            # A house number in front of its accepted space: its carriers, then what is inside.
            f"rsub {_cls(_n(_UP_TO_SIX) + ['dc.n.ng'])}' space.hw by dc.ok;",
            f"rsub {_cls(_n(_UP_TO_SIX))}' {_cls(['hyphen.hw', 'slash.hw', 'space.hw'])} "
            "by dc.ok;",
            f"rsub {_cls(_words('letter'))}' space.hw by dc.ok;",
            f"rsub dc.n.ng' {ok} by dc.ok;",
            f"rsub hyphen.hn' {ok} by hyphen.hw;",
            f"rsub slash.hn' {ok} by slash.hw;",
            f"rsub space.hm' {ok} by space.hw;",
        ])
        carriers = ALL_WORDS + _any_n(NUMBER_KINDS) + MONTH_REACH + _OK + [
            "dc.w0", "dc.n0", "dc.z", "dc.zl", "dc.hn", _UNIT_AHEAD, _FLOOR_NUMBER, *_TAIL_WORDS]
        fea.lookup(
            ["sub @DNN by @DTL;", "sub @DB by @DTD;"]
            + [f"sub {g}.w by {g}.T;" for g in _W] + [f"sub {g}.hw by {g}.T;" for g in _HN]
            + ["sub @DNM by @DPL;", "sub @DNI by @DPL;", "sub @DA by @DPD;"]
            + [f"sub {g}.v by {g};" for g in _V]
            + [f"sub {g}.hn by {g};" for g in _HN]
            + ["sub space.hm by space;"])
        fea.lookup([f"sub {c} by {REMOVED};" for c in carriers])
        # What a carrier can stand behind: a letter or digit, taken or not, or a sign.
        alnum = [*self.letters, *self.digits]
        hosts = [*alnum, *(f"{g}.T" for g in alnum), *self.others, *(f"{g}.T" for g in _W)]
        remove_helpers(fea, [g for g in dict.fromkeys(hosts) if g not in ("space", "space.T")])

    # -- 6: postal codes ---------------------------------------------------

    def postal(self):
        fea = self.fea
        glyph = {c: g for g, c in self.letters.items()}
        digit = "@D"
        near = _cls([glyph[c] for c in string.ascii_letters] + self.digits)
        to_t = fea.single([(glyph[c], f"{glyph[c]}.T") for c in string.ascii_letters]
                          + [(d, f"{d}.T") for d in self.digits] + [("space", "space.T")])
        rules = []
        for first, other, gap in (
            (oracle._ANY1, oracle._ANY2, ["space"]), (oracle._P1, oracle._P2, []),
        ):
            a = _cls(glyph[c] for c in first)
            b = _cls(glyph[c] for c in other)
            atoms = [a, digit, b, *gap, digit, b, digit]
            rules.append(_ignore(atoms, back=[near]))
            rules.append(_ignore(atoms, ahead=[near]))
            rules.append(_rule(atoms, [to_t] * len(atoms)))
        fea.lookup(rules)
        self._postal_country(glyph, to_t)

    def _postal_country(self, glyph, to_t):
        """"K1A 0B1, Canada": the country behind a postal code."""
        fea = self.fea
        comma = fea.single([("comma", "comma.T")])
        digit = _cls(f"{d}.T" for d in self.digits)
        near = _cls([*self.letters, *self.digits])
        rules = []
        for first, other, gap in (
            (oracle._ANY1, oracle._ANY2, ["space.T"]), (oracle._P1, oracle._P2, []),
        ):
            a = _cls(f"{glyph[c]}.T" for c in first)
            b = _cls(f"{glyph[c]}.T" for c in other)
            back = [a, digit, b, *gap, digit, b, digit]
            for country in ("Canada", "CANADA"):
                for mark in (["comma"], []):
                    for spaces in (1, 2):
                        atoms = [*mark, *["space"] * spaces, *(glyph[c] for c in country)]
                        lookups = [comma if x == "comma" else to_t for x in atoms]
                        rules.append(_ignore(atoms, back=back, ahead=[near]))
                        rules.append(_rule(atoms, lookups, back=back))
        fea.lookup(rules)


def build(letters: dict[str, str], others: list[str], detected: set[str], marks_after=()):
    """The fea text: definitions, helper lookups, and the lookups for calt.

    `detected` is the glyphs that have a detected form.
    """
    b = _Builder(letters, others)
    b.start()
    b.ipv6()
    b.carriers()
    b.shapes()
    b.word_list()
    b.ipv4()
    b.birth()
    b.prepare_addresses()
    b.house_numbers()
    b.addresses()
    b.tails()
    b.finish()
    b.postal()

    nm, ni = b.marks_nm, b.marks_ni
    nn = [f"{g}.nn" for g in letters]
    a, db = b.marks_a, [f"{d}.b" for d in b.digits]
    marks = nm + ni + a + [f"{g}.v" for g in _V] + ["dc.z", "dc.zl", _FLOOR_NUMBER]
    accepted = nn + db
    anything = others + ALL_WORDS + _any_n(NUMBER_KINDS) + MONTH_REACH + _OK + [
        f"{g}.w" for g in _W]
    # Also what has been detected already: the text does not end in front of it.
    anything += ["@DACC"] + [f"{g}.T" for g in [*letters, *b.digits, *_W, *others]
                             if g in detected]
    definitions = [
        f"@DNM = {_cls(nm)};",
        f"@DNI = {_cls(ni)};",
        f"@DNN = {_cls(nn)};",
        f"@DA = {_cls(a)};",
        f"@DB = {_cls(db)};",
        f"@DPL = {_cls(letters)};",
        f"@DPD = {_cls(b.digits)};",
        f"@DTL = {_cls(f'{g}.T' for g in letters)};",
        f"@DTD = {_cls(f'{d}.T' for d in b.digits)};",
        f"@DACC = {_cls(accepted)};",
        f"@DANY = {_cls(dict.fromkeys(anything))};",
        f"@DTANY = {_cls(f'{g}.T' for g in [*letters, *b.digits, *_W, *others] if g in detected)};",
        f"@DMARKS = {_cls(marks)};",
        f"@DKEPT = {_cls(g for g in marks if g not in ('dc.z', 'dc.zl', _FLOOR_NUMBER))};",
        f"table GDEF {{ GlyphClassDef , , {_cls([*marks, *marks_after])}, ; }} GDEF;",
    ]
    return definitions, b.fea.text(), b.fea.calt
