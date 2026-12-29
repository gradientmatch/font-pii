"""Font rules for ZIP codes behind a state and for labelled values (docs/DETAILS.md, round 2).

They run behind every other detail: what earlier kinds took is .T by then and matches none
of the plain glyphs below. oracle.py says what they must find.

1. The first letter of a word is tagged as a first and the last as a last one, so that a label is one rule.
2. A label gets a marker (a mark) behind its last letter; so does a state in front of a
   ZIP code.
3. The gap behind a marker turns into .j marks, glyph by glyph, so that the value rules
   see the marker straight in front of the value.
4. Fixed shapes are matched as they are. Open ones (id, user name, password) are tagged .u
   from their first character on, accepted if they hold what their shape asks for, and
   cleared again.

A space only ever changes one for one (WebKit draws a full space for every glyph of it).
"""
import itertools
import string

from pii_font import detail_rules, oracle

_D = "zero one two three four five six seven eight nine".split()
_LOWER = list(string.ascii_lowercase)
_UPPER = list(string.ascii_uppercase)
_ALPHA = _LOWER + _UPPER
_SHAPES = [*oracle.LABELS]  # one marker each
_PRINTABLE = [chr(c) for c in range(0x21, 0x7F)]
_GAP_LETTERS = sorted({c for w in oracle.GAP_WORDS.split() for c in w})


def _name(char: str) -> str:
    from pii_font import rules

    return rules.name(char)


def _marker(shape: str) -> str:
    return f"dc.k.{shape}"


# What a marker becomes when it is done with (detail_rules.py says why); clean() takes it out.
REMOVED, REMOVED_FRONT = detail_rules.REMOVED, detail_rules.REMOVED_FRONT


# Every label of a case number (round 6) needs something behind it, so no shape of
# oracle.LABELS gives it its marker: they are named here. "office" is the labels "case" and "index".
_CASES = ["case", "office"]
MARKERS = [_marker(s) for s in [*_SHAPES, *_CASES]]
# Round 8. Behind a value that a list can go on from: one marker for codes and tokens, and one for
# each fixed shape. In a list the value of a fixed shape has a front marker of its own, so that it
# can be taken back, and so that a plate takes no space there.
LIST = "dc.k.li"
_LISTED = ["d9", "tax", "passport", "plate", "vin"]
_ENDS = {shape: f"dc.le.{shape}" for shape in _LISTED}
_ITEMS = {shape: f"dc.f.item.{shape}" for shape in _LISTED}
# What stands between two items of a list, longest first.
_SEPARATORS = [["comma", "space", "a", "n", "d", "space"], ["comma", "space", "o", "r", "space"],
               ["[comma semicolon]", "space"], ["space", "[ampersand slash]", "space"],
               ["space", "a", "n", "d", "space"], ["space", "o", "r", "space"]]
# A label that needs something behind it has this marker until that has been looked at.
_PENDING = [_marker(c) for c in oracle.CONDITIONAL]


def _names(shape: str) -> list[str]:
    """The labels that have the marker of `shape`."""
    kinds = oracle.LABELS[shape] if shape in oracle.LABELS else oracle.CONDITIONAL[shape][1]
    names = [label for labels in kinds.values() for label in labels.split(", ")]
    if shape == "bare":  # the role words name their plurals
        return names
    return names + [f"{label}s" for label in names if oracle.plural(label)]
# What is left of the marker of an id label inside a token: a single run can start there.
_INNER = "dc.k.run"
# A second marker straight in front of a value of a fixed shape, behind the whole gap.
_FIXED = ["d9", "d3", "cvv", "pin", "transit", "zip", "imei", "tax", "passport", "plate",
          "vin"]


def _front(shape: str) -> str:
    return f"dc.f.{shape}"


# A case number has one too: a secret can take the gap behind a case label ("Case_#") and
# must not take the number with it.
_FRONTS = [_front(s) for s in [*_FIXED, *_CASES]]


def _gap_glyphs() -> list[str]:
    return [_name(c) for c in oracle.GAP_CHARS] + ["period", "quoteright"]  # quoteright: "'s"


def _j_marks() -> list[str]:
    """Glyphs that the rules skip over: the gap behind a label."""
    letters = [x for c in _GAP_LETTERS for x in (c, c.upper())]
    plain = list(dict.fromkeys(_gap_glyphs() + letters + ["s", "S"]))
    return [f"{g}.j" for g in plain] + ["colon.js", "equal.js"]


# The comma between a state and its ZIP code, skipped while the state is read; so are a period
# behind the two letters, and the second and third space.
_COMMA, _PERIOD, _SPACE = "comma.sk", "period.sk", "space.sk"
_ROUND8 = [_marker("bare"), _marker("token"), LIST, *_ENDS.values(), *_ITEMS.values()]
# Added at the end of the glyph order (detail_rules.late_glyphs says why).
LATE = [_PERIOD, _SPACE, *_ROUND8, REMOVED, REMOVED_FRONT]


# The glyphs of the line edge rules, which run later, are free here.
def _u(glyph: str) -> str:
    """A character of an open value."""
    from pii_font import rules

    return f"{glyph}.c" if glyph in rules.C_GLYPHS else f"{glyph}.u"


def _ua(glyph: str) -> str:
    """A character of an accepted open value."""
    from pii_font import rules

    return f"{glyph}.e" if glyph in rules.E_GLYPHS else f"{glyph}.ua"


def _ls(letter: str) -> str:
    return f"{letter}.k"  # first letter of a word


def _le(letter: str) -> str:
    return f"{letter}.m"  # last letter of a word


def marks() -> list[str]:
    return [*MARKERS, *_PENDING, _INNER, *_FRONTS, _COMMA, _PERIOD, _SPACE, *_j_marks(),
            LIST, *_ENDS.values(), *_ITEMS.values(), REMOVED, REMOVED_FRONT]


def new_glyphs() -> list[str]:
    from pii_font import rules

    plain = [*(_name(c) for c in _PRINTABLE), "space"]
    values = [make(g) for make in (_u, _ua) for g in plain]
    return marks() + [g for g in values if g not in set(rules.INTERMEDIATE)]


def _cls(glyphs) -> str:
    return "[" + " ".join(glyphs) + "]"


def _hosts(chars) -> list[str]:
    """The glyphs of these characters at the end of this stage: as they were, or detected."""
    return [form for g in map(_name, chars) for form in (g, f"{g}.T")]


def _marked(atoms, lookup) -> str:
    return " ".join(f"{a}' lookup {lookup}" for a in atoms)


def _sub(atoms, lookups, back=(), ahead=()) -> str:
    body = [f"{a}' lookup {l}" if l else f"{a}'" for a, l in zip(atoms, lookups)]
    return f"sub {' '.join([*back, *body, *ahead])};"


def _no(atoms, back=(), ahead=()) -> str:
    return f"ignore sub {' '.join([*back, atoms[0] + chr(39), *atoms[1:], *ahead])};"


class _Stage:
    def __init__(self, fea):
        self.fea = fea
        self.alnum = _cls(_ALPHA + _D)
        self.digit = _cls(_D)
        cap = [*_UPPER, *_D]
        self.cap = _cls(cap)
        self.plain = [_name(c) for c in _PRINTABLE]
        # one for one
        self.to_t = fea.single([(g, f"{g}.T") for g in [*self.plain, "space", "quoteright"]])
        # A gap behind a label that stands inside a value is part of that value.
        self.to_u = fea.single([(g, _u(g)) for g in [*self.plain, "space"]]
                               + [(g, _u(g.rsplit('.', 1)[0])) for g in _j_marks()
                                  if g != "quoteright.j"])
        self.from_u = fea.single([(_u(g), g) for g in [*self.plain, "space"]])
        j = [(g[:-2], g) for g in _j_marks() if g.endswith(".j")]
        self.to_j = fea.single(j)
        self.to_sign = fea.single([("colon", "colon.js"), ("equal", "equal.js")])
        self.add = {s: self._adder(s) for s in [*_SHAPES, *oracle.CONDITIONAL]}

    def _adder(self, shape):
        """Puts the marker of `shape` behind a letter that can end one of its labels."""
        ends = {name[-1] for name in _names(shape)}
        glyphs = []
        for c in sorted(ends):
            if c.isdigit():
                glyphs.append(_name(c))
                continue
            for case in (c.lower(), c.upper()):
                glyphs += [case, _le(case), _ls(case)]
        return self.fea.multiple([(g, [g, _marker(shape)]) for g in dict.fromkeys(glyphs)])

    def _drop(self, glyphs, front=False):
        """Turns these helpers into REMOVED (or REMOVED_FRONT) wherever they are; clean() takes
        them out of the line."""
        gone = REMOVED_FRONT if front else REMOVED
        self.fea.lookup([f"sub {g} by {gone};" for g in glyphs])

    # -- words and labels --------------------------------------------------

    def words(self):
        fea = self.fea
        start = [_ls(c) for c in _ALPHA]
        before = _cls(_ALPHA + start)
        to_s = fea.single([(c, _ls(c)) for c in _ALPHA])
        fea.lookup([f"ignore sub {before} {_cls(_ALPHA)}';",
                    f"sub {_cls(_ALPHA)}' lookup {to_s};"])
        # The end of a word, or of a part in camel case.
        to_e = fea.single([(c, _le(c)) for c in _ALPHA])
        fea.lookup([f"ignore sub {_cls(_ALPHA)}' {_cls(_LOWER)};",
                    f"ignore sub {_cls(_UPPER)}' {_cls(_UPPER)};",
                    f"sub {_cls(_ALPHA)}' lookup {to_e};"])
        # "driver's license": the possessive is skipped while the labels are read.
        ends = _cls(_le(c) for c in _ALPHA)
        letters = _cls(x for c in _ALPHA for x in (c, _ls(c), _le(c)))
        fea.lookup([f"ignore sub {ends} [quotesingle quoteright]' [s.k S.k] {letters};",
                    f"sub {ends} [quotesingle quoteright]' lookup {self.to_j} "
                    f"[s.k S.k]' lookup {fea.single([('s.k', 's.j'), ('S.k', 'S.j')])};"])

    def labels(self):
        # "social insurance" ends where the stem "insurance" does: it gets both markers.
        both = self.fea.multiple([
            (g, [g, _marker("d9"), _marker("stem")]) for g in (x for c in "eE"
             for x in (c, _le(c), _ls(c)))])
        # The labels in capitals only and "3-digit code" have classes that overlap the others': a lookup of their
        # own, so that the compiler can still write one class table for the rest.
        rules, in_capitals = [], []
        labels = [(label, shape) for shape in [*_SHAPES, *oracle.CONDITIONAL]
                  for label in _names(shape)]
        # A role word is also a stem ("employee id"): one rule gives both markers, the stem's
        # nearest to the gap.
        roles = set(_names("bare")) & set(_names("stem"))
        labels = [(label, shape) for label, shape in labels
                  if not (shape == "bare" and label in roles)]
        with_role = self.fea.multiple([
            (g, [g, _marker("bare"), _marker("stem")])
            for c in sorted({r[-1] for r in roles}) for x in (c, c.upper())
            for g in (x, _le(x), _ls(x))])

        def letter(c, variant=lambda x: x, capitals=False):
            if c.isdigit() or c == "-":  # "cvv2", "3-digit"
                return _name(c)
            return _cls([variant(c.upper())] if capitals else [variant(c), variant(c.upper())])

        # Every letter has the same three classes wherever it stands (first, middle, last),
        # none of which overlap: the compiler then writes one small class table for all rules.
        # Longest first: a label can end another one ("branch transit", "transit").
        for label, shape in sorted(labels, key=lambda l: -len(l[0].replace(" ", ""))):
            capitals = label in oracle.CAPITALS
            # "3-digit code" too: its hyphen is also one of what stands between two words.
            out = in_capitals if capitals or "-" in label else rules
            words = label.split()
            # Between two words: a separator, a hump ("taxId") or nothing ("taxid").
            # A role label of three words ("with the id") may join them in two ways ("WITHtheId").
            kinds, gaps = ("sep", "hump", "none"), len(words) - 1
            joins = (itertools.product(kinds, repeat=gaps) if shape == "bare"
                     else [(k,) * gaps for k in kinds] if gaps else [()])
            for join in joins:
                atoms = []
                for i, word in enumerate(words):
                    for k, c in enumerate(word):
                        if (k == 0 and (i == 0 or join[i - 1] == "sep")) or word[k - 1:k] == "-":
                            atoms.append(letter(c, _ls, capitals))
                        elif word[k + 1:].isdigit() or (
                                k == len(word) - 1 and (i == gaps or join[i] != "none")):
                            atoms.append(letter(c, _le, capitals))
                        else:
                            atoms.append(letter(c, capitals=capitals))
                    if i < gaps and join[i] == "sep":
                        atoms.append("[space underscore hyphen]")
                if label[0].isdigit():  # no letter in front of "3-digit code"
                    front = _cls(x for c in _ALPHA for x in (c, _ls(c), _le(c)))
                    out.append(_no(atoms[-1:], back=[front, *atoms[:-1]]))
                if label[-1].isdigit():  # "cvv228" is "cvv" and a value
                    out.append(_no(atoms[-1:], back=atoms[:-1], ahead=[
                        _cls([*(x + v for x in _ALPHA for v in ("", ".k", ".m")), *_D])]))
                # Glued, "insurance" is no word of its own and so no stem.
                add = (both if label == "social insurance" and join == ("sep",)
                       else with_role if shape == "stem" and label in roles
                       else self.add[shape])
                if label == "case":
                    # Not behind "use" or "test". A letter in these can be the end of a part
                    # in camel case, so their classes overlap the others': the second lookup.
                    out = in_capitals
                    for word in ("use", "test"):
                        front = [letter(word[0], _ls)]
                        front += [_cls(x for u in (c, c.upper()) for x in (u, _le(u)))
                                  for c in word[1:]]
                        out.append(_no(atoms[-1:], back=[*front, "[space underscore hyphen]",
                                                         *atoms[:-1]]))
                out.append(_sub(atoms[-1:], [add], back=atoms[:-1]))
        self.fea.lookup(rules, "IgnoreMarks")
        self.fea.lookup(in_capitals, "IgnoreMarks")
        # No camel case end for a role word ("memberIdle"); as a stem it has one ("memberNumber").
        bare = _marker("bare")
        drop = self.fea.single([(bare, REMOVED)])
        capitals = _cls(x for c in _UPPER for x in (c, _ls(c), _le(c)))
        self.fea.lookup([f"sub {bare}' lookup {drop} {capitals};"],
                        f"UseMarkFilteringSet [{bare}]")

    def restore_words(self):
        fea = self.fea
        rules = [f"sub {c}.{x} by {c};" for c in _ALPHA for x in ("k", "m")]
        rules += ["sub s.j by s;", "sub S.j by S;", "sub quotesingle.j by quotesingle;",
                  "sub quoteright.j by quoteright;"]
        fea.lookup(rules)

    # -- the state in front of a ZIP code ----------------------------------

    def states(self):
        """The first digit behind a space behind a letter is tagged .c; every rule of a state
        starts there. A ZIP code behind its state is taken before any labelled value."""
        fea = self.fea
        # One to three spaces: the second and third are skipped. Behind four or more, one is
        # left over and no state fits.
        skip = fea.single([("space", _SPACE)])
        last = _cls([*_ALPHA, "comma", "period"])  # what can stand in front of the spaces
        digits = " ".join([self.digit] * 5)
        fea.lookup([f"sub {last} space space' lookup {skip} space' lookup {skip} {digits};",
                    f"sub {last} space space' lookup {skip} {digits};"], "IgnoreMarks")
        comma = fea.single([("comma", _COMMA)])
        period = fea.single([("period", _PERIOD)])
        upper = _cls(_UPPER)
        fea.lookup([f"sub comma' lookup {comma} space {self.digit};",
                    # A period only behind two capitals with a boundary.
                    f"ignore sub {self.alnum} {upper} {upper} period';",
                    f"sub {upper} {upper} period' lookup {period} space {self.digit};"],
                   "IgnoreMarks")
        tagged = [f"{d}.c" for d in _D]
        tag = fea.single([(d, f"{d}.c") for d in _D])
        fea.lookup([f"sub {_cls(_ALPHA)} space {self.digit}' lookup {tag} "
                    f"{' '.join([self.digit] * 4)};"], "IgnoreMarks")
        fit = fea.single([(f"{d}.c", f"{d}.e") for d in _D])
        names, codes = [], []
        for code, (full, ranges) in oracle.STATES.items():
            firsts: dict[str, list[str]] = {}
            for prefix in oracle.zip_prefixes(ranges):
                firsts.setdefault(prefix[0], []).append(_D[int(prefix[1])])
            for first, seconds in firsts.items():
                atom = [tagged[int(first)]]
                ahead = [_cls(seconds)]
                codes.append(_sub(atom, [fit], back=[*code, "space"], ahead=ahead))
                if full:
                    back = []
                    for i, c in enumerate(full):
                        if c == " ":
                            back.append("space")
                        elif i == 0 or full[i - 1] == " ":
                            back.append(c)
                        else:
                            back.append(f"[{c} {c.upper()}]")
                    names.append(_sub(atom, [fit], back=[*back, "space"], ahead=ahead))
        # The longer names first ("West Virginia"), then the two capitals with a boundary.
        names.sort(key=lambda r: -len(r))
        boundary = (f"ignore sub {self.alnum} {_cls(_UPPER)} {_cls(_UPPER)} space "
                    f"{_cls(tagged)}';")
        fea.lookup(names + [boundary] + codes, "IgnoreMarks")
        # Five digits, or five, a hyphen and four.
        ok = [_cls(f"{d}.e" for d in _D)]
        take = fea.single([(f"{d}.e", f"{d}.T") for d in _D])
        five = [*ok, *[self.digit] * 4]
        long = [*five, "hyphen", *[self.digit] * 4]
        lookups = [take] + [self.to_t] * 4
        fea.lookup([
            _sub(five, lookups, ahead=["hyphen", *[self.digit] * 4, self.alnum]),
            _sub(long, lookups + [self.to_t] * 5),
            _no(five, ahead=[self.alnum]),
            _sub(five, lookups),
        ])
        fea.lookup([f"sub {_COMMA} by comma;", f"sub {_PERIOD} by period;",
                    f"sub {_SPACE} by space;"]
                   + [f"sub {d}.{x} by {d};" for d in _D for x in ("c", "e")])

    # -- the gap -----------------------------------------------------------

    def gap(self):
        fea = self.fea
        behind = _cls(MARKERS + _PENDING + [_INNER] + _j_marks())
        chars = _cls(_name(c) for c in oracle.GAP_CHARS if c not in oracle.SIGNS)
        rules = [f"sub {behind} {chars}' lookup {self.to_j};",
                 f"sub {behind} [colon equal]' lookup {self.to_sign};"]
        dotted = oracle.DOTTED_WORDS.split()
        for word in sorted(oracle.GAP_WORDS.split(), key=len, reverse=True):
            atoms = [f"[{c} {c.upper()}]" for c in word]
            if word in dotted:
                lookups = [self.to_j] * len(atoms)
                rules.append(_sub([*atoms, "period"], [*lookups, self.to_j], back=[behind]))
            # The whole word is the input of these two: the compiler then keeps one table
            # of glyph classes for all these rules. No rule could start inside the word.
            none = [None] * len(atoms)
            rules.append("ignore " + _sub(atoms, none, back=[behind], ahead=[self.alnum]))
            # A later label of the same words has its marker there already.
            rules.append("ignore " + _sub(atoms, none, back=[behind],
                                          ahead=[_cls(MARKERS + _PENDING), self.alnum]))
            rules.append(_sub(atoms, [self.to_j] * len(atoms), back=[behind]))
        # "Policy no.": the dot behind a label that ends in "no", whose marker stands there.
        rules.append("subtable;")
        rules.append(f"sub [n N n.j N.j] [o O o.j O.j] {_cls(MARKERS + _PENDING)} period' "
                     f"lookup {self.to_j};")
        # "Hosp.": the dot of a short stem belongs to the gap.
        rules.append("subtable;")
        rules.append(f"sub {_marker('stemdot')} period' lookup {self.to_j};")
        fea.lookup(rules)

    # -- labels that need something behind them ------------------------------

    def confirm(self):
        """Behind the gap: a pending marker becomes that of its value's shape when the gap
        starts with an ending or holds its sign, and goes away when it does not."""
        fea = self.fea
        to = {p: fea.single([(_marker(p), _marker(oracle.CONDITIONAL[p][0]))])
              for p in oracle.CONDITIONAL}
        stemmed = ("stem", "stemdot", "chart", "ss", "court", "docket", "lone")
        ends = fea.single([(_marker(p), _marker(oracle.CONDITIONAL[p][0])) for p in stemmed])
        stems = _cls(map(_marker, stemmed))
        seps = "[space.j underscore.j hyphen.j]"
        # "number", "no", "num" and "nbr" are the gap words that start with "n".
        first = "[n.j N.j numbersign.j]"
        rules = []
        for head in ([], ["period.j"]):
            for gap in ([], [seps]):
                start = f"sub {stems}' lookup {ends} {' '.join(head + gap)}"
                rules += [f"{start} {first};", f"{start} [i.j I.j] [d.j D.j];"]
        # "User: Lisa Buck": a value with a capital in front is left to the name model.
        drop = fea.single([(_marker("user"), REMOVED)])
        capitals = _cls(x for c in _UPPER for x in (c, _u(c), f"{c}.T"))
        fea.lookup([f"sub {_marker('user')}' lookup {drop} {capitals};"],
                   f"UseMarkFilteringSet [{_marker('user')}]")
        skipped = _cls(f"{_name(c)}.j" for c in " \"'*_)]")
        rules += [f"sub {_marker('social')}' lookup {to['social']} {gap} [i.j I.j] [s.j S.j];"
                  for gap in ("", "space.j")]
        for name, signs in (("chart", "[colon.js numbersign.j]"), ("user", "[colon.js equal.js]"),
                            ("social", "[colon.js numbersign.j]"),
                            ("pass", "[colon.js equal.js]"),
                            ("docket", "[colon.js numbersign.j]")):
            for n in range(3):
                rules.append(f"sub {_marker(name)}' lookup {to[name]} "
                             f"{' '.join([skipped] * n)} {signs};")
        fea.lookup(rules)
        self._drop(map(_marker, oracle.CONDITIONAL))
        # A label that was none leaves no gap: its glyphs behind no marker are plain again.
        behind = _cls([*MARKERS, *_j_marks()])
        plain = fea.single([(g, g.rsplit(".", 1)[0]) for g in _j_marks()])
        fea.lookup([f"ignore sub {behind} {_cls(_j_marks())}';",
                    f"sub {_cls(_j_marks())}' lookup {plain};"])

    # -- fixed shapes ------------------------------------------------------

    def fronts(self):
        fea = self.fea
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        rules = []
        for shape in [*_FIXED, *_CASES]:
            add = fea.multiple([(g, [_front(shape), g]) for g in alnum])
            rules.append(f"sub {_marker(shape)}' {_cls(alnum)}' lookup {add};")
        fea.lookup(rules, f"UseMarkFilteringSet {_cls(map(_marker, [*_FIXED, *_CASES]))}")

    def _fixed_flag(self, shapes) -> str:
        """Markers of other labels are skipped, the gap behind one is not."""
        items = [_ITEMS[s] for s in shapes if s in _ITEMS]
        return f"UseMarkFilteringSet {_cls([*map(_front, shapes), *items, *_j_marks()])}"

    def _fixed(self, rules, shape, atoms, ahead=None, boundary=True, front=None):
        # The rules start at the marker: letters and digits without one are not tried.
        front = front or self._either(shape)
        if boundary:
            rules.append(_no([front, *atoms], ahead=[ahead or self.alnum]))
        rules.append(_sub([front, *atoms], [None, *self._taken(shape, len(atoms))]))

    def _either(self, shape) -> str:
        """The front markers of a value: behind a label, or in a list."""
        return f"[{_front(shape)} {_ITEMS[shape]}]" if shape in _ITEMS else _front(shape)

    def _taken(self, shape, length) -> list[str]:
        """The lookups of a value's glyphs: the last one of a listed shape gets its end marker."""
        if shape not in _ENDS:
            return [self.to_t] * length
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        last = self.fea.multiple([(g, [f"{g}.T", _ENDS[shape]]) for g in alnum])
        return [self.to_t] * (length - 1) + [last]

    def digits(self):
        d = self.digit

        def run(n):
            return [d] * n

        rules = []
        self._fixed(rules, "d9", run(9))
        self._fixed(rules, "d3", run(3))
        for n in (4, 3):
            self._fixed(rules, "cvv", run(n))
        for n in range(8, 3, -1):
            self._fixed(rules, "pin", run(n))
        # "12345-678" or, when no three digits follow, the five alone.
        # "12345-678" first; with a letter or digit behind it, only the five are taken.
        for shape, tail in (("transit", 3), ("zip", 4)):
            long = [*run(5), "hyphen", *run(tail)]
            rules.append(_sub([_front(shape), *run(5)], [None] + [self.to_t] * 5,
                              ahead=["hyphen", *run(tail), self.alnum]))
            self._fixed(rules, shape, long, boundary=False)
            self._fixed(rules, shape, run(5))
        for atoms in ([*run(2), "hyphen", *run(7)], *map(run, (11, 10, 9, 8)),
                      [*run(3), "hyphen", *run(2), "hyphen", *run(4)]):
            self._fixed(rules, "tax", atoms)
        for atoms in (run(15), [*run(2), "hyphen", *run(6), "hyphen", *run(6), "hyphen", d]):
            self._fixed(rules, "imei", atoms)
        shapes = ["d9", "d3", "cvv", "pin", "transit", "zip", "imei", "tax"]
        self.lists(["d9", "tax"], self.fea.lookup(rules, self._fixed_flag(shapes)))

    def explicit(self):
        """Passport numbers, number plates and VINs."""
        d, cap, upper = self.digit, self.cap, _cls(_UPPER)
        self.plates()
        rules = []
        for length in range(9, 5, -1):
            for letters in (0, 1, 2):
                if length - letters >= 5:
                    self._fixed(rules, "passport", [upper] * letters + [d] * (length - letters))
        # Two groups with a space, only behind a label (the hyphenated forms are found by
        # plates()). One group behind a label and in a list.
        for front, sep, sizes in [
            *((_front("plate"), "space", [a, b]) for a in (4, 3, 2) for b in (4, 3, 2)),
            *((self._either("plate"), None, [n]) for n in (10, 9, 8, 7, 6, 5)),
        ]:
            atoms, letters = [], []
            for i, size in enumerate(sizes):
                atoms += ([sep] if i else []) + [cap] * size
                letters += ([sep] if i else []) + [upper] * size
            rules.append(_no([front, *atoms], ahead=[self.alnum]))
            rules.append(_no([front, *letters]))
            rules.append(_sub([front, *atoms], [None, *self._taken("plate", len(atoms))]))
        vin = _cls([c for c in _UPPER if c not in "IOQ"] + _D)
        self._fixed(rules, "vin", [vin] * 17)
        shapes = ["passport", "plate", "vin"]
        self.lists(shapes, self.fea.lookup(rules, self._fixed_flag(shapes)))

    def plates(self):
        """Groups joined by hyphens: the first of one to four capitals and digits, the others of
        one to six, with a digit somewhere and at least five capitals and digits in all. A group
        is taken only with a boundary behind it."""
        fea = self.fea
        lower, front = _cls(_LOWER), self._either("plate")
        caps = [*_UPPER, *_D]
        cap, hyphen = self.cap, "hyphen"
        u = _cls(map(_u, caps))
        to_u = fea.single([(g, _u(g)) for g in [*caps, "hyphen"]])
        # What makes the group behind a hyphen none.
        bad = [[cap] * 7, *([*[cap] * n, lower] for n in range(1, 7))]
        rules = []
        for n in (4, 3, 2, 1):
            atoms = [front, *[cap] * n, hyphen]
            rules += [_no(atoms, ahead=tail) for tail in bad]
            rules.append(_sub(atoms[:-1], [None] + [to_u] * n, ahead=[hyphen, cap]))
        fea.lookup(rules, self._fixed_flag(["plate"]))
        gaps = f"UseMarkFilteringSet {_cls(_j_marks())}"
        rules = [_no([hyphen], back=[u], ahead=tail) for tail in bad]
        rules.append(f"sub {u} {hyphen}' lookup {to_u} {cap};")
        rules.append(f"sub [{u[1:-1]} {_u('hyphen')}] {cap}' lookup {to_u};")
        fea.lookup(rules, gaps)
        # Fewer than five capitals and digits are no plate: what holds five is found by its
        # fifth and tagged .ua as a whole, what is not is given back.
        values = [*caps, "hyphen"]
        v, done = _cls(map(_u, values)), _cls(map(_ua, values))
        found = fea.single([(_u(g), _ua(g)) for g in values])
        rules = []
        for hyphens in itertools.product([False, True], repeat=4):
            atoms = [u]
            for hyphen_here in hyphens:
                atoms += ([_u("hyphen")] if hyphen_here else []) + [u]
            rules.append(f"sub {' '.join(atoms)}' lookup {found};")
        fea.lookup(rules, gaps)
        fea.lookup([f"sub {done} {v}' lookup {found};"], gaps)
        fea.lookup([f"rsub {v}' {done} by {done};"], gaps)
        fea.lookup([f"sub {_u(g)} by {g};" for g in values]
                   + [f"sub {_ua(g)} by {_u(g)};" for g in values])
        accept = fea.single([(_u(d), _ua(d)) for d in _D])
        fea.lookup([f"sub {_cls(_u(d) for d in _D)}' lookup {accept};"])
        self._spread(values, more=False, mark=_ENDS["plate"])

    # -- lists ---------------------------------------------------------------

    def lists(self, shapes, values: str):
        """Further values of a fixed shape, behind a value that has an end marker. For each shape,
        one pass puts an item's front marker in front of everything that could be in the list, and
        tags it .u only to find where the next could start. The rules of the shapes then look at
        all of them at once (`values` is their lookup), and what is not directly behind a value
        and a separator is taken back."""
        fea = self.fea
        caps = [*_UPPER, *_D]
        cap, u = self.cap, _cls(map(_u, [*caps, "hyphen"]))
        to_u = fea.single([(g, _u(g)) for g in [*caps, "hyphen"]])
        untag = [f"sub {_u(g)} by {g};" for g in [*caps, "hyphen"]]
        for shape in shapes:
            end, item = _ENDS[shape], _ITEMS[shape]
            # The marker goes to the item's first character, which is tagged with it: a space
            # must not become two glyphs (WebKit would draw two).
            add = fea.multiple([(g, [item, _u(g)]) for g in caps])
            # ", and " is one separator.
            # Plain separators only: a list of a fixed shape ends at a label's gap.
            rules = self._separated(end, u, add, _SEPARATORS, last=cap)
            rules += [f"sub {u} {cap}' lookup {to_u};",
                      f"sub {u} hyphen' lookup {to_u} {cap};"]
            fea.lookup(rules, f"UseMarkFilteringSet {_cls([end, item, *_j_marks()])}")
            fea.lookup(untag)
        items = [_ITEMS[s] for s in shapes]
        fea.lookup([f"sub {_cls(items)}' lookup {values};"],
                   f"UseMarkFilteringSet {_cls(items)}")
        if "plate" in shapes:
            self.plates()
        # Taken back: a value in a list that is not directly behind a value and a separator, and
        # with it its end marker, so that the next one is taken back too.
        ends = [_ENDS[s] for s in shapes]
        done = _cls(f"{g}.T" for g in [*caps, "hyphen"])
        back = fea.single([(f"{g}.T", _u(g)) for g in [*caps, "hyphen"]])
        drop = fea.single([(m, REMOVED) for m in ends])
        rules = [_no([done], back=[_cls(ends), *sep, _cls(items)]) for sep in _SEPARATORS]
        rules += [f"sub [{' '.join(items)} {u[1:-1]}] {done}' lookup {back};",
                  f"sub {u} {_cls(ends)}' lookup {drop};"]
        fea.lookup(rules, f"UseMarkFilteringSet {_cls([*ends, *items, *_j_marks()])}")
        fea.lookup(untag)
        self._drop(ends)
        self._drop(items, front=True)

    def _separated(self, marker, tagged, lookup, seps, last=None) -> list[str]:
        """The rules for each separator, behind a value's marker and behind a tagged glyph. The
        lookup is applied to the last glyph of the separator, or to `last` behind it. ", and " is
        one separator: where it has no item behind it, "and" is none either.

        Behind the marker the match starts at it, which costs next to nothing. A tagged glyph has
        only just been tagged when it is passed, so there the match starts at the separator."""
        rules = []
        for behind, head in ((None, [marker]), (tagged, [])):
            back = [behind] if behind else []
            def rule(sep):
                atoms = head + sep + ([last] if last else [])
                return _sub(atoms, [None] * (len(atoms) - 1) + [lookup], back=back)
            # ", " is the third of them.
            ignores = [_no(head + [*seps[2], *word], back=back)
                       for word in ([*"and", "space"], [*"or", "space"])]
            rules += [rule(s) for s in seps[:2]] + ignores + [rule(s) for s in seps[2:]]
        return rules

    def _any(self, atom) -> str:
        """A character or a class of them, plain or as part of a gap: an item of a list can end
        in a label's word, and what stands behind it is then a gap."""
        return _cls(self._input(atom.strip("[]").split()))

    def _seps(self) -> list[list[str]]:
        return [[self._any(atom) for atom in sep] for sep in _SEPARATORS]

    def token_lists(self):
        """Further tokens with five digits in a row, behind a code or a token value.
        The whole chain is tagged .u from the marker on; a token with five digits is accepted;
        and what is behind a token that was not is given back."""
        fea = self.fea
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        values = [*alnum, "hyphen", "slash", "period"]
        v = _cls(_u(g) for g in values)
        start = f"[{LIST} {v[1:-1]}]"
        more = _cls(self._input(alnum))
        # ", and " is one separator: "and" behind a comma is no token.
        rules = self._separated(LIST, v, self.to_u, self._seps(), last=more)
        inner = _cls(self._input(["hyphen", "slash", "period"]))
        rules.append(f"sub {v} {more}' lookup {self.to_u};")
        rules.append(f"sub {v} {inner}' lookup {self.to_u} {self._ahead(*alnum)};")
        fea.lookup(rules, f"UseMarkFilteringSet {_cls([LIST, *_j_marks()])}")
        gaps = f"UseMarkFilteringSet {_cls(_j_marks())}"
        dv = _cls(_u(d) for d in _D)
        accept = fea.single([(_u(d), _ua(d)) for d in _D])
        fea.lookup([f"sub {dv} {dv} {dv} {dv} {dv}' lookup {accept};"], gaps)
        done = _cls(_ua(g) for g in values)
        spread = fea.single([(_u(g), _ua(g)) for g in values])
        fea.lookup([f"sub {done} {v}' lookup {spread};"], gaps)
        fea.lookup([f"rsub {v}' {done} by {done};"], gaps)
        back = fea.single([(_ua(g), _u(g)) for g in values])
        rules = [f"sub {v} {' '.join(sep)} {done}' lookup {back};" for sep in self._seps()]
        rules.append(f"sub {v} {done}' lookup {back};")
        fea.lookup(rules, gaps)
        fea.lookup([f"sub {_u(g)} by {g};" for g in values]
                   + [f"sub {_ua(g)} by {g}.T;" for g in values])
        self._drop([LIST])
        self.gap()

    # -- role words and tokens ----------------------------------------------

    def bare(self):
        """Behind a role word alone: a token without a space that starts with a capital and holds
        four digits in a row that do not start with 19 or 20 (five in a row always hold such
        four), or starts with six digits. Six to ten digits alone, then a space and a capital,
        are a numbered company."""
        fea = self.fea
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        values = [*alnum, "hyphen", "slash", "period"]
        v = _cls(_u(g) for g in values)
        marker = _marker("bare")
        only = f"UseMarkFilteringSet [{marker}]"
        company = [f"ignore sub {marker} {self.digit}' {' '.join([self.digit] * (n - 1))} "
                   f"space {_cls(_UPPER)};" for n in range(6, 11)]
        fea.lookup([f"sub {marker} {_cls(_UPPER)}' lookup {self.to_u};", *company,
                    f"sub {marker} {self.digit}' lookup {self.to_u} "
                    f"{' '.join([self.digit] * 5)};"], only)
        self._tokens(values, ["hyphen", "slash", "period"])
        dv = _cls(_u(d) for d in _D)
        accept = fea.single([(_u(d), _ua(d)) for d in _D])
        fea.lookup([f"sub {marker} {dv}' lookup {accept};"], only)
        years = [f"ignore sub {_u(_D[a])} {_u(_D[b])} {dv} {dv}';" for a, b in ((1, 9), (2, 0))]
        fea.lookup([*years, f"sub {dv} {dv} {dv} {dv}' lookup {accept};"],
                   f"UseMarkFilteringSet {_cls(_j_marks())}")
        self._spread(values, mark=LIST)

    def token(self):
        """Behind "device id" and the like: letters and digits with single hyphens, at least eight
        characters with a digit."""
        fea = self.fea
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        values = [*alnum, "hyphen"]
        marker = _marker("token")
        fea.lookup([f"sub {marker} {self.alnum}' lookup {self.to_u};"],
                   f"UseMarkFilteringSet [{marker}]")
        self._tokens(values, ["hyphen"])
        self._unmark(["token"], values)
        self._revert(["token"], values, 8)
        accept = fea.single([(_u(d), _ua(d)) for d in _D])
        fea.lookup([f"sub {_cls(_u(d) for d in _D)}' lookup {accept};"])
        self._spread(values, mark=LIST)

    def _tokens(self, values, joiners):
        """A tagged token goes on: letters and digits, and a joiner in front of one."""
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        v = _cls(_u(g) for g in values)
        self.fea.lookup([f"sub {v} {_cls(self._input(alnum))}' lookup {self.to_u};",
                         f"sub {v} {_cls(self._input(joiners))}' lookup {self.to_u} "
                         f"{self._ahead(*alnum)};"], f"UseMarkFilteringSet {_cls(_j_marks())}")

    # -- open shapes -------------------------------------------------------

    def _ahead(self, *glyphs) -> str:
        """A class for what stands ahead: an inner label may have tagged it already, or
        taken it for its gap."""
        return _cls([*self._input(glyphs), *(_u(g) for g in glyphs)])

    def _input(self, glyphs) -> list[str]:
        gap = {g.rsplit(".", 1)[0]: g for g in _j_marks() if g != "quoteright.j"}
        return [x for g in glyphs for x in (g, gap.get(g)) if x]

    def _unmark(self, shapes, values, left=REMOVED):
        """A label of the same kind inside a token: its marker would end the token."""
        markers = [_marker(s) for s in shapes]
        v = _cls(_u(g) for g in values)
        drop = self.fea.single([(m, left) for m in markers])
        self.fea.lookup([f"sub {v} {_cls(markers)}' lookup {drop} {v};"],
                        f"UseMarkFilteringSet {_cls([*markers, *_j_marks()])}")

    def _revert(self, shapes, values, shortest):
        """Tokens behind these markers that are shorter than `shortest` are no values."""
        v = _cls(_u(g) for g in values)
        markers = [_marker(s) for s in shapes]
        # A token starts behind its marker or behind the gap.
        start = _cls([*markers, *_j_marks()])
        rules = []
        for n in range(shortest - 1, 0, -1):
            atoms = [v] * n
            rules.append(_no(atoms, back=[start], ahead=[v]))
            rules.append(_sub(atoms, [self.from_u] * n, back=[start]))
        self.fea.lookup(rules, f"UseMarkFilteringSet {start}")

    def _spread(self, values, more=True, mark=None):
        """Every .u glyph next to an accepted one in the same token is accepted too."""
        fea = self.fea
        v = _cls(_u(g) for g in values)
        # .ua, not .T: what an earlier kind took may stand right next to the token.
        done = _cls(_ua(g) for g in values)
        accept = fea.single([(_u(g), _ua(g)) for g in values])
        # The gap behind a label ends a token; the label's own marker does not.
        flag = f"UseMarkFilteringSet {_cls(_j_marks())}"
        fea.lookup([f"sub {done} {v}' lookup {accept};"], flag)
        fea.lookup([f"rsub {v}' {done} by {done};"], flag)
        if mark:  # behind the last glyph of a value that a list may follow
            # A value never ends in a space, and a space must not become two glyphs.
            add = fea.multiple([(_ua(g), [_ua(g), mark]) for g in values if g != "space"])
            fea.lookup([f"sub {done}' lookup {add} {self._any('[comma semicolon space]')};"], flag)
        fea.lookup([f"sub {_u(g)} by {g};" for g in values]
                   + [f"sub {_ua(g)} by {g}.T;" for g in values])
        # A token that was none has given its glyphs back: mark the gaps inside it again.
        if more:
            self.gap()

    def identifiers(self):
        fea = self.fea
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        values = [*alnum, "hyphen", "slash", "period", "space"]
        v = _cls(_u(g) for g in values)
        gaps = f"UseMarkFilteringSet {_cls(_j_marks())}"  # markers inside a token are skipped
        dv = _cls(_u(d) for d in _D)
        marker = _marker("id")
        fea.lookup([f"sub {marker} {self.alnum}' lookup {self.to_u};"],
                   f"UseMarkFilteringSet [{marker}]")
        rules = []
        inner = _cls(self._input(["hyphen", "slash", "period"]))
        any_alnum = self._ahead(*alnum)
        any_digit = self._ahead(*_D)
        any_cap = self._ahead(*_UPPER, *_D)
        any_upper = self._ahead(*_UPPER)
        more = _cls(self._input(alnum))
        for back in [v]:
            rules.append(f"sub {back} {more}' lookup {self.to_u};")
            rules.append(f"sub {back} {inner}' lookup {self.to_u} {any_alnum};")
            # A space, then two capitals or digits with a digit in the first six.
            space = _cls(self._input(["space"]))
            for ahead in ([any_digit, any_alnum],
                          *([any_upper, *[any_cap] * k, any_digit] for k in range(5))):
                rules.append(f"sub {back} {space}' lookup {self.to_u} {' '.join(ahead)};")
        fea.lookup(rules, gaps)
        self._unmark(["id"], values, _INNER)
        # Three or four digits alone are no value.
        rules = []
        start = _cls([marker, *_j_marks()])
        for n in (4, 3):
            atoms = [dv] * n
            rules.append(_no(atoms, back=[start], ahead=[v]))
            rules.append(_sub(atoms, [self.from_u] * n, back=[start]))
        fea.lookup(rules, f"UseMarkFilteringSet {start}")
        accept = fea.single([(_u(d), _ua(d)) for d in _D])
        fea.lookup([f"sub {dv} {dv} {dv}' lookup {accept};"],
                   f"UseMarkFilteringSet {_cls(_j_marks())}")
        self._spread(values, mark=LIST)

    def runs(self):
        """The other id value: one run of 5 to 16 capitals and digits with two digits or more.
        It is tagged .u, then counted from the right: .u no digit yet, .ua one, .T two."""
        fea = self.fea
        caps = [*_UPPER, *_D]
        u, ua = _cls(map(_u, caps)), _cls(map(_ua, caps))
        cap = _cls(caps)
        gaps = f"UseMarkFilteringSet {_cls(_j_marks())}"
        to_u = fea.single([(g, _u(g)) for g in caps])
        # A lookup for each marker: one that the other left inside a run is skipped.
        for marker in (_marker("id"), _INNER):
            fea.lookup([f"sub {marker} {cap}' lookup {to_u} {' '.join([cap] * 4)};"],
                       f"UseMarkFilteringSet [{marker}]")
        fea.lookup([f"sub {u} {cap}' lookup {to_u};"], gaps)
        # A seventeenth one and all behind it, then a small letter behind: no run.
        over = fea.single([(_u(g), _ua(g)) for g in caps])
        fea.lookup([f"sub {' '.join([u] * 16)} {u}' lookup {over};",
                    f"sub {ua} {u}' lookup {over};"], gaps)
        fea.lookup([f"rsub {u}' {_cls([*map(_ua, caps), *caps, *_LOWER])} by {cap};"], gaps)
        fea.lookup([f"sub {_ua(g)} by {g};" for g in caps])
        # Counted in .k, a form of the line edge rules: a detected glyph next door is no digit.
        two = _cls([*map(_ua, caps), *(f"{g}.k" for g in caps)])
        done = _cls(f"{g}.k" for g in caps)
        digits, letters = _cls(map(_u, _D)), _cls(map(_u, _UPPER))
        fea.lookup([f"rsub {digits}' {two} by {_cls(f'{d}.k' for d in _D)};",
                    f"rsub {digits}' by {_cls(map(_ua, _D))};",
                    f"rsub {letters}' {done} by {_cls(f'{c}.k' for c in _UPPER)};",
                    f"rsub {letters}' {ua} by {_cls(map(_ua, _UPPER))};"], gaps)
        left = [*map(_u, caps), *map(_ua, caps)]
        take = fea.single([(_u(g), f"{g}.k") for g in caps] + [(_ua(g), f"{g}.k") for g in caps])
        fea.lookup([f"sub {done} {_cls(left)}' lookup {take};"], gaps)
        add = fea.multiple([(f"{g}.k", [f"{g}.k", LIST]) for g in caps])
        fea.lookup([f"sub {done}' lookup {add} {self._any('[comma semicolon space]')};"], gaps)
        fea.lookup([f"sub {_u(g)} by {g};" for g in caps]
                   + [f"sub {_ua(g)} by {g};" for g in caps]
                   + [f"sub {g}.k by {g}.T;" for g in caps])

    def names(self):
        """User names."""
        fea = self.fea
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        joiners = ["period", "underscore", "hyphen"]
        values = [*alnum, *joiners]
        v = _cls(_u(g) for g in values)
        join = _cls(self._input(joiners))
        self.to_u_more = fea.single([(g, _u(g)) for g in joiners]
                                    # "emp.smith": a short stem has taken the dot for a gap.
                                    + [(f"{g}.j", _u(g)) for g in joiners])
        markers = [_marker("word"), _marker("screen")]
        fea.lookup([f"sub {_cls(markers)} {self.alnum}' lookup {self.to_u};"],
                   f"UseMarkFilteringSet {_cls(markers)}")
        rules = []
        gaps = f"UseMarkFilteringSet {_cls(_j_marks())}"
        for back in [v]:
            rules.append(f"sub {back} {_cls(self._input(alnum))}' lookup {self.to_u};")
            for n in range(3):
                ahead = " ".join([_cls([join[1:-1], *(_u(g) for g in joiners)])] * n
                                 + [self._ahead(*alnum)])
                rules.append(f"sub {back} {join}' lookup {self.to_u_more} {ahead};")
        fea.lookup(rules, gaps)
        self._unmark(["word", "screen"], values)
        self._revert(["word", "screen"], values, 3)
        hit = [*_D, "period", "underscore"]
        accept = fea.single([(_u(g), _ua(g)) for g in hit])
        fea.lookup([f"sub {_cls(_u(g) for g in hit)}' lookup {accept};"])
        # ':' or '=' in the gap: any word, but not behind "login".
        signs = "[colon.js equal.js]"
        first = fea.single([(_u(g), _ua(g)) for g in values])
        rules = [f"sub {_marker('word')} {' '.join([signs] * n)} {v}' lookup {first};"
                 for n in (1, 2, 3)]
        fea.lookup(rules, f"UseMarkFilteringSet [{_marker('word')} colon.js equal.js]")
        self._spread(values)

    def secrets(self):
        fea = self.fea
        values = self.plain
        v = _cls(_u(g) for g in values)
        closers = [_name(c) for c in oracle.CLOSERS]
        close = _cls(self._input(closers))
        other = _cls(self._input([g for g in values if g not in closers]))
        other_ahead = self._ahead(*(g for g in values if g not in closers))
        marker = _marker("secret")
        fea.lookup([f"sub {marker} {other}' lookup {self.to_u};"],
                   f"UseMarkFilteringSet [{marker}]")
        rules = []
        for back in [v]:
            rules.append(f"sub {back} {other}' lookup {self.to_u};")
            rules.append(f"sub {back} {close}' lookup {self.to_u} {other_ahead};")
            rules.append(f"sub {back} {close}' lookup {self.to_u} {self._ahead(*closers)} "
                         f"{other_ahead};")
        fea.lookup(rules, f"UseMarkFilteringSet {_cls(_j_marks())}")
        self._unmark(["secret"], values)
        self._revert(["secret"], values, 6)
        hit = [_name(c) for c in oracle.SECRET_SIGNS + string.digits]
        accept = fea.single([(_u(g), _ua(g)) for g in hit])
        fea.lookup([f"sub {_cls(_u(g) for g in hit)}' lookup {accept};"])
        # Ten letters in a row, a small one and a capital behind the first of them: such a
        # run has a small letter and a capital side by side, somewhere in ten of its letters.
        letters = _cls(_u(g) for g in _ALPHA)
        lower, upper = (_cls(map(_u, x)) for x in (_LOWER, _UPPER))
        first = fea.single([(_u(g), _ua(g)) for g in _ALPHA])
        rules = []
        for k in range(9):
            behind = " ".join([letters] * (8 - k))
            for one, other in ((lower, upper), (upper, lower)):
                back = [letters] * k
                if one == upper and not back:  # this capital is not the run's first letter
                    back = [letters]
                rules.append(f"sub {' '.join(back)} {one}' lookup {first} {other} {behind};")
        fea.lookup(rules, f"UseMarkFilteringSet {_cls(_j_marks())}")
        self._spread(values, more=False)

    # -- court case numbers --------------------------------------------------

    def cases(self):
        """The "case" shape, behind every other labelled value. It is tagged .u from its marker
        on, what is no case number is given back, and two digits in a row accept the rest."""
        fea = self.fea
        alnum = [_name(c) for c in string.ascii_letters + string.digits]
        values = [*alnum, "hyphen", "slash", "period", "space", "colon"]
        v = _cls(_u(g) for g in values)
        dv = _cls(_u(d) for d in _D)
        front = _cls(map(_front, _CASES))
        marks = [*map(_front, _CASES)]
        # The first character, and with it a first group of one or two digits and its ':'.
        colon = [self.digit, "colon", self.alnum]
        fea.lookup([_sub([front, *atoms], [None] + [self.to_u] * len(atoms))
                    for atoms in ([self.digit, *colon], colon, [self.alnum])],
                   f"UseMarkFilteringSet {front}")
        inner = _cls(self._input(["hyphen", "slash", "period"]))
        space = _cls(self._input(["space"]))
        more = _cls(self._input(alnum))
        any_alnum, any_digit = self._ahead(*alnum), self._ahead(*_D)
        any_cap, any_upper = self._ahead(*_UPPER, *_D), self._ahead(*_UPPER)
        rules = [f"sub {v} {more}' lookup {self.to_u};",
                 f"sub {v} {inner}' lookup {self.to_u} {any_alnum};"]
        # A space, only behind a digit or a capital.
        cap = _cls(_u(c) for c in [*_D, *_UPPER])
        for ahead in ([any_digit, any_alnum],
                      *([any_upper, *[any_cap] * k, any_digit] for k in range(5)),
                      [any_upper, any_upper, self._ahead("space"), any_digit]):
            rules.append(f"sub {cap} {space}' lookup {self.to_u} {' '.join(ahead)};")
        fea.lookup(rules, f"UseMarkFilteringSet {_cls(_j_marks())}")
        # Given back: a date, and one to four digits alone, a decimal part or not.
        sep = _cls(_u(g) for g in ("hyphen", "slash", "period"))
        short, year = [[dv] * 2, [dv]], [dv] * 4
        dates = [atoms for m in short for d in short
                 for atoms in ([*year, sep, *m, sep, *d], [*m, sep, *d, sep, *year])]
        alone = [[dv] * n + ([_u("period"), *[dv] * k] if k else [])
                 for n in (4, 3, 2, 1) for k in (2, 1, 0)]
        # Not at the marker of a case label inside a value: the value goes on there.
        rules = [f"ignore sub {v} {front} {dv}';"]
        for atoms in [*sorted(dates, key=len, reverse=True), *alone]:
            rules.append(_no(atoms, back=[front], ahead=[v]))
            rules.append(_sub(atoms, [self.from_u] * len(atoms), back=[front]))
        fea.lookup(rules, f"UseMarkFilteringSet {_cls([*marks, *_j_marks()])}")
        self._digits_alone(_front("office"))
        accept = fea.single([(_u(d), _ua(d)) for d in _D])
        fea.lookup([f"sub {dv} {dv}' lookup {accept};"], f"UseMarkFilteringSet {_cls(_j_marks())}")
        self._spread(values, more=False)

    def _digits_alone(self, front):
        """Gives back a value of digits only behind `front`, of any length: its digits are
        marked .ua from the front on, unmarked from the right when a value glyph stands behind
        them, and what is still marked is given back."""
        fea = self.fea
        dv, da = _cls(map(_u, _D)), _cls(map(_ua, _D))
        to_a = fea.single([(_u(d), _ua(d)) for d in _D])
        values = _cls(map(_u, [*(_name(c) for c in string.ascii_letters + string.digits),
                               "hyphen", "slash", "period", "space", "colon"]))
        fea.lookup([f"ignore sub {values} {front} {dv}';",
                    f"sub {_cls([front, *map(_ua, _D)])} {dv}' lookup {to_a};"],
                   f"UseMarkFilteringSet {_cls([front, *_j_marks()])}")
        gaps = f"UseMarkFilteringSet {_cls(_j_marks())}"
        # From the right: .u again with a value glyph behind, else plain.
        fea.lookup([f"rsub {da}' {values} by {dv};", f"rsub {da}' by {_cls(_D)};"], gaps)

    def clean(self):
        j = [f"sub {g} by {g.rsplit('.', 1)[0]};" for g in _j_marks()]
        self.fea.lookup(j)
        self._drop([*MARKERS, _INNER])
        self._drop(_FRONTS, front=True)
        # One pass for all that this stage removed: a pass over the line for every place that
        # removes something costs speed. A helper is behind a letter or digit, or behind one of
        # the three signs that can end a value with a list behind it.
        alnum = string.ascii_letters + string.digits
        detail_rules.remove_helpers(self.fea, _hosts([*alnum, "-", "/", "."]))
        detail_rules.remove_helpers(self.fea, _hosts(alnum), front=True)


def build(fea) -> None:
    """Adds the lookups of this stage to `fea`."""
    # A removed helper stays in the line until clean(). Every lookup of this stage has to skip it
    # as if it were gone. It is a mark, so those that ignore marks or name their own set of marks
    # do; the others skip it, and no other mark, by this set.
    fea.flag = f"UseMarkFilteringSet {_cls(m for m in marks() if m not in (REMOVED, REMOVED_FRONT))}"
    stage = _Stage(fea)
    stage.words()
    stage.labels()
    stage.restore_words()
    stage.states()
    stage.gap()
    stage.confirm()
    stage.fronts()
    stage.digits()
    stage.explicit()
    stage.identifiers()
    stage.runs()
    stage.bare()
    stage.token()
    stage.token_lists()
    stage.names()
    stage.secrets()
    stage.cases()
    stage.clean()
