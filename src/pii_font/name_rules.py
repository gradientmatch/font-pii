"""Compiles the name model into GSUB lookups. names.py defines what these lookups must find.

The lookups run after the structured rules, inside calt:

1. Every token gets one "carrier" glyph: a mark inserted behind the last letter of a word, behind a
   run of digits or of detected characters, and behind each punctuation character. Letters are
   turned into marks too, so that later rules can skip them.
2. The carrier of a word learns its shape, then its class (word list, then endings), and so its
   starting flag. It is one glyph per (class, shape, flag).
3. Each context rule of the model is one lookup that sees carriers only.
4. Initials in front of a name join it, and two of them make a name of the word after them.
5. The steps for a surname in front of a comma and for names in e-mail headers.
6. Letters of the words flagged as names are tagged, carriers are removed with ligatures, the
   gaps inside a name are filled, and the tagged letters become detected glyphs.

The layout is described in docs/NAMES.md. Nothing about the model is fixed here: words, classes,
endings, rules, token kinds and joiners are all read from names.py and its data file.
"""
from fontTools.otlLib import builder
from fontTools.ttLib.tables import otTables as ot

from pii_font import names
from pii_font.rules import T_GLYPHS

# Lookup flags.
_IGNORE_BASE = 0x0002
_USE_FILTER = 0x0010
_EXTENSION = 7
# Room for one subtable of the word list. Offsets inside a subtable are 16 bits.
_SUBTABLE_BYTES = 40_000
# Words of one length that stand together in a set of the word list. A set's list of rule
# offsets then repeats from letter to letter, which Brotli packs well.
_GROUP = 32

SHAPES = (names.LOWER, names.CAPITALISED, names.CAPS, names.ONE_CAPITAL, names.MIXED)
# Characters that shapers hide and skip over by themselves. They must not be substituted, or
# they would be drawn. See docs/NAMES.md.
_HIDDEN_BY_SHAPER = ("\u00ad",)


class Alphabet:
    """The glyphs of the name stage and what each one stands for."""

    def __init__(self, cmap: dict[int, str]):
        self.letters: dict[str, str] = {}  # glyph -> character
        self.punct: dict[str, int] = {}  # glyph -> K code
        self.digits: list[str] = []
        self.hidden: list[str] = []
        kinds: dict[str, object] = {}
        for char in sorted(names.IN_FONT):
            glyph = cmap[ord(char)]
            segments = names.tokenize(f"a{char}a")
            tokens = [t for s in segments for t in s]
            if len(segments) != 1:
                raise ValueError(f"{char!r} is in the font but ends a segment")
            if len(tokens) == 1:
                kind = -1
            elif len(tokens) == 2:
                kind = "skip"
            else:
                kind = tokens[1][2]
            if kinds.setdefault(glyph, kind) != kind:
                raise ValueError(f"glyph {glyph} stands for characters of two kinds")
            if char in _HIDDEN_BY_SHAPER:
                self.hidden.append(glyph)
            elif kind == -1:
                self.letters[glyph] = char
            elif kind == names.NUMBER:
                self.digits.append(glyph)
            elif kind != "skip":
                self.punct[glyph] = kind
        self.punct[".notdef"] = names.EOS  # a character outside the font: a boundary

        self.upper = [g for g, c in self.letters.items() if names.fold(c) != c]
        self.lower = [g for g in self.letters if g not in set(self.upper)]
        self.fold: dict[str, list[str]] = {}
        for glyph, char in self.letters.items():
            self.fold.setdefault(names.fold(char), []).append(glyph)

    # Letter glyphs while the name stage runs: .ni first of a word, .nm later in it,
    # .nn part of a word found to be a name.
    def inner(self, glyphs=None) -> list[str]:
        return [f"{g}.nm" for g in (self.letters if glyphs is None else glyphs)]

    def initial(self, glyphs=None) -> list[str]:
        return [f"{g}.ni" for g in (self.letters if glyphs is None else glyphs)]

    def named(self, glyphs=None) -> list[str]:
        return [f"{g}.nn" for g in (self.letters if glyphs is None else glyphs)]

    def variants(self, glyphs=None) -> list[str]:
        return self.inner(glyphs) + self.initial(glyphs)


def detected_glyphs(cmap: dict[int, str]) -> list[str]:
    """Base glyphs that need a .T glyph for names, besides the structured ones."""
    alphabet = Alphabet(cmap)
    gaps = [cmap[ord(c)] for c in sorted(names._JOINERS)] + [cmap[ord(".")]]
    seen = set(T_GLYPHS)
    out = []
    for glyph in list(alphabet.letters) + gaps:
        if glyph not in seen:
            seen.add(glyph)
            out.append(glyph)
    return out


class Carriers:
    """Names of the carrier glyphs."""

    def __init__(self, alphabet: Alphabet, classes: int):
        self.classes = classes
        # Word carriers before the class is known: one per shape, and two on the way there.
        self.pending = {s: f"nc.w{s}" for s in SHAPES}
        self.first_upper, self.some_upper = "nc.wf", "nc.wu"
        self.words = {(c, s, f): f"nc.c{c}.{s}.{f}"
                      for c in range(classes) for s in SHAPES for f in (0, 1)}
        codes = sorted({names.NUMBER, names.PII, *alphabet.punct.values()} - {names.EOS})
        self.tokens = {k: f"nc.k{k}" for k in codes}
        self.boundary = "nc.bnd"
        self.module = "nc.pam"  # "pam" of "pam_unix", no name
        self.removed = "nc.z"
        self.far = "nc.far"  # a "," that may not stand inside a name
        self.opens = "nc.adr"  # the "/" that opens a directory address
        self.opens_sure = "nc.ads"  # the same, of an address that is sure by itself
        self.after_code = "nc.adc"  # a "," behind a directory code
        self.listed = "nc.lst"  # the "," of a list item that was taken
        self.all = [*self.pending.values(), self.first_upper, self.some_upper,
                    *self.words.values(), *self.tokens.values(), self.boundary, self.removed,
                    self.module, self.far, self.opens, self.opens_sure, self.after_code,
                    self.listed]
        # What each carrier that a context rule can see stands for: (kind, shape, flag).
        self.meaning = {g: (c, s, f) for (c, s, f), g in self.words.items()}
        self.meaning.update({g: (k, names.NOT_A_WORD, 0) for k, g in self.tokens.items()})


def new_glyphs(cmap: dict[int, str], model: names.Model) -> list[str]:
    """Empty glyphs that only exist while the name stage runs."""
    alphabet = Alphabet(cmap)
    return (alphabet.inner() + alphabet.initial() + alphabet.named()
            + Carriers(alphabet, len(model.init)).all)


class _Lookups:
    """Appends lookups to a GSUB lookup list and remembers which ones calt runs."""

    def __init__(self, glyph_map, first_index):
        self.glyph_map = glyph_map
        self.first = first_index
        self.lookups: list[ot.Lookup] = []
        self.run: list[int] = []  # applied by the feature, the others only by rules

    def add(self, subtables, kind, flag=0, filter_set=None, run=False, extension=False) -> int:
        if extension:
            wrapped = []
            for subtable in subtables:
                outer = ot.ExtensionSubst()
                outer.Format = 1
                outer.ExtensionLookupType = kind
                outer.ExtSubTable = subtable
                wrapped.append(outer)
            subtables, kind = wrapped, _EXTENSION
        lookup = ot.Lookup()
        lookup.LookupType = kind
        lookup.LookupFlag = flag
        lookup.SubTable = list(subtables)
        lookup.SubTableCount = len(lookup.SubTable)
        if filter_set is not None:
            lookup.LookupFlag |= _USE_FILTER
            lookup.MarkFilteringSet = filter_set
        index = self.first + len(self.lookups)
        self.lookups.append(lookup)
        if run:
            self.run.append(index)
        return index

    # -- subtables ---------------------------------------------------------

    def coverage(self, glyphs):
        return builder.buildCoverage(set(glyphs), self.glyph_map)

    def single(self, mapping, **kw) -> int:
        return self.add([builder.buildSingleSubstSubtable(mapping)], 1, **kw)

    def multiple(self, mapping, **kw) -> int:
        return self.add([builder.buildMultipleSubstSubtable(mapping)], 2, **kw)

    def ligature(self, mapping, **kw) -> int:
        return self.add([builder.buildLigatureSubstSubtable(mapping)], 4, **kw)

    def chain(self, back, inputs, ahead, actions=()):
        """One format 3 context subtable. `back` is nearest first. No actions: ignore."""
        table = ot.ChainContextSubst()
        table.Format = 3
        table.BacktrackCoverage = [self.coverage(g) for g in back]
        table.InputCoverage = [self.coverage(g) for g in inputs]
        table.LookAheadCoverage = [self.coverage(g) for g in ahead]
        table.BacktrackGlyphCount = len(back)
        table.InputGlyphCount = len(inputs)
        table.LookAheadGlyphCount = len(ahead)
        table.SubstLookupRecord = _records(actions)
        table.SubstCount = len(table.SubstLookupRecord)
        return table

    def class_chain(self, first, classes, rules, back_classes=None):
        """One format 2 context subtable.

        `first` is the coverage of the first input glyph. `classes` maps input glyph to class
        number, `back_classes` backtrack glyph to class number. Each rule is
        (backtrack classes, input classes, actions); rules keep their order.
        """
        table = ot.ChainContextSubst()
        table.Format = 2
        table.Coverage = self.coverage(first)
        table.BacktrackClassDef = _class_def(back_classes or {})
        table.InputClassDef = _class_def(classes)
        table.LookAheadClassDef = _class_def({})
        sets: list = [None] * (max(classes[g] for g in first) + 1)
        for back, inputs, actions in rules:
            rule = ot.ChainSubClassRule()
            rule.Backtrack, rule.BacktrackGlyphCount = list(back), len(back)
            rule.Input, rule.InputGlyphCount = list(inputs[1:]), len(inputs)
            rule.LookAhead, rule.LookAheadGlyphCount = [], 0
            rule.SubstLookupRecord = _records(actions)
            rule.SubstCount = len(rule.SubstLookupRecord)
            found = sets[inputs[0]]
            if found is None:
                found = sets[inputs[0]] = ot.ChainSubClassSet()
                found.ChainSubClassRule = []
            found.ChainSubClassRule.append(rule)
        for found in sets:
            if found is not None:
                found.ChainSubClassRuleCount = len(found.ChainSubClassRule)
        table.ChainSubClassSet = sets
        table.ChainSubClassSetCount = len(sets)
        return table

    def reverse(self, mapping, ahead):
        """One subtable of a reverse lookup: it runs from the end of the line to the start."""
        table = ot.ReverseChainSingleSubst()
        table.Format = 1
        glyphs = sorted(mapping, key=self.glyph_map.__getitem__)
        table.Coverage = self.coverage(glyphs)
        table.BacktrackCoverage, table.BacktrackGlyphCount = [], 0
        table.LookAheadCoverage = [self.coverage(g) for g in ahead]
        table.LookAheadGlyphCount = len(ahead)
        table.Substitute = [mapping[g] for g in glyphs]
        table.GlyphCount = len(glyphs)
        return table


def _records(actions):
    out = []
    for position, lookup in actions:
        record = ot.SubstLookupRecord()
        record.SequenceIndex, record.LookupListIndex = position, lookup
        out.append(record)
    return out


def _class_def(classes):
    table = ot.ClassDef()
    table.classDefs = dict(classes)
    return table


# -- the stages ---------------------------------------------------------------

def _tokens(out: _Lookups, a: Alphabet, c: Carriers, cmap) -> None:
    """Letters become marks and every token gets its carrier."""
    out.single({g: f"{g}.nm" for g in a.letters}, run=True)

    detected = [f"{g}.T" for g in [*T_GLYPHS, *detected_glyphs(cmap)]]
    punct = {g: c.boundary if k == names.EOS else c.tokens[k] for g, k in a.punct.items()}
    # No glyph is ever added to a space: WebKit draws a full space for every glyph of a space
    # character, also for one that is deleted again. A detected run that ends in a space has
    # its carrier in front of the space, which the rules skip over in any case.
    space = [g for g in detected if g == "space.T"]
    detected = [g for g in detected if g not in space]
    add = out.multiple(
        {**{f"{g}.nm": [f"{g}.nm", c.pending[names.LOWER]] for g in a.letters},
         **{g: [g, c.tokens[names.NUMBER]] for g in a.digits},
         **{g: [g, c.tokens[names.PII]] for g in detected}})
    subtables = []
    # The last glyph of each run. A shaper skips a soft hyphen unless a rule names it, so the
    # run is ended first where one follows.
    for run in (a.inner(), a.digits, detected):
        if a.hidden:
            subtables.append(out.chain([], [run], [a.hidden], [(0, add)]))
        subtables.append(out.chain([], [run], [run]))
        if run is detected and space:
            subtables.append(out.chain([], [run], [space, run]))
        subtables.append(out.chain([], [run], [], [(0, add)]))
    out.add(subtables, 6, run=True)
    out.multiple({g: [g, carrier] for g, carrier in punct.items()}, run=True)

    # The first letter of a word.
    first = out.single({f"{g}.nm": f"{g}.ni" for g in a.letters})
    out.add([out.chain([a.variants()], [a.inner()], []),
             out.chain([], [a.inner()], [], [(0, first)])], 6, run=True)


def _shapes(out: _Lookups, a: Alphabet, c: Carriers, filters) -> None:
    """The carrier of a word learns the word's shape. The rules skip upper or lower case."""
    lower = c.pending[names.LOWER]
    to_first = out.single({lower: c.first_upper})
    to_some = out.single({lower: c.some_upper})
    # The last upper case letter is the first letter: it is the only one.
    out.add([out.chain([a.initial(a.upper)], [[lower]], [], [(0, to_first)]),
             out.chain([a.inner(a.upper)], [[lower]], [], [(0, to_some)])],
            6, filter_set=filters["upper"], run=True)
    one = [(c.first_upper, names.CAPITALISED, names.ONE_CAPITAL),
           (c.some_upper, names.MIXED, names.CAPS)]
    subtables = []
    for state, with_lower, without in one:
        yes = out.single({state: c.pending[with_lower]})
        no = out.single({state: c.pending[without]})
        subtables.append(out.chain([a.variants(a.lower)], [[state]], [], [(0, yes)]))
        subtables.append(out.chain([], [[state]], [], [(0, no)]))
    out.add(subtables, 6, filter_set=filters["lower"], run=True)


def _setters(out: _Lookups, c: Carriers, model: names.Model) -> list[int]:
    """One lookup per class: the word carrier gets the class and the starting flag."""
    return [
        out.single({c.pending[s]: c.words[k, s, model.init[k] >> s & 1] for s in SHAPES})
        for k in range(c.classes)
    ]


def _word_list(out: _Lookups, a: Alphabet, c: Carriers, model: names.Model, setters) -> None:
    folded = sorted(a.fold)
    number = {letter: i for i, letter in enumerate(folded)}
    # Classes: 1.. a first letter, then a later letter, then the carrier.
    classes = {}
    for letter, glyphs in a.fold.items():
        for glyph in glyphs:
            classes[f"{glyph}.ni"] = 1 + number[letter]
            classes[f"{glyph}.nm"] = 1 + len(folded) + number[letter]
    end = 1 + 2 * len(folded)
    for glyph in c.pending.values():
        classes[glyph] = end

    # One rule per word, in cells of one word length and one first letter.
    cells: dict[tuple[int, int], list] = {}
    for word, cls in sorted(model.classes.items()):
        # A word with a character that is no letter, or not folded, never matches.
        if word and all(letter in number for letter in word) and len(word) < 60:
            inputs = [1 + number[word[0]]]
            inputs += [1 + len(folded) + number[x] for x in word[1:]]
            rule = ((), [*inputs, end], [(len(word), setters[cls])])
            cells.setdefault((len(word), inputs[0]), []).append(rule)

    # Only one rule can match a word, so rules and subtables may stand in any order. Each cell
    # is cut into groups of _GROUP rules, and group n of every letter at one length goes into
    # one subtable. What is left of a letter, shortest words first, is cut again in the same way.
    groups: dict[tuple[int, int], list] = {}  # (word length, n)
    rest: dict[int, list] = {}  # first letter: its rules that fill no group
    for (length, first), rules in sorted(cells.items()):
        full = len(rules) - len(rules) % _GROUP
        for i in range(0, full, _GROUP):
            groups.setdefault((length, i // _GROUP), []).extend(rules[i:i + _GROUP])
        rest.setdefault(first, []).extend(rules[full:])
    mixed: dict[int, list] = {}  # n
    for _, rules in sorted(rest.items()):
        for i in range(0, len(rules), _GROUP):
            mixed.setdefault(i // _GROUP, []).extend(rules[i:i + _GROUP])

    subtables = []

    def emit(rules):
        # Offsets inside a subtable are 16 bits: halve by first letters what could pass them.
        # One letter has at most _GROUP rules here, which always fit.
        letters = sorted({r[1][0] for r in rules})
        if len(letters) > 1 and sum(16 + 2 * len(r[1]) for r in rules) > _SUBTABLE_BYTES:
            low = set(letters[:len(letters) // 2])
            emit([r for r in rules if r[1][0] in low])
            emit([r for r in rules if r[1][0] not in low])
        else:
            first = [g for g, k in classes.items() if k in letters]
            subtables.append(out.class_chain(first, classes, rules))

    for table in (groups, mixed):
        for key in sorted(table):
            emit(table[key])
    if subtables:
        out.add(subtables, 6, run=True, extension=True)


def _endings(out: _Lookups, a: Alphabet, c: Carriers, model: names.Model, setters) -> None:
    """Words that are not listed. The longest ending wins, and the word must be longer."""
    folded = sorted(a.fold)
    number = {letter: i for i, letter in enumerate(folded)}
    # An ending never takes the first letter, so it is made of .nm glyphs only.
    classes = {f"{g}.nm": 1 + number[letter] for letter, gs in a.fold.items() for g in gs}
    end = 1 + len(folded)
    inputs = dict(classes)
    for glyph in c.pending.values():
        inputs[glyph] = end
    found = []
    for ending, cls in sorted(model.endings.items(), key=lambda e: (-len(e[0]), e[0])):
        if all(letter in number for letter in ending):
            back = [1 + number[x] for x in reversed(ending[:-1])]
            found.append((back, [1 + number[ending[-1]], end], [(1, setters[cls])]))
    if found:
        lasts = {r[1][0] for r in found}
        first = [g for g, k in classes.items() if k in lasts]
        out.add([out.class_chain(first, inputs, found, back_classes=classes)], 6,
                run=True, extension=True)
    # Whatever is left is class 0.
    out.single({c.pending[s]: c.words[0, s, model.init[0] >> s & 1] for s in SHAPES}, run=True)


def _attribute(meaning, attribute: int) -> int:
    kind, shape, flag = meaning
    if attribute == names.A_KIND:
        return kind
    if attribute == names.A_SHAPE:
        return shape
    if attribute == names.A_FLAG:
        return flag
    if attribute == names.A_KIND_SHAPE:
        return kind * 8 + shape
    if attribute == names.A_SHAPE_FLAG:
        return shape * 2 + flag
    raise ValueError(f"unknown attribute {attribute}")


class _Rule:
    """One model rule as sets of carriers."""

    def __init__(self, c: Carriers, rule):
        self.from_flag, cls, shape, tests = rule
        self.own = {g for (k, s, f), g in c.words.items()
                    if f == self.from_flag and cls in (-1, k) and shape in (-1, s)}
        self.anything = set(c.meaning)  # every token; the boundary and no glyph are the edge
        self.wanted: dict[int, set] = {}
        at_edge: dict[int, bool] = {}
        for offset, attribute, value in tests:
            fits = {g for g, m in c.meaning.items() if _attribute(m, attribute) == value}
            edge_kind = names.BOS if offset < 0 else names.EOS
            edge = _attribute((edge_kind, names.NOT_A_WORD, 0), attribute) == value
            self.wanted[offset] = self.wanted.get(offset, self.anything) & fits
            at_edge[offset] = at_edge.get(offset, True) and edge
        # A test that also holds beyond the ends of the line cannot be written as "this
        # neighbour is in a set", because there may be no neighbour. It is written as an
        # ignore rule instead: there is a neighbour and it is not in the set.
        self.unless = {o: self.anything - self.wanted[o] for o in sorted(self.wanted)
                       if at_edge[o] and self.anything - self.wanted[o]}
        self.need = {o: self.wanted[o] for o in self.wanted if not at_edge[o]}
        # Words whose flag this rule can change, as they are before the change.
        self.alive = bool(self.own) and all(self.need.values())

    def subtables(self, out: _Lookups, flips):
        """Ignore rules first. Each asks for everything else the rule needs, so that it only
        matches a word the rule would otherwise have changed: a match also tells the browser
        that the line cannot be broken there without shaping it again."""
        def context(wanted):
            rows = {-1: [], 1: []}
            for offset in sorted(wanted, key=abs):
                row = rows[-1 if offset < 0 else 1]
                row += [self.anything] * (abs(offset) - len(row))
                row[abs(offset) - 1] = wanted[offset]
            return rows[-1], rows[1]

        found = []
        for offset, others in self.unless.items():
            back, ahead = context({**self.need, offset: others})
            found.append(out.chain(back, [self.own], ahead))
        back, ahead = context(self.need)
        found.append(out.chain(back, [self.own], ahead, [(0, flips[self.from_flag])]))
        return found


def _can_share(first: "_Rule", second: "_Rule", flipped) -> bool:
    """Whether one lookup may hold both rules, `first` before `second`.

    One rule per lookup means: `first` runs over the whole line, then `second` does. In one
    lookup both are tried at each position before the next one. That is the same when
    neither can see a difference.
    """
    # The same word: an ignore rule of the first would stop the second, and a change by the
    # first could make the second apply.
    if first.unless and first.own & second.own:
        return False
    if {flipped[g] for g in first.own} & second.own:
        return False

    def sees(rule, side, changer):
        """Does a test of `rule` on that side tell a word `changer` changes from before?"""
        return any(offset * side > 0 and any((g in glyphs) != (flipped[g] in glyphs)
                                             for g in changer.own)
                   for offset, glyphs in rule.wanted.items())

    # To the right of a word, the first rule has not run yet when the second one looks. To
    # the left, the second rule has already run when the first one looks.
    return not sees(second, 1, first) and not sees(first, -1, second)


def _context_rules(out: _Lookups, c: Carriers, model: names.Model, filters) -> None:
    flips = [
        out.single({c.words[k, s, f]: c.words[k, s, 1 - f]
                    for k in range(c.classes) for s in SHAPES})
        for f in (0, 1)
    ]
    flipped = {g: c.words[k, s, 1 - f] for (k, s, f), g in c.words.items()}
    groups: list[list[_Rule]] = []
    for rule in (_Rule(c, r) for r in model.rules):
        if not rule.alive:
            continue
        if groups and all(_can_share(earlier, rule, flipped) for earlier in groups[-1]):
            groups[-1].append(rule)
        else:
            groups.append([rule])
    for group in groups:
        out.add([t for rule in group for t in rule.subtables(out, flips)], 6, flag=_IGNORE_BASE,
                filter_set=filters["carriers"], run=True, extension=True)


def _middle(out: _Lookups, c: Carriers, model: names.Model, filters) -> None:
    """names.Model.apply_middle. Only the word that becomes a name is input, so that the lookup
    goes on with the next word and sees the change behind it."""
    words, classes = c.words, range(c.classes)
    could_be = {
        words[k, s, 0]: words[k, s, 1]
        for k in classes for s in (names.CAPITALISED, names.CAPS, names.MIXED)
        if k in names.UNLISTED or model.init[k] >> s & 1
    }
    if not could_be:
        return
    flag = out.single(could_be)
    capital = [words[k, names.ONE_CAPITAL, f] for k in classes for f in (0, 1)]
    named = [g for (_, s, f), g in words.items() if f and s != names.ONE_CAPITAL]
    dot = [c.tokens[names._DOT]]
    out.add([out.chain(back, [list(could_be)], [], [(0, flag)])
             for back in ([capital, named], [dot, capital, named])],
            6, flag=_IGNORE_BASE, filter_set=filters["carriers"], run=True)


def _comma(out: _Lookups, a: Alphabet, c: Carriers, model: names.Model, cmap, filters) -> None:
    """names.Model.apply_comma, after the initials. A "," with more than one space behind it, or
    with a Markdown mark, loses its carrier first (it gets c.far), so that the word rules,
    which see carriers only, need not look at the characters. Spaces in front of a name stay safe
    places to break a line: the first rule matches two of them in a row only."""
    words, classes = c.words, range(c.classes)
    could_be = {
        words[k, s, 0]: words[k, s, 1]
        for k in classes for s in (names.CAPITALISED, names.CAPS, names.MIXED)
        if k in names.UNLISTED or model.init[k] >> s & 1
    }
    if not could_be:
        return
    comma = [c.tokens[names._COMMA]]
    far = out.single({comma[0]: c.far})
    spaces = sorted({cmap[ord(" ")], cmap[ord("\u00a0")]})
    marks = sorted({cmap[ord(x)] for x in names.SKIPPED if x not in " \u00a0\u00ad"})
    out.add([out.chain([], [comma], [marks], [(0, far)]),
             out.chain([], [comma], [spaces, [*spaces, *marks]], [(0, far)])], 6, run=True)
    flag = out.single(could_be)
    first = [g for (_, s, f), g in words.items() if f and s != names.ONE_CAPITAL]
    named = [g for (_, _, f), g in words.items() if f]
    lower = [g for (_, s, f), g in words.items() if not f and s == names.LOWER]
    # Ignore rules first: a second name word behind the comma unless the surname is in capitals,
    # then a word in lower case in front, or behind one, two or three name words, then an "@"
    # or "/" in front.
    address = [c.tokens[k] for k in sorted(names.COMMA_NOT_BEHIND)]
    not_caps = [g for (k, s, f), g in words.items() if not f and s != names.CAPS and g in could_be]
    rules = [out.chain([], [not_caps], [comma, first, first])] if not_caps else []
    rules.append(out.chain([lower], [list(could_be)], [comma, first]))
    rules += [out.chain([], [list(could_be)], [comma, first, *[named] * n, lower])
              for n in range(names.COMMA_NAMES)]
    rules.append(out.chain([address], [list(could_be)], [comma, first]))
    rules.append(out.chain([], [list(could_be)], [comma, first], [(0, flag)]))
    out.add(rules, 6, flag=_IGNORE_BASE, filter_set=filters["carriers"], run=True)


class _Header:
    """Sets of carriers that the steps for e-mail headers look for, and their lookups."""

    def __init__(self, out: _Lookups, c: Carriers, model: names.Model, filters):
        self.out = out
        self.filter = filters["carriers"]
        could_be = {(k, s) for k in range(c.classes) for s in names.UPPER
                    if k in names.UNLISTED or model.init[k] >> s & 1}

        def words(shapes, wanted=lambda k, s, f: True):
            return [g for (k, s, f), g in c.words.items() if s in shapes and wanted(k, s, f)]

        def is_name(k, s, f):  # names.Model.is_name
            return f or (k, s) in could_be

        capital = (names.CAPITALISED, names.MIXED)
        self.any_word = list(c.words.values())
        self.flagged = words(SHAPES, lambda k, s, f: f)
        self.upper = words(names.UPPER)
        self.caps = words((names.CAPS,))
        # A given name of a list: sure (tagged, or a listed word that could be a name), or a
        # word the list does not hold that only a neighbour can vouch for.
        self.sure = words(names.UPPER, lambda k, s, f: f or (k, s) in could_be and k not in names.UNLISTED)
        self.unsure = words(names.UPPER, lambda k, s, f: not f and k in names.UNLISTED)
        self.one = words((names.ONE_CAPITAL,))
        self.name = words(names.UPPER, is_name)
        self.first_name = words(capital, is_name)
        self.capital = words(capital)
        self.could_be = words(capital, lambda k, s, f: not f and (k, s) in could_be)
        self.code = self.upper + self.one
        self.code_or_amp = self.code + [c.tokens[names._AMP]]
        slash, at = c.tokens[names._SLASH], c.tokens[names._AT]
        self.slash = [slash, c.opens, c.opens_sure]
        self.slash_or_at = [*self.slash, at]
        self.dot = [c.tokens[names._DOT], c.removed]  # removed: the dot of an abbreviation
        self.comma = [c.tokens[names._COMMA]]
        self.semi = [c.tokens[names._SEMI]]
        self.colon = [c.tokens[names._COLON]]
        self.pii = [c.tokens[names.PII]]
        # Every token of a segment: what "nothing in front" and "nothing behind" must not see.
        self.anything = [*c.meaning, c.removed, c.far, c.opens, c.opens_sure, c.after_code,
                         c.listed]
        # One lookup flags any word that a step may make a name.
        self.flag = out.single({
            g: c.words[k, s, 1] for (k, s, f), g in c.words.items()
            if not f and s in (*names.UPPER, names.ONE_CAPITAL)
        })

    def add(self, subtables) -> None:
        self.out.add(subtables, 6, flag=_IGNORE_BASE, filter_set=self.filter, run=True)


def _directory(out: _Lookups, h: _Header, c: Carriers) -> None:
    """names.Model.apply_directory. First the "/" of an address gets a carrier of its own, one
    for a sure address and one for any other, then the word in front of it is flagged, then the
    words in front of that word."""
    slash = [c.tokens[names._SLASH]]
    at = [c.tokens[names._AT]]
    mark = out.single({slash[0]: c.opens})
    mark_sure = out.single({slash[0]: c.opens_sure})

    def codes(first):
        """A code of one to DIRECTORY_CODE tokens whose first word is in `first`."""
        return [[first], [first, h.code], [first, h.code_or_amp, h.code]]

    # The sure addresses first: the first that matches a "/" decides.
    sure = [[*code, slash + at] for code in codes(h.caps)]
    sure += [[*code, at] for code in codes(h.upper)]
    sure += [[*code, slash, *second, at] for code in codes(h.upper) for second in codes(h.upper)]
    subtables = [out.chain([h.any_word], [slash], ahead, [(0, mark_sure)]) for ahead in sure]
    # A detail is an address too, never a sure one.
    subtables += [out.chain([h.any_word], [slash], ahead, [(0, mark)])
                  for ahead in [*([*code, slash] for code in codes(h.upper)), [h.pii]]]
    h.add(subtables)

    # The word in front of the address. It could be a name and the address is sure, or a name
    # stands in front of it.
    address = [[c.opens, c.opens_sure]]
    could_change = [g for g in h.capital if g not in set(h.flagged)]
    act = [(0, h.flag)]
    h.add([out.chain([h.slash_or_at], [could_change], address),
           out.chain([], [h.could_be], [[c.opens_sure]], act),
           *(out.chain(back, [could_change], address, act)
             for back in ([h.name], [h.one, h.name], [h.dot, h.one, h.name]))])

    # The words in front, as one match that starts as far to the left as the walk goes: a name
    # or two, each word of them and the surname behind at most one initial. In text order.
    initial = [[], [h.one], [h.one, h.dot]]
    heads = [[*x, h.name] for x in initial]  # one name in front of the surname,
    heads += [[h.name, *head] for head in heads]  # or two
    walks = [x for x in initial if x]  # no name, the surname's own initial
    walks += [[*head, *x] for head in heads for x in initial]
    subtables = []
    for walk in walks:
        actions = [(i, h.flag) for i, glyphs in enumerate(walk) if glyphs is not h.dot]
        subtables.append(out.chain([], walk, [h.flagged, [c.opens, c.opens_sure]], actions))
    h.add(subtables)


def _directory_end(out: _Lookups, h: _Header, c: Carriers) -> None:
    """names.Model.apply_directory_end. First the "," behind a code gets a carrier of its own,
    then the words behind that "," are flagged if nothing follows them. The rules begin at that
    carrier, not at a word, so that ordinary text does not try them."""
    mark = out.single({h.comma[0]: c.after_code})
    codes = [[*[h.code_or_amp] * n, h.slash_or_at]  # nearest first
             for n in range(1, names.DIRECTORY_CODE + 1)]
    h.add([out.chain(back, [h.comma], [], [(0, mark)]) for back in codes])

    second = h.name + h.one
    tails = [  # longest first: what one of them ignores, no shorter one may take
        [h.first_name, second, h.one, h.dot],
        [h.first_name, second, h.one],
        [h.first_name, h.one, h.dot],
        [h.first_name, second],
        [h.first_name],
    ]
    subtables = []
    for tail in tails:
        actions = [(i, h.flag) for i, glyphs in enumerate(tail, 1) if glyphs is not h.dot]
        subtables.append(out.chain([], [[c.after_code], *tail], [h.anything]))
        subtables.append(out.chain([], [[c.after_code], *tail], [], actions))
    h.add(subtables)


def _list(out: _Lookups, h: _Header, c: Carriers) -> None:
    """names.Model.apply_list. An item with ";" behind it may have ";", ":" or nothing in front;
    one at the end of the segment needs ";" in front. "Nothing" is written as an ignore rule for
    any other token. An item with an unsure given name also asks for a name in front of its ";",
    or for an item with a sure given name behind it.

    The rules begin at the "," of the item, not at a word, so that ordinary text does not try
    them. They flag the given name and the initial and give the "," a carrier of its own; one
    more lookup then flags the surname in front of that carrier."""
    others = [g for g in h.anything if g not in {*h.semi, *h.colon}]
    tails = [[h.one, h.dot], [h.one], []]  # longest first
    # What stands in front of the ";" in front of the surname, nearest first.
    fronts = [[h.semi, h.flagged], [h.semi, h.dot, [g for g in h.one if g in set(h.flagged)]]]
    take = out.single({h.comma[0]: c.listed})

    def item(given, tail):
        """The input from the "," on, and what a match does."""
        glyphs = [h.comma, given, *tail]
        flags = [(i, h.flag) for i, x in enumerate(glyphs) if i and x is not h.dot]
        return glyphs, [(0, take), *flags]

    subtables = []

    def behind(given, ahead):
        """An item with ";" behind it, whatever is in front of it."""
        for tail in tails:
            glyphs, actions = item(given, tail)
            subtables.append(out.chain([h.upper, others], glyphs, ahead))
            subtables.append(out.chain([h.upper], glyphs, ahead, actions))

    def after_name(given, ahead):
        """An item behind a name and ";"; `ahead` is empty for the end of the segment."""
        for tail in tails:
            glyphs, actions = item(given, tail)
            for front in fronts:
                back = [h.upper, *front]
                if not ahead:
                    subtables.append(out.chain(back, glyphs, [h.anything]))
                subtables.append(out.chain(back, glyphs, ahead, actions))

    behind(h.sure, [h.semi])
    after_name(h.unsure, [h.semi])
    behind(h.unsure, [h.semi, h.upper, h.comma, h.sure])
    for tail in tails:
        glyphs, actions = item(h.sure, tail)
        subtables.append(out.chain([h.upper, h.semi], glyphs, [h.anything]))
        subtables.append(out.chain([h.upper, h.semi], glyphs, [], actions))
    after_name(h.unsure, [])
    h.add(subtables)

    unflagged = [g for g in h.upper if g not in set(h.flagged)]
    h.add([out.chain([], [unflagged], [[c.listed]], [(0, h.flag)])])


def _headers(out: _Lookups, c: Carriers, model: names.Model, filters) -> None:
    """The three fixed steps for names in e-mail headers, after the comma step. They add no
    glyph to the text, only carriers that stand for a token of another kind."""
    h = _Header(out, c, model, filters)
    _directory(out, h, c)
    _directory_end(out, h, c)
    _list(out, h, c)


def _abbreviations(out: _Lookups, a: Alphabet, c: Carriers, capital, filters) -> None:
    """The "." between the letters of a pair in names.NOT_INITIALS loses its carrier early (it
    gets c.removed), so that the pair does not count as two initials. The only rule that reads
    the letters."""
    glyphs = {char: f"{glyph}.ni" for glyph, char in a.letters.items()}
    seconds: dict[str, list] = {}
    for first, second in names.NOT_INITIALS:
        seconds.setdefault(first, []).append(second)
    firsts: dict[tuple, list] = {}  # first letters that take the same second letters
    for first, after in seconds.items():
        firsts.setdefault(tuple(sorted(after)), []).append(first)
    dot = c.tokens[names._DOT]
    mark = out.single({dot: c.removed})
    # Each rule starts at the carrier of a one-capital word, which is rare.
    out.add([out.chain([[glyphs[x] for x in before]], [capital, [dot]],
                       [[glyphs[x] for x in after], capital], [(1, mark)])
             for after, before in firsts.items()],
            6, flag=_IGNORE_BASE, filter_set=filters["upper"], run=True)


def _initials(out: _Lookups, a: Alphabet, c: Carriers, model: names.Model, filters) -> None:
    """names.Model.apply_initials, after the context rules. All it sees are carriers, but for
    the letters of abbreviations."""
    words, classes = c.words, range(c.classes)
    dot = [c.tokens[names._DOT]]
    capital = [words[k, names.ONE_CAPITAL, f] for k in classes for f in (0, 1)]
    # Two initials in a row make a name of an unflagged word that could be one. It starts at
    # the first initial, so that a word is only looked at from where initials stand.
    _abbreviations(out, a, c, capital, filters)
    could_be = {
        words[k, s, 0]: words[k, s, 1]
        for k in classes for s in (names.CAPITALISED, names.CAPS, names.MIXED)
        if k in names.UNLISTED or model.init[k] >> s & 1
    }
    if could_be:
        flag = out.single(could_be)
        out.add([out.chain([], [capital, dot, capital, dot, list(could_be)], [], [(4, flag)])],
                6, flag=_IGNORE_BASE, filter_set=filters["carriers"], run=True)
    # An initial in front of a name is part of it. From the end of the line, so that each one
    # that joins lets the one before it join.
    named = [g for (_, _, f), g in words.items() if f]
    join = {words[k, names.ONE_CAPITAL, 0]: words[k, names.ONE_CAPITAL, 1] for k in classes}
    out.add([out.reverse(join, [[*dot, c.removed], named])], 8, flag=_IGNORE_BASE,
            filter_set=filters["carriers"], run=True)


def _pam_module(out: _Lookups, c: Carriers, cmap, filters) -> None:
    """"pam_unix" in a log names a module. The carrier of "pam" with a "_" behind becomes one
    that says so, and takes the flag off the word behind the "_" too. A word's carrier stands
    behind its letters."""
    module = out.single({g: c.module for g in c.words.values()})
    underscore = [cmap[ord("_")]]
    out.add([out.chain([], [[f"{cmap[ord('p')]}.ni"], [f"{cmap[ord('a')]}.nm"],
                            [f"{cmap[ord('m')]}.nm"], list(c.words.values())],
                       [underscore], [(3, module)])], 6, run=True)
    off = out.single({g: c.words[k, s, 0] for (k, s, f), g in c.words.items() if f})
    out.add([out.chain([underscore, [c.module]],
                       [[g for (_, _, f), g in c.words.items() if f]], [], [(0, off)])],
            6, filter_set=filters["carriers"], run=True)


def _spans(out: _Lookups, a: Alphabet, c: Carriers, cmap) -> None:
    """Tags the letters of name words, removes the carriers and fills the gaps."""
    flagged = [g for (_, _, f), g in c.words.items() if f]
    mapping = {f"{g}.{x}": f"{g}.nn" for g in a.letters for x in ("nm", "ni")}
    out.add([out.reverse(mapping, [flagged + a.named()])], 8, run=True)
    out.single({f"{g}.{x}": g for g in a.letters for x in ("nm", "ni")}, run=True)

    out.single({g: c.removed for g in c.all if g != c.removed}, run=True)
    carried = [*a.letters, *a.named(), *a.digits,
               *(f"{g}.T" for g in [*T_GLYPHS, *detected_glyphs(cmap)] if g != "space"),
               *a.punct]
    out.ligature({(g, c.removed): g for g in dict.fromkeys(carried)}, run=True)

    def both(glyphs):
        """A gap character as it is, or already detected."""
        return [x for g in glyphs for x in (g, f"{g}.T")]

    joiners = list(dict.fromkeys(cmap[ord(x)] for x in sorted(names._JOINERS)))
    space, dot = cmap[ord(" ")], cmap[ord(".")]
    name = a.named()
    capital = a.named(a.upper)  # as a word of its own: an initial found to be a name
    initials = a.upper + a.named(a.upper) + [f"{g}.T" for g in a.upper if g in set(T_GLYPHS)]
    marked = [*joiners, dot, *initials]
    tag = out.single({g: f"{g[:-3] if g.endswith('.nn') else g}.T"
                      for g in marked if not g.endswith(".T")})
    gap, spaces, dots = both(joiners), both([space]), both([dot])

    subtables = []

    def gap_rule(back, inputs, ahead=(), actions=()):
        """One subtable of the gap lookup. No `ahead`: an ignore rule."""
        if a.hidden:
            # A shaper steps over a soft hyphen, which is no joiner. So first stop wherever
            # one stands in the middle of what this rule would match.
            if back:
                subtables.append(out.chain([a.hidden], inputs[:1], []))
            for end in range(1, len(inputs) + bool(ahead)):
                subtables.append(out.chain(back, inputs[:end], [a.hidden]))
        subtables.append(out.chain(back, inputs, list(ahead), actions))

    def every(n):
        return [(i, tag) for i in range(n)]

    gap_rule([name], [gap], [name], every(1))
    # "J. Smith" and "J.Smith": only after a name word of one capital letter.
    if a.hidden:
        # A soft hyphen ends a word. The capital after it is a word of its own, but the next
        # rule would step over the soft hyphen and take it for the end of the word before.
        gap_rule([capital, a.hidden], [dots], [name], every(1))
        gap_rule([capital, a.hidden], [dots, spaces], [name], every(2))
    gap_rule([capital, name], [dots])
    gap_rule([capital], [dots], [name], every(1))
    gap_rule([capital], [dots, spaces], [name], every(2))
    # "John Q. Smith": a capital, with or without a dot, between two names.
    gap_rule([name], [spaces, initials, spaces], [name], every(3))
    gap_rule([name], [spaces, initials, dots, spaces], [name], every(4))
    out.add(subtables, 6, run=True)
    out.single({f"{g}.nn": f"{g}.T" for g in a.letters}, run=True)


# -- assembly -----------------------------------------------------------------

def _gdef(font, a: Alphabet, c: Carriers) -> dict[str, int]:
    """Glyph classes, and the mark sets that the rules skip over."""
    marks = set(a.inner()) | set(a.initial()) | set(c.all)
    order = font.getGlyphOrder()
    sets = {
        "upper": set(a.variants(a.upper)) | set(c.all),
        "lower": set(a.variants(a.lower)) | set(c.all),
        "carriers": set(c.all),
    }
    glyph_map = font.getReverseGlyphMap()
    old = font["GDEF"].table if "GDEF" in font else None
    kept = []  # mark sets of the structured rules keep their numbers
    if old is not None:
        marks |= {g for g, k in old.GlyphClassDef.classDefs.items() if k == 3}
        if getattr(old, "MarkGlyphSetsDef", None) is not None:
            kept = old.MarkGlyphSetsDef.Coverage
    gdef = ot.GDEF()
    gdef.Version = 0x00010002
    gdef.GlyphClassDef = ot.GlyphClassDef()
    gdef.GlyphClassDef.classDefs = {g: 3 if g in marks else 1 for g in order}
    gdef.AttachList = gdef.LigCaretList = gdef.MarkAttachClassDef = None
    gdef.MarkGlyphSetsDef = ot.MarkGlyphSetsDef()
    gdef.MarkGlyphSetsDef.MarkSetTableFormat = 1
    gdef.MarkGlyphSetsDef.Coverage = kept + [
        builder.buildCoverage(s, glyph_map) for s in sets.values()]
    gdef.MarkGlyphSetsDef.MarkSetCount = len(gdef.MarkGlyphSetsDef.Coverage)
    from fontTools.ttLib import newTable

    font["GDEF"] = newTable("GDEF")
    font["GDEF"].table = gdef
    return {name: len(kept) + i for i, name in enumerate(sets)}


def add_name_rules(font, model: names.Model) -> dict[str, list[int]]:
    """Adds the name stage to a font whose GSUB already has calt and ss01.

    Returns the lookup indices of each part, for size reports.
    """
    cmap = font.getBestCmap()
    a = Alphabet(cmap)
    c = Carriers(a, len(model.init))
    filters = _gdef(font, a, c)

    table = font["GSUB"].table
    features = {r.FeatureTag: r.Feature for r in table.FeatureList.FeatureRecord}
    # ss01 must stay after calt: take its lookup off the end and put it back afterwards.
    last = len(table.LookupList.Lookup) - 1
    if features["ss01"].LookupListIndex != [last]:
        raise ValueError("ss01 is expected to be one lookup at the end of the list")
    to_block = table.LookupList.Lookup.pop()

    out = _Lookups(font.getReverseGlyphMap(), last)
    parts = {}

    def part(label, make, *args):
        start = out.first + len(out.lookups)
        result = make(out, *args)
        parts[label] = list(range(start, out.first + len(out.lookups)))
        return result

    part("tokens", _tokens, a, c, cmap)
    part("shapes", _shapes, a, c, filters)
    setters = part("setters", _setters, c, model)
    part("word list", _word_list, a, c, model, setters)
    part("endings", _endings, a, c, model, setters)
    part("context rules", _context_rules, c, model, filters)
    part("middle initial", _middle, c, model, filters)
    part("initials", _initials, a, c, model, filters)
    part("surname comma", _comma, a, c, model, cmap, filters)
    part("headers", _headers, c, model, filters)
    part("pam module", _pam_module, c, cmap, filters)
    part("spans", _spans, a, c, cmap)

    extra = detected_glyphs(cmap)
    subtable = to_block.SubTable[0]
    subtable.mapping.update({f"{g}.T": "block" for g in extra})

    table.LookupList.Lookup += [*out.lookups, to_block]
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    features["ss01"].LookupListIndex = [table.LookupList.LookupCount - 1]
    calt = features["calt"]
    calt.LookupListIndex = calt.LookupListIndex + out.run
    calt.LookupCount = len(calt.LookupListIndex)
    return parts
