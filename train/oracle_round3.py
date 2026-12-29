# The oracle the shipped name model was trained with, kept so that training can be repeated
# exactly (NAMES_ORACLE=round3, see train/data.py). The font follows src/pii_font/oracle.py.
"""Reference detector in plain Python. What this module says is what the font must do."""
import re

_A = "[A-Za-z0-9]"
_D = "[0-9]"
_NOT_BEFORE = f"(?<!{_A})"
_NOT_AFTER = f"(?!{_A})"
# Stands for a character an earlier kind matched. It is in none of the classes below.
_MATCHED = "\x00"
_NORMALISE = str.maketrans({"\u00a0": " ", "\u2011": "-"})


def luhn_ok(text: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed([c for c in text if c in "0123456789"])):
        value = int(ch) * (2 if i % 2 else 1)
        total += value - 9 if value > 9 else value
    return total % 10 == 0


def _email_ok(text: str) -> bool:
    return re.search(r"\.[A-Za-z]{2}", text.split("@", 1)[1]) is not None


_EMAIL = re.compile(rf"[A-Za-z0-9._%+-]+@{_A}+(?:[.-]{_A}+)*")

_INTL = re.compile(rf"\+[2-9](?:(?: \(|\) |\)-|[ .()-])?{_D}){{7,}}")

_EXCHANGE = f"[2-9]{_D}{_D}"
_NANP = re.compile(
    rf"(?!(?<={_A}){_D})"  # a match that starts with a digit must not follow ALNUM
    r"(?:\+?1[ .-]?)?"
    rf"(?:\({_EXCHANGE}\) ?{_EXCHANGE}-{_D}{{4}}"
    rf"|{_EXCHANGE}([ .-]){_EXCHANGE}\1{_D}{{4}}"
    rf"|{_EXCHANGE}{_EXCHANGE}{_D}{{4}})"
    + _NOT_AFTER
)

_PREFIX16 = f"(?:4{_D}{{3}}|5[1-5]{_D}{{2}}|2[2-7]{_D}{{2}}|35{_D}{{2}}|6011|65{_D}{{2}})"
_CARD = re.compile(
    _NOT_BEFORE
    + rf"(?:{_PREFIX16}([ -]?){_D}{{4}}\1{_D}{{4}}\1{_D}{{4}}"
    + rf"|3[47]{_D}{{2}}([ -]?){_D}{{6}}\2{_D}{{5}})"
    + _NOT_AFTER
)


def _card_ok(match: re.Match) -> bool:
    """A number in card groups is a card even when the checksum fails, unless the groups go on."""
    if luhn_ok(match.group()):
        return True
    separated = not match.group().isdigit()
    return separated and not re.match("[ -][0-9]", match.string[match.end():match.end() + 2])


def _keyword(word: str) -> str:
    return rf"{_NOT_BEFORE}{word}[:#]? ?(?P<digits>{_D}{{9}}){_NOT_AFTER}"


_SSN = re.compile(
    rf"{_NOT_BEFORE}{_D}{{3}}([ -]){_D}{{2}}\1{_D}{{4}}{_NOT_AFTER}|" + _keyword("SSN")
)
_SIN = re.compile(
    rf"{_NOT_BEFORE}{_D}{{3}}([ -]){_D}{{3}}\1{_D}{{3}}{_NOT_AFTER}|" + _keyword("SIN")
)

# -- birth dates, IP addresses, street addresses, postal codes (docs/DETAILS.md) ---------------

_LETTERS = "A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u017f"
_L = f"[{_LETTERS}]"
_UPPER = "".join(c for c in map(chr, range(0x41, 0x180))
                 if re.match(_L, c) and c.lower() != c and len(c.lower()) == 1)
_U = f"[{_UPPER}]"


def _fold(text: str) -> str:
    """Lower case, one character for one character."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in text)


def _alternatives(found) -> str:
    """A group that matches any of the strings, longest first."""
    return "(?:" + "|".join(map(re.escape, sorted(set(found), key=lambda f: (-len(f), f)))) + ")"


def _forms(words: str) -> str:
    """Each word in small letters, with a first capital or in capitals."""
    return _alternatives(f for w in words.split() for f in (w, w[0].upper() + w[1:], w.upper()))


def _capital_forms(words: str) -> str:
    """Each word with a first capital or in capitals."""
    return _alternatives(f for w in words.split() for f in (w.capitalize(), w.upper()))


def _merge(spans):
    out = []
    for start, end in sorted(spans):
        if out and start < out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


# IPv4: four numbers without leading zeros.
_OCTET = r"(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])"
# Next to IPv4, any letter of the font counts, also an accented one.
_IPV4_LETTERS = "A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u017f"
_IPV4 = re.compile(
    rf"(?<![0-9{_IPV4_LETTERS}])(?<![0-9]\.){_OCTET}(?:\.{_OCTET}){{3}}"
    rf"(?![0-9{_IPV4_LETTERS}])(?!\.[0-9])"
)
_HEX_GROUP = re.compile(r"[0-9A-Fa-f]{1,4}")
_IPV6_RUN = re.compile(rf"[0-9{_IPV4_LETTERS}:]+")
# A run with three dotted parts behind it ends in an IPv4 address ("::ffff:192.168.1.1"), which
# is left to the IPv4 pattern so that it is masked whole.
_DOTTED_TAIL = re.compile(rf"(?:\.[0-9{_IPV4_LETTERS}]+){{3}}")


def _ipv6_ok(run: str) -> bool:
    halves = run.split("::")
    if len(halves) > 2 or not any(c in "0123456789" for c in run):
        return False
    groups = [g for half in halves if half for g in half.split(":")]
    if not all(_HEX_GROUP.fullmatch(g) for g in groups):
        return False
    return len(groups) == 8 if len(halves) == 1 else 2 <= len(groups) <= 7


def _ip_spans(work: str):
    spans = [m.span() for m in _IPV6_RUN.finditer(work)
             if ":" in m.group() and _ipv6_ok(m.group())
             and not (m.group()[-1] != ":" and _DOTTED_TAIL.match(work, m.end()))]
    for start, end in spans:  # an IPv4 address is looked for in what is left
        work = work[:start] + _MATCHED * (end - start) + work[end:]
    spans += [m.span() for m in _IPV4.finditer(work)]
    return _merge(spans)


# Canadian postal codes, with the letters Canada Post uses.
_P1 = "ABCEGHJKLMNPRSTVXY"
_P2 = "ABCEGHJKLMNPRSTVWXYZ"
_ANY1, _ANY2 = _P1 + _P1.lower(), _P2 + _P2.lower()
_POSTAL = re.compile(
    rf"(?<![A-Za-z0-9])(?:[{_ANY1}][0-9][{_ANY2}] [0-9][{_ANY2}][0-9]"
    rf"|[{_P1}][0-9][{_P2}][0-9][{_P2}][0-9])(?![A-Za-z0-9])"
)

# Birth dates. A date counts only when a cue stands before it.
_CUE = re.compile(
    rf"(?<!{_L})(?:d\.o\.b(?!{_L})\.?|(?:born|birth|birthdate|birthday|dateofbirth|dob|bday)(?!{_L}))"
)
MONTHS_LONG = ("january february march april may june july august september october november "
               "december")
MONTHS_SHORT = "jan feb mar apr jun jul aug sep sept oct nov dec"
_MONTH_LONG = set(MONTHS_LONG.split())
_MONTH_SHORT = set(MONTHS_SHORT.split())
_M = r"(?:1[0-2]|0[1-9]|[1-9])"
_DAY = r"(?:3[01]|[12][0-9]|0[1-9]|[1-9])"
_ORD = r"(?:st|nd|rd|th)"
_NUMERIC_DATE = re.compile(
    rf"(?:[0-9]{{4}}([-/.]){_M}\1{_DAY}"
    rf"|(?:{_M}([-/.]){_DAY}\2|(?:1[3-9]|2[0-9]|3[01])([-/.]){_M}\3)(?:[0-9]{{4}}|[0-9]{{2}}))"
    rf"(?:(?=T[0-9])|(?![0-9{_LETTERS}]))"
)
_YEAR = re.compile(rf",? [0-9]{{4}}(?![0-9{_LETTERS}])")
_WORD = re.compile(f"{_L}+")
_DAY_TOKEN = re.compile(rf"{_DAY}(?![0-9])(?:{_ORD}(?!{_L}))?")
_DAY_FIRST = re.compile(rf"{_DAY}(?:{_ORD})?(?: of)? ")
# The start of a numeric date, or a day, that the end of the text cuts off. A dot at the very
# end is a full stop.
_HALF_NUMERIC = re.compile(
    rf"(?:[0-9]{{4}}(?:([-/])(?:[0-9]{{1,2}}\1?)?|\.[0-9]{{1,2}})"
    rf"|[0-9]{{1,2}}(?:([-/])(?:[0-9]{{1,2}}\2?)?|\.[0-9]{{1,2}})?"
    rf"|[0-9]{{1,2}}(?:{_ORD})?(?: of)?)[ -]?"
)


def _month_at(work, low, p):
    """The end of a month name that starts at p, and whether it is a short one."""
    word = _WORD.match(low, p)
    if not word:
        return None
    name, seen = word.group(), work[p:word.end()]
    if name not in _MONTH_LONG | _MONTH_SHORT:
        return None
    if seen not in (name, name[0].upper() + name[1:], name.upper()):
        return None
    return word.end(), name in _MONTH_SHORT


def _date_at(work, low, p):
    """Where the birth date that starts at p ends, or None."""
    n = len(work)
    month = _month_at(work, low, p)
    if month:
        end, short = month
        if work[end:] in ("", " ", "-") or (short and work[end:] in (".", ". ", ".-")):
            return n
        if short and work[end:end + 1] == ".":
            end += 1
        if work[end:end + 1] != " ":
            return None
        day = _DAY_TOKEN.match(low, end + 1)
        if not day or _WORD.match(low, day.end()):
            return None
        year = _YEAR.match(work, day.end())
        return year.end() if year else day.end()
    if work[p] not in "0123456789":
        return None
    if _HALF_NUMERIC.fullmatch(low, p):
        return n
    found = _NUMERIC_DATE.match(work, p)
    if found:
        return found.end()
    found = _DAY_FIRST.match(low, p)
    month = found and _month_at(work, low, found.end())
    if not month:
        return None
    end, short = month
    dot = 1 if short and work[end:end + 1] == "." else 0
    year = _YEAR.match(work, end + dot)
    return year.end() if year else end


def _birth_spans(work: str):
    low = _fold(work)
    spans = []
    for cue in _CUE.finditer(low):
        words = 0
        for p in range(cue.end(), len(work)):
            digit = work[p] in "0123456789"
            starts_word = bool(re.match(_L, work[p])) and (
                p == cue.end() or not re.match(_L, work[p - 1]))
            if digit or starts_word:
                end = _date_at(work, low, p)
                if end is not None:
                    spans.append((p, end))
                words += starts_word
                if end is not None or digit or words > 5:
                    break
            elif work[p] == _MATCHED or (
                    work[p] == " " and p > cue.end() and work[p - 1] in ".!?;"):
                break
    return _merge(spans)


# Street addresses.
# The names of the US Postal Service, without those that mostly matched something else in the
# training rows (Estate, Point, Beach, Course, Dam).
STREET_TYPES = (
    "Alley Arcade Avenue Bend Boulevard Branch Bridge Broadway Brook Burg Burgs Bypass Camp "
    "Canyon Cape Causeway Center Centers Centre Circle Cliff Club Common Commons Corner Court "
    "Courts Cove Coves Creek Crescent Crest Crossing Crossroad Curve Dale Divide Drive Drives "
    "Expressway Extension Extensions Fall Falls Ferry Field Fields Flat Flats Ford Forest Forge "
    "Forges Fork Forks Fort Freeway Garden Gardens Gateway Glen Green Grove Harbor Haven "
    "Heights Highway Hill Hills Hollow Inlet Island Islands Isle Junction Junctions Key Keys "
    "Knoll Knolls Lake Lakes Land Landing Lane Light Lights Loaf Lock Locks Lodge Loop Mall "
    "Manor Manors Meadow Meadows Mews Mill Mills Mission Motorway Mount Mountain Mountains "
    "Neck Orchard Oval Overpass Park Parks Parkway Pass Passage Path Pike Pine Pines Place "
    "Plain Plains Plaza Port Ports Prairie Radial Ramp Ranch Rapid Rapids Rest Ridge River "
    "Road Roads Route Row Rue Run Shoal Shoals Shore Shores Skyway Spring Springs Spur Spurs "
    "Square Squares Station Stravenue Stream Streets Street Summit Terrace Throughway Trace "
    "Track Trafficway Trail Tunnel Turnpike Underpass Union Unions Valley Valleys Via Viaduct "
    "View Views Village Villages Ville Vista Walk Walks Wall Way Ways Well Wells"
)
STREET_SHORT = ("St Ave Av Rd Dr Ln Blvd Ct Cir Pl Ter Pkwy Hwy Trl Sq Cres Xing Cv "
                "Bnd Trce Wy Bl Aly Crk Pky Lp Rdg Tr")
DIRECTIONS = "N S E W NE NW SE SW North South East West"
ROADS = ("Highway", "Hwy", "Route", "County Road", "State Road", "State Route",
         "State Highway", "US Highway", "US Route", "Road", "Rd", "CR", "Cr", "FM", "Fm", "SR",
         "County Highway")
UNIT_WORDS = "apt apartment unit suite ste"

_NO_MORE = rf"(?![0-9{_LETTERS}]|['’-]{_L})"
_CAPWORD = rf"{_U}{_L}*(?:['’-]{_L}+)*"
_TYPE = f"(?:{_capital_forms(STREET_TYPES)}|{_capital_forms(STREET_SHORT)}){_NO_MORE}"
_DIR = _capital_forms(DIRECTIONS)
_DIR_SHORT = _capital_forms("N S E W NE NW SE SW")
# Before the name words; only an abbreviation takes a dot.
_LEADING = rf"(?:(?:{_DIR_SHORT}\.?|{_DIR}) )?"
_FIRST = rf"(?:St\.|ST\.|{_CAPWORD}|[0-9]+(?i:st|nd|rd|th))"
_NAMEWORD = rf"(?:{_FIRST}|of|the)"
_HOUSE = (
    rf"(?<![0-9{_LETTERS}$])(?<![0-9][-/.,:])[0-9]{{1,6}}"
    rf"(?:[-/][0-9]{{1,6}}(?![0-9{_LETTERS}])| 1/2|[A-Za-z](?![0-9{_LETTERS}]))?,? "
)
_ROAD = "(?:" + "|".join(
    " ".join(_capital_forms(w) for w in road.split()) for road in ROADS) + ")"
_STREETS = [
    re.compile(_HOUSE + rf"{_LEADING}{_FIRST} (?:{_NAMEWORD} ){{0,3}}{_TYPE}"),
    re.compile(_HOUSE + rf"{_LEADING}{_ROAD} [0-9]{{1,4}}{_NO_MORE}"),
    # A numbered street, "79 SW 13 St", and a grid address, "106 W 540 S".
    re.compile(_HOUSE + rf"(?:{_DIR_SHORT}\.?|{_DIR}) [0-9]{{1,6}} {_TYPE}"),
    re.compile(_HOUSE + rf"{_capital_forms('N S E W')} [0-9]{{2,5}} {_capital_forms('N S E W')}{_NO_MORE}"),
]
_BOX = re.compile(
    rf"(?<![0-9{_LETTERS}])(?:PO|Po|po|P\.O\.|p\.o\.) (?:Box|BOX|box) "
    rf"[0-9]{{1,6}}(?![0-9{_LETTERS}])"
)
# A dot is part of the address when something follows an abbreviation.
_SHORT_END = re.compile(
    rf"(?<!{_L})(?:{_capital_forms(STREET_SHORT)}|{_capital_forms('N S E W NE NW SE SW')})\Z"
)
_TRAILING = re.compile(rf" {_DIR}{_NO_MORE}")
_UNIT = re.compile(
    rf",? (?:{_forms(UNIT_WORDS)}\.? (?:(?:# ?)?[0-9]{{1,6}}[A-Za-z]?|[A-Z])"
    rf"|# ?[0-9]{{1,6}}[A-Za-z]?)(?![0-9{_LETTERS}])"
)


def _extend(work, end):
    """The end of an address with its direction and unit."""
    for pattern in (_TRAILING, _UNIT):
        dot = 1 if work[end:end + 1] == "." and _SHORT_END.search(work, 0, end) else 0
        found = pattern.match(work, end + dot)
        if found:
            end = found.end()
    return end


def _address_spans(work: str):
    spans = [m.span() for m in _BOX.finditer(work)]
    for pattern in _STREETS:
        spans += [(m.start(), _extend(work, m.end())) for m in pattern.finditer(work)]
    return _merge(spans)


# Order matters. The second item is the check that a candidate must also pass.
_KINDS = (
    ("email", _EMAIL, _email_ok),
    ("phone", _INTL, None),
    ("phone", _NANP, None),
    ("card", _CARD, _card_ok),
    ("ssn", _SSN, None),
    ("sin", _SIN, luhn_ok),
)
# Found after the kinds above, each by a function, in this order.
_MORE = (("ip", _ip_spans), ("birth", _birth_spans), ("address", _address_spans),
         ("postal", lambda work: [m.span() for m in _POSTAL.finditer(work)]))


# -- line edges: half a detail at the start or end of the text -----------------

_AT_END = r"[ -]?\Z"  # nothing more, or one space or hyphen, which is matched too
_PHONE_PREFIX = r"(?:\+?1[ .-]?)?"


def _end_patterns() -> list[re.Pattern]:
    three, four = f"{_D}{{3}}", f"{_D}{{4}}"
    patterns = []
    for sep in (" ", "-"):
        # Not the tail of a longer row of digit groups. A match starting with "+"
        # cannot be one.
        not_tail = rf"(?!(?<={_D}{sep}){_D})"
        patterns += [
            not_tail + body
            for body in (
                f"{_PREFIX16}{sep}{four}(?:{sep}{four})?",
                f"3[47]{_D}{{2}}{sep}{_D}{{6}}",
                f"{_PHONE_PREFIX}{three}{sep}{_D}{{2,3}}",
            )
        ]
    patterns.append(rf"{_PHONE_PREFIX}\({three}\) ?{three}")
    patterns.append(rf"\+[2-9](?:(?: \(|\) |\)-|[ .()-])?{_D}){{2,6}}")
    return [re.compile(_NOT_BEFORE + p + _AT_END) for p in patterns]


_END = _end_patterns()
_END_EMAIL = re.compile(
    rf"{_NOT_BEFORE}[A-Za-z0-9._%+-]+@(?P<domain>(?:{_A}+(?:[.-]{_A}+)*[.-]?)?)" + _AT_END
)

# Start of the text: a long row of digits, such as the rest of a wrapped number.
_ROW = re.compile(rf"\(?{_D}(?:(?: \(|\) |\)-|[ ()-])?{_D}){{6,}}")
_DATE = re.compile(
    rf"(?:{_D}{{4}}([ -]){_D}{{2}}\1{_D}{{2}}|{_D}{{2}}([ -]){_D}{{2}}\2{_D}{{4}})(?!{_D})"
)
_SHORT = [re.compile(rf"{_D}{{9}}{_NOT_AFTER}")] + [
    re.compile(
        rf"(?:{_D}{{3}}{sep}{_D}{{3}}|{_D}{{2}}{sep}{_D}{{4}}){_NOT_AFTER}(?!{sep}{_D})"
    )
    for sep in (" ", "-")
]


def _head(work: str) -> int:
    """How much is masked from the first character on."""
    ends = [m.end() for p in _SHORT if (m := p.match(work))]
    row = _ROW.match(work)
    # The first character is a digit or "(", so a separator can only come after it.
    if row and re.search(r"[ ()-]", row.group()[1:]) and not _DATE.match(work):
        ends.append(row.end())
    return max(ends, default=0)


def _edge_spans(work: str) -> list[tuple[int, int]]:
    """What is masked at the two edges. Where the two overlap, they become one span."""
    head = _head(work)
    tails = [m.start() for p in _END if (m := p.search(work))]
    email = _END_EMAIL.search(work)
    if email and not re.search(r"\.[A-Za-z]{2}", email.group("domain")):
        tails.append(email.start())
    tail = min(tails, default=len(work))
    if head > tail:
        return [(0, len(work))]
    return [s for s in ((0, head), (tail, len(work))) if s[0] < s[1]]


def find_spans(text: str) -> list[tuple[int, int, str]]:
    work = text.translate(_NORMALISE)
    spans = []
    for kind, pattern, check in _KINDS:
        found = []
        # finditer consumes every candidate, also the ones that fail the check.
        for match in pattern.finditer(work):
            group = "digits" if match.groupdict().get("digits") else 0
            if check is None or check(match if check is _card_ok else match.group(group)):
                found.append(match.span(group))
        for start, end in found:
            work = work[:start] + _MATCHED * (end - start) + work[end:]
            spans.append((start, end, kind))
    for kind, finder in _MORE:
        for start, end in finder(work):
            work = work[:start] + _MATCHED * (end - start) + work[end:]
            spans.append((start, end, kind))
    spans += [(start, end, "edge") for start, end in _edge_spans(work)]
    return sorted(spans)


def mask(text: str) -> str:
    out = ["."] * len(text)
    for start, end, _ in find_spans(text):
        out[start:end] = "X" * (end - start)
    return "".join(out)
