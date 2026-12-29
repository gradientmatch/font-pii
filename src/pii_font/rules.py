"""Writes the OpenType feature (.fea) text. oracle.py defines what these rules must find.

Every kind tags its candidates with intermediate glyphs, accepts some of them as .T,
and removes its intermediate glyphs before the next kind starts.
"""
import string

from pii_font import detail_rules, label_rules, late_rules, oracle

_DIGIT_NAMES = "zero one two three four five six seven eight nine".split()
_NAMES = {
    " ": "space", "#": "numbersign", "%": "percent", "(": "parenleft",
    ")": "parenright", "+": "plus", "-": "hyphen", ".": "period",
    ":": "colon", "@": "at", "_": "underscore", ",": "comma", "/": "slash",
    "'": "quotesingle", "\u2019": "quoteright",
    "!": "exclam", '"': "quotedbl", "$": "dollar", "&": "ampersand", "*": "asterisk",
    ";": "semicolon", "<": "less", "=": "equal", ">": "greater", "?": "question",
    "[": "bracketleft", "\\": "backslash", "]": "bracketright", "^": "asciicircum",
    "`": "grave", "{": "braceleft", "|": "bar", "}": "braceright", "~": "asciitilde",
}
_NAMES.update({c: c for c in string.ascii_letters})
_NAMES.update(dict(zip(string.digits, _DIGIT_NAMES)))


def name(char: str) -> str:
    return _NAMES[char]


D = _DIGIT_NAMES
LETTERS = list(string.ascii_letters)
ALNUM = LETTERS + D
# Characters that have a detected (.T) glyph, and those that have a candidate (.c) glyph.
# A password can hold any of these.
T_GLYPHS = ALNUM + [name(c) for c in "._%+-@() :,#/'\u2019!\"$&*;<=>?[\\]^`{|}~"]
C_GLYPHS = ALNUM + [name(c) for c in ".-@+() _%"]
# Line edges: what the start-of-text rules found (.h), and the glyphs that can be in it.
H_GLYPHS = _DIGIT_NAMES + ["space", "hyphen", "parenleft", "parenright"]
# Line edges: the last glyph of the text (.e), and a possible address tail (.k).
E_GLYPHS = ALNUM + [name(c) for c in ".-@ "]
K_GLYPHS = ALNUM + [name(c) for c in ".-@"]
M_GLYPHS = ALNUM + [name(c) for c in "._%+-"]  # its local part, once the @ is found
STATES = range(10)

# Every glyph the rules need besides the base font's.
INTERMEDIATE = (
    ["colon.xm", "hyphen.xm", "period.xm"]
    + [f"{g}.c" for g in C_GLYPHS]
    + [f"{d}.a" for d in D]
    + [f"{d}.b" for d in D]
    + [f"{d}.s{k}" for d in D for k in STATES]
    + [f"{g}.e" for g in E_GLYPHS]
    + [f"{g}.k" for g in K_GLYPHS]
    + [f"{g}.m" for g in M_GLYPHS]
    + [f"{g}.h" for g in H_GLYPHS]
    + ["period.x"]  # a dot that ends the search for an unfinished address
    # Phone extensions: the last digit of a number, the word glued to it, the first digit of
    # an extension and the digits accepted behind it.
    + [f"{d}.{x}" for d in D for x in ("xp", "xq", "xr")]
    + [f"{c}.xt" for c in "eExX"]
    + ["comma.xp", "space.xp"]
    + [f"{c}.xw" for c in "eExX"]
)


def _cls(glyphs, suffix="") -> str:
    return "[" + " ".join(g + suffix for g in glyphs) + "]"


def _marked(atoms, lookups) -> str:
    """A context rule body in which every atom is input with its own lookup."""
    return " ".join(f"{a}' lookup {l}" for a, l in zip(atoms, lookups))


def _ignore(atoms, back=(), ahead=()) -> str:
    # Only the first glyph is marked. A matching ignore rule moves the lookup past its
    # input, so marking more would hide candidates that start inside the rejected one.
    words = [*back, atoms[0] + "'", *atoms[1:], *ahead]
    return f"ignore sub {' '.join(words)};"


def _bounded(atoms, left=True) -> list[str]:
    """Ignore rules for 'not next to ALNUM'."""
    rules = [_ignore(atoms, ahead=["@ALNUM"])]
    if left:
        rules.append(_ignore(atoms, back=["@ALNUM"]))
    return rules


def _lookup(tag, rules) -> str:
    body = "\n".join("    " + r for r in rules)
    return f"  lookup {tag} {{\n{body}\n  }} {tag};"


def _single(tag, pairs) -> str:
    body = " ".join(f"sub {a} by {b};" for a, b in pairs)
    return f"lookup {tag} {{ {body} }} {tag};"


def _groups(sizes, sep=None) -> list[str]:
    """Digit positions of a grouped number; 'S' marks a separator."""
    atoms = []
    for i, size in enumerate(sizes):
        if sep and i:
            atoms.append(sep)
        atoms += ["@D"] * size
    return atoms


# -- shared helper lookups, only called from context rules ---------------------

def _helpers() -> list[str]:
    out = [
        _single("toC", [(g, f"{g}.c") for g in C_GLYPHS]
                + [(f"{g}.e", f"{g}.c") for g in E_GLYPHS if g in C_GLYPHS]
                + [(f"{g}.k", f"{g}.c") for g in K_GLYPHS]
                + [(f"{g}.m", f"{g}.c") for g in M_GLYPHS]
                + [(f"{g}.h", f"{g}.c") for g in H_GLYPHS]),
        _single("toH", [(g, f"{g}.h") for g in H_GLYPHS]
                + [(f"{d}.{x}", f"{d}.h") for d in D for x in "ab"]
                + [(f"{g}.c", f"{g}.h") for g in _PHONE_SEPS if g in H_GLYPHS]),
        _single("toE", [(g, f"{g}.e") for g in E_GLYPHS]
                + [(f"{g}.k", f"{g}.e") for g in K_GLYPHS]),
        _single("toK", [(g, f"{g}.k") for g in K_GLYPHS]),
        _single("toX", [("period", "period.x")]),
        _single("toWeb", [("period.c", "period.x")]),
        _single("fromC", [(f"{g}.c", g) for g in ALNUM + ["underscore"]]),
        _single("toT", [(g, f"{g}.T") for g in T_GLYPHS]
                + [(f"{c}.xt", f"{c}.T") for c in "eExX"]
                + [(f"{g}.c", f"{g}.T") for g in ALNUM]),
        _single("toA", [(d, f"{d}.a") for d in D]),
        _single("toB", [(d, f"{d}.b") for d in D]),
        _single("toXT", [(c, f"{c}.xt") for c in "eExX"]),
        _single("toXE", [(g, f"{c}.c") for c in "xXtTnN"
                         for g in ([c, f"{c}.xt"] if c in "xX" else [c])]),
        _single("toXM", [(x, f"{x}.xm") for x in ("colon", "hyphen", "period")]),
    ]
    out += [_single(f"to{x.upper()}", [(d, f"{d}.{x}") for d in D]) for x in ("xp", "xq")]
    out.append(_single("toXW", [(g, f"{c}.xw") for c in "eExX" for g in (c, f"{c}.xt")]
                       + [(f"{c}.c", f"{c}.xw") for c in "xX"]))
    out.append(_single("toXPgap", [("comma", "comma.xp"), ("space", "space.xp")]))
    out.append(_single("toXR", [(g, f"{d}.xr") for d in D for g in (d, f"{d}.xq")]))
    for k in range(1, 9):
        out.append(_single(f"count{k}", [(d, f"{d}.s{k}") for d in D]))
    for k in STATES:
        pairs = []
        for value, d in enumerate(D):
            doubled = value * 2 - 9 if value > 4 else value * 2
            pairs.append((f"{d}.a", f"{d}.s{(k + value) % 10}"))
            pairs.append((f"{d}.b", f"{d}.s{(k + doubled) % 10}"))
        out.append(_single(f"add{k}", pairs))
    out += [_single(n, [pair]) for n, pair in _TOLL_HELPERS.items()]
    out.append(_single(
        "acceptT",
        [(f"{d}.s{k}", f"{d}.T") for d in D for k in STATES]
        + [("space.c", "space.T"), ("hyphen.c", "hyphen.T")],
    ))
    return out


# -- email ---------------------------------------------------------------------

def _email() -> list[str]:
    dom = ALNUM + ["period", "hyphen"]
    local = ALNUM + ["period", "underscore", "percent", "plus", "hyphen"]
    dom_c = _cls(dom, ".c")
    dom_t = _cls(dom, ".T")
    after_at = _cls(["at.c"] + [g + ".c" for g in dom])
    return [
        _lookup("email_tag", [
            "sub @LOCAL at' lookup toC @ALNUM;",
            f"sub {after_at} @ALNUM' lookup toC;",
            f"sub {after_at} [period hyphen]' lookup toC @ALNUM;",
        ]),
        _lookup("email_dot", [
            f"sub period.c' {_cls(LETTERS, '.c')} {_cls(LETTERS, '.c')} by period.T;",
        ]),
        _lookup("email_to_at", [
            f"rsub {_cls(dom + ['at'], '.c')}' {dom_t} by {_cls(dom + ['at'], '.T')};",
        ]),
        _lookup("email_to_end", [
            f"sub {_cls(['at.T'] + [g + '.T' for g in dom])} {dom_c}' by {dom_t};",
        ]),
        _lookup("email_local", [
            f"rsub {_cls(local)}' {_cls(['at.T'] + [g + '.T' for g in local])} by {_cls(local, '.T')};",
        ]),
        _lookup("email_clean", [f"sub {_cls(dom + ['at'], '.c')} by {_cls(dom + ['at'])};"]),
    ]


# -- codes that carry their label ------------------------------------------------

def _codes() -> list[str]:
    """"MRN-304417": a prefix in capitals, maybe "_", "-" or "-" and a capital, and 5 to 12
    digits. The prefix is tagged .c at a boundary; the digits are counted behind it, accepted
    (.a) and spread; then the accepted part is read backwards to the start of the prefix. The
    marker behind the last digit is for the list that may follow (label_rules.py)."""
    prefixes = [p for words in oracle.PREFIXES.values() for p in words.split()]
    upper = list(string.ascii_uppercase)
    up = _cls(upper)
    tag = []
    for prefix in prefixes:
        tag.append(_ignore(list(prefix), back=["@ALNUM"]))
        tag.append(f"sub {_marked(prefix, ['toC'] * len(prefix))} [hyphen underscore @D];")
    last = _cls(sorted({p[-1] for p in prefixes}), ".c")
    five = " ".join(["@D"] * 4)
    start = [f"sub {last} {sep}@D' lookup toC {five};"
             for sep in ("", "[hyphen underscore] ", f"hyphen {up} ")]
    first = _cls(D, ".c")
    bound = [_ignore([first, *["@D"] * (n - 1), _cls(string.ascii_letters)]) for n in range(5, 13)]
    bound += [_ignore([first, *["@D"] * 12]), f"sub {first}' lookup codeA;"]
    tagged = _cls(upper, ".c")
    back = [
        f"rsub {up}' @A by {_cls(upper, '.k')};",
        f"rsub [hyphen underscore]' [@A {' '.join(f'{c}.k' for c in upper)}] "
        "by [hyphen.c underscore.c];",
        f"rsub {tagged}' [@A hyphen.c underscore.c {' '.join(f'{c}.T' for c in upper)}] "
        f"by {_cls(upper, '.T')};",
    ]
    clean = [f"sub @A by {_cls(D, '.T')};",
             f"sub {_cls(upper, '.k')} by {_cls(upper, '.T')};",
             f"sub {tagged} by {up};", f"sub {first} by @D;",
             "sub hyphen.c by hyphen.T;", "sub underscore.c by underscore.T;"]
    return [
        _lookup("code_tag", tag),
        _lookup("code_start", start),
        _lookup("code_bound", bound),
        _lookup("code_spread", ["sub @A @D' lookup toA;"]),
        _lookup("code_back", back),
        _lookup("code_list", ["sub @A' lookup codeList [comma semicolon space];"]),
        _lookup("code_clean", clean),
    ]


def _code_helpers() -> list[str]:
    return [_single("codeA", [(f"{d}.c", f"{d}.a") for d in D]),
            _single("codeList", [(f"{d}.a", f"{d}.a {label_rules.LIST}") for d in D])]


# -- international phone -------------------------------------------------------

_PHONE_SEPS = ["space", "hyphen", "period", "parenleft", "parenright"]


def _international() -> list[str]:
    s29 = D[2:]
    count = [f"sub plus {_cls(s29)}' lookup count1;"]
    for k in range(1, 9):
        state = f"@S{k}"
        for between in ("", "@PSEP ", "space parenleft ", "parenright space ",
                        "parenright hyphen "):
            count.append(f"sub {state} {between}@D' lookup count{min(k + 1, 8)};")

    # A digit with count 8 marks its run as accepted (.a). The reverse lookup then
    # carries that back to the plus sign.
    before = "[@S1 @S2 @S3 @S4 @S5 @S6 @S7 @A]"
    acc = _cls([f"{d}.a" for d in D] + [f"{s}.c" for s in _PHONE_SEPS])
    states = [f"{d}.s{k}" for k in range(1, 8) for d in D]
    back = [f"rsub {_cls(states)}' {acc} by {_cls([f'{d}.a' for _ in range(1, 8) for d in D])};"]
    back += [f"rsub {before} {s}' @A by {s}.c;" for s in _PHONE_SEPS]
    back += [
        f"rsub {before} space parenleft' @A by parenleft.c;",
        f"rsub {before} space' parenleft.c by space.c;",
        f"rsub {before} parenright' [space.c hyphen.c] by parenright.c;",
        f"rsub {before} parenright space' @A by space.c;",
        f"rsub {before} parenright hyphen' @A by hyphen.c;",
        "rsub plus' @A by plus.c;",
    ]

    clean = [f"sub @A by {_cls(D, '.T')};"]
    clean += [f"sub {s}.c by {s}.T;" for s in _PHONE_SEPS + ["plus"]]
    clean += [f"sub @S{k} by @D;" for k in range(1, 8)]
    return [
        _lookup("intl_count", count),
        _lookup("intl_full", [f"sub @S8 by {_cls(D, '.a')};"]),
        _lookup("intl_back", back),
        _lookup("intl_clean", clean),
    ]


# -- North American phone ------------------------------------------------------

_TICKET_WORDS = ("ticket claim order citation dossier case invoice reference ref confirmation "
                 "booking tracking file").split()


def _ticket() -> tuple[list[str], str, str]:
    """Ten digits behind a ticket word are no phone number. The last letter of the word is
    marked, then that of "no" or "number" behind it, then the first digit, which the phone
    rules do not know; one lookup afterwards takes all marks off."""
    gap = "[space numbersign colon period]"
    letters = "abcdefghijklmnopqrstuvwxyz"
    letter = _cls([g for c in letters for g in (c, c.upper())])
    spell = lambda word: [f"[{c} {c.upper()}]" for c in word]
    ends = sorted({w[-1] for w in _TICKET_WORDS})
    marked = _cls([g for c in ends for g in (c, c.upper())], ".k")
    # "casecase": the first word's mark is a letter too.
    letter = _cls([g for c in letters for g in (c, c.upper())]
                  + [f"{g}.k" for c in ends for g in (c, c.upper())])
    words = []
    for word in _TICKET_WORDS:
        *front, last = spell(word)
        if word == "ref":  # not the start of "reference"
            words.append(_ignore([last], back=front, ahead=["[e E]"]))
        words += [_ignore([last], back=[letter, *front]),
                  f"sub {' '.join(front)} {last}' lookup toK;"]
    behind = []
    for word in ("no", "number"):
        *front, last = spell(word)
        behind += [f"sub {' '.join([marked, *[gap] * n, *front])} {last}' lookup toC;"
                   for n in range(4)]
    # "no" and "number" leave a mark of their own, which no further "no" follows.
    pairs = [(f"{g}{x}", g) for chars, x in ((ends, ".k"), ("or", ".c"))
             for c in chars for g in (c, c.upper())]
    marked = _cls(a for a, _ in pairs)
    digits = []
    for n in range(1, 4):  # glued to a letter, digits are no phone number anyway
        atoms = ["@D"] * 10
        back = [marked, *[gap] * n]
        digits += [_ignore(atoms, back=back, ahead=["@ALNUM"]),
                   f"sub {' '.join(back)} @D' lookup toB {' '.join(atoms[1:])};"]
    unmark = _single("ticket_off", pairs + [(f"{d}.b", d) for d in D])
    return [_lookup("ticket_word", words), _lookup("ticket_no", behind),
            _lookup("ticket_digits", digits)], unmark, " ".join(a for a, _ in pairs)


# The one for one lookups of the toll-free rules.
_TOLL_HELPERS = {"tollTag": ("eight.T", late_rules.TOLL_TAG),
                 "tollFound": (late_rules.TOLL_TAG, late_rules.TOLL)}


def _helper_name(pairs) -> str:
    return next(n for n, pair in _TOLL_HELPERS.items() if [pair] == pairs)


def _north_american() -> list[str]:
    x = _cls(D[2:])
    area = [x, "@D", "@D"]
    last = ["@D"] * 4
    paren = ["parenleft", *area, "parenright"]
    bodies = [
        [*paren, "space", *area, "hyphen", *last],
        [*paren, *area, "hyphen", *last],
        [*area, "hyphen", *area, "hyphen", *last],
        [*area, "period", *area, "period", *last],
        [*area, "space", *area, "space", *last],
        [*area, *area, *last],
    ]
    # "871.224.7473x307": the word of an extension, glued to the number, is no letter here.
    glued = [f"sub @D [x X]' lookup toXT {' '.join(['@XSEP'] * n)} @D;" for n in range(3)]
    for word in ("ext", "extension"):
        rest = [f"[{c} {c.upper()}]" for c in word[1:]]
        for tail in ([], ["@XSEP"], ["@XSEP"] * 2, ["period", "@XSEP", "@XSEP"]):
            glued.append(f"sub @D [e E]' lookup toXT {' '.join([*rest, *tail])} @D;")

    seps = "[space hyphen period]"
    prefixes = [[], ["one"], ["one", seps], ["plus", "one"], ["plus", "one", seps]]
    ignores, subs = [], []
    mark, unmark, marked = _ticket()
    for prefix in prefixes:
        for body in bodies:
            atoms = prefix + body
            ignores.append(_ignore(atoms, ahead=["@ALNUM"]))
            if atoms[0] not in ("plus", "parenleft"):
                ignores.append(_ignore(atoms, back=[f"[@ALNUM x.xt X.xt {marked}]"]))
            lookups = ["toT"] * (len(atoms) - 1) + ["toXP"]
            subs.append(f"sub {_marked(atoms, lookups)};")
    # A toll-free number is marked here, where its last digit (.xp) says that it is a phone.
    toll = late_rules.toll_tags(lambda pairs: _helper_name(pairs))
    return [_lookup("ext_glued", glued), *mark, _lookup("nanp", ignores + subs), unmark,
            *[_lookup(f"toll{i}", r) for i, r in enumerate(toll)], *_extension()]


def _extension() -> list[str]:
    """", ext. 22" behind a North American number, whose last digit is .xp.

    Every lookup starts at a glyph that only a matched number leads to (.xp, then .c and .xr),
    so that text without one costs next to nothing.
    """
    # The number's last digit, or a comma or space behind it.
    last = _cls([*(f"{d}.xp" for d in D), "comma.xp", "space.xp"])
    words = {"x": ["x"], "ext": ["e", "x", "t"], "extension": list("extension")}
    # The word's last letter, straight behind the number, is tagged .c.
    ends = []
    for word, letters in reversed(words.items()):  # "extension" before "ext"
        atoms = [f"[{c} {c.upper()}]" for c in letters]
        if word == "x":
            atoms = ["[x X x.xt X.xt]"]
        else:
            atoms[0] = "[e E e.xt E.xt]"
        ends.append(f"sub {last}' {' '.join(f'{a}\'' for a in atoms[:-1])} "
                    f"{atoms[-1]}' lookup toXE;")
    start = "[x X x.xt X.xt e E e.xt E.xt]"
    end = "[x.c X.c t.c T.c n.c N.c]"
    # The first digit of one to six digits that follow the word.
    first = []
    for seps in ([], ["@XSEP"], ["@XSEP", "@XSEP"], ["period", "@XSEP", "@XSEP"]):
        head = [end, *seps]
        marked = " ".join(f"{a}'" for a in head)
        for n in range(6, 0, -1):
            atoms = ["@D"] * n
            first.append(_ignore([*head, *atoms], ahead=["@ALNUM"]))
            first.append(f"sub {marked} @D' lookup toXQ {' '.join(atoms[1:])};")
    found = []
    x_end = "[x X x.xt X.xt x.c X.c]"
    for word, letters in words.items():
        atoms = [f"[{c} {c.upper()}]" for c in letters]
        if word == "x":
            atoms = [x_end]
        else:
            atoms[0] = "[e E e.xt E.xt]"
            c = letters[-1]
            atoms[-1] = f"[{c} {c.upper()} {c}.c {c.upper()}.c]"
        tails = [[], ["@XSEP"], ["@XSEP"] * 2]
        if word != "x":
            tails.append(["period", "@XSEP", "@XSEP"])
        for tail in tails:
            body = [*atoms, *tail]
            marked = _marked(body, ["toXW"] + ["toT"] * (len(body) - 1))
            found.append(f"sub {last} {marked} {_cls(D, '.xq')}' lookup toXR;")
    xr = _cls(D, ".xr")
    rest = [f"sub {xr}' {' '.join(['@D\' lookup toXR'] * n)};" for n in range(5, 0, -1)]
    xw = " ".join(f"{c}.xw" for c in "eExX")
    return [
        # Only in front of a word's first letter: a rule that matches also forbids the
        # browser to break there without shaping again.
        _lookup("ext_gap", [
            f"sub {_cls(D, '.xp')}' comma' lookup toXPgap space' lookup toXPgap {start};",
            f"sub {_cls(D, '.xp')}' comma' lookup toXPgap {start};",
            f"sub {_cls(D, '.xp')}' space' lookup toXPgap {start};"]),
        _lookup("ext_end", ends),
        _lookup("ext_first", first),
        _lookup("ext_found", found),
        _lookup("ext_rest", rest),
        # The space and comma in front of an accepted word belong to it.
        _lookup("ext_back", [
            f"rsub space.xp' [{xw}] by space.T;",
            f"rsub comma.xp' [{xw} space.T] by comma.T;",
        ]),
        _lookup("ext_clean", [f"sub {_cls(D, f'.{x}')} by {_cls(D, '.T')};" for x in ("xp", "xr")]
                + [f"sub {_cls(D, '.xq')} by @D;"]
                + [f"sub {c}.xt by {c};" for c in "eExX"]
                + [f"sub {c}.c by {c};" for c in "xXtTnN"]
                + [f"sub {c}.xw by {c}.T;" for c in "eExX"]
                + ["sub comma.xp by comma;", "sub space.xp by space;"]),
    ]


# -- numbers: card, SSN, SIN ---------------------------------------------------

def _tag(atoms, doubled_parity) -> str:
    """Tag a candidate: separators .c, digits .a, or .b if doubled in the Luhn sum."""
    lookups, index = [], 0
    for atom in atoms:
        if atom in ("space", "hyphen"):
            lookups.append("toC")
        else:
            lookups.append("toB" if index % 2 == doubled_parity else "toA")
            index += 1
    return f"sub {_marked(atoms, lookups)};"


def _luhn(tag) -> str:
    rules = []
    for k in STATES:
        rules.append(f"sub @S{k} [space.c hyphen.c] [@A @B]' lookup add{k};")
        rules.append(f"sub @S{k} [@A @B]' lookup add{k};")
    rules.append("sub [@A @B]' lookup add0;")
    return _lookup(tag, rules)


def _accept_atoms(sizes, sep=False, last="@S0") -> list[str]:
    atoms = _groups(sizes, "[space.c hyphen.c]" if sep else None)
    end = len(atoms) - 1
    return [(last if i == end else "@SALL") if a == "@D" else a for i, a in enumerate(atoms)]


def _accept_rule(sizes, sep=False, last="@S0") -> str:
    atoms = _accept_atoms(sizes, sep, last)
    return f"sub {_marked(atoms, ['acceptT'] * len(atoms))};"


def _any_checksum(sizes) -> list[str]:
    """A number in card groups is a card also when the checksum fails, unless the groups go on."""
    atoms = _accept_atoms(sizes, sep=True, last="@SALL")
    more = ["[space hyphen space.c hyphen.c]", "[@D @A @B @SALL]"]
    return [_ignore(atoms, ahead=more), _accept_rule(sizes, sep=True, last="@SALL")]


def _state_clean(tag) -> str:
    rules = [f"sub @S{k} by @D;" for k in STATES]
    rules += ["sub space.c by space;", "sub hyphen.c by hyphen;"]
    return _lookup(tag, rules)


def _card() -> list[str]:
    def digits(chars):
        return _cls([name(c) for c in chars])

    heads16 = [
        ["four", "@D", "@D", "@D"],
        ["five", digits("12345"), "@D", "@D"],
        ["two", digits("234567"), "@D", "@D"],
        ["three", "five", "@D", "@D"],
        ["six", "zero", "one", "one"],
        ["six", digits("25"), "@D", "@D"],  # 62 and 65
    ]
    # Whole numbers only; the line-edge rules keep their own, shorter list.
    heads16 += [["six", "four", digits("456789"), "@D"]]
    head15 = ["three", digits("47"), "@D", "@D"]
    heads14 = [["three", "zero", digits("012345"), "@D"], ["three", digits("689"), "@D", "@D"]]
    # An IMEI without hyphens: 15 digits with these heads and the same checksum. Behind the
    # cards, so that 16 digits that start with 35 are still a card.
    imei = [[*head, *["@D"] * 13] for head in
            (["zero", "one"], ["three", "five"], ["eight", "six"])]
    ignores, subs = [], []
    for sep in (None, "space", "hyphen"):
        # 16 digits: the 1st, 3rd, ... are doubled; 15 digits: the 2nd, 4th, ...
        shapes = [(head + _groups([4, 4, 4, 4], sep)[4:], 0) for head in heads16]
        shapes.append((head15 + _groups([4, 6, 5], sep)[4:], 1))
        shapes += [(head + _groups([4, 6, 4], sep)[4:], 0) for head in heads14]
        for atoms, parity in shapes:
            ignores += _bounded(atoms, left=False)
            subs.append(_tag(atoms, parity))
    # No card starts behind a letter or digit: said once for every shape. Most digits of a
    # number are done with at this rule.
    ignores.insert(0, "ignore sub @ALNUM @D';")
    for atoms in imei:
        subs += [*_bounded(atoms, left=False), _tag(atoms, 1)]

    plain15 = ["@SALL"] * 15
    accept = [
        _accept_rule([4, 4, 4, 4]),
        _accept_rule([4, 4, 4, 4], sep=True),
        # Do not accept the first 15 digits of a longer candidate.
        _ignore(plain15, ahead=["@SALL"]),
        _accept_rule([4, 6, 5]),
        _accept_rule([4, 6, 5], sep=True),
        *_any_checksum([4, 4, 4, 4]),
        *_any_checksum([4, 6, 5]),
        # Nor the first 14.
        _ignore(["@SALL"] * 14, ahead=["@SALL"]),
        _ignore(_accept_atoms([4, 6, 4], True, "@SALL"), ahead=["@SALL"]),
        _accept_rule([4, 6, 4]),
        _accept_rule([4, 6, 4], sep=True),
        *_any_checksum([4, 6, 4]),
    ]
    return [
        _lookup("card_tag", ignores + subs),
        _luhn("card_luhn"),
        _lookup("card_accept", accept),
        _state_clean("card_clean"),
    ]


def _identifier(sizes, tag_rule) -> list[str]:
    """Rules for the grouped form. Nine digits behind a label are a labelled value."""
    ignores, subs = [], []
    for sep in ("space", "hyphen"):
        atoms = _groups(sizes, sep)
        ignores += _bounded(atoms)
        subs.append(tag_rule(atoms))
    return ignores + subs


def _ssn() -> list[str]:
    def detect(atoms):
        return f"sub {_marked(atoms, ['toT'] * len(atoms))};"

    # Round 10: the same number with spaced hyphens.
    spaced = ["@D"] * 3 + ["space", "hyphen", "space"] + ["@D"] * 2 + ["space", "hyphen", "space"]
    spaced += ["@D"] * 4
    return [_lookup("ssn", [*_identifier([3, 2, 4], detect), *_bounded(spaced), detect(spaced)])]


def _sin() -> list[str]:
    rules = _identifier([3, 3, 3], lambda atoms: _tag(atoms, 1))
    return [
        _lookup("sin_tag", rules),
        _luhn("sin_luhn"),
        _lookup("sin_accept", [_accept_rule([3, 3, 3]), _accept_rule([3, 3, 3], sep=True)]),
        _state_clean("sin_clean"),
    ]


# -- numbers that explain themselves ---------------------------------------------

def _explicit(atoms, back=(), ahead=()) -> str:
    return " ".join(["sub", *back, _marked(atoms, ["toT"] * len(atoms)), *ahead]) + ";"


def _whole(atoms) -> list[str]:
    """Ignore rules for a letter or digit on either side."""
    return [_ignore(atoms, ahead=["@ALNUM"]), _ignore(atoms, back=["@ALNUM"])]


def _mac() -> list[str]:
    """The rules start at the first separator, so that a letter or digit is not tried at all."""
    hexes = _cls(D + list("abcdefABCDEF"))
    rules = []
    for sep in ("colon", "hyphen"):
        atoms = [hexes, hexes]
        for _ in range(5):
            atoms += [sep, hexes, hexes]
        digits = [sep if a == sep else "@D" for a in atoms]
        head, body = atoms[:2], atoms[2:]
        rules += [
            _ignore(body, back=head, ahead=["@ALNUM"]),
            _ignore(body, back=["@ALNUM", *head]),
            _ignore(body, back=[hexes, "[colon hyphen]", *head]),
            _ignore(body, back=head, ahead=["[colon hyphen]", hexes]),
            _ignore(digits[2:], back=digits[:2]),
            " ".join(["sub", *head, _marked(body, ["toXM" if i == 0 else "toT"
                                                  for i in range(len(body))])]) + ";",
        ]
    seps = "[colon.xm hyphen.xm]"
    done = _cls([g for d in D for g in (f"{d}.T",)] + [f"{c}.T" for c in "abcdefABCDEF"])
    plain = D + list("abcdefABCDEF")
    taken = _cls(f"{g}.T" for g in plain)
    two = [f"rsub {_cls(plain)}' {done} {seps} by {taken};"]
    one = [f"rsub {_cls(plain)}' {seps} by {taken};"]
    return [
        _lookup("mac", rules),
        # The two digits in front of the first separator.
        _lookup("mac_back", one + two),
        *_mac_dotted(),
    ]


def _mac_dotted() -> list[str]:
    """"0a1b.2c3d.4e5f", all capitals or all small, with a letter and a digit. The rules start
    at the first dot."""
    rules = []
    for case in ("abcdef", "ABCDEF"):
        hexes = _cls(D + list(case))
        head = [hexes] * 4
        body = ["period", *head, "period", *head]
        every = _cls(D + list("abcdefABCDEF"))
        rules += [
            _ignore(body, back=head, ahead=["@ALNUM"]),
            _ignore(body, back=["@ALNUM", *head]),
            _ignore(body, back=[every, "period", *head]),
            _ignore(body, back=head, ahead=["period", every]),
        ]
        for one in ("@D", _cls(case)):  # digits only, letters only
            only = [a if a == "period" else one for a in body]
            rules.append(_ignore(only, back=[one] * 4))
        rules.append(" ".join(["sub", *head, _marked(body, ["toXM" if i == 0 else "toT"
                                                            for i in range(len(body))])]) + ";")
    # The four in front of the first dot.
    plain = D + list("abcdefABCDEF")
    done, taken = _cls(f"{g}.T" for g in plain), _cls(f"{g}.T" for g in plain)
    back = [f"rsub {_cls(plain)}' {' '.join([done] * n)} period.xm by {taken};" for n in range(4)]
    return [_lookup("mac_dot", rules), _lookup("mac_dot_back", back)]


def _grouped(first, sep, *sizes) -> list[str]:
    """`first` glued to the first group of digits, the others behind `sep`."""
    return [first, *_groups(list(sizes), sep)]


def _inner_tagged(atoms) -> list[str]:
    """Inside a number a letter or digit behind a separator may carry the tag of a number that
    could start there: both forms match."""
    seps = ("space", "hyphen", "[space hyphen]")

    def both(before, atom):
        if before not in seps:
            return atom
        if atom == "@D":
            return "@DC"
        if not atom.startswith("["):
            return atom
        glyphs = atom[1:-1].split()
        return _cls([*glyphs, *(f"{g}.c" for g in glyphs if g in ALNUM)])

    return [atoms[0], *map(both, atoms, atoms[1:])]


def _numbers_with_a_form() -> list[str]:
    """VINs, Medicare numbers, Canadian business numbers and the health numbers of round 3.

    A first lookup tags the first glyph of what could be one, and the rules start there: a
    letter or digit is then tried against a few rules instead of all of them.
    """
    letters = [c for c in string.ascii_uppercase if c not in "IOQ"]
    char, letter = _cls(letters + D), _cls(letters)
    upper = _cls(string.ascii_uppercase)
    either = _cls(list(string.ascii_uppercase) + D)
    vin = [char] * 12 + ["@D"] * 5
    medicare = [_cls(D[1:]), upper, either, "@D", "hyphen", upper, either, "@D", "hyphen",
                upper, upper, "@D", "@D"]
    business = [["@D"] * 9 + gap + ["[R]", "[T C P M R Z]"] + ["@D"] * 4
                for gap in ([], ["space"])]
    mbi = _cls(c for c in string.ascii_uppercase if c not in "SLOIBZ")
    mbi_either = _cls([c for c in string.ascii_uppercase if c not in "SLOIBZ"] + D)
    plain_medicare = [_cls(D[1:]), mbi, mbi_either, "@D", mbi, mbi_either, "@D", mbi, mbi,
                      "@D", "@D"]
    # Quebec: four capitals, two digits of the year, a month, a day and two more digits.
    months = [(_cls(["zero", "five"]), _cls(D[1:])), (_cls(["one", "six"]), _cls(D[:3]))]
    days = [("zero", _cls(D[1:])), (_cls(["one", "two"]), "@D"), ("three", _cls(D[:2]))]
    quebec = [[upper] * 4 + gap + ["@D", "@D", *month] + gap + [*day, "@D", "@D"]
              for gap in (["space"], []) for month in months for day in days]
    # Driver's licences: Ontario's capital and 14 digits, Quebec's capital and 12.
    licences = [[upper, *["@D"] * 14], [upper, *["@D"] * 12],
                *(_grouped(upper, sep, 4, 5, 5) for sep in ("space", "hyphen")),
                _grouped(upper, "hyphen", 4, 6, 2)]
    imei = ["@D", "@D", "hyphen", *["@D"] * 6, "hyphen", *["@D"] * 6, "hyphen", "@D"]
    starts = [*string.ascii_uppercase, *D]
    # No letter or digit in front, also not one that has a tag.
    behind = _cls([*ALNUM, *(f"{g}.c" for g in ALNUM)])
    tag = [f"ignore sub {behind} {_cls(starts)}';"]
    # A tag only has to be rare: the rules below look at the whole of it.
    tag += [f"sub {atoms[0]}' lookup toC {' '.join(atoms[1:])};"
            for atoms in (vin, medicare[:5], ["@D"] * 9, plain_medicare[:5],
                          [upper] * 4 + ["[space @D]"], [upper] + ["@D"] * 4, imei[:5],
                          [_cls(D[1:]), "@D", "@D", "@D", "[space hyphen]", "@D", "@D", "@D",
                           "[space hyphen]"],
                          ["@D"] * 5 + ["hyphen"], ["R", "R"], ["R", "period", "R"])]

    def tagged(atoms):
        first = {"@D": D, char: letters + D, letter: letters, upper: string.ascii_uppercase,
                 _cls(D[1:]): D[1:], "R": "R"}[atoms[0]]
        return [_cls(f"{g}.c" for g in first), *atoms[1:]]

    rules = [_ignore(tagged(vin), ahead=["@ALNUM"]), _ignore(tagged(["@D"] * 17))]
    # At least two letters: not twelve characters with only one.
    rules += [_ignore(tagged(["@D"] * i + [letter] + ["@D"] * (16 - i))) for i in range(12)]
    rules.append(_explicit(tagged(vin)))
    for atoms in (medicare, *business):
        atoms = _inner_tagged(tagged(atoms))  # "123456789 RR 0001": "RR" may be a rural route
        rules += [_ignore(atoms, ahead=["@ALNUM"]), _explicit(atoms)]
    # A lookup of their own: their classes overlap those above, which makes the file larger.
    more = []
    for atoms in (plain_medicare, *quebec, *licences, imei):
        atoms = _inner_tagged(tagged(atoms))
        more += [_ignore(atoms, ahead=["@ALNUM"]), _explicit(atoms)]
    return [_lookup("formed_tag", tag), _lookup("formed", rules), _lookup("formed_more", more),
            *[_lookup(f"health{i}", r) for i, r in enumerate(_health(tagged, upper))],
            _lookup("formed_short", _zip4_and_rural(tagged)),
            # And the MAC address separator that carried its rules.
            _lookup("formed_clean", [f"sub {g}.c by {g};" for g in starts]
                    + [f"sub {s}.xm by {s}.T;" for s in ("colon", "hyphen", "period")])]


def _zip4_and_rural(tagged) -> list[str]:
    """"12345-6789" with nothing glued to it, and rural routes: "RR 7", "R.R. #7"."""
    atoms = _inner_tagged(tagged([*["@D"] * 5, "hyphen", *["@D"] * 4]))
    rules = [_ignore(atoms, ahead=["@ALNUM"]), _ignore(atoms, ahead=["hyphen"]),
             _ignore(atoms, back=["hyphen"]), _explicit(atoms)]
    for head in (["R", "R"], ["R", "period", "R", "period"]):
        for gap in (["space", "numbersign"], ["space"], []):
            for digits in (3, 2, 1):
                # Behind a space or "#" the digits may carry a tag, as in "RR 11-96".
                number = ["@DC" if gap else "@D", *["@D"] * (digits - 1)]
                atoms = tagged([*head, *gap, *number])
                rules += [_ignore(atoms, ahead=["@ALNUM"]), _explicit(atoms)]
    return rules


def _health(tagged, upper) -> list[list[str]]:
    """Ten digits in 4-3-3 or with two capitals glued on. Behind the lookups before, so that
    what they have found is no digit group in front any more. One lookup for each shape: the
    file is smaller so."""
    first = _cls(D[1:])
    digit = _cls(D + [f"{d}.c" for d in D])
    code = [f"{upper}", f"{upper}"]
    out = []
    for sep in ("space", "hyphen"):
        rules = []
        out.append(rules)
        atoms = _inner_tagged(tagged([first, *["@D"] * 3, sep, *["@D"] * 3, sep, *["@D"] * 3]))
        gaps = list(dict.fromkeys([sep, "space"]))
        rules.append(_ignore(atoms, back=[digit, "[space hyphen]"]))
        # A version code that runs on is none: the number alone.
        rules += [_explicit(atoms, ahead=[gap, *code, "@ALNUM"]) for gap in gaps]
        for gap in gaps:
            rules.append(_explicit(atoms + [gap, *code]))
        rules += [_ignore(atoms, ahead=["@ALNUM"]),
                  _ignore(atoms, ahead=["[space hyphen]", digit]),
                  _explicit(atoms)]
    atoms = _inner_tagged(tagged([first, *["@D"] * 9, *code]))
    out.append([_ignore(atoms, ahead=["@ALNUM"]), _explicit(atoms)])
    return out


# -- account handles -----------------------------------------------------------

def _handle() -> list[str]:
    """"@maya_chen": tagged .c from the at sign on, given back when it ends like a web address,
    and detected otherwise."""
    word = ALNUM + ["underscore"]
    w = _cls(word)
    body = [*word, "period"]
    tagged = _cls(["at", *body], ".c")
    letter = _cls(LETTERS)
    front = "[space parenleft bracketleft quotedbl quotesingle]"
    # Two more characters behind the first letter, with single dots between.
    shapes = [f"{letter} {a}{w} {b}{w}" for a in ("", "period ") for b in ("", "period ")]
    tag = [f"sub {front} at' lookup toC {x};" for x in shapes]
    tag += ["ignore sub @ANY at';"] + [f"sub at' lookup toC {x};" for x in shapes]
    rules = [_lookup("handle_tag", tag),
             _lookup("handle_more", [f"sub {tagged} {w}' lookup toC;",
                                     f"sub {tagged} period' lookup toC {w};"])]
    ends = []
    for end in ("com", "net", "org", "edu", "gov", "ca", "us", "uk", "io", "co"):
        atoms = " ".join(f"[{c}.c {c.upper()}.c]" for c in end)
        ends += [f"ignore sub period.c' {atoms} {_cls(body, '.c')};",
                 f"sub period.c' lookup toWeb {atoms};"]
    plain = _cls(["at", *body])
    rules += [
        _lookup("handle_web", ends),
        # Given back, from the dot to the at sign, and then from the dot to the end.
        # A dot on the way back becomes period.x too, so that a sentence's dot gives nothing back.
        _lookup("handle_back", [f"rsub {tagged}' {_cls(['period.x', *word])} by "
                                f"{_cls(['at', *word, 'period.x'])};"]),
        _lookup("handle_rest", [f"sub {_cls(['period.x', *word])} {_cls(word, '.c')}' lookup fromC;"]),
        _lookup("handle_found", [f"sub period.x by period;",
                                 f"sub {tagged} by {_cls(['at', *body], '.T')};"]),
    ]
    return rules


# -- line edges ----------------------------------------------------------------

def _end_mark() -> list[str]:
    """Marks the last glyph of the text, but only where it could end half a detail.

    A rule that matches also tells the browser that the line cannot be broken inside what it
    matched without shaping it again. So "nothing follows" is only asked of a candidate: a
    digit, or a glyph of an address after its at sign, and the space or hyphen behind one.
    Asked of every glyph, it would leave no safe place to break anywhere.
    """
    local = ALNUM + ["period", "underscore", "percent", "plus", "hyphen"]
    domain = ALNUM + ["period", "hyphen"]
    before_at = [*local, "period.x", *(f"{g}.h" for g in D + ["hyphen"]),
                 *(f"{g}.k" for g in domain)]  # "a@b@c": the second address starts inside
    tagged = [f"{g}.k" for g in domain + ["at"]]
    # A tagged glyph is in a class of its own, so the classes below name both forms.
    candidate = _cls(D + tagged)
    # A digit that a start-of-line rule already took can still have a last space behind it.
    before_tail = _cls(D + [f"{d}.h" for d in D] + tagged)
    return [
        _lookup("end_tail", [
            f"sub {_cls(before_at)} at' lookup toK;",
            f"sub {_cls(tagged)} {_cls(domain)}' lookup toK;",
        ]),
        _lookup("end_mark", [
            f"ignore sub {before_tail} [space hyphen]' @ANY;",
            f"sub {before_tail} [space hyphen]' lookup toE;",
            f"ignore sub {candidate}' @ANY;",
            f"sub {candidate}' lookup toE;",
        ]),
        _lookup("end_tail_clean", [f"sub {_cls(tagged)} by {_cls(domain + ['at'])};"]),
    ]


def _end_email() -> list[str]:
    """Reads an unfinished address backwards from the last glyph."""
    def k(glyphs):
        return [f"{g}.k" for g in glyphs]

    def e(glyphs):
        return [f"{g}.e" for g in glyphs]

    seps = ["period", "hyphen"]
    final = ["space.e", "hyphen.e"]
    local = ALNUM + ["period", "underscore", "percent", "plus", "hyphen"]
    in_row = [f"{g}.h" for g in D + ["hyphen"]]
    # what may follow a letter or digit, a dot or hyphen, and the at sign
    after_alnum = _cls(k(ALNUM + seps) + e(ALNUM + seps) + ["space.e"])
    after_sep = _cls(k(ALNUM) + e(ALNUM) + final)
    after_at = _cls(k(ALNUM) + e(ALNUM) + final)
    local_m = [f"{g}.m" for g in local]
    dom = ALNUM + seps
    dom_c = _cls(["at.c"] + [f"{g}.c" for g in dom])

    return [
        # A dot before two letters means this is not an unfinished address.
        _lookup("end_dot", [
            f"sub period' lookup toX {_cls(LETTERS + e(LETTERS))} {_cls(LETTERS + e(LETTERS))};",
        ]),
        _lookup("end_domain", [
            f"rsub {_cls(ALNUM)}' {after_alnum} by {_cls(k(ALNUM))};",
            f"rsub @ALNUM {_cls(seps)}' {after_sep} by {_cls(k(seps))};",
            f"rsub [@LOCAL period.x {' '.join(in_row)}] at' {after_at} by at.k;",
        ]),
        _lookup("end_local", [
            # A dot before two letters is an ordinary dot again in front of the @.
            f"rsub {_cls(local + ['period.x'] + in_row)}' "
            f"{_cls(['at.k', 'at.e'] + local_m)} "
            f"by {_cls(local_m + ['period.m'] + [g[:-2] + '.m' for g in in_row])};",
        ]),
        # Forwards again: keep only the tail that an accepted at sign leads to.
        _lookup("end_accept", [
            f"sub {_cls(local_m)}' lookup toC;",
            f"sub {_cls([g + '.c' for g in local])} at.e' lookup toC;",
            "sub at.k' lookup toC;",
            f"sub {dom_c} {_cls(k(dom))}' lookup toC;",
        ]),
        _lookup("end_rest", [f"sub {_cls(k(K_GLYPHS) + ['period.x'])} by {_cls(K_GLYPHS + ['period'])};"]),
    ]


def _end_international() -> list[str]:
    s29 = D[2:]
    count = [
        # A letter or digit in front; a digit counted by this lookup is one too.
        f"ignore sub [{_cls(ALNUM + [d + '.h' for d in D])[1:-1]} @S1 @S2 @S3 @S4 @S5 @S6 @S7] plus {_cls(s29)}';",
        f"sub plus {_cls(s29)}' lookup count1;",
    ]
    for k in range(1, 8):
        for between in ("", "@PSEP ", "space parenleft ", "parenright space ",
                        "parenright hyphen "):
            count.append(f"sub @S{k} {between}@D' lookup count{min(k + 1, 7)};")

    # Accepted from the end: three to seven digits, the last one marked .e, or
    # followed by a final space or hyphen.
    states = [f"{d}.s{k}" for k in range(1, 8) for d in D]
    marked = _cls(states)
    to_a = _cls([f"{d}.a" for _ in range(1, 8) for d in D])
    last = _cls(D, ".e")
    acc = _cls([f"{d}.a" for d in D] + [f"{s}.c" for s in _PHONE_SEPS])
    two_plus = _cls([f"{d}.s{k}" for k in range(2, 8) for d in D])
    three_plus = _cls([f"{d}.s{k}" for k in range(3, 8) for d in D])
    three_to_a = _cls([f"{d}.a" for _ in range(3, 8) for d in D])
    two_to_a = _cls([f"{d}.a" for _ in range(2, 8) for d in D])
    any_state = "[@S1 @S2 @S3 @S4 @S5 @S6 @S7 @A]"

    back = [
        f"rsub {three_plus}' [space.e hyphen.e] by {three_to_a};",
        f"rsub {two_plus}' {last} by {two_to_a};",
        f"rsub {marked}' {acc} by {to_a};",
    ]
    # Separators before the last digit need two digits ahead of them; earlier ones one.
    for before, after in ((two_plus, last), (any_state, "@A")):
        back += [f"rsub {before} {s}' {after} by {s}.c;" for s in _PHONE_SEPS]
        back += [
            f"rsub {before} space parenleft' {after} by parenleft.c;",
            f"rsub {before} parenright space' {after} by space.c;",
            f"rsub {before} parenright hyphen' {after} by hyphen.c;",
        ]
    back += [
        f"rsub {any_state} space' parenleft.c by space.c;",
        f"rsub {any_state} parenright' [space.c hyphen.c] by parenright.c;",
        "rsub plus' @A by plus.c;",
    ]
    clean = [f"sub @A by {_cls(D, '.c')};"]
    clean += [f"sub @S{k} by @D;" for k in range(1, 8)]
    return [
        _lookup("end_count", count),
        _lookup("end_back", back),
        _lookup("end_count_clean", clean),
    ]


def _end_numbers() -> list[str]:
    """Half a card, phone number, SSN or SIN that runs into the end of the text.

    The last atom carries the .e mark and gets no lookup, so that it keeps the mark.
    """
    def one_of(chars):
        return _cls([name(c) + x for x in ("", ".c", ".h") for c in chars
                     if x != ".h" or name(c) in H_GLYPHS])

    d = "@DC"
    heads = [
        [one_of("4"), d, d, d],
        [one_of("5"), one_of("12345"), d, d],
        [one_of("2"), one_of("234567"), d, d],
        [one_of("3"), one_of("5"), d, d],
        [one_of("6"), one_of("0"), one_of("1"), one_of("1")],
        [one_of("6"), one_of("5"), d, d],
    ]
    amex = [one_of("3"), one_of("47"), d, d]
    one, plus = one_of("1"), "[plus plus.c]"
    prefix_sep = "[space hyphen period space.c hyphen.c period.c space.h hyphen.h]"
    prefixes = [[], [one], [one, prefix_sep], [plus, one], [plus, one, prefix_sep]]
    open_ = "[parenleft parenleft.c parenleft.h]"
    close = "[parenright parenright.c parenright.h]"

    ignores, subs = [], []

    def add(atoms, sep=None):
        for tail in ([], ["[space.e hyphen.e]"]):
            body = atoms + tail
            if not tail:
                body = atoms[:-1] + ["@DE"]
            ignores.append(_ignore(body, back=["@ALNUMC"]))
            if sep:  # not the tail of a longer row of digit groups
                ignores.append(_ignore(body, back=["@DC", sep]))
            lookups = " ".join(f"{a}' lookup toC" for a in body[:-1])
            subs.append(f"sub {lookups} {body[-1]}';")

    for sep in ("space", "hyphen"):
        s = f"[{sep} {sep}.c {sep}.h]"
        for head in heads:
            add(head + [s] + [d] * 4, s)
            add(head + [s] + [d] * 4 + [s] + [d] * 4, s)
        add(amex + [s] + [d] * 6, s)
        for prefix in prefixes:
            for size in (2, 3):
                starts_with_digit = not prefix or prefix[0] != plus
                add(prefix + [d] * 3 + [s] + [d] * size, s if starts_with_digit else None)
    for prefix in prefixes:
        for gap in ([], ["[space space.c space.h]"]):
            add(prefix + [open_, d, d, d, close] + gap + [d] * 3)
    return [_lookup("end_numbers", ignores + subs)]


def _end() -> list[str]:
    unmark = _cls(E_GLYPHS, ".e")
    return (
        # The international rules use .c separators of their own, so they run before
        # anything else writes one. Their matches cannot overlap an address.
        _end_mark() + _end_international() + _end_email() + _end_numbers()
        + [
            # Any .c glyph now belongs to a match that runs to the last glyph.
            _lookup("end_last", [f"sub @CANY {unmark}' lookup toC;"]),
            _lookup("end_unmark", [f"sub {unmark} by {_cls(E_GLYPHS)};"]),
        ]
    )


def _start_row() -> list[str]:
    """A long row from the first glyph: seven or more digits and some separator."""
    seps = ["space", "hyphen", "parenleft", "parenright"]
    betweens = ["", "[space hyphen parenleft parenright] ", "space parenleft ",
                "parenright space ", "parenright hyphen "]
    count = [f"sub @S{k} {between}@D' lookup count{min(k + 1, 7)};"
             for k in range(1, 8) for between in betweens]
    count += [
        "ignore sub @ANY parenleft @D';",
        "sub parenleft @D' lookup count1;",
        "ignore sub @ANY @D';",
    ]
    # A date is left alone, unless a digit follows it.
    for sep in ("space", "hyphen"):
        for sizes in ((4, 2, 2), (2, 2, 4)):
            date = _groups(sizes, sep)
            count.append(f"sub @D' lookup count1 {' '.join(date[1:])} @D;")
            count.append(_ignore(date))
    count.append("sub @D' lookup count1;")

    # From the seventh digit back to the first. .a: accepted, no separator further
    # right. .b: accepted, with one. So the first digit knows if the row has any.
    before = "[@S1 @S2 @S3 @S4 @S5 @S6 @S7]"  # not yet turned into .a or .b
    states = [f"{d}.s{k}" for k in range(1, 8) for d in D]
    seventh = [f"{d}.s7" for d in D]
    marked_seps = _cls(seps, ".c")

    def to(glyphs, suffix):
        return _cls([g.split(".")[0] + suffix for g in glyphs])

    back = [
        f"rsub {_cls(states)}' {marked_seps} by {to(states, '.b')};",
        f"rsub {_cls(states)}' @B by {to(states, '.b')};",
        f"rsub {_cls(states)}' @A by {to(states, '.a')};",
        f"rsub {_cls(seventh)}' by {to(seventh, '.a')};",
    ]
    back += [f"rsub {before} {s}' [@A @B] by {s}.c;" for s in seps]
    back += [
        f"rsub {before} space parenleft' [@A @B] by parenleft.c;",
        f"rsub {before} space' parenleft.c by space.c;",
        f"rsub {before} parenright space' [@A @B] by space.c;",
        f"rsub {before} parenright hyphen' [@A @B] by hyphen.c;",
        f"rsub {before} parenright' [space.c hyphen.c] by parenright.c;",
    ]

    found = _cls(H_GLYPHS, ".h")
    accept = [
        f"sub {found} [@A @B]' lookup toH;",
        f"sub {found} {marked_seps}' lookup toH;",
        "ignore sub @ANY parenleft' @B;",
        "sub parenleft' lookup toH @B' lookup toH;",
        "ignore sub @ANY @B';",
        "sub @B' lookup toH;",
    ]
    clean = [f"sub @A by {_cls(D)};", f"sub @B by {_cls(D)};"]
    clean += [f"sub {s}.c by {s};" for s in seps]
    clean += [f"sub @S{k} by @D;" for k in range(1, 8)]
    return [
        _lookup("row_count", count),
        _lookup("row_back", back),
        _lookup("row_accept", accept),
        _lookup("row_clean", clean),
    ]


def _start_short() -> list[str]:
    """Nine bare digits, or six in two groups, at the first glyph."""
    nine = ["@D"] * 9
    rules = [
        "ignore sub @ANY @D';",
        _ignore(nine, ahead=["@ALNUMC"]),
        f"sub {_marked(nine, ['toH'] * 9)};",
    ]
    for sizes in ((3, 3), (2, 4)):
        for sep in ("space", "hyphen"):
            atoms = _groups(sizes, sep)
            rules += [
                _ignore(atoms, ahead=["@ALNUMC"]),
                _ignore(atoms, ahead=[sep, "@D"]),
                f"sub {_marked(atoms, ['toH'] * len(atoms))};",
            ]
    return [_lookup("start_short", rules)]


def _edge_apply() -> list[str]:
    return [_lookup("edge_apply", [
        f"sub @CANY by {_cls(C_GLYPHS, '.T')};",
        f"sub {_cls(H_GLYPHS, '.h')} by {_cls(H_GLYPHS, '.T')};",
    ])]


def features(glyphs, letters: dict[str, str], others: list[str]) -> str:
    """The feature text. `glyphs` is every glyph in the font, for the edge rules.

    `letters` (glyph -> letter) and `others` (glyphs that are no letter or digit) are for the
    rules in detail_rules.py.
    """
    head = [
        "languagesystem DFLT dflt;",
        "languagesystem latn dflt;",
        f"@D = {_cls(D)};",
        f"@ALNUM = {_cls(ALNUM)};",
        f"@LOCAL = {_cls(ALNUM + ['period', 'underscore', 'percent', 'plus', 'hyphen'])};",
        "@PSEP = [space hyphen period parenleft parenright];",
        f"@A = {_cls(D, '.a')};",
        f"@B = {_cls(D, '.b')};",
        "@XSEP = [space period colon numbersign];",
    ]
    head += [f"@S{k} = {_cls(D, f'.s{k}')};" for k in STATES]
    head += [
        "@ANY = [" + " ".join("\\" + g for g in glyphs) + "];",
        f"@E = {_cls(E_GLYPHS)};",
        f"@DC = {_cls(D + [d + '.c' for d in D] + [d + '.h' for d in D])};",
        f"@DE = {_cls(D, '.e')};",
        f"@ALNUMC = {_cls(ALNUM + [g + '.c' for g in ALNUM] + [d + '.h' for d in D])};",
        f"@CANY = {_cls(C_GLYPHS, '.c')};",
    ]
    head.append(f"@SALL = [{' '.join(f'@S{k}' for k in STATES)}];")
    detected = T_GLYPHS + [g for g in letters if g not in set(T_GLYPHS)]
    definitions, detail_helpers, detail_calt = detail_rules.build(
        letters, others, set(detected), label_rules.marks() + late_rules.marks())
    head += definitions
    labels = detail_rules._Fea("lab", extension=False)
    label_rules.build(labels)
    late = detail_rules._Fea("late")
    late_rules.build(late)
    calt = (_email() + _codes() + _international() + _north_american() + _card() + _ssn()
            + _sin() + _mac() + _numbers_with_a_form() + detail_calt + labels.calt + _handle() + _start_row() + _start_short() + _end() + _edge_apply()
            + late.calt)
    block = _single("to_block", [(_cls(detected, ".T"), "block")])
    return "\n".join(
        head + _helpers() + _code_helpers() + detail_helpers + labels.text() + late.text()
        + ["feature calt {", *calt, "} calt;"]
        + ["feature ss01 {", "  " + block, "} ss01;"]
    ) + "\n"
