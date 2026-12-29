"""Reference detector in plain Python. What this module says is what the font must do."""
import re

_A = "[A-Za-z0-9]"
_D = "[0-9]"
_NOT_BEFORE = f"(?<!{_A})"
_NOT_AFTER = f"(?!{_A})"
# Stands for a character an earlier kind matched. It is in none of the classes below.
_MATCHED = "\x00"
# U+202F, U+2009 and U+2007 are read as U+00A0 is.
_NORMALISE = str.maketrans({"\u00a0": " ", "\u202f": " ", "\u2009": " ", "\u2007": " ",
                            "\u2011": "-"})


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

# An extension belongs to a North American number: ", ext. 22", "x362".
_EXT_WORD = "(?i:extension|ext|x)"
_EXT_SEP = "[ .:#]"
_EXT = re.compile(
    rf",? ?(?:(?i:extension|ext)\.?|[xX]){_EXT_SEP}{{0,2}}{_D}{{1,6}}{_NOT_AFTER}"
)
# The number may be glued to the word of its extension: "871.224.7473x307".
_PHONE_AFTER = rf"(?:{_NOT_AFTER}|(?=(?:(?i:extension|ext)\.?|[xX]){_EXT_SEP}{{0,2}}{_D}))"

_EXCHANGE = f"[2-9]{_D}{_D}"
_NANP = re.compile(
    rf"(?!(?<={_A}){_D})"  # a match that starts with a digit must not follow ALNUM
    r"(?:\+?1[ .-]?)?"
    rf"(?:\({_EXCHANGE}\) ?{_EXCHANGE}-{_D}{{4}}"
    rf"|{_EXCHANGE}([ .-]){_EXCHANGE}\1{_D}{{4}}"
    rf"|{_EXCHANGE}{_EXCHANGE}{_D}{{4}})"
    + _PHONE_AFTER
)

# Ten digits written together right behind one of these words are its number, not a phone.
_TICKET = re.compile(
    r"(?<![A-Za-z])(?i:ticket|claim|order|citation|dossier|case|invoice|reference|ref|"
    r"confirmation|booking|tracking|file)(?:[ #:.]{0,3}(?i:number|no))?[ #:.]{0,3}\Z"
)


def _alternatives_of(words: str) -> str:
    return "(?:" + "|".join(words.split()) + ")"


def _phone_ok(match: re.Match) -> bool:
    return not (re.fullmatch(f"{_D}{{10}}", match.group())
                and _TICKET.search(match.string, 0, match.start()))


# Round 10. A North American number with one of these area codes is a company's: it is found as any
# other, so that nothing later marks it, and gets no mark.
TOLL_FREE = "800 833 844 855 866 877 888"


def _toll_free(phone: str) -> bool:
    """Decided by the digits, behind one leading 1: an area code never starts with 1."""
    if re.match(r"\+[2-9]", phone):  # a country code is no area code ("+855" is Cambodia)
        return False
    digits = re.sub("[^0-9]", "", phone)
    return digits.removeprefix("1").startswith(tuple(TOLL_FREE.split()))


_PREFIX16 = f"(?:4{_D}{{3}}|5[1-5]{_D}{{2}}|2[2-7]{_D}{{2}}|35{_D}{{2}}|6011|65{_D}{{2}})"
# Whole numbers also start with these. The line-edge rules keep the shorter list above.
_PREFIX16_ALL = f"(?:{_PREFIX16}|62{_D}{{2}}|64[4-9]{_D})"
_CARD = re.compile(
    _NOT_BEFORE
    + rf"(?:{_PREFIX16_ALL}([ -]?){_D}{{4}}\1{_D}{{4}}\1{_D}{{4}}"
    + rf"|3[47]{_D}{{2}}([ -]?){_D}{{6}}\2{_D}{{5}}"
    + rf"|(?:30[0-5]{_D}|3[689]{_D}{{2}})([ -]?){_D}{{6}}\3{_D}{{4}})"
    + _NOT_AFTER
)


def _card_ok(match: re.Match) -> bool:
    """A number in card groups is a card even when the checksum fails, unless the groups go on."""
    if luhn_ok(match.group()):
        return True
    separated = not match.group().isdigit()
    return separated and not re.match("[ -][0-9]", match.string[match.end():match.end() + 2])


_SSN = re.compile(rf"{_NOT_BEFORE}{_D}{{3}}([ -]){_D}{{2}}\1{_D}{{4}}{_NOT_AFTER}")
_SIN = re.compile(rf"{_NOT_BEFORE}{_D}{{3}}([ -]){_D}{{3}}\1{_D}{{3}}{_NOT_AFTER}")
# Round 10: the same number with spaced hyphens.
_SSN_SPACED = re.compile(rf"{_NOT_BEFORE}{_D}{{3}} - {_D}{{2}} - {_D}{{4}}{_NOT_AFTER}")

# -- birth dates, IP addresses, street addresses, postal codes (docs/DETAILS.md) ---------------

_ACCENTED = "\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u017f"  # the letters outside ASCII
_LETTERS = f"A-Za-z{_ACCENTED}"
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


# "version 1.2.3.4" is no address: the word, at most two other words, and no digit between.
VERSION_WORDS = ("version versions ver build builds release firmware update changelog patch")
_SEPARATOR = "[ :#=(\"'.,-]"
# At most two words between a word and the number, and no digit.
_TWO_WORDS = rf"(?:{_SEPARATOR}{{1,2}}(?<!{_L}){_L}+(?!{_L})){{0,2}}"
_VERSION = re.compile(
    rf"(?<!{_L})(?i:{'|'.join(sorted(VERSION_WORDS.split(), key=len, reverse=True))})"
    rf"(?!{_L}){_TWO_WORDS}{_SEPARATOR}{{1,4}}\Z"
)
# Clause numbers (round 7). "Section 14.2.4.1" is no address either: as the version words, and
# "§", which may also stand straight in front of the number.
SECTION_WORDS = ("section sections subsection subsections clause clauses paragraph paragraphs "
                 "article articles")
_SECTION = re.compile(
    rf"(?:(?<!{_L})(?i:{'|'.join(sorted(SECTION_WORDS.split(), key=len, reverse=True))})"
    rf"(?!{_L}){_TWO_WORDS}{_SEPARATOR}{{1,4}}|§{_TWO_WORDS}{_SEPARATOR}{{0,4}})\Z"
)
# A paragraph number: parts of 1 to 99 and a space or ". " behind, at the start of its line or,
# inside a flattened line, behind three spaces or behind a period or semicolon and spaces.
_PARAGRAPH = re.compile(r"[1-9][0-9]?(?:\.[1-9][0-9]?){3}(?=\.? )")
_PARAGRAPH_GAP = re.compile(r"(?: {3}|[.;] +)\Z")


# A run of clause numbers: what may stand between one that is ruled out and the next.
CLAUSE_WORDS = "through to and or"
_CLAUSE_JOIN = re.compile(rf" (?i:{'|'.join(CLAUSE_WORDS.split())}) |, | ?[-–] ?")


def _paragraph_number(work: str, start: int) -> bool:
    return _PARAGRAPH.match(work, start) is not None and (
        not work[:start].strip(" ") or _PARAGRAPH_GAP.search(work, 0, start) is not None)


def _ip_spans(work: str):
    spans = [m.span() for m in _IPV6_RUN.finditer(work)
             if ":" in m.group() and _ipv6_ok(m.group())
             and not (m.group()[-1] != ":" and _DOTTED_TAIL.match(work, m.end()))]
    for start, end in spans:  # an IPv4 address is looked for in what is left
        work = work[:start] + _MATCHED * (end - start) + work[end:]
    clause = None  # where the last clause number ends
    for m in _IPV4.finditer(work):
        if (clause is not None and _CLAUSE_JOIN.fullmatch(work, clause, m.start())
                or _paragraph_number(work, m.start()) or _SECTION.search(work, 0, m.start())):
            clause = m.end()
        elif not _VERSION.search(work, 0, m.start()):
            spans.append(m.span())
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
# "13-FEB-2000": the month name between the same two signs, then the year.
_DMY_HEAD = re.compile(rf"{_DAY}([-/])")
_DMY_YEAR = re.compile(rf"(?:[0-9]{{4}}|[0-9]{{2}})(?![0-9{_LETTERS}])")
# The start of a numeric date, or a day, that the end of the text cuts off. A dot at the very
# end is a full stop.
_HALF_NUMERIC = re.compile(
    rf"(?:[0-9]{{4}}(?:([-/])(?:[0-9]{{1,2}}\1?)?|\.[0-9]{{1,2}})"
    rf"|[0-9]{{1,2}}(?:([-/])(?:[0-9]{{1,2}}\2?)?|\.[0-9]{{1,2}})?"
    rf"|[0-9]{{1,2}}(?:{_ORD})?(?: of)?)[ -]?"
)


_LONE_NUMBER = re.compile(r"[0-9]{1,2}[ -]?")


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
        # "<3" is a heart, not the start of a date.
        if not (work[:p].endswith("<") and _LONE_NUMBER.fullmatch(low, p)):
            return n
    found = _NUMERIC_DATE.match(work, p)
    if found:
        return found.end()
    head = _DMY_HEAD.match(work, p)
    month = head and _month_at(work, low, head.end())
    if month and work[month[0]:month[0] + 1] == head.group(1):
        year = _DMY_YEAR.match(work, month[0] + 1)
        if year:
            return year.end()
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
# The common street types of the US and Canada. The many rare ones (Key, Island, Valley ...)
# found next to no addresses and turned ordinary phrases into them.
STREET_TYPES = (
    "Alley Avenue Bend Boulevard Broadway Circle Court Cove Crescent Crossing Drive Gardens "
    "Gate Grove Heights Highway Lane Loop Mews Parkway Pass Path Pike Place Plaza Ridge Road "
    "Row Run Square Street Terrace Trace Trail Turnpike Way"
)
# Ordinary phrases end in these ("Help Line"): a street only behind four or five digits, and
# "Concession Line" behind any house number.
LONG_NUMBER_TYPES = "Line Sideroad"
STREET_SHORT = ("St Ave Av Rd Dr Ln Blvd Ct Cir Pl Ter Pkwy Hwy Trl Sq Cres Xing Cv "
                "Bnd Trce Wy Bl Aly Pky Lp Rdg Tr")
# A type is none behind these words, house number or not: "8 Supreme Court", "5 Food Drive".
NOT_A_STREET = (
    ("Court Ct", "Supreme District Superior Federal County Provincial Appeals"),
    ("Drive Dr", "Annual Food Toy Blood Fund Test Hard Flash Pledge Membership"),
    ("Highway Hwy", "MPG City"),
)
DIRECTIONS = "N S E W NE NW SE SW North South East West"
ROADS = ("Highway", "Hwy", "Route", "County Road", "State Road", "State Route",
         "State Highway", "US Highway", "US Route", "Road", "Rd", "CR", "Cr", "FM", "Fm", "SR",
         "County Highway", "Concession")
UNIT_WORDS = "apt apartment unit suite ste"
# The unit words that make an address without a street type ("Math Unit 3" is none).
UNIT_ONLY_WORDS = "apt apartment suite ste"

_NO_MORE = rf"(?![0-9{_LETTERS}]|['’-]{_L})"
_CAPWORD = rf"{_U}{_L}*(?:['’-]{_L}+)*"
_BLOCKED = "".join(
    f"(?<! {word} {kind})"
    for kinds, words in NOT_A_STREET
    for k in kinds.split() for w in words.split()
    for kind in (k, k.upper()) for word in sorted({w.capitalize(), w.upper()})
)
_TYPE = (
    f"(?:{_capital_forms(STREET_TYPES)}|{_capital_forms(STREET_SHORT)}"
    f"|(?<= Concession )(?:Line|LINE)|(?<= CONCESSION )(?:Line|LINE)){_NO_MORE}{_BLOCKED}"
)
_LONG_TYPE = f"(?:{_capital_forms(LONG_NUMBER_TYPES)}){_NO_MORE}"
_DIR = _capital_forms(DIRECTIONS)
_DIR_SHORT = _capital_forms("N S E W NE NW SE SW")
# Before the name words; only an abbreviation takes a dot.
_LEADING = rf"(?:(?:{_DIR_SHORT}\.?|{_DIR}) )?"
_FIRST = rf"(?:St\.|ST\.|{_CAPWORD}|[0-9]+(?i:st|nd|rd|th))"
_NAMEWORD = rf"(?:{_FIRST}|of|the)"
_HOUSE = (
    rf"(?<![0-9{_LETTERS}$])(?<![0-9][-/.,:])[0-9]{{1,6}}"
    rf"(?:[-/][0-9]{{1,6}}(?![0-9{_LETTERS}])| 1/2|[A-Za-z](?![0-9{_LETTERS}]))? "
)
_ROAD = "(?:" + "|".join(
    " ".join(_capital_forms(w) for w in road.split()) for road in ROADS) + ")"
# A house number with no leading zero (a letter glued to it is not looked into).
_HOUSE_NUMBER = (
    rf"(?<![0-9{_LETTERS}$])(?<![0-9][-/.,:])"
    rf"(?:[1-9][0-9]{{0,5}}(?:[-/][1-9][0-9]{{0,5}}(?![0-9{_LETTERS}])| 1/2"
    rf"|[A-Za-z](?![0-9{_LETTERS}]))?|0[0-9]{{0,5}}[-/][1-9][0-9]{{0,5}}(?![0-9{_LETTERS}])"
    rf"|0[0-9]{{0,5}}[A-Za-z](?![0-9{_LETTERS}])) "
)
# The same for the types of LONG_NUMBER_TYPES: four or five digits stand in front of the space.
_LONG_HOUSE = (
    rf"(?<![0-9{_LETTERS}$])(?<![0-9][-/.,:])(?:[0-9]{{1,6}}[-/])?[0-9]{{4,5}} "
)
_LONG_NUMBER = (
    rf"(?<![0-9{_LETTERS}$])(?<![0-9][-/.,:])(?:[0-9]{{1,6}}[-/])?[1-9][0-9]{{3,4}} "
)
# Streets named the French way: "8327 rue Belvédère", "12 montée de l'Église".
FRENCH_TYPES = "rue chemin avenue boulevard côte rang montée place route"
FRENCH_SHORT = "boul av"  # with their dot
FRENCH_DIRECTIONS = "Est Ouest Nord Sud O"
_FRENCH_LINK = "(?:(?:de|du|des|la) ){0,2}(?:[a-z]['’])?"  # "de la ", "de l'", "d'"
# "Gagnon Apt 4": behind the first name word, a unit word with its number is no part of it.
_SAINT = rf"(?:(?:St|ST)\.(?= {_U})|{_CAPWORD})"  # "rue St. Jean"
_FRENCH_NAME = (
    rf"(?!(?:{_forms(UNIT_WORDS)})\.? (?:(?:# ?)?[0-9]|[A-Z](?![A-Za-z]))){_SAINT}"
)
_FRENCH = re.compile(
    _HOUSE + rf"(?:{_forms(FRENCH_TYPES)}|(?:{_forms(FRENCH_SHORT)})\.) {_FRENCH_LINK}"
    rf"(?:[0-9]+[a-z] {_capital_forms(FRENCH_TYPES)}{_NO_MORE}|{_SAINT}(?: {_FRENCH_NAME}){{0,2}})"
)
# A street named by a number alone: "10230 104 Street".
_NUMBERED = re.compile(
    "(?=(" + rf"(?:{_HOUSE_NUMBER}[0-9]{{1,3}} {_TYPE}|{_LONG_NUMBER}[0-9]{{1,3}} {_LONG_TYPE})))"
)
_STREETS = [
    *(re.compile(house + rf"{_LEADING}{_FIRST} (?:{_NAMEWORD} ){{0,3}}{kind}")
      for house, kind in ((_HOUSE, _TYPE), (_LONG_HOUSE, _LONG_TYPE))),
    # Overlapping, as a road's number can be the next house number: "1 Road 43 Rd 5".
    re.compile("(?=(" + _HOUSE + rf"{_LEADING}{_ROAD} [0-9]{{1,4}}{_NO_MORE}))"),
    # A numbered street, "79 SW 13 St", and a grid address, "106 W 540 S".
    *(re.compile(house + rf"(?:{_DIR_SHORT}\.?|{_DIR}) [0-9]{{1,6}} {kind}")
      for house, kind in ((_HOUSE, _TYPE), (_LONG_HOUSE, _LONG_TYPE))),
    # In a grid address the long number can stand behind the direction: "5 W 10001 Line".
    re.compile(_HOUSE + rf"(?:{_DIR_SHORT}\.?|{_DIR}) [0-9]{{4,5}} {_LONG_TYPE}"),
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
_TRAILING = re.compile(rf" (?:{_DIR}|{_capital_forms(FRENCH_DIRECTIONS)}){_NO_MORE}")
_UNIT = re.compile(
    rf",? (?:{_forms(UNIT_WORDS)}\.? (?:(?:# ?)?[0-9]{{1,6}}[A-Za-z]?|[A-Z])"
    rf"|# ?[0-9]{{1,6}}[A-Za-z]?"
    # A floor is a unit too: "8th Floor", "Floor 3".
    rf"|[0-9]{{1,2}}(?:st|nd|rd|th|ST|ND|RD|TH) (?:floor|Floor|FLOOR)"
    rf"|(?:Floor|FLOOR) [0-9]{{1,2}})(?![0-9{_LETTERS}])"
)


# House number, direction, one to four name words and a unit: "1050 Bewick Apt 4". No name
# word holds a digit behind its start, but a unit's number can be the next house number, so
# the lookahead finds overlapping matches too.
_UNIT_ONLY = re.compile(
    "(?=(" + _HOUSE + rf"(?:{_DIR_SHORT}\.? )?{_FIRST}(?: {_FIRST}){{0,3}},? "
    rf"(?:{_capital_forms(UNIT_ONLY_WORDS)})\.? (?:# ?)?[0-9]{{1,5}}[A-Za-z]?(?![0-9{_LETTERS}])))"
)


def _extend(work, end):
    """The end of an address with its direction and unit."""
    for pattern in (_TRAILING, _UNIT):
        dot = 1 if work[end:end + 1] == "." and _SHORT_END.search(work, 0, end) else 0
        found = pattern.match(work, end + dot)
        if found:
            end = found.end()
    return end


# Town, state, code and country (round 9). A tail stands behind an address; a town, a state and a
# code are an address without a street too.
_PROVINCES = "AB BC MB NB NL NS NT NU ON PE QC SK YT"
_ZIP4_MARK = "\x01"  # stands for a character of a ZIP+4 that _ZIP4 found
_COUNTRIES = ("United States of America", "United States", "U.S.A.", "USA", "Canada")
# A code behind a state or a word: an optional mark, one to three spaces, then five digits with
# nothing glued on or a ZIP+4 found before.
_CODE_GAP = (rf" {{1,3}}(?:{_D}{{5}}(?![0-9{_LETTERS}-])"
             rf"|{_ZIP4_MARK}{{10}}(?![{_MATCHED}{_ZIP4_MARK}]))")
_CODE = rf"[.,]?{_CODE_GAP}"


def _country_pattern() -> str:
    """Not where the word goes on: "Canada's" and "Canada-based" are other words. Nor with a
    code behind it: there the word may be the one in front of a code ("Dunmere, Canada 62704").
    The last dot of "U.S.A." is the mark of such a code already."""
    forms = [f for c in _COUNTRIES for f in (c, c.upper())]
    dotted = _alternatives(f for f in forms if f.endswith("."))
    plain = _alternatives(f for f in forms if not f.endswith("."))
    return (rf",? {{1,2}}(?:{dotted}{_NO_MORE}(?!{_CODE_GAP})"
            rf"|{plain}{_NO_MORE}(?!{_CODE}))")


_COUNTRY = _country_pattern()


def _with_tail(work: str, end: int) -> int:
    """The end of an address with the longest tail behind it."""
    dot = 1 if work[end:end + 1] == "." and _SHORT_END.search(work, 0, end) else 0
    ends = [m.end() for p in _TAILS if (m := p.match(work, end + dot))]
    return max(ends, default=end)


def _street_spans(work: str):
    """The addresses without what a tail adds."""
    spans = [m.span() for m in _BOX.finditer(work)]
    # A numbered street goes first: no other street begins inside it ("104 Avenue B").
    numbered = [(m.start(), m.end(1)) for m in _NUMBERED.finditer(work)]
    spans += [m.span(1) for m in _UNIT_ONLY.finditer(work)
              if not any(a < m.start() < b for a, b in numbered)]
    spans += [(start, _extend(work, end)) for start, end in numbered]
    named = [(m.start(), m.end(pattern.groups))
             for pattern in _STREETS for m in pattern.finditer(work)
             if not any(a < m.start() < b for a, b in numbered)]
    spans += [(start, _extend(work, end)) for start, end in named]
    # A French street goes last: not at a number inside another ("23 North 2256 Place Gate").
    spans += [(m.start(), _extend(work, m.end())) for m in _FRENCH.finditer(work)
              if not any(a < m.start() < b for a, b in [*numbered, *named])]
    return _merge(spans)


def _address_spans(work: str, zip4=()):
    """`zip4` is where the ZIP+4 codes are that were found before."""
    marked = work
    for start, end in zip4:
        marked = marked[:start] + _ZIP4_MARK * (end - start) + marked[end:]
    spans = [(start, _with_tail(marked, end)) for start, end in _street_spans(work)]
    spans += [m.span() for m in _ALONE.finditer(marked)]
    return _merge(spans)


# -- numbers that explain themselves --------------------------------------------------------

_HEX = "[0-9A-Fa-f]"
_MAC = re.compile(
    rf"{_NOT_BEFORE}(?<!{_HEX}[:-])(?=(?:{_HEX}{{2}}[:-]){{0,5}}[0-9]?[A-Fa-f])"
    rf"{_HEX}{{2}}([:-])(?:{_HEX}{{2}}\1){{4}}{_HEX}{{2}}{_NOT_AFTER}(?![:-]{_HEX})"
)
# Cisco's way of writing a MAC address: all capitals or all small.
_MAC_DOTTED = re.compile(
    rf"{_NOT_BEFORE}(?<!{_HEX}\.)(?:[0-9a-f]{{4}}(?:\.[0-9a-f]{{4}}){{2}}"
    rf"|[0-9A-F]{{4}}(?:\.[0-9A-F]{{4}}){{2}}){_NOT_AFTER}(?!\.{_HEX})"
)


def _mac_dotted_ok(text: str) -> bool:
    return re.search("[A-Fa-f]", text) is not None and re.search(_D, text) is not None


# A ZIP+4, or a health number of Alberta.
_ZIP4 = re.compile(rf"(?<![A-Za-z0-9-]){_D}{{5}}-{_D}{{4}}(?![A-Za-z0-9-])")
# Rural routes.
_RURAL = re.compile(rf"{_NOT_BEFORE}(?:RR|R\.R\.)(?: #?)?{_D}{{1,3}}{_NOT_AFTER}")
_VIN_CHAR = "[A-HJ-NPR-Z0-9]"
_VIN = re.compile(rf"{_NOT_BEFORE}{_VIN_CHAR}{{12}}{_D}{{5}}{_NOT_AFTER}")
_MEDICARE = re.compile(
    rf"{_NOT_BEFORE}[1-9][A-Z][A-Z0-9]{_D}-[A-Z][A-Z0-9]{_D}-[A-Z]{{2}}{_D}{{2}}{_NOT_AFTER}"
)
_BUSINESS = re.compile(rf"{_NOT_BEFORE}{_D}{{9}} ?R[TCPMRZ]{_D}{{4}}{_NOT_AFTER}")


# Round 3. Health numbers: ten digits in 4-3-3, or with two capitals glued on.
_HEALTH_10 = re.compile(
    rf"{_NOT_BEFORE}(?<!{_D}[ -])[1-9]{_D}{{3}}([ -]){_D}{{3}}\1{_D}{{3}}"
    rf"(?:(?:\1| )[A-Z]{{2}}{_NOT_AFTER}|{_NOT_AFTER}(?![ -]{_D}))"
)
_HEALTH_GLUED = re.compile(rf"{_NOT_BEFORE}[1-9]{_D}{{9}}[A-Z]{{2}}{_NOT_AFTER}")
# Quebec: four capitals, then year, month, day and two more digits.
_HEALTH_QC = re.compile(
    rf"{_NOT_BEFORE}[A-Z]{{4}}( ?){_D}{{2}}(?:0[1-9]|1[0-2]|5[1-9]|6[0-2])\1"
    rf"(?:0[1-9]|[12]{_D}|3[01]){_D}{{2}}{_NOT_AFTER}"
)
_MBI = "[AC-HJKMNPQRT-Y]"  # no S L O I B Z
_MEDICARE_PLAIN = re.compile(
    rf"{_NOT_BEFORE}[1-9]{_MBI}(?:{_MBI}|{_D}){_D}{_MBI}(?:{_MBI}|{_D}){_D}{_MBI}{{2}}{_D}{{2}}"
    + _NOT_AFTER
)


# Round 3. Driver's licences of Ontario and Quebec.
_LICENCE = re.compile(
    rf"{_NOT_BEFORE}[A-Z](?:{_D}{{14}}|{_D}{{4}}([ -]){_D}{{5}}\1{_D}{{5}}"
    rf"|{_D}{{12}}|{_D}{{4}}-{_D}{{6}}-{_D}{{2}}){_NOT_AFTER}"
)
_IMEI_DASHED = re.compile(rf"{_NOT_BEFORE}{_D}{{2}}-{_D}{{6}}-{_D}{{6}}-{_D}{_NOT_AFTER}")
_IMEI = re.compile(rf"{_NOT_BEFORE}(?:01|35|86){_D}{{13}}{_NOT_AFTER}")


# Account handles. A dot stands between two other characters; behind the last dot, the part
# that ends an address of the web or of mail makes it none.
_HANDLE = re.compile(r"(?<![^ (\[\"'])@[A-Za-z](?:\.?[A-Za-z0-9_]){2,}")
_WEB_ENDS = "com net org edu gov ca us uk io co".split()


def _handle_spans(work: str):
    out = []
    for found in _HANDLE.finditer(work):
        head, dot, last = found.group().rpartition(".")
        if not (dot and last.lower() in _WEB_ENDS):
            out.append(found.span())
    return out


def _vin_ok(text: str) -> bool:
    return sum(c.isalpha() for c in text) >= 2


# -- ZIP codes behind a state ---------------------------------------------------------------

# State: (full name, the first two digits of its ZIP codes).
STATES = {
    "AL": ("Alabama", "35-36"), "AK": ("Alaska", "99"), "AZ": ("Arizona", "85-86"),
    "AR": ("Arkansas", "71-72"), "CA": ("California", "90-96"), "CO": ("Colorado", "80-81"),
    "CT": ("Connecticut", "06"), "DE": ("Delaware", "19"), "DC": ("", "20"),
    "FL": ("Florida", "32-34"), "GA": ("Georgia", "30-31 39"), "HI": ("Hawaii", "96"),
    "ID": ("Idaho", "83"), "IL": ("Illinois", "60-62"), "IN": ("Indiana", "46-47"),
    "IA": ("Iowa", "50-52"), "KS": ("Kansas", "66-67"), "KY": ("Kentucky", "40-42"),
    "LA": ("Louisiana", "70-71"), "ME": ("Maine", "03-04"), "MD": ("Maryland", "20-21"),
    "MA": ("Massachusetts", "01-02"), "MI": ("Michigan", "48-49"),
    "MN": ("Minnesota", "55-56"), "MS": ("Mississippi", "38-39"), "MO": ("Missouri", "63-65"),
    "MT": ("Montana", "59"), "NE": ("Nebraska", "68-69"), "NV": ("Nevada", "88-89"),
    "NH": ("New Hampshire", "03"), "NJ": ("New Jersey", "07-08"),
    "NM": ("New Mexico", "87-88"), "NY": ("New York", "10-14"),
    "NC": ("North Carolina", "27-28"), "ND": ("North Dakota", "58"), "OH": ("Ohio", "43-45"),
    "OK": ("Oklahoma", "73-74"), "OR": ("Oregon", "97"), "PA": ("Pennsylvania", "15-19"),
    "PR": ("Puerto Rico", "00"), "RI": ("Rhode Island", "02"), "SC": ("South Carolina", "29"),
    "SD": ("South Dakota", "57"), "TN": ("Tennessee", "37-38"), "TX": ("Texas", "75-79 88"),
    "UT": ("Utah", "84"), "VT": ("Vermont", "05"), "VA": ("Virginia", "20 22-24"),
    "WA": ("Washington", "98-99"), "WV": ("West Virginia", "24-26"),
    "WI": ("Wisconsin", "53-54"), "WY": ("Wyoming", "82-83"),
}


def zip_prefixes(ranges: str) -> list[str]:
    out = []
    for part in ranges.split():
        low, _, high = part.partition("-")
        out += [f"{n:02}" for n in range(int(low), int(high or low) + 1)]
    return out


def _state_zips() -> list[re.Pattern]:
    patterns = []
    for code, (full, ranges) in STATES.items():
        # A comma may follow, behind the two letters also a period ("NJ. 08054").
        names = [rf"{_NOT_BEFORE}{code}[,.]?"]
        if full:  # a capital first letter in each word, either case behind it
            names.append(" ".join(f"{w[0]}(?i:{w[1:]})" for w in full.split()) + ",?")
        prefix = "|".join(zip_prefixes(ranges))
        patterns.append(re.compile(
            rf"(?:{'|'.join(names)}) {{1,3}}(?P<zip>(?:{prefix}){_D}{{3}}(?:-{_D}{{4}})?){_NOT_AFTER}"
        ))
    return patterns


_STATE_ZIPS = _state_zips()


def _tail_patterns():
    """The forms of a tail, and the town, state and code that need no street."""
    state = rf"{_alternatives([*STATES, *_PROVINCES.split()])}{_NO_MORE}"
    code = _CODE
    word = rf"(?:St\.|ST\.|{_CAPWORD})"
    # A tail ends at the state only where no broken code stands behind it: five digits and a
    # hyphen that make no ZIP+4 ("IL 62704-12"), or up to six digits with a letter outside ASCII
    # glued on. Such a state is left alone, so that its ZIP code is still found behind it.
    whole = rf"(?![.,]? {{1,3}}(?:{_D}{{5}}-|{_D}{{1,6}}[{_ACCENTED}]))"

    def words(count):
        return " ".join([word] * count)

    forms = [rf",? {state}{code}"]
    for count in (1, 2, 3):
        town = words(count)
        forms += [rf", {town},? {state}(?:{code}|{whole})", rf" {town}, {state}(?:{code}|{whole})",
                  rf" {town} {state}{code}"]
        for more in (1, 2):
            forms += [rf", {town}, {words(more)}{code}", rf" {town}, {words(more)}{code}"]
    tails = [re.compile(rf"{form}(?:{_COUNTRY})?") for form in forms]
    alone = re.compile(
        rf"(?<![0-9{_LETTERS}'’.-]){word}(?: {word}){{0,2}}, {state}{code}(?:{_COUNTRY})?")
    return tails, alone


_TAILS, _ALONE = _tail_patterns()


def _zip_spans(work: str, streets: str):
    """`streets` is the line with the addresses taken but not their tails: a state in the tail of
    an address still has its ZIP code behind it."""
    return [m.span("zip") for pattern in _STATE_ZIPS for m in pattern.finditer(streets)
            if _MATCHED not in work[slice(*m.span("zip"))]]


# -- labelled values ------------------------------------------------------------------------

# Shape of the value -> kind -> labels, words apart by spaces.
LABELS = {
    "d9": {"routing": "routing, aba, rtn", "ssn": "ssn, social security",
           "sin": "sin, social insurance"},
    "transit": {"routing": "transit number, transit no, branch transit"},
    "d3": {"routing": "institution number, institution no, institution code"},
    "cvv": {"cvv": "cvv, cvc, cvv2, cvc2, security code, 3-digit code, "
                    "4-digit code, card code"},
    "pin": {"pin": "pin"},
    "zip": {"zip": "zip, zip code, postal code, post code"},
    "imei": {"imei": "imei"},
    "tax": {"taxid": "ein, fein, tin, itin, tax id, tax identification, taxpayer id, "
                     "taxpayer identification, employer identification, business number, "
                     "gst, hst"},
    "passport": {"passport": "passport, ppt"},
    "plate": {"plate": "plate"},
    "vin": {"vin": "vin, vehicle identification, vehicle identifier, vehicle id"},
    "id": {
        "account": "account, acct",
        "licence": "driver license, drivers license, driver licence, dl, license number, "
                   "licence number, certificate number, permit number, operator license, "
                   "operator licence",
        "health": "health card, health number, ohip, phn, ramq, medicare, "
                  "medicaid, mbi, beneficiary, health plan, policy number, policy no, "
                  "policy id, insurance id, insurance number, subscriber id, mrn, "
                  "medical record, patient id, hcn, hsn, uli, mcp, nam, phin",
        "id": "employee id, employee number, staff id, customer id, customer number, "
              "client id, member id, membership number, student id, student number, "
              "badge number, national id, badge",
    },
    # Round 8. A role word alone, and the labels of codes that may hold hyphens.
    "bare": {"id": "employee, employees, customer, customers, client, clients, member, members, "
                   "patient, patients, student, students, subscriber, subscribers, with id, "
                   "with the id, with identifier, with the identifier"},
    "token": {"id": "biometric identifier, biometric id, unique identifier, unique id, "
                    "device identifier, device id"},
    "word": {"login": "user name, user id, gamertag, handle, screen name"},
    "screen": {"login": "login, logon"},
    "secret": {"secret": "password, passcode, passphrase, pwd, api key, secret key, "
                         "access key, access token, auth token, pw, token, bearer, secret, "
                         "client secret, temporary password, temp password"},
}
# Labels that are common words in small letters: found in capitals only.
CAPITALS = frozenset("nam mcp uli hsn hcn phin ppt".split())
# A label that ends in one of these words is also found with an "s" behind it, and so are these
# labels ("employee ids", "api keys", "SSNs").
PLURAL_WORDS = frozenset("number id no identifier plate key".split())
PLURAL_LABELS = frozenset("ssn mrn".split())


def plural(label: str) -> bool:
    return label.split()[-1] in PLURAL_WORDS or label in PLURAL_LABELS
# Labels that need something behind them: name -> (value shape, {kind: labels}).
# "stem" and "stemdot": an ending; "chart": an ending, ':' or '#'; "user" and "pass": ':' or '='.
CONDITIONAL = {
    "stem": ("id", {
        "id": "employee, staff, payroll, customer, client, member, membership, student, "
              "loyalty, national",
        "health": "hospital, patient, subscriber, health, health care, health services, care card, "
                  "policy, "
                  "insurance",
        "licence": "licence, license, certificate, permit",
    }),
    "stemdot": ("id", {"id": "emp, cust", "health": "hosp"}),
    "chart": ("id", {"health": "chart"}),
    "user": ("word", {"login": "user"}),
    "pass": ("secret", {"secret": "pass"}),
    "ss": ("d9", {"ssn": "ss"}),
    "social": ("d9", {"ssn": "social"}),
    # Court case numbers (round 6). "docket" takes an ending, ':' or '#', as "chart".
    "court": ("case", {"case": "court file, civil action, cause, appeal, criminal action"}),
    "docket": ("case", {"case": "docket"}),
    # Support desks and offices have cases, and statistics and catalogues index numbers, in
    # digits alone: behind these labels such a value is none.
    "lone": ("office", {"case": "case, index"}),
}
_ENDING = r"[ _-]?(?:(?i:numbers?|nbr|num|nos?|ids?)(?![A-Za-z0-9])|#)"
_SKIPPED = r"[ \"'*_)\]]{0,2}"  # what may stand in front of a sign
CONDITIONS = {
    "stem": rf"(?={_ENDING})",
    "stemdot": rf"\.?(?={_ENDING})",
    "chart": rf"(?={_ENDING}|{_SKIPPED}[:#])",
    "user": rf"(?={_SKIPPED}[:=])",
    "pass": rf"(?={_SKIPPED}[:=])",
    "ss": rf"(?={_ENDING})",
    "social": rf"(?= ?(?i:is)(?![A-Za-z0-9])|{_SKIPPED}[:#])",
    "court": rf"(?={_ENDING})",
    "lone": rf"(?={_ENDING})",
    "docket": rf"(?={_ENDING}|{_SKIPPED}[:#])",
}
GAP_WORDS = "number numbers no nos num nbr code id ids is was are of the as which such"
DOTTED_WORDS = "no num nbr"  # a dot belongs to the gap only behind these
GAP_CHARS = " :#,-=()[]\"'*|_"
SIGNS = ":="

_ALNUM_END = rf"(?!{_A})"
# Every printable ASCII character but the space; a secret does not end in one of the closers.
_PRINTABLE = "!-~"
CLOSERS = ".,;:*)\"'"
SECRET_SIGNS = "!@#$%^&+=?~"
_CAP = "[A-Z0-9]"


def _any_of(shape: str) -> str:
    return rf"(?:{shape}){_ALNUM_END}"


_SHAPES = {
    "d9": _any_of(f"{_D}{{9}}"),
    "transit": _any_of(f"{_D}{{5}}(?:-{_D}{{3}}(?!{_A}))?"),
    "d3": _any_of(f"{_D}{{3}}"),
    "cvv": _any_of(f"{_D}{{3,4}}"),
    "pin": _any_of(f"{_D}{{4,8}}"),
    "zip": _any_of(f"{_D}{{5}}(?:-{_D}{{4}}(?!{_A}))?"),
    "imei": _any_of(f"{_D}{{15}}|{_D}{{2}}-{_D}{{6}}-{_D}{{6}}-{_D}"),
    "tax": _any_of(f"{_D}{{2}}-{_D}{{7}}|{_D}{{8,11}}|{_D}{{3}}-{_D}{{2}}-{_D}{{4}}"),
    # Six to nine characters, at most two letters in front.
    "passport": rf"(?={_CAP}{{6,9}}{_ALNUM_END})[A-Z]{{0,2}}{_D}{{5,9}}{_ALNUM_END}",
    # One group of five to ten; two of two to four with a space; or groups joined by hyphens, the
    # first of one to four and the others of one to six. A digit somewhere.
    "plate": _any_of(rf"{_CAP}{{1,4}}(?:-{_CAP}{{1,6}}{_ALNUM_END})+|{_CAP}{{2,4}} {_CAP}{{2,4}}"
                     rf"|{_CAP}{{5,10}}"),
    "vin": _any_of(f"{_VIN_CHAR}{{17}}"),
    # Letters and digits with single - / . inside. A space goes on when what follows starts
    # with two capitals or digits that hold a digit within six.
    "id": rf"{_A}+(?:(?:[-/.]| (?=(?:{_D}{_A}|{_CAP}{{1,5}}{_D}))){_A}+)*",
    "word": rf"{_A}+(?:[._-]{{1,3}}{_A}+)*",
    "screen": rf"{_A}+(?:[._-]{{1,3}}{_A}+)*",
    "secret": rf"(?![{re.escape(CLOSERS)}])"
              rf"(?:[{re.escape(CLOSERS)}]{{0,2}}(?![{re.escape(CLOSERS)}])[{_PRINTABLE}])+",
    # A court case number: as "id", also with ':' behind a first group of one or two digits
    # ("2:19-cv-01234"). A space goes on only behind a digit or a capital, and also in front of
    # two capitals and a space with a digit behind it ("2021 CV 000123").
    "case": rf"(?:{_D}{{1,2}}:(?={_A}))?"
            rf"{_A}+(?:(?:[-/.]|(?<=[0-9A-Z]) (?=(?:{_D}{_A}|{_CAP}{{1,5}}{_D}|[A-Z]{{2}} {_D})))"
            rf"{_A}+)*",
}
_SHAPES["office"] = _SHAPES["case"]  # the same, but digits alone are no value
# Round 8. Behind a role word: no space inside, a capital or a digit in front.
_SHAPES["bare"] = rf"(?=[A-Z0-9]){_A}+(?:[-/.]{_A}+)*"
_SHAPES["token"] = rf"{_A}+(?:-{_A}+)*"
# A software's "use case" and "test case": "case" is no label behind one of these words.
_NOT_BEHIND = {"case": "".join(rf"(?<!(?<![A-Za-z])(?i:{word})[ _-])" for word in ("use", "test"))}
_SHAPE_RE = {name: re.compile(pattern) for name, pattern in _SHAPES.items()}
# What the id shape also takes: one run of capitals and digits with two digits or more.
_RUN = re.compile(rf"{_CAP}{{5,16}}{_ALNUM_END}")
# The shapes of one step do not see what an earlier step matched.
# Inside a step, a shape named here sees what the ones before it have found.
_IN_TURN = (("id",), ("bare",), ("token",))
_STEPS = (("d9", "transit", "d3", "cvv", "pin", "zip", "imei", "tax"),
          ("passport", "plate", "vin"), ("id", "bare", "token"), ("word", "screen"),
          ("secret",), ("case", "office"))
# No case number, although it has two digits in a row: one to four digits alone, with or
# without a decimal part of one or two, and a date.
_NOT_CASE = re.compile(
    rf"{_D}{{1,4}}(?:\.{_D}{{1,2}})?|{_D}{{4}}[-/.]{_D}{{1,2}}[-/.]{_D}{{1,2}}"
    rf"|{_D}{{1,2}}[-/.]{_D}{{1,2}}[-/.]{_D}{{4}}"
)


_HUMP = re.compile("[a-z][A-Z]")


# -- lists (round 8): further values behind a value of a label, or behind a code -----------------

LIST_SEPARATORS = (", and ", ", or ", ", ", " and ", " or ", " & ", "; ", " / ")
_LIST_SEP = re.compile("|".join(map(re.escape, LIST_SEPARATORS)))
# Behind these an item is a token with five digits in a row.
_CODE_SHAPES = ("id", "bare", "token")
_ITEM = re.compile(rf"{_A}+(?:[-/.]{_A}+)*")
# Behind these an item has the same shape, without a space.
_ITEM_SHAPES = {name: _SHAPE_RE[name] for name in ("d9", "tax", "passport", "vin")}
_ITEM_SHAPES["plate"] = re.compile(
    _any_of(rf"{_CAP}{{1,4}}(?:-{_CAP}{{1,6}}{_ALNUM_END})+|{_CAP}{{5,10}}"))


def _list_at(shape: str, work: str, end: int):
    """The items of the list that goes on at `end`, behind a value of this shape."""
    while shape in _CODE_SHAPES or shape in _ITEM_SHAPES:
        separator = _LIST_SEP.match(work, end)
        if not separator:
            return
        if shape in _CODE_SHAPES:
            item = _ITEM.match(work, separator.end())
            if not item or not re.search(f"{_D}{{5}}", item.group()):
                return
        else:
            item = _ITEM_SHAPES[shape].match(work, separator.end())
            if not item or not _value_ok(shape, item.group(), False):
                return
        yield item.span()
        end = item.end()


# The "s" of a plural. A capital one only behind a capital: "userIDS", while in "idS8U" the "S"
# starts the next part of the word.
_PLURAL_S = "(?:(?-i:s)|(?<=(?-i:[A-Z]))(?-i:S))?"


def _label_pattern(label: str, plurals: bool) -> str:
    words = label.split()
    out = []
    for i, word in enumerate(words):
        if i + 1 < len(words):
            out.append(f"({word})(?:['’]s(?![A-Za-z]))?")
        else:
            out.append(f"({word}{_PLURAL_S if plurals and plural(label.lower()) else ''})")
    return "[ _-]?".join(out)


def _labels() -> list[tuple[str, str, re.Pattern, str | None]]:
    out = []
    plain = [(shape, kinds, None) for shape, kinds in LABELS.items()]
    conditional = [(shape, kinds, name) for name, (shape, kinds) in CONDITIONAL.items()]
    for shape, kinds, condition in plain + conditional:
        for kind, labels in kinds.items():
            for label in labels.split(", "):
                plurals = shape != "bare"  # the role words name their plurals
                word = (_label_pattern(label.upper(), plurals) if label in CAPITALS
                        else f"(?i:{_label_pattern(label, plurals)})")
                pattern = re.compile(
                    rf"(?<![A-Za-z]){_NOT_BEHIND.get(label, '')}{word}"
                    # The end of a word, or of a part in camel case: "accountNumber". "cvv2"
                    # takes no digit behind it: "cvv228" is "cvv" and its value.
                    + (r"(?![A-Za-z0-9])" if label[-1].isdigit()
                       else r"(?![A-Za-z])" if shape == "bare"  # no camel case end
                       else r"(?:(?![A-Za-z])|(?<=[a-z])(?=[A-Z]))")
                    # "social security code" is read as the card's "security code".
                    + (r"(?!(?<=(?i:social)[ _-](?i:security))[ _-](?i:code)(?![A-Za-z]))"
                       if label == "social security" else "")
                    + CONDITIONS.get(condition, "")
                )
                out.append((shape, kind, pattern, condition))
    return out


_LABEL_RES = _labels()
_GAP_WORD = re.compile(
    rf"(?i:(?P<word>{'|'.join(sorted(GAP_WORDS.split(), key=len, reverse=True))}))(?!{_A})"
)


def _gap(work: str, p: int, dot: bool):
    """Where the gap behind a label that ends at p ends, and whether it holds ':' or '='.

    `dot`: the label ends in a word that takes one ("policy no.").
    """
    sign = False
    while p < len(work):
        word = _GAP_WORD.match(work, p)
        if work[p] in GAP_CHARS:
            sign, dot, p = sign or work[p] in SIGNS, False, p + 1
        elif word:
            dot, p = word["word"].lower() in DOTTED_WORDS.split(), word.end()
        elif work[p] == "." and dot:
            dot, p = False, p + 1
        else:
            break
    return p, sign


def _value_ok(shape: str, text: str, sign: bool) -> bool:
    if shape == "id":
        # A run of three digits in some group; three or four digits alone are no value.
        return (re.search(f"{_D}{{3}}", text) is not None
                and re.fullmatch(f"{_D}{{3,4}}", text) is None)
    if shape == "office" and text.isdigit():
        return False
    if shape in ("case", "office"):
        return re.search(f"{_D}{{2}}", text) is not None and _NOT_CASE.fullmatch(text) is None
    if shape == "screen":  # "login": a bare word behind ':' is too often something else
        sign = False
        shape = "word"
    if shape == "word":
        return len(text) >= 3 and (sign or re.search("[0-9._]", text) is not None)
    if shape == "secret":
        return len(text) >= 6 and (
            any(c in SECRET_SIGNS or c in "0123456789" for c in text) or _mixed_letters(text))
    if shape == "plate":  # with a hyphen, at least five letters and digits
        return re.search(_D, text) is not None and (
            "-" not in text or len(text.replace("-", "")) >= 5)
    if shape == "bare":  # a capital and four digits that are no year, or six digits in front
        # Some four digits in a row that do not start with 19 or 20 ("FY2025" is a year). Five
        # digits in a row always hold such four.
        return ((text[0].isupper() and re.search(f"(?!19|20){_D}{{4}}", text) is not None)
                or re.match(f"{_D}{{6}}", text) is not None)
    if shape == "token":
        return len(text) >= 8 and re.search(_D, text) is not None
    return True


def _mixed_letters(text: str) -> bool:
    """A run of ten or more letters with a small letter and a capital behind its first."""
    return any(len(run) >= 10 and run != run.upper() and run[1:] != run[1:].lower()
               for run in re.findall("[A-Za-z]+", text))


def _value_at(shape: str, work: str, start: int, sign: bool):
    """The value of this shape that starts here, or None."""
    value = _SHAPE_RE[shape].match(work, start)
    # A numbered company ("1048822 Ontario Inc."): six to ten digits alone, a space, a capital.
    if (value and shape == "bare" and re.fullmatch(f"{_D}{{6,10}}", value.group())
            and re.match(" [A-Z]", work[value.end():value.end() + 2])):
        return None
    if value and _value_ok(shape, value.group(), sign):
        return value
    if shape == "id":
        run = _RUN.match(work, start)
        if run and sum(c in "0123456789" for c in run.group()) >= 2:
            return run
    return None


def _humped(work: str, found: re.Match) -> bool:
    """A capital behind a small letter inside one of the label's words."""
    for i, word in enumerate(found.groups()):
        start = found.start(i + 1)
        # The first letter of the label, or one behind a separator, can be either.
        if _HUMP.search(word[1:] if i == 0 or work[start - 1] in " _-." else word):
            return True
    return False


def _labelled(work: str, codes=()) -> list[tuple[int, int, str]]:
    starts = []  # (shape, kind, start of the value, sign)
    gaps = set()  # a value of a fixed shape does not run into the gap behind another label
    for shape, kind, pattern, condition in _LABEL_RES:
        for found in pattern.finditer(work):
            # No capital behind a small letter inside one word of a label ("pasSword").
            if _humped(work, found):
                continue
            start, sign = _gap(work, found.end(),
                                   found.groups()[-1].lower() in DOTTED_WORDS.split())
            gaps.update(range(found.end(), start))
            # "User: Lisa Buck" is left to the name model.
            if condition == "user" and work[start:start + 1].isascii() \
                    and work[start:start + 1].isupper():
                continue
            starts.append((shape, kind, start, sign))
    spans = []
    for step in _STEPS:
        found = []
        behind = []  # (shape, kind, end) of what a list can go on from
        seen = work
        if step in _STEPS[:2]:
            seen = "".join(_MATCHED if i in gaps else c for i, c in enumerate(work))
        if "id" in step:
            behind += [("id", kind, end) for _, end, kind in codes]
        for shapes in _IN_TURN if "id" in step else (step,):
            values = []
            for shape, kind, start, sign in starts:
                if shape in shapes:
                    value = _value_at(shape, seen, start, sign)
                    if value:
                        values.append((start, value.end(), kind))
                        behind.append((shape, kind, value.end()))
            # So a list ends in front of what a label of the same step has found.
            for start, end, _ in values:
                seen = seen[:start] + _MATCHED * (end - start) + seen[end:]
            found += values
        for shape, kind, end in behind:
            found += [(a, b, kind) for a, b in _list_at(shape, seen, end)]
        for start, end, kind in found:
            work = work[:start] + _MATCHED * (end - start) + work[end:]
        spans += found
    merged = []
    for start, end, kind in sorted(spans):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]), merged[-1][2])
        else:
            merged.append((start, end, kind))
    return merged


# Round 8. A code that carries its label: the kind it stands for -> the prefixes, in capitals.
PREFIXES = {"health": "MRN MED HPBN POL", "id": "EMP CUST CUS CID BIO", "account": "ACCT",
            "licence": "CERT LIC"}
_CODES = tuple(
    (kind, re.compile(rf"{_NOT_BEFORE}(?:{'|'.join(words.split())})(?:-[A-Z]?|_)?"
                      rf"{_D}{{5,12}}{_NOT_AFTER}"), None)
    for kind, words in PREFIXES.items()
)
_CODE_PATTERNS = frozenset(pattern for _, pattern, _ in _CODES)

# Order matters. The second item is the check that a candidate must also pass.
_KINDS = (
    ("email", _EMAIL, _email_ok),
    *_CODES,
    ("phone", _INTL, None),
    ("phone", _NANP, _phone_ok),
    ("card", _CARD, _card_ok),
    ("imei", _IMEI, luhn_ok),
    ("ssn", _SSN, None),
    ("ssn", _SSN_SPACED, None),
    ("sin", _SIN, luhn_ok),
    ("mac", _MAC, None),
    ("mac", _MAC_DOTTED, _mac_dotted_ok),
    ("vin", _VIN, _vin_ok),
    ("health", _MEDICARE, None),
    ("taxid", _BUSINESS, None),
    ("licence", _LICENCE, None),
    ("imei", _IMEI_DASHED, None),
    ("health", _MEDICARE_PLAIN, None),
    ("health", _HEALTH_QC, None),
    ("health", _HEALTH_10, None),
    ("health", _HEALTH_GLUED, None),
    ("zip", _ZIP4, None),
    ("address", _RURAL, None),
)
# Found after the kinds above, each by a function, in this order.
# A Canadian postal code takes "Canada" behind it (round 9).
_POSTAL_COUNTRY = re.compile(
    rf"(?:{_POSTAL.pattern})(?:,? {{1,2}}(?:Canada|CANADA)(?![0-9{_LETTERS}]))?", _POSTAL.flags
)
_MORE = (("ip", _ip_spans), ("birth", _birth_spans), ("address", _address_spans),
         ("postal", lambda work: [m.span() for m in _POSTAL_COUNTRY.finditer(work)]),
         ("zip", _zip_spans))


# -- round 10: what a label does not have to say ------------------------------------------------

# Behind one of these words, across the gap behind a label, the next value is no personal detail:
# it stays visible. Whole words in any case; one dot may follow ("Ref. no.").
TRADE_WORDS = (
    "order invoice ticket po purchase part serial tracking project sow receipt transaction "
    "shipment recall incident reference ref quote booking model sku item batch lot isbn memo "
    "feedback assessment campaign claim catalog product version release form section exhibit "
    "schedule flight confirmation rma work barcode upc ean gtin roll accession session encounter "
    "citation error issue dossier file application waybill lading imo complaint exp iat nbf "
    "timestamp epoch build commit bug case docket patent cusip isin"
)
_TRADE = re.compile(rf"(?<![A-Za-z])(?ai:{_alternatives_of(TRADE_WORDS)})(?![A-Za-z])")
# A code that starts with one of these, then a hyphen or a digit, names a thing of trade itself.
TRADE_PREFIXES = "INV ORD PO TKT INC PN SN SKU REF TXN SHP CLAIM RMA WO SO QU ISO ISBN COVID FORM"
_TRADE_PREFIX = re.compile(rf"{_alternatives_of(TRADE_PREFIXES)}[-0-9]")

# Identifiers known by their shape.
BARE_CODE_SHAPES = {
    # K4829175: one to three capitals, six to twelve digits, maybe a capital.
    "token": rf"[A-Z]{{1,3}}{_D}{{6,12}}[A-Z]?",
    # RX-204-88157: two to five groups of capitals and digits with single hyphens, the first of
    # one to six, the others of one to eight; a capital somewhere and five digits or more.
    "groups": rf"(?=[A-Z0-9-]*[A-Z])(?=(?:[A-Z-]*{_D}){{5}})"
              rf"[A-Z0-9]{{1,6}}(?:-[A-Z0-9]{{1,8}}){{1,4}}",
    # 4471-203-9958: three to five groups of digits with single hyphens, the first of two to six,
    # the others of one to ten; ten digits or more.
    "digits": rf"(?=(?:-?{_D}){{10}}){_D}{{2,6}}(?:-{_D}{{1,10}}){{2,4}}",
    # ZT 48 21 97 K: two capitals, six digits (maybe in pairs), a capital, spaces between.
    # Written together it is a "token".
    "pairs": rf"[A-Z]{{2}} (?:{_D}{{6}}|{_D}{{2}} {_D}{{2}} {_D}{{2}}) [A-Z]",
}
# Nor is one in front of a colon and a digit: "2025-03-14T09:30" is a time.
_BARE_CODES = [
    re.compile(rf"(?<![A-Za-z0-9#/_.-]){shape}(?![A-Za-z0-9_-]|[./]{_A}|:{_D})")
    for shape in BARE_CODE_SHAPES.values()
]
# A run of 9 to 19 digits with nothing that makes it an amount or a part of something longer.
_NUMBER = re.compile(
    rf"(?<![A-Za-z0-9$#.,/_-]){_D}{{9,19}}(?![A-Za-z0-9_]|[.,/-]{_D})"
)

# Two more labels. They are kept apart from LABELS, as they are read after everything above and
# what stands behind them has a shape of its own. kind -> labels.
EXPIRY_LABELS = ("exp, expires, expiry, expiration, exp date, expiry date, expiration date, "
                 "exp. date, valid thru, valid through, valid until, good thru")
TAIL_LABELS = ("ending in, ending with, ending, last four digits, last 4 digits, last four, "
               "last 4")
# "year ending 2027" is a period, not the end of a card number.
NOT_BEFORE_ENDING = "year years period quarter month months week weeks"
_NOT_PERIOD = "".join(f"(?<!(?i:{word}) )" for word in NOT_BEFORE_ENDING.split())
# kind -> labels, a dot behind the label is part of its gap, the value
_LATE = (
    ("expiry", EXPIRY_LABELS, True, "",
     re.compile(rf"(?:0[1-9]|1[0-2]) ?/ ?(?:{_D}{{4}}|{_D}{{2}})(?![0-9/])")),
    ("tail", TAIL_LABELS, False, _NOT_PERIOD, re.compile(rf"{_D}{{4}}(?![A-Za-z0-9-])")),
)
# Between two words: a space, "_", "-" or nothing. No possessive, as LABELS has.
_LATE_LABELS = [
    (kind, re.compile(
        rf"(?<![A-Za-z]){behind}"
        rf"(?ai:{'[ _-]?'.join(f'({word})' for word in label.replace('.', chr(92) + '.').split())})"
        + (r"(?![A-Za-z0-9])" if label[-1].isdigit()
           else r"(?:(?![A-Za-z])|(?<=[a-z])(?=[A-Z]))")), dot, value)
    for kind, labels, dot, behind, value in _LATE
    for label in labels.split(", ")
]


def _late_spans(work: str, line: str, edges) -> list[tuple[int, int, str]]:
    """What round 10 adds. `work` is the line with all that was found before taken, `line` the
    whole line: the patterns read the line, and a value counts where nothing of it is taken.
    What the line edges mask is taken too."""
    taken = bytearray(c == _MATCHED for c in work)
    for start, end in edges:
        taken[start:end] = b"\1" * (end - start)
    out = []

    def take(start, end, kind):
        if not any(taken[start:end]):
            taken[start:end] = b"\1" * (end - start)
            out.append((start, end, kind))

    def untaken():  # the line with all that is taken blanked out
        return "".join(_MATCHED if t else c for c, t in zip(line, taken))

    # A label or a trade word is read only where nothing of it is taken, and the gap behind it
    # ends at a character that is.
    for kind, pattern, dot, shape in _LATE_LABELS:
        for found in pattern.finditer(line):
            if any(taken[slice(*found.span())]) or _humped(line, found):
                continue
            value = shape.match(line, _gap(untaken(), found.end(), dot)[0])
            if value:
                take(*value.span(), kind)
    # A blocked value is only kept from the two kinds below: the line edges do not see this.
    # Every trade word speaks, also one that is the value of the word in front ("Booking ref").
    masked = untaken()
    for word in _TRADE.finditer(line):
        if _MATCHED in masked[slice(*word.span())]:  # as it was before any trade word
            continue
        value = _ITEM.match(masked, _gap(masked, word.end(), True)[0])
        if value:
            start, end = value.span()
            taken[start:end] = b"\1" * (end - start)
    for pattern in _BARE_CODES:
        for found in pattern.finditer(line):
            if not _TRADE_PREFIX.match(found.group()):
                take(*found.span(), "code")
    for found in _NUMBER.finditer(line):
        take(*found.span(), "number")
    return out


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
    line = work = text.translate(_NORMALISE)
    spans = []
    codes = []  # a list can go on behind them
    for kind, pattern, check in _KINDS:
        found = []
        # finditer consumes every candidate, also the ones that fail the check.
        for match in pattern.finditer(work):
            group = "digits" if match.groupdict().get("digits") else 0
            if check is None or check(
                    match if check in (_card_ok, _phone_ok) else match.group(group)):
                found.append(match.span(group))
        for start, end in found:
            work = work[:start] + _MATCHED * (end - start) + work[end:]
            spans.append((start, end, kind))
        if pattern in _CODE_PATTERNS:
            codes += [(start, end, kind) for start, end in found]
        if pattern is _NANP:
            # Behind all numbers are found: an extension does not take the next number.
            for start, end in found:
                more = _EXT.match(work, end)
                if more:
                    work = work[:end] + _MATCHED * (more.end() - end) + work[more.end():]
                    spans.remove((start, end, kind))
                    spans.append((start, more.end(), kind))
    streets = work  # with the addresses taken, but not their tails
    for kind, finder in _MORE:
        if kind == "address":
            for start, end in _street_spans(work):
                streets = streets[:start] + _MATCHED * (end - start) + streets[end:]
            found = finder(work, [(a, b) for a, b, k in spans if k == "zip"])
        elif kind == "zip":
            found = finder(work, streets)
        else:
            found = finder(work)
        for start, end in found:
            work = work[:start] + _MATCHED * (end - start) + work[end:]
            spans.append((start, end, kind))
    for start, end, kind in _labelled(work, codes):
        work = work[:start] + _MATCHED * (end - start) + work[end:]
        spans.append((start, end, kind))
    for start, end in _handle_spans(work):
        work = work[:start] + _MATCHED * (end - start) + work[end:]
        spans.append((start, end, "handle"))
    edges = _edge_spans(work)  # read without what round 10 adds, which gives way to them
    spans += _late_spans(work, line, edges)
    spans += [(start, end, "edge") for start, end in edges]
    spans = [s for s in spans
             if not (s[2] == "phone" and _toll_free(line[s[0]:s[1]]))]
    return sorted(spans)


def mask(text: str) -> str:
    out = ["."] * len(text)
    for start, end, _ in find_spans(text):
        out[start:end] = "X" * (end - start)
    return "".join(out)
