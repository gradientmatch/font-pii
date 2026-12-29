"""Font rules for round 10: what a label does not have to say (oracle._late_spans, _toll_free).

They run behind the line edge rules, so whatever anything else found is .T by then and matches
none of the plain glyphs below, while the classes for what stands round a value name both.

1. Card expiry and the last four digits: the words of a line are tagged at both ends, a label
   marks its last letter, and the gap behind it is passed on glyph by glyph.
2. Trade words: the same, and the first letter or digit behind the gap is taken out of play.
   So is the first letter of a code with a trade prefix.
3. Codes and long numbers: a mark is put behind every glyph of what could be one, and the marks
   count from left to right. A second pass carries the answer back to the first mark.
4. Toll-free numbers were found like any other; their glyphs are given back at the very end.

No rule deletes a glyph (detail_rules.py says why).
"""
import itertools
import re
import string

from pii_font import detail_rules, label_rules, oracle

_D = "zero one two three four five six seven eight nine".split()
_LOWER = list(string.ascii_lowercase)
_UPPER = list(string.ascii_uppercase)
_ALPHA = _LOWER + _UPPER

# The first digit of a toll-free area code: tagged, and then confirmed.
TOLL_TAG, TOLL = "dc.tq", "dc.tf"


def _marks(prefix, names) -> list[str]:
    return [f"dc.x.{prefix}{n}" for n in names]


# The marks of a chain: not yet counted (q for a token or number, h for a code with hyphens), then
# the states of the first pass.
_Q, _QH = "dc.x.q", "dc.x.qh"
_TC = _marks("tc", (1, 2, 3))  # a token: capitals so far
_TD = _marks("td", range(1, 13))  # ... digits behind them
_TZ = "dc.x.tz"  # ... and a capital behind those
_NS = _marks("n", range(1, 20))  # a number: digits so far
_H = _marks("h", range(5))  # hyphens so far
_HS = _marks("hs", range(5))  # ... behind a first group of one digit
# The answers: accepted, no, and the two ways on to the second pass, which counts digits.
_OK, _NO, _ANY, _CAP = "dc.x.ok", "dc.x.no", "dc.x.any", "dc.x.cap"
_J, _JP = "dc.x.j", "dc.x.jp"  # not yet counted: any code, or only one with a capital
_BN = _marks("bn", range(11))  # no capital yet
_BK = _marks("bk", range(6))  # a capital
_BP = _marks("bp", range(6))  # no capital yet, and only a code with one is one
_BL = _marks("bl", (9, 10))  # a group of nine or more digits: no code with a capital
_STATES1 = [*_TC, *_TD, _TZ, *_NS, *_H, *_HS]
_DEAD = "dc.x.dead"  # a group of nine digits and a capital: no code
_STATES2 = [*_BN, *_BK, *_BP, *_BL, _DEAD]
_ALL_MARKS = [_Q, _QH, *_STATES1, _OK, _NO, _ANY, _CAP, _J, _JP, *_STATES2]


def marks() -> list[str]:
    return list(_ALL_MARKS)


def new_glyphs() -> list[str]:
    return [*_ALL_MARKS, TOLL_TAG, TOLL]


def _name(char: str) -> str:
    from pii_font import rules

    return rules.name(char)


def _cls(glyphs) -> str:
    return "[" + " ".join(dict.fromkeys(glyphs)) + "]"


def _u(glyph: str) -> str:
    return label_rules._u(glyph)


def _raw(chars) -> list[str]:
    """Every form these characters can have here: plain, detected, or taken out of play."""
    out = []
    for g in map(_name, chars):
        out += [g, f"{g}.T"]
        if g in _ALPHA or g in _D or g == "hyphen":
            out.append(_u(g))
        if g in _D:
            out.append(f"{g}.k")  # the ninth digit of a group
        if g == "eight":
            out.append(TOLL)
    return out


def _sub(atoms, lookups, back=(), ahead=()) -> str:
    body = [f"{a}' lookup {l}" if l else f"{a}'" for a, l in zip(atoms, lookups)]
    return f"sub {' '.join([*back, *body, *ahead])};"


def _no(atoms, back=(), ahead=()) -> str:
    # All of `atoms` is input: the classes behind them are then only those of `ahead`, and fewer
    # classes overlap (_subtables). Nothing that could match starts inside them.
    return f"ignore sub {' '.join([*back, *(a + chr(39) for a in atoms), *ahead])};"


# -- subtables -----------------------------------------------------------------

_TOKEN = re.compile(r"(\[[^\]]*\]|[^\s\[\]';]+)('?)")


def _contexts(rule):
    """The classes of a contextual rule: in front, the input, behind."""
    body = re.split(r" by | from ", rule.rstrip(";"))[0]
    body = body.split("sub ", 1)[1]
    body = re.sub(r" lookup [^ ;]+", "", body)
    out = ([], [], [])
    for atom, marked in _TOKEN.findall(body):
        part = 1 if marked else (2 if out[1] else 0)
        out[part].append(frozenset(atom.strip("[]").split()))
    return out


def _subtables(rules) -> list[str]:
    """`rules` with a "subtable;" wherever the classes of the next rule overlap, without being the
    same, those of the rules before it. Each stretch can then be one class based subtable and not
    one subtable for every rule, which makes the file smaller and keeps the order of the rules."""
    out, seen = [], None
    for rule in rules:
        found = _contexts(rule)

        def fits(classes):
            trial = [dict(c) for c in classes]
            for part, atoms in zip(trial, found):
                for atom in atoms:
                    for glyph in atom:
                        if part.setdefault(glyph, atom) != atom:
                            return None
            return trial

        grown = None if seen is None else fits(seen)
        if grown is None:
            if seen is not None:
                out.append("subtable;")
            grown = fits([{}, {}, {}])
        seen = grown
        out.append(rule)
    return out


# -- toll-free numbers, called from rules.py ----------------------------------

def _toll_bodies() -> list[list[str]]:
    """What stands behind the first three digits of a North American number, as detected."""
    d = _cls([*(f"{g}.T" for g in _D), TOLL_TAG])
    three, four = [d] * 3, [d] * 3 + [_cls(f"{g}.xp" for g in _D)]
    hyphen, period, space = "hyphen.T", "period.T", "space.T"
    close = "parenright.T"
    return [
        [close, space, *three, hyphen, *four],
        [close, *three, hyphen, *four],
        [hyphen, *three, hyphen, *four],
        [period, *three, period, *four],
        [space, *three, space, *four],
        [*three, *four],
    ]


def toll_tags(single) -> list[list[str]]:
    """The two lookups behind the North American rules, where the last digit is still .xp.
    `single` gives the name of a one for one lookup."""
    tag = single([("eight.T", TOLL_TAG)])
    found = single([(TOLL_TAG, TOLL)])
    pairs = [_D[int(area[1])] + ".T" for area in oracle.TOLL_FREE.split()]
    first = [f"sub eight.T' lookup {tag} {g} {g};" for g in pairs]
    two = [_cls([*(f"{g}.T" for g in _D), TOLL_TAG])] * 2
    check = [_sub([TOLL_TAG], [found], ahead=[*two, *body]) for body in _toll_bodies()]
    return [first, check, [f"sub {TOLL_TAG} by eight.T;"]]


# -- the stage -----------------------------------------------------------------

class _Late:
    def __init__(self, fea):
        self.fea = fea
        self.to_t = fea.single([(g, f"{g}.T") for g in [*_ALPHA, *_D, "space", "slash", "hyphen"]]
                               + [(f"{d}.k", f"{d}.T") for d in _D])
        self.letters = _cls(_raw(string.ascii_letters))
        self.alnum = _cls(_raw(string.ascii_letters + string.digits))

    def _single(self, mapping) -> str:
        return self.fea.single(mapping)

    def _lookup(self, rules) -> None:
        """A lookup of contextual rules. A reverse rule has a subtable of its own anyway."""
        if not rules[0].startswith("rsub"):
            rules = _subtables(rules)
        self.fea.lookup(rules)

    # -- words -------------------------------------------------------------

    def _tag_words(self, camel: bool):
        """The first letter of a word is tagged .m and the last .e; with `camel` also the last of
        a part in camel case."""
        fea = self.fea
        start = self._single([(c, f"{c}.m") for c in _ALPHA])
        end = self._single([(c, f"{c}.e") for c in _ALPHA])
        before = _cls([*_raw(string.ascii_letters), *(f"{c}.m" for c in _ALPHA)])
        self._lookup([f"ignore sub {before} {_cls(_ALPHA)}';",
                    f"sub {_cls(_ALPHA)}' lookup {start};"])
        if camel:
            lower = _cls(_raw(string.ascii_lowercase))
            upper = _cls(_raw(string.ascii_uppercase))
            rules = [f"ignore sub {_cls(_ALPHA)}' {lower};",
                     f"ignore sub {_cls(_UPPER)}' {upper};"]
        else:
            rules = [f"ignore sub {_cls(_ALPHA)}' {self.letters};"]
        self._lookup(rules + [f"sub {_cls(_ALPHA)}' lookup {end};"])

    def _untag_words(self):
        self.fea.lookup([f"sub {c}.{x} by {c};" for c in _ALPHA for x in ("m", "e")])

    # -- labels ------------------------------------------------------------

    def labels(self):
        """Tags the last glyph of an expiry label .k and of a "last four" label .c."""
        fea = self.fea
        self._tag_words(camel=True)

        def forms(c, *suffixes):
            return _cls(x + s for x in (c, c.upper()) for s in suffixes)

        # "year ending 2027": the first letter of the label is not one.
        first = self._single([(f"{c}.m", c) for c in ("e", "E", "l", "L")])
        rules = []
        for word in oracle.NOT_BEFORE_ENDING.split():
            back = [forms(c, "", ".T", ".m", ".e") for c in word] + ["[space space.T]"]
            for start, second in (("e", "n"), ("l", "a")):
                rules.append(f"sub {' '.join(back)} {forms(start, '.m')}' lookup {first} "
                             f"{forms(second, '', '.e')};")
        self._lookup(rules)

        rules = []
        for labels, end in ((oracle.EXPIRY_LABELS, "k"), (oracle.TAIL_LABELS, "c")):
            ends = self._single([(x, f"{x.split('.')[0]}.{end}")
                                 for c in [*_ALPHA, "four"]
                                 for x in ([c] if c == "four" else [c, f"{c}.e"])])
            for label in sorted(labels.split(", "), key=len, reverse=True):
                rules += self._label(label, ends)
        self._lookup(rules)
        self._untag_words()

    def _label(self, label, ends) -> list[str]:
        words = label.split()

        # A letter that ends a word may have been marked already, as the end of a shorter label.
        def atom(char, kind):
            if char == "4":
                return "[four four.k four.c]"
            if not char.isalpha():
                return _name(char)
            suffixes = {"start": [".m"], "end": [".e", ".k", ".c"], "middle": [""]}[kind]
            return _cls(x + s for x in (char, char.upper()) for s in suffixes)

        out = []
        for joins in itertools.product(("sep", "none", "hump"), repeat=len(words) - 1):
            atoms, possible = [], True
            for i, word in enumerate(words):
                for k, c in enumerate(word):
                    kind = "middle"
                    if k == 0:
                        if i == 0 or joins[i - 1] == "sep" or not words[i - 1][-1].isalpha():
                            kind = "start"
                        elif joins[i - 1] == "hump":
                            # A letter here is a capital: only there was the one before it
                            # tagged as an end.
                            possible = possible and c.isalpha()
                    following = word[k + 1:k + 2]
                    if c.isalpha():
                        if following and not following.isalpha():
                            kind = "end"  # "exp."
                        elif not following and (i == len(words) - 1 or joins[i] != "none"
                                                or not words[i + 1][0].isalpha()):
                            kind = "end"
                    atoms.append(atom(c, kind))
                if i < len(words) - 1:
                    if joins[i] == "hump" and not word[-1].isalpha():
                        possible = False
                    if joins[i] == "sep":
                        atoms.append("[space underscore hyphen]")
            if not possible:
                continue
            last = label[-1]
            if last.isdigit():  # "last 4821" is no "last 4"
                out.append(_no(atoms[-1:], back=atoms[:-1], ahead=[self.alnum]))
            out.append(_sub(atoms[-1:], [ends], back=atoms[:-1]))
        return list(dict.fromkeys(out))

    # -- the gap behind a label or a trade word ----------------------------

    def gap(self, ends, dot, values=None, block=None):
        """Passes on from `ends` over the gap (oracle._gap): punctuation turns into its .u form
        and the letters of a gap word into .m. `values` are rules for what stands behind, given
        the class of what a value can follow; with `block`, a letter or digit behind the gap is
        given that lookup."""
        fea = self.fea
        chars = [_name(c) for c in oracle.GAP_CHARS]
        punct = [_u(g) for g in chars]
        letters = sorted({c for w in oracle.GAP_WORDS.split() for c in w})
        in_word = [f"{x}.m" for c in letters for x in (c, c.upper())]
        state = _cls([*ends, *punct, *in_word, "period.c"])
        to_u = self._single([(g, _u(g)) for g in [*chars, "period"]])
        to_m = self._single([(x, f"{x}.m") for c in letters for x in (c, c.upper())])
        rules = []
        if dot:
            rules.append(f"sub {_cls(ends)} period' lookup {to_u};")
        dotted = oracle.DOTTED_WORDS.split()
        for word in sorted(oracle.GAP_WORDS.split(), key=len, reverse=True):
            atoms = [f"[{c} {c.upper()}]" for c in word]
            if word in dotted:
                rules.append(_sub([*atoms, "period"], [to_m] * len(atoms) + [to_u], back=[state]))
            none = [None] * (len(atoms) - 1)
            if block:  # "order no5": no gap word, and its first letter is the value
                rules.append(_sub(atoms, [block, *none], back=[state], ahead=[self.alnum]))
            else:
                rules.append(_no(atoms, back=[state], ahead=[self.alnum]))
            rules.append(_sub(atoms, [to_m] * len(atoms), back=[state]))
        rules.append(f"sub {state} {_cls(chars)}' lookup {to_u};")
        if values:
            rules += values(state)
        if block:
            rules.append(f"sub {state} {_cls([*_ALPHA, *_D])}' lookup {block};")
        self._lookup(rules)
        self.fea.lookup([f"sub {_u(g)} by {g};" for g in [*chars, "period"]]
                   + [f"sub {x}.m by {x};" for c in letters for x in (c, c.upper())])

    def expiry(self, state):
        zero, one, slash = "zero", "one", "slash"
        d = _cls(_D)
        after = _cls([*_raw(string.digits), "slash", "slash.T"])
        rules = []
        for month in ([zero, _cls(_D[1:])], [one, _cls(_D[:3])]):
            for left, right in itertools.product(([], ["space"]), repeat=2):
                head = [*month, *left, slash, *right]
                for year in (4, 2):
                    atoms = [*head, *[d] * year]
                    rules.append(_no(atoms, back=[state], ahead=[after]))
                    rules.append(_sub(atoms, [self.to_t] * len(atoms), back=[state]))
        return rules

    def tail(self, state):
        atoms = [_cls(_D)] * 4
        after = _cls([*_raw(string.ascii_letters + string.digits), "hyphen", "hyphen.T"])
        return [_no(atoms, back=[state], ahead=[after]),
                _sub(atoms, [self.to_t] * 4, back=[state])]

    def labelled(self):
        self.labels()
        letters = [*_ALPHA, "four"]
        for end, dot, values in (("k", True, self.expiry), ("c", False, self.tail)):
            self.gap([f"{c}.{end}" for c in letters], dot, values)
            self.fea.lookup([f"sub {c}.{end} by {c};" for c in letters])

    # -- trade words and prefixes ------------------------------------------

    def trade(self):
        fea = self.fea
        self._tag_words(camel=False)
        mark = self._single([(f"{c}.e", f"{c}.k") for c in _ALPHA])
        words = oracle.TRADE_WORDS.split()

        def forms(c, *suffixes):
            return _cls(x + s for x in (c, c.upper()) for s in suffixes)

        rules = []
        for word in sorted(words, key=len, reverse=True):
            back = [forms(word[0], ".m"), *(forms(c, "") for c in word[1:-1])]
            rules.append(_sub([forms(word[-1], ".e")], [mark], back=back))
        self._lookup(rules)
        self._untag_words()
        block = self._single([(g, _u(g)) for g in [*_ALPHA, *_D]])
        ends = [f"{c}.k" for c in _ALPHA]
        self.gap(ends, True, block=block)
        self.fea.lookup([f"sub {c}.k by {c};" for c in _ALPHA])

        # "INV-204-88157": a code with a trade prefix.
        prefixes = oracle.TRADE_PREFIXES.split()
        after = _cls([*_raw(string.digits), "hyphen", "hyphen.T"])
        rules = [f"ignore sub {self._code_before()} "
                 f"{_cls(p[0] for p in prefixes)}';"]
        for p in prefixes:
            rules.append(_sub([p[0]], [block], ahead=[*p[1:], after]))
        self._lookup(rules)

    # -- codes and long numbers --------------------------------------------

    def _code_before(self) -> str:
        return _cls(_raw(string.ascii_letters + string.digits + "#/_.-"))

    def _time(self) -> list[str]:
        """A colon and a digit, in front of which nothing is a code."""
        return [_cls(_raw(":")), _cls(_raw(string.digits))]

    def pairs(self):
        upper, d = _cls(_UPPER), _cls(_D)
        before = self._code_before()
        after = _cls(_raw(string.ascii_letters + string.digits + "_-"))
        rules = [f"ignore sub {before} {upper}';"]
        for middle in ([d] * 6, [d, d, "space", d, d, "space", d, d]):
            atoms = [upper, upper, "space", *middle, "space", upper]
            rules.append(_no(atoms, ahead=[after]))
            rules.append(_no(atoms, ahead=["[period period.T slash slash.T]", self.alnum]))
            rules.append(_no(atoms, ahead=self._time()))
            rules.append(_sub(atoms, [self.to_t] * len(atoms)))
        self._lookup(rules)

    def chains(self):
        fea = self.fea
        upper, digit = _cls(_UPPER), _cls([*_D, *(f"{d}.k" for d in _D)])
        chars = [*_UPPER, *_D, *(f"{d}.k" for d in _D)]
        cd = _cls(chars)
        cdh = _cls([*chars, "hyphen"])
        block = self._single([(g, _u(g)) for g in [*_UPPER, *_D, "hyphen"]])
        before = self._code_before()

        # What ends a chain in front of it: a second hyphen, and a group that is too long.
        d, c = _cls(_D), _cls([*_UPPER, *_D])
        rules = [f"sub hyphen' lookup {block} hyphen;",
                 _sub([c], [block], back=["hyphen"], ahead=[c] * 10)]
        for k in range(9):  # nine with a capital among them
            atoms = [c] * k + [upper] + [c] * (8 - k)
            rules.append(_sub(atoms[:1], [block], back=["hyphen"], ahead=atoms[1:]))
        self._lookup(rules)
        ninth = self._single([(g, f"{g}.k") for g in _D])
        self._lookup([_sub([d], [ninth], back=["hyphen", *[d] * 8])])

        def add(mark):
            return fea.multiple([(g, [g, mark]) for g in [*chars, "hyphen"]])

        add_q, add_qh = add(_Q), add(_QH)
        rules = [f"sub [{_H[0]} {_HS[0]} {_QH}] {cdh}' lookup {add_qh};",
                 f"sub [{_TC[0]} {_NS[0]} {_Q}] {cd}' lookup {add_q};",
                 f"ignore sub {before} {cd}';"]
        d = _cls(_D)
        more = _cls(_raw("$,"))
        rules.append(f"ignore sub {more} {d}' {' '.join([d] * 8)};")
        rules.append(f"sub {d}' lookup {add(_NS[0])} {' '.join([d] * 8)};")
        add_single, add_h = add(_HS[0]), add(_H[0])
        rules.append(f"sub {_cls(_D)}' lookup {add_single} hyphen;")
        for k in range(6):
            rules.append(f"sub {cd}' lookup {add_h} {' '.join([cd] * k + ['hyphen'])};")
        add_t = add(_TC[0])
        six = " ".join([_cls(_D)] * 6)
        for k in range(3):
            rules.append(f"sub {upper}' lookup {add_t} {' '.join([upper] * k + [six])};")
        self._lookup(rules)

        # -- the first pass, from left to right --
        def step(state, glyphs, mark, to):
            return f"sub {state} {glyphs} {mark}' by {to};"

        rules = []
        rules += [step(_TC[0], upper, _Q, _TC[1]), step(_TC[1], upper, _Q, _TC[2]),
                  step(_cls(_TC), _cls(_D), _Q, _TD[0])]
        rules += [step(a, _cls(_D), _Q, b) for a, b in zip(_TD, _TD[1:])]
        rules.append(step(_cls(_TD[5:]), upper, _Q, _TZ))
        rules += [step(a, _cls(_D), _Q, b) for a, b in zip(_NS, _NS[1:])]
        for states in (_H, _HS):
            for k, state in enumerate(states):
                rules += [step(state, upper, _QH, state), step(state, digit, _QH, state)]
                if k + 1 < len(states):
                    rules.append(step(state, "hyphen", _QH, states[k + 1]))
        self._lookup(rules)

        # -- the answer, from right to left --
        def back(states, verdicts):
            """A mark takes the answer of the mark behind it."""
            many = _cls(states)
            return [f"rsub {many}' {cdh} {v} by {v};" for v in verdicts]

        def answer(states, to, back_="", ahead=""):
            return f"rsub {back_}{_cls(states)}' {ahead}by {to};"

        first = [_Q, _QH, *_STATES1]
        rules = back(first, [_OK, _NO, _ANY, _CAP])
        codes = [_Q, _QH, *_TC, *_TD, _TZ, *_H, *_HS]
        # hyphen.u: a second hyphen, which ends a chain.
        after = _cls(_raw(string.ascii_letters + string.digits + "_-"))
        dot = _cls(_raw("./"))
        rules += [answer(codes, _NO, ahead=f"{after} "),
                  answer(codes, _NO, ahead=f"{dot} {self.alnum} "),
                  answer(codes, _NO, ahead=f"{' '.join(self._time())} ")]
        rules += [answer(_NS, _NO, ahead=f"{_cls(_raw(string.ascii_letters + string.digits + '_'))} "),
                  answer(_NS, _NO, ahead=f"{_cls(_raw('.,/-'))} {_cls(_raw(string.digits))} "),
                  answer(_NS[8:], _OK)]
        rules.append(answer([*_TD[5:], _TZ], _OK))
        rules.append(answer([*_H, *_HS], _NO, back_="hyphen "))
        rules.append(answer(_H[2:], _ANY))
        rules.append(answer([_H[1], *_HS[1:]], _CAP))
        rules.append(answer(first, _NO))
        self._lookup(rules)
        self.count_digits(cdh, upper, back)
        ok = self.fea.single([(g, f"{g}.T") for g in [*_UPPER, *_D, "hyphen"]]
                             + [(f"{d}.k", f"{d}.T") for d in _D])
        self._lookup([f"sub {cdh}' lookup {ok} {_OK};"])
        self.fea.lookup([f"sub {_cls(_ALL_MARKS)} by {detail_rules.REMOVED};"])

    def count_digits(self, cdh, upper, back):
        """The second pass, over a code with hyphens: five digits and a capital, or ten digits."""
        fea = self.fea
        self.fea.lookup([f"sub {_ANY} by {_J};", f"sub {_CAP} by {_JP};"])
        todo = f"[{_J} {_JP}]"
        rules = []

        def step(state, glyphs, to, marks_=todo):
            # A class by one glyph, which feaLib writes as one for one.
            for m in marks_.strip("[]").split():
                rules.append(f"sub {state} {glyphs} {m}' by {to};")

        d, ninth = _cls(_D), _cls(f"{g}.k" for g in _D)
        for k, state in enumerate(_BN):
            step(state, d, _BN[min(k + 1, 10)])
            step(state, upper, _BK[min(k, 5)])
            step(state, "hyphen", state)
            if k >= 8:
                step(state, ninth, _BL[min(k - 8, 1)])
        for k, state in enumerate(_BK):
            step(state, d, _BK[min(k + 1, 5)])
            step(state, f"[{upper[1:-1]} hyphen]", state)
        for k, state in enumerate(_BP):
            step(state, d, _BP[min(k + 1, 5)])
            step(state, upper, _BK[k])
            step(state, "hyphen", state)
        step(_cls(_BL), f"[{d[1:-1]} {ninth[1:-1]}]", _BL[1])
        for state in _BL:
            step(state, "hyphen", state)
        step(_cls(_BL), upper, _DEAD)
        step(_cls([*_BK, *_BP]), ninth, _DEAD)
        # The first mark of a chain: not one behind a mark that was left uncounted, which is
        # where a chain has ended.
        rules.append(f"ignore sub {todo} {cdh} {todo}';")
        rules.append(f"ignore sub {_DEAD} {cdh} {todo}';")
        for glyphs, mark, to in ((d, _J, _BN[1]), (upper, _J, _BK[0]), (d, _JP, _BP[1]),
                                 (upper, _JP, _BK[0])):
            rules.append(f"sub {glyphs} {mark}' by {to};")
        self._lookup(rules)
        second = [_J, _JP, *_STATES2]
        good = [_BK[5], _BN[10], _BL[1]]
        rules = back(second, [_OK, _NO])
        rules += [f"rsub {_cls(good)}' by {_OK};", f"rsub {_cls(second)}' by {_NO};"]
        self._lookup(rules)

    def clean(self):
        """Gives back what was taken out of play, and removes the marks of the chains."""
        rules = [f"sub {_u(g)} by {g};" for g in [*_ALPHA, *_D, "hyphen"]]
        rules += [f"sub {d}.k by {d};" for d in _D]
        self.fea.lookup(rules)
        hosts = [f for c in string.ascii_uppercase + string.digits + "-"
                 for f in (_name(c), f"{_name(c)}.T")]
        detail_rules.remove_helpers(self.fea, hosts)

    # -- toll-free ---------------------------------------------------------

    def toll_free(self):
        """A number behind a toll-free area code is given back, and its extension with it."""
        fea = self.fea
        seps = ["space", "hyphen", "period"]
        plain = self._single([(f"{g}.T", g) for g in [*_D, *seps, "parenleft", "parenright",
                                                      "one", "plus"]] + [(TOLL, "eight")])
        last = self._single([(f"{g}.T", _u(g)) for g in _D])
        # In front of the area code: "+1 (". A "(" only where the number has its ")".
        one, sep, plus = "one.T", _cls(f"{g}.T" for g in seps), "plus.T"
        area = [TOLL, _cls(f"{d}.T" for d in _D), _cls(f"{d}.T" for d in _D)]
        rules = []
        for prefix in ([plus, one, sep], [plus, one], [one, sep], [one], []):
            for paren in (["parenleft.T"], []):
                atoms = [*prefix, *paren]
                if not atoms:
                    continue
                ahead = [*area, "parenright.T"] if paren else [TOLL]
                if atoms[0] == one:  # "21 800-..." has no prefix
                    rules.append(_no(atoms, back=[self.alnum], ahead=ahead))
                rules.append(_sub(atoms, [plain] * len(atoms), ahead=ahead))
        self._lookup(rules)
        d = _cls(f"{g}.T" for g in _D)
        rules = []
        for body in _toll_bodies():
            body = [d if a.startswith("[") else a for a in body]  # .xp is .T by now
            atoms = [TOLL, d, d, *body]
            rules.append(_sub(atoms, [plain] * (len(atoms) - 1) + [last]))
        self._lookup(rules)
        # The extension, from the last digit on. It is given back step by step, as oracle._EXT
        # reads it: something else may be masked behind it (".5@" at the end of a line).
        letters = [x for c in "extnsio" for x in (c, c.upper())]
        signs = ["period", "space", "colon", "numbersign"]
        ext = ["comma", *signs, *_D, *letters]
        steps = [(_D, ["comma", "space", *_D]),
                 (["comma"], ["space", "x", "X", "e", "E"]),
                 (["space", "period", "colon", "numbersign"], [*signs, "x", "X", "e", "E", *_D]),
                 (letters, [*letters, *signs, *_D])]
        to_u = self._single([(f"{g}.T", _u(g)) for g in ext])
        rules = [f"sub {_cls(_u(g) for g in state)} {_cls(f'{g}.T' for g in to)}' "
                 f"lookup {to_u};" for state, to in steps]
        self._lookup(self._glued_ext(to_u) + rules)
        self.fea.lookup([f"sub {_u(g)} by {g};" for g in ext])

    def _glued_ext(self, to_u) -> list[str]:
        """An extension word with no space in front of it is one only with its digits: else it
        is the start of what else is masked there ("ext42X@" at the end of a line)."""
        last = [_cls(_u(d) for d in _D)]
        digit, sep = _cls(_raw(string.digits)), _cls(_raw(" .:#"))
        rules = []
        for word in ("x", "ext", "extension"):
            first, *rest = [_cls(_raw([c, c.upper()])) for c in word]
            tails = [[], [sep], [sep, sep]]
            if word != "x":
                tails.append([_cls(_raw(".")), sep, sep])
            for tail in tails:
                head = [*rest, *tail]
                rules.append(_no([first], back=last, ahead=[*head, *[digit] * 7]))
                for n in range(1, 7):
                    rules.append(_no([first], back=last, ahead=[*head, *[digit] * n, self.letters]))
                rules.append(_sub([first], [to_u], back=last, ahead=[*head, digit]))
        return rules


def build(fea) -> None:
    """Adds the lookups of this stage to `fea`."""
    stage = _Late(fea)
    stage.labelled()
    stage.trade()
    stage.pairs()
    stage.chains()
    stage.clean()
    stage.toll_free()
