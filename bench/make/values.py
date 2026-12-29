"""Generators of personal values.

Every generator takes a random.Random and returns a Value: the text as written,
its kind (section 1 of docs/BENCHMARK.md), its sub-kind, the tags of the way it
was written, and what a validator needs to check it.
"""

import datetime
import random
import string
import unicodedata
from typing import NamedTuple

from bench.make import checks as c

LETTERS = string.ascii_uppercase
DIGITS = string.digits


class Value(NamedTuple):
    text: str
    kind: str
    sub: str
    tags: tuple = ()
    check: dict = {}


class Person(NamedTuple):
    given: str
    middle: str
    surname: str
    gender: str
    title: str
    birth: datetime.date
    source: str = ""  # how the name was drawn, see people.py


def pick(rng, weights):
    """Choose a key of {key: weight}."""
    return rng.choices(list(weights), list(weights.values()))[0]


def digits(rng, n):
    return "".join(rng.choice(DIGITS) for _ in range(n))


def letters(rng, n, alphabet=LETTERS):
    return "".join(rng.choice(alphabet) for _ in range(n))


def plain_letters(text):
    """Upper-case A-Z only, accents removed."""
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text.upper() if ch in LETTERS)


def random_birth(rng):
    first = datetime.date(1930, 1, 1).toordinal()
    last = datetime.date(2015, 12, 31).toordinal()
    return datetime.date.fromordinal(rng.randint(first, last))


def fill_shape(rng, shape, first=None):
    """Fill a licence or plate shape; `first` fixes the leading letter."""
    out, prefix = [], ""
    if shape.startswith("WDL"):
        prefix, shape = "WDL", shape[3:]
    for i, ch in enumerate(shape):
        if ch == "A":
            out.append(first if i == 0 and first else rng.choice(LETTERS))
        elif ch == "9":
            out.append(rng.choice(DIGITS))
        elif ch == "X":
            out.append(rng.choice(LETTERS + DIGITS))
        else:
            out.append(ch)
    return prefix + "".join(out)


# --- dates ------------------------------------------------------------------

DATE_FORMS = ("month_day_year", "mon_day_year", "day_month_year", "slashes", "iso",
              "dd_mon_yyyy", "short", "ordinal")


def write_date(date, form):
    month = c.MONTHS[date.month - 1]
    d, m, y = date.day, date.month, date.year
    if form == "month_day_year":
        return f"{month} {d}, {y}"
    if form == "mon_day_year":
        return f"{month[:3]} {d}, {y}"
    if form == "day_month_year":
        return f"{d} {month} {y}"
    if form == "slashes":
        return f"{m:02d}/{d:02d}/{y}"
    if form == "iso":
        return date.isoformat()
    if form == "dd_mon_yyyy":
        return f"{d:02d}-{month[:3].upper()}-{y}"
    if form == "short":
        return f"{m}/{d}/{y % 100:02d}"
    suffix = "th" if 10 <= d % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(d % 10, "th")
    return f"{month} {d}{suffix}, {y}"


def birth_date(rng, person=None, form=None):
    date = person.birth if person else random_birth(rng)
    form = form or rng.choice(DATE_FORMS)
    return Value(write_date(date, form), "birth_date", "birth_date", (form,))


def other_date(rng, form=None):
    date = datetime.date(2022, 1, 1) + datetime.timedelta(days=rng.randrange(1800))
    form = form or rng.choice(DATE_FORMS)
    return Value(write_date(date, form), "date", "date", (form,))


TODAY = datetime.date(2026, 12, 25)  # fixed, so that a seed gives the same ages every year
# age group: (youngest, oldest) in whole years on TODAY
AGES = {"adult": (18, 85), "child": (0, 15), "senior": (65, 120)}


def birth_of_age(rng, age=None):
    """A date of birth between 1930 and 2015, in the age group if one is given."""
    first, last = datetime.date(1930, 1, 1), datetime.date(2015, 12, 31)
    if age:
        youngest, oldest = AGES[age]
        first = max(first, TODAY.replace(year=TODAY.year - oldest - 1) + datetime.timedelta(days=1))
        last = min(last, TODAY.replace(year=TODAY.year - youngest))
    return datetime.date.fromordinal(rng.randint(first.toordinal(), last.toordinal()))


# --- names ------------------------------------------------------------------

NAME_FORMS = ("full", "lastfirst", "middle", "initial", "upper", "lower", "first", "last")


def name(rng, person, form=None):
    """A person's name.  form None mixes the forms usual in running text."""
    if form is None:
        form = pick(rng, {"full": 80, "middle": 10, "initial": 10})
    elif form == "chat":
        form = pick(rng, {"full": 9, "lower": 1})
    if form == "middle" and not person.middle:
        form = "full"
    given, surname = person.given, person.surname
    text = {
        "full": f"{given} {surname}",
        "lastfirst": f"{surname}, {given}",
        "middle": f"{given} {person.middle}. {surname}",
        "initial": f"{given[0]}. {surname}",
        "upper": f"{given} {surname}".upper(),
        "lower": f"{given} {surname}".lower(),
        "first": given,
        "last": surname,
    }[form]
    return Value(text, "name", "name", (form,), {"source": person.source} if person.source else {})


# --- identity ---------------------------------------------------------------

def _nine(rng, area, group, serial, form):
    form = form or pick(rng, {"dashes": 70, "spaces": 10, "plain": 20})
    sep = {"dashes": "-", "spaces": " ", "plain": ""}[form]
    return sep.join((f"{area:03d}", f"{group:02d}", f"{serial:04d}")), form


def ssn(rng, form=None):
    area = rng.choice([a for a in range(1, 900) if a != 666])
    text, form = _nine(rng, area, rng.randint(1, 99), rng.randint(1, 9999), form)
    return Value(text, "gov_id", "ssn", (form,))


def itin(rng, form=None):
    group = rng.choice(sorted(c.ITIN_GROUPS))
    text, form = _nine(rng, rng.randint(900, 999), group, rng.randint(0, 9999), form)
    return Value(text, "gov_id", "itin", (form,))


def sin(rng, form=None):
    body = rng.choice("1234567" "9") + digits(rng, 7)
    number = body + c.luhn_digit(body)
    form = form or pick(rng, {"spaces": 55, "dashes": 25, "plain": 20})
    sep = {"spaces": " ", "dashes": "-", "plain": ""}[form]
    return Value(sep.join((number[:3], number[3:6], number[6:])), "gov_id", "sin", (form,))


def passport_us(rng, form=None):
    form = form or pick(rng, {"digits": 1, "letter": 1})
    text = digits(rng, 9) if form == "digits" else letters(rng, 1) + digits(rng, 8)
    return Value(text, "gov_id", "passport_us", (form,))


def passport_ca(rng, form=None):
    return Value(letters(rng, 2) + digits(rng, 6), "gov_id", "passport_ca", ("two_letters",))


# States whose licence number starts with the first letter of the family name.
_US_INITIAL = ("FL", "IL", "MI", "NJ", "WI")


def licence_us(rng, state=None, person=None):
    state = state or rng.choice(sorted(c.US_LICENCE_SHAPES))
    shapes = c.US_LICENCE_SHAPES[state]
    shape = rng.choice(shapes)
    first = None
    if person and state in _US_INITIAL:
        first = plain_letters(person.surname)[:1] or None
    style = "grouped" if "-" in shape or " " in shape else "plain"
    return Value(fill_shape(rng, shape, first), "licence", "licence_us", (state, style), {"state": state})


def licence_ca(rng, province=None, person=None):
    province = province or rng.choice(sorted(c.CA_LICENCE_SHAPES))
    shapes = c.CA_LICENCE_SHAPES[province]
    shape = rng.choice(shapes)
    style = "grouped" if "-" in shape or " " in shape else "plain"
    surname = plain_letters(person.surname) if person else ""
    first = surname[:1] if province in ("ON", "QC", "NL") and surname else None
    if province == "ON":
        # Letter, four digits of name code, then six digits of birth date (YYMMDD,
        # month plus 50 for women); written A1234-56789-01234.
        birth = person.birth if person else random_birth(rng)
        female = person.gender == "female" if person else rng.random() < 0.5
        number = digits(rng, 8) + f"{birth.year % 100:02d}{birth.month + 50 * female:02d}{birth.day:02d}"
        text = (first or rng.choice(LETTERS)) + number
        if style == "grouped":
            text = f"{text[:5]}-{text[5:10]}-{text[10:]}"
    else:
        text = fill_shape(rng, shape, first)
        if province == "NS" and len(surname) >= 5:
            text = surname[:5] + text[5:]
    return Value(text, "licence", "licence_ca", (province, style), {"province": province})


# --- health -----------------------------------------------------------------

def health_on(rng, form=None):
    body = rng.choice("123456789") + digits(rng, 8)
    number = body + c.luhn_digit(body)
    form = form or pick(rng, {"dashes_version": 35, "spaces_version": 25, "plain_version": 15, "dashes": 25})
    sep = {"dashes_version": "-", "spaces_version": " ", "plain_version": "", "dashes": "-"}[form]
    parts = [number[:4], number[4:7], number[7:]]
    if form != "dashes":
        parts.append(letters(rng, 2))
    return Value(sep.join(parts), "health_id", "health_on", (form,))


def health_qc(rng, person=None, form=None):
    if person:
        surname = (plain_letters(person.surname) + "XXX")[:3]
        given = (plain_letters(person.given) + "X")[:1]
        birth, female = person.birth, person.gender == "female"
    else:
        surname, given = letters(rng, 3), letters(rng, 1)
        birth, female = random_birth(rng), rng.random() < 0.5
    first = f"{birth.year % 100:02d}{birth.month + 50 * female:02d}"
    second = f"{birth.day:02d}{digits(rng, 2)}"
    form = form or pick(rng, {"spaces": 2, "plain": 1})
    parts = (surname + given, first, second)
    return Value((" " if form == "spaces" else "").join(parts), "health_id", "health_qc", (form,))


def health_bc(rng, form=None):
    while True:
        body = "9" + digits(rng, 8)
        check = c.bc_check_digit(body)
        if check is not None:
            break
    number = body + check
    form = form or pick(rng, {"spaces": 2, "plain": 1})
    sep = " " if form == "spaces" else ""
    return Value(sep.join((number[:4], number[4:7], number[7:])), "health_id", "health_bc", (form,))


def health_ab(rng, form=None):
    number = digits(rng, 9)
    form = form or pick(rng, {"dash": 2, "plain": 1})
    text = f"{number[:5]}-{number[5:]}" if form == "dash" else number
    return Value(text, "health_id", "health_ab", (form,))


def _grouped(sub, sizes):
    """A health number of fixed length, plain or in groups."""
    def make(rng, form=None):
        number = digits(rng, sum(sizes))
        form = form or pick(rng, {"spaces": 1, "plain": 1})
        if form == "spaces":
            parts, at = [], 0
            for size in sizes:
                parts.append(number[at:at + size])
                at += size
            number = " ".join(parts)
        return Value(number, "health_id", sub, (form,))
    return make


health_sk = _grouped("health_sk", (3, 3, 3))
health_mb = _grouped("health_mb", (3, 3, 3))
health_nb = _grouped("health_nb", (3, 3, 3))
health_ns = _grouped("health_ns", (4, 3, 3))
health_nl = _grouped("health_nl", (3, 3, 3, 3))


def health_pe(rng, form=None):
    return Value(digits(rng, 8), "health_id", "health_pe", ("plain",))


def medicare_us(rng, form=None):
    a = c.MBI_LETTERS
    x = c.MBI_LETTERS + DIGITS
    alphabets = ("123456789", a, x, DIGITS, a, x, DIGITS, a, a, DIGITS, DIGITS)
    number = "".join(rng.choice(s) for s in alphabets)
    form = form or pick(rng, {"dashes": 1, "plain": 1})
    text = f"{number[:4]}-{number[4:7]}-{number[7:]}" if form == "dashes" else number
    return Value(text, "health_id", "medicare_us", (form,))


def health_plan_us(rng, form=None):
    form = form or pick(rng, {"three_letters": 2, "one_letter": 1, "digits": 1})
    if form == "three_letters":
        text = letters(rng, 3) + digits(rng, 9)
    elif form == "one_letter":
        text = letters(rng, 1) + digits(rng, 8)
    else:
        text = digits(rng, rng.randint(9, 11))
    return Value(text, "health_id", "health_plan_us", (form,))


def mrn(rng, form=None):
    n = rng.randint(6, 10)
    form = form or pick(rng, {"digits": 3, "leading_zeros": 1})
    if form == "digits":
        text = rng.choice("123456789") + digits(rng, n - 1)
    else:
        zeros = rng.randint(1, 3)
        text = "0" * zeros + digits(rng, n - zeros)
    return Value(text, "health_id", "mrn", (form,))


# --- contact ----------------------------------------------------------------

PHONE_LAYOUTS = {
    "brackets": "({a}) {e}-{n}", "dashes": "{a}-{e}-{n}", "dots": "{a}.{e}.{n}",
    "spaces": "{a} {e} {n}", "plus_one": "+1 {a} {e} {n}", "one_dashes": "1-{a}-{e}-{n}",
    "plain": "{a}{e}{n}",
}
EXTENSIONS = {"ext_abbr": " ext. {}", "ext_x": " x{}", "ext_word": " extension {}"}


def _phone(rng, country, form=None, extension=None):
    codes = c.US_AREA_CODES if country == "US" else c.CA_AREA_CODES
    while True:
        exchange = str(rng.randint(200, 999))
        if exchange[1:] != "11" and exchange != "555":
            break
    form = form or pick(rng, {"brackets": 25, "dashes": 30, "dots": 10, "spaces": 10,
                              "plus_one": 10, "one_dashes": 8, "plain": 7})
    text = PHONE_LAYOUTS[form].format(a=rng.choice(codes), e=exchange, n=digits(rng, 4))
    if extension is None:
        extension = rng.random() < 0.125
    tags = [form]
    if extension:
        style = rng.choice(sorted(EXTENSIONS))
        text += EXTENSIONS[style].format(rng.randint(10, 9999))
        tags.append(style)
    return Value(text, "phone", "phone_" + country.lower(), tuple(tags), {"country": country})


def phone_us(rng, form=None, extension=None):
    return _phone(rng, "US", form, extension)


def phone_ca(rng, form=None, extension=None):
    return _phone(rng, "CA", form, extension)


COMMON_DOMAINS = ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "aol.com",
                  "comcast.net", "proton.me")
CA_DOMAINS = ("rogers.com", "shaw.ca", "sympatico.ca", "videotron.ca", "telus.net", "yahoo.ca", "hotmail.ca")
COMPANY_DOMAINS = ("bluecedarlogistics.com", "harrowgate-dental.ca", "nortonvale.org", "quillmarsh.io",
                   "pinebarrowgroup.com", "tamarackfoods.ca", "velmontcu.org", "ostrandsupply.net")
SUBDOMAINS = ("mail", "corp", "students", "staff", "hr", "west")
HANDLE_WORDS = ("maple", "river", "pixel", "ember", "otter", "granite", "nova", "harbour", "cedar", "comet",
                "lantern", "quartz", "willow", "falcon", "juniper", "tundra")


def _ascii_name(text):
    return plain_letters(text).lower() or "x"


def email(rng, person=None, form=None):
    form = form or (pick(rng, {"first.last": 30, "firstlast": 10, "f.last": 10, "first_last": 8,
                               "lastf": 7, "first+tag": 7, "handle": 28}) if person
                    else "handle")
    if form != "handle":
        first, last = _ascii_name(person.given), _ascii_name(person.surname)
        local = {"first.last": f"{first}.{last}", "firstlast": first + last, "f.last": f"{first[0]}.{last}",
                 "first_last": f"{first}_{last}", "lastf": last + first[0], "first+tag": f"{first}.{last}+"}[form]
        if form == "first+tag":
            local += rng.choice(("shop", "news", "bills", "work", "travel"))
        elif rng.random() < 0.3:
            local += str(rng.randint(1, 99))
    else:
        local = rng.choice(HANDLE_WORDS) + rng.choice(("", ".", "_")) + rng.choice(HANDLE_WORDS)
        local += str(rng.randint(1, 9999))
    where = pick(rng, {"common": 50, "ca": 15, "company": 25, "subdomain": 10})
    if where == "common":
        domain = rng.choice(COMMON_DOMAINS)
    elif where == "ca":
        domain = rng.choice(CA_DOMAINS)
    elif where == "company":
        domain = rng.choice(COMPANY_DOMAINS)
    else:
        domain = f"{rng.choice(SUBDOMAINS)}.{rng.choice(COMPANY_DOMAINS)}"
    return Value(f"{local}@{domain}", "email", "email", (form, where))


US_STREETS = ("Maple", "Oak", "Washington", "Lakeview", "Cedar", "Sunset", "Hillcrest", "Park", "Franklin",
              "Meadowbrook", "Juniper", "Magnolia", "Prairie", "Ridge", "Jefferson", "Willow Creek",
              "Sycamore", "Highland", "Elm", "Birchwood", "Copper Hill", "2nd", "5th", "42nd", "Fox Run",
              "Orchard", "Chestnut", "Spruce", "Hawthorne", "Riverside")
CA_STREETS = ("Yonge", "King", "Queen", "Wellington", "Dundas", "Portage", "Jasper", "Robson", "Granville",
              "Spadina", "Bloor", "Elgin", "Lakeshore", "Barrington", "Water", "Albert", "Victoria",
              "Dufferin", "Ossington", "Kingsway", "17th", "104", "Glenmore", "Fairview", "Whyte",
              "Hespeler", "Brant", "Talbot", "Simcoe", "Cambie")
FR_STREETS = ("Sainte-Catherine", "Saint-Denis", "Sherbrooke", "des Érables", "Saint-Jean", "du Parc",
              "de la Montagne", "Papineau", "Ontario", "Laurier", "des Pins", "Belvédère")
US_TYPES = ("St", "Street", "Ave", "Avenue", "Blvd", "Rd", "Road", "Dr", "Drive", "Way", "Lane", "Ct", "Pl",
            "Trail")
CA_TYPES = ("St", "Street", "Ave", "Avenue", "Blvd", "Rd", "Road", "Dr", "Cres", "Crescent", "Way", "Lane",
            "Ct", "Pl", "Trail", "Line")


def unit(rng, country="US", form=None):
    """A secondary address such as Apt 5B."""
    form = form or pick(rng, {"apt": 4, "unit": 2, "hash": 2, "suite": 2})
    number = str(rng.randint(1, 1500))
    if form == "apt":
        return f"Apt {rng.randint(1, 40)}{rng.choice(['', 'A', 'B', 'C', 'D'])}", form
    return {"unit": "Unit " + number, "hash": "#" + number, "suite": "Suite " + number}[form], form


def street_name(rng, country="US", bare=False):
    """bare: without its type, for text that adds "Street" itself."""
    name = rng.choice(US_STREETS if country == "US" else CA_STREETS)
    return name if bare else f"{name} {rng.choice(US_TYPES if country == 'US' else CA_TYPES)}"


def building_number(rng):
    return str(rng.randint(2, 19999))


def _address(rng, country, form=None, only=None):
    weights = {"street": 50, "unit": 30, "po_box": 6, "rr": 4}
    if country == "CA":
        weights.update({"unit_prefix": 8, "french": 10, "concession": 3})
    if only == "pobox":
        form = "po_box"
    elif only == "rural":
        form = "rr"
    elif only == "street":
        del weights["po_box"], weights["rr"]
    form = form or pick(rng, weights)
    number = rng.randint(2, 9999)
    tags = [form]
    if form == "po_box":
        text = f"{rng.choice(['PO Box', 'P.O. Box'])} {rng.randint(10, 9999)}"
    elif form == "rr":
        text = f"RR {rng.randint(1, 9)}"
    elif form == "concession":
        text = f"{number} Concession {rng.randint(2, 12)}"
    elif form == "french":
        way = rng.choice(("rue", "avenue", "boulevard", "chemin"))
        end = rng.choice(("", "", " O", " E", " Ouest", " Est"))
        text = f"{number} {way} {rng.choice(FR_STREETS)}{end}"
    else:
        direction = rng.choice(("", "", "", "N", "S", "E", "W", "NW", "SW"))
        street = street_name(rng, country)
        if direction and rng.random() < 0.5:
            text = f"{number} {direction} {street}"
        else:
            text = f"{number} {street} {direction}".rstrip()
        if form == "unit":
            extra, style = unit(rng, country)
            tags.append(style)
            text += rng.choice((" ", ", ")) + extra
        elif form == "unit_prefix":
            text = f"{rng.randint(1, 40)}-{text}"
    return Value(text, "address", "address_" + country.lower(), tuple(tags))


def address_us(rng, form=None, only=None):
    """only: "street" (never a box or route), "pobox" or "rural"."""
    return _address(rng, "US", form, only)


def address_ca(rng, form=None, only=None):
    return _address(rng, "CA", form, only)


def zip_code(rng, prefix=None, state=None, form=None):
    if prefix is None:
        choices = [row for row in c.US_CITIES if state in (None, row[1])]
        _, state, prefix = rng.choice(choices)
    form = form or pick(rng, {"five": 3, "plus4": 1})
    text = prefix + f"{rng.randint(1, 99):02d}"
    if form == "plus4":
        text += "-" + digits(rng, 4)
    return Value(text, "postal", "zip", (form,), {"state": state})


def postal_ca(rng, letter=None, province=None, form=None):
    if letter is None:
        choices = [row for row in c.CA_CITIES if province in (None, row[1])]
        _, province, letter = rng.choice(choices)
    first = f"{letter}{rng.randint(1, 9)}{rng.choice(c.POSTAL_LETTERS)}"
    second = f"{rng.choice(DIGITS)}{rng.choice(c.POSTAL_LETTERS)}{rng.choice(DIGITS)}"
    form = form or pick(rng, {"space": 75, "no_space": 20, "lower": 5})
    text = first + ("" if form == "no_space" else " ") + second
    if form == "lower":
        text = text.lower()
    return Value(text, "postal", "postal_ca", (form,), {"province": province})


# --- money ------------------------------------------------------------------

BRANDS = ("visa", "mastercard", "amex", "discover")


def card(rng, brand=None, form=None):
    brand = brand or pick(rng, {"visa": 45, "mastercard": 30, "amex": 15, "discover": 10})
    if brand == "visa":
        start, length = "4", 16
    elif brand == "mastercard":
        start = str(rng.randint(51, 55)) if rng.random() < 0.7 else str(rng.randint(2221, 2720))
        length = 16
    elif brand == "amex":
        start, length = rng.choice(("34", "37")), 15
    else:
        start, length = rng.choice(("6011", "65")), 16
    body = start + digits(rng, length - 1 - len(start))
    number = body + c.luhn_digit(body)
    form = form or pick(rng, {"plain": 35, "spaces": 50, "dashes": 15})
    if form != "plain":
        cuts = (0, 4, 10, 15) if length == 15 else (0, 4, 8, 12, 16)
        number = (" " if form == "spaces" else "-").join(number[a:b] for a, b in zip(cuts, cuts[1:]))
    return Value(number, "card", "card", (brand, form))


def cvv(rng, brand=None):
    brand = brand or pick(rng, {"visa": 45, "mastercard": 30, "amex": 15, "discover": 10})
    n = 4 if brand == "amex" else 3
    return Value(digits(rng, n), "card_code", "cvv", (f"{n}_digits",))


def pin(rng):
    n = pick(rng, {4: 6, 5: 1, 6: 3})
    return Value(digits(rng, n), "card_code", "pin", (f"{n}_digits",))


def bank_us(rng):
    return Value(digits(rng, rng.randint(8, 12)), "bank", "bank_us", ("plain",))


def routing_us(rng):
    lead = rng.choice(list(range(1, 13)) + list(range(21, 33)))
    body = f"{lead:02d}" + digits(rng, 6)
    total = sum(int(d) * w for d, w in zip(body, (3, 7, 1, 3, 7, 1, 3, 7)))
    return Value(body + str(-total % 10), "bank_code", "routing_us", ("plain",))


def card_expiry(rng, form=None):
    """The expiry of a payment card, in one of the years after TODAY."""
    month, year = rng.randint(1, 12), rng.randint(TODAY.year + 1, TODAY.year + 5)
    form = form or pick(rng, {"mm/yy": 80, "mm/yyyy": 12, "mm-yy": 8})
    text = {"mm/yy": f"{month:02d}/{year % 100:02d}", "mm/yyyy": f"{month:02d}/{year}",
            "mm-yy": f"{month:02d}-{year % 100:02d}"}[form]
    return Value(text, "date", "card_expiry", (form,))


def transit_ca(rng, form=None):
    """Transit and institution, or the branch (transit) number alone."""
    branch = digits(rng, 5)
    if form == "branch":
        return Value(branch, "bank_code", "transit_ca", ("branch",))
    return Value(f"{branch}-{rng.choice(c.INSTITUTIONS)}", "bank_code", "transit_ca", ("dash",))


def institution_ca(rng):
    return Value(rng.choice(c.INSTITUTIONS), "bank_code", "institution_ca", ("plain",))


def bank_ca(rng, form=None):
    form = form or pick(rng, {"account": 3, "full": 1})
    account = digits(rng, rng.randint(7, 12))
    if form == "full":
        account = f"{transit_ca(rng).text}-{account}"
    return Value(account, "bank", "bank_ca", (form,))


def iban(rng, country=None, form=None):
    country = country or rng.choice(("DE", "FR", "GB"))
    if country == "DE":
        bban = digits(rng, 18)
    elif country == "FR":
        bank, branch, account = digits(rng, 5), digits(rng, 5), digits(rng, 11)
        key = 97 - (89 * int(bank) + 15 * int(branch) + 3 * int(account)) % 97
        bban = f"{bank}{branch}{account}{key:02d}"
    else:
        bban = letters(rng, 4) + digits(rng, 14)
    number = "".join(str(int(ch, 36)) for ch in bban + country + "00")
    text = f"{country}{98 - int(number) % 97:02d}{bban}"
    form = form or pick(rng, {"compact": 1, "grouped": 1})
    if form == "grouped":
        text = " ".join(text[i:i + 4] for i in range(0, len(text), 4))
    return Value(text, "bank", "iban", (country, form))


# --- records and logins -----------------------------------------------------

_RECORD_PREFIXES = {
    "customer_id": ("C", "CUS-", "CUST-", "AC"),
    "employee_id": ("EMP-", "E", "EID", "HR-"),
    "student_id": ("S", "ST", "STU-"),
    "member_id": ("M", "MBR-", "MB", "GYM-"),
}


def _record(sub):
    def make(rng, form=None):
        form = form or pick(rng, {"digits": 4, "prefix": 4, "mixed": 2})
        if form == "digits":
            text = rng.choice("123456789") + digits(rng, rng.randint(5, 9))
        elif form == "prefix":
            text = rng.choice(_RECORD_PREFIXES[sub]) + digits(rng, rng.randint(5, 8))
        else:
            text = letters(rng, 2) + digits(rng, 2) + letters(rng, 1) + digits(rng, rng.randint(2, 5))
        return Value(text, "record_id", sub, (form,))
    return make


customer_id = _record("customer_id")
employee_id = _record("employee_id")
student_id = _record("student_id")
member_id = _record("member_id")


def username(rng, person=None, form=None):
    if form == "handle":  # a nickname, not built from the person's name
        first, second = rng.sample(HANDLE_WORDS, 2)
        text = first + rng.choice(("", ".", "_")) + second if rng.random() < 0.6 else first
        text += str(rng.randint(1, 9999)) if rng.random() < 0.6 or text == first else ""
        return Value(text, "username", "username", (form,))
    if form == "corp":  # a staff login
        text = letters(rng, rng.randint(1, 4)).lower() + digits(rng, rng.randint(3, 6))
        return Value(text, "username", "username", (form,))
    if person:
        first, last = _ascii_name(person.given), _ascii_name(person.surname)
    else:
        first, last = rng.choice(HANDLE_WORDS), rng.choice(HANDLE_WORDS)
    form = form or pick(rng, {"initial_last": 35, "first_last": 25, "initial_dot_last": 25, "at": 15})
    number = f"{rng.randint(0, 99):02d}"
    if form == "initial_last":
        text = first[0] + last + number
    elif form == "initial_dot_last":
        text = f"{first[0]}.{last}" + (number if rng.random() < 0.2 else "")
    else:
        text = f"{first}_{last}" + (number if rng.random() < 0.3 else "")
        if form == "at":
            text = "@" + text
    return Value(text, "username", "username", (form,))


_WORDS = ("Maple", "Sunshine", "Bluebird", "Tigers", "Coffee", "Summer", "Winter", "Dragon", "Purple",
          "Canoe", "Pickle", "Rocket", "Hockey", "Banjo", "Meadow", "Falcon")


def password(rng, form=None):
    form = form or pick(rng, {"word_digits": 3, "word_symbol": 3, "random": 4})
    if form == "random":
        pool = string.ascii_letters + DIGITS + "!@#$%^&*?-_=+"
        text = "".join(rng.choice(pool) for _ in range(rng.randint(10, 20)))
    else:
        word = rng.choice(_WORDS)
        if rng.random() < 0.3:
            word = word.lower()
        if form == "word_digits":
            text = word + str(rng.randint(10, 2030))
            text += digits(rng, max(0, 8 - len(text)))
        else:
            text = word + rng.choice("!@#$*_-") + str(rng.randint(10, 9999))
            text += rng.choice(("!", "?", "")) if len(text) >= 8 else "!!"
    return Value(text, "secret", "password", (form,))


# Made-up prefixes: none is known to belong to a real vendor.
KEY_PREFIXES = ("key_", "zqk_", "vxr_")


def api_key(rng, form=None):
    form = form or pick(rng, {"mixed": 2, "hex": 2, "prefixed": 2})
    n = rng.randint(24, 48)
    if form == "hex":
        text = "".join(rng.choice("0123456789abcdef") for _ in range(n))
    else:
        text = "".join(rng.choice(string.ascii_letters + DIGITS) for _ in range(n))
        if form == "prefixed":
            text = rng.choice(KEY_PREFIXES) + text
    return Value(text, "secret", "api_key", (form,))


# --- devices and vehicles ---------------------------------------------------

def ipv4(rng, form=None):
    form = form or pick(rng, {"public": 6, "private": 4})
    if form == "private":
        head = rng.choice(("10.{}", "192.168", "172.{}"))
        head = head.format(rng.randint(16, 31) if head.startswith("172") else rng.randint(0, 255))
    else:
        while True:
            a, b = rng.randint(1, 223), rng.randint(0, 255)
            if a not in (10, 127) and (a, b) != (192, 168) and not (a == 172 and 16 <= b <= 31):
                break
        head = f"{a}.{b}"
    return Value(f"{head}.{rng.randint(0, 255)}.{rng.randint(1, 254)}", "ip", "ipv4", (form,))


def ipv6(rng, form=None):
    form = form or pick(rng, {"full": 1, "shortened": 2})
    start = rng.choice(("2001", "2607", "2605", "fe80", "fd12"))
    if form == "linklocal":
        text = "fe80::" + ":".join(f"{rng.randrange(1, 65536):x}" for _ in range(rng.randint(1, 4)))
    elif form == "full":
        groups = [start] + [f"{rng.randrange(65536):04x}" for _ in range(7)]
        text = ":".join(groups)
    else:
        head = [start] + [f"{rng.randrange(1, 65536):x}" for _ in range(rng.randint(0, 2))]
        tail = [f"{rng.randrange(1, 65536):x}" for _ in range(rng.randint(1, 4))]
        text = ":".join(head) + "::" + ":".join(tail)
    case = "upper" if rng.random() < 0.25 else "lower"
    text = text.upper() if case == "upper" else text
    return Value(text, "ip", "ipv6", (form, case))


def mac(rng, form=None):
    form = form or pick(rng, {"colons": 5, "dashes": 3, "dots": 2})
    raw = "".join(rng.choice("0123456789ABCDEF") for _ in range(12))
    if form == "dots":
        text = ".".join(raw[i:i + 4] for i in (0, 4, 8))
    else:
        text = (":" if form == "colons" else "-").join(raw[i:i + 2] for i in range(0, 12, 2))
    case = "lower" if rng.random() < 0.4 else "upper"
    text = text.lower() if case == "lower" else text
    return Value(text, "device", "mac", (form, case))


def imei(rng, form=None):
    body = rng.choice(("35", "86", "01")) + digits(rng, 12)
    number = body + c.luhn_digit(body)
    form = form or pick(rng, {"plain": 3, "dashes": 1})
    if form == "dashes":
        number = f"{number[:2]}-{number[2:8]}-{number[8:14]}-{number[14]}"
    return Value(number, "device", "imei", (form,))


# World manufacturer identifiers of makers that sell cars in North America.
WMIS = ("1HG", "2HG", "JHM", "1FA", "1FT", "3FA", "1G1", "2G1", "1GC", "1C4", "2C3", "4T1", "2T1", "JTD",
        "1N4", "5NP", "KMH", "KNA", "JM1", "4S4", "5YJ", "3VW", "WVW", "WBA", "WDD")


def vin(rng):
    pool = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"
    body = (rng.choice(WMIS) + letters(rng, 5, pool) + "0" + rng.choice("ABCDEFGHJKLMNPRSTVWXY123456789")
            + rng.choice(pool) + digits(rng, 6))
    return Value(body[:8] + c.vin_check_digit(body) + body[9:], "vehicle", "vin", ("plain",))


def _plate(rng, sub, table, where):
    shapes = table[where]
    shape = rng.choice(shapes)
    return Value(fill_shape(rng, shape), "vehicle", sub, (where, shape), {"where": where})


def plate_us(rng, state=None):
    return _plate(rng, "plate_us", c.US_PLATE_SHAPES, state or rng.choice(sorted(c.US_PLATE_SHAPES)))


def plate_ca(rng, province=None):
    return _plate(rng, "plate_ca", c.CA_PLATE_SHAPES, province or rng.choice(sorted(c.CA_PLATE_SHAPES)))


# --- optional things that sit next to personal details ----------------------

ORGS = ("Blue Cedar Logistics", "Harrowgate Dental", "Nortonvale Foundation", "Quillmarsh Software",
        "Pine Barrow Group", "Tamarack Foods", "Velmont Credit Union", "Ostrand Supply Co.",
        "Greyfield Insurance", "Lakemont Clinic", "Corvane Energy", "Sundial Property Management")


def org(rng):
    return Value(rng.choice(ORGS), "org", "org", ("plain",))


def url(rng):
    host = rng.choice(COMPANY_DOMAINS)
    path = rng.choice(("", "/support", "/account/settings", "/forms/intake", "/billing", "/help/contact"))
    www = rng.choice(("www.", ""))
    return Value(f"https://{www}{host}{path}", "url", "url", ("plain",))


def ein(rng):
    return Value(f"{rng.randint(10, 99)}-{digits(rng, 7)}", "other", "ein", ("dash",))


def business_number(rng):
    number = digits(rng, 9)
    form = pick(rng, {"plain": 2, "program": 1})
    if form == "program":
        number += f" {rng.choice(('RT', 'RP', 'RC'))}0001"
    return Value(number, "other", "business_number", (form,))


# --- the registry, used by the tests and by anyone who wants random values ---

def _person_free(make):
    return lambda rng: make(rng)


def _checked(validator, *keys):
    return lambda value: validator(value.text, *(value.check[k] for k in keys))


_PHONE_TAGS = set(PHONE_LAYOUTS) | set(EXTENSIONS)
_LAYOUT3 = {"dashes", "spaces", "plain"}

# name: (generator, validator of a Value, every tag that must occur)
GENERATORS = {
    "ssn": (ssn, _checked(c.is_ssn), _LAYOUT3),
    "sin": (sin, _checked(c.is_sin), _LAYOUT3),
    "itin": (itin, _checked(c.is_itin), _LAYOUT3),
    "passport_us": (passport_us, _checked(c.is_passport_us), {"digits", "letter"}),
    "passport_ca": (passport_ca, _checked(c.is_passport_ca), {"two_letters"}),
    "licence_us": (licence_us, _checked(c.is_licence_us, "state"),
                   set(c.US_LICENCE_SHAPES) | {"plain", "grouped"}),
    "licence_ca": (licence_ca, _checked(c.is_licence_ca, "province"),
                   set(c.CA_LICENCE_SHAPES) | {"plain", "grouped"}),
    "birth_date": (_person_free(birth_date), _checked(c.is_birth_date), set(DATE_FORMS)),
    "date": (other_date, _checked(c.is_date), set(DATE_FORMS)),
    "health_on": (health_on, _checked(c.is_health_on),
                  {"dashes_version", "spaces_version", "plain_version", "dashes"}),
    "health_qc": (_person_free(health_qc), _checked(c.is_health_qc), {"spaces", "plain"}),
    "health_bc": (health_bc, _checked(c.is_health_bc), {"spaces", "plain"}),
    "health_ab": (health_ab, _checked(c.is_health_ab), {"dash", "plain"}),
    "health_sk": (health_sk, _checked(c.is_health_sk), {"spaces", "plain"}),
    "health_mb": (health_mb, _checked(c.is_health_mb), {"spaces", "plain"}),
    "health_nb": (health_nb, _checked(c.is_health_nb), {"spaces", "plain"}),
    "health_ns": (health_ns, _checked(c.is_health_ns), {"spaces", "plain"}),
    "health_nl": (health_nl, _checked(c.is_health_nl), {"spaces", "plain"}),
    "health_pe": (health_pe, _checked(c.is_health_pe), {"plain"}),
    "medicare_us": (medicare_us, _checked(c.is_medicare_us), {"dashes", "plain"}),
    "health_plan_us": (health_plan_us, _checked(c.is_health_plan_us), {"three_letters", "one_letter", "digits"}),
    "mrn": (mrn, _checked(c.is_mrn), {"digits", "leading_zeros"}),
    "phone_us": (phone_us, _checked(c.is_phone, "country"), _PHONE_TAGS),
    "phone_ca": (phone_ca, _checked(c.is_phone, "country"), _PHONE_TAGS),
    "email": (_person_free(email), _checked(c.is_email), {"handle", "common", "ca", "company", "subdomain"}),
    "address_us": (address_us, _checked(c.is_address), {"street", "unit", "po_box", "rr", "apt", "hash",
                                                        "suite"}),
    "address_ca": (address_ca, _checked(c.is_address), {"street", "unit", "po_box", "rr", "unit_prefix",
                                                        "french", "concession", "apt", "hash", "suite"}),
    "zip": (zip_code, _checked(c.is_zip, "state"), {"five", "plus4"}),
    "postal_ca": (postal_ca, _checked(c.is_postal_ca, "province"), {"space", "no_space", "lower"}),
    "card": (card, _checked(c.is_card), set(BRANDS) | {"plain", "spaces", "dashes"}),
    "cvv": (cvv, _checked(c.is_cvv), {"3_digits", "4_digits"}),
    "pin": (pin, _checked(c.is_pin), {"4_digits", "5_digits", "6_digits"}),
    "bank_us": (bank_us, _checked(c.is_bank_us), {"plain"}),
    "routing_us": (routing_us, _checked(c.is_routing_us), {"plain"}),
    "bank_ca": (bank_ca, _checked(c.is_bank_ca), {"account", "full"}),
    "transit_ca": (transit_ca, _checked(c.is_transit_ca), {"dash"}),
    "transit_branch": (lambda rng: transit_ca(rng, "branch"), _checked(c.is_transit_branch), {"branch"}),
    "institution_ca": (institution_ca, _checked(c.is_institution_ca), {"plain"}),
    "card_expiry": (card_expiry, _checked(c.is_card_expiry), {"mm/yy", "mm/yyyy", "mm-yy"}),
    "username_handle": (lambda rng: username(rng, None, "handle"), _checked(c.is_username), {"handle"}),
    "username_corp": (lambda rng: username(rng, None, "corp"), _checked(c.is_username), {"corp"}),
    "ipv6_linklocal": (lambda rng: ipv6(rng, "linklocal"), _checked(c.is_ipv6), {"linklocal"}),
    "iban": (iban, _checked(c.is_iban), {"DE", "FR", "GB", "compact", "grouped"}),
    "customer_id": (customer_id, _checked(c.is_record_id), {"digits", "prefix", "mixed"}),
    "employee_id": (employee_id, _checked(c.is_record_id), {"digits", "prefix", "mixed"}),
    "student_id": (student_id, _checked(c.is_record_id), {"digits", "prefix", "mixed"}),
    "member_id": (member_id, _checked(c.is_record_id), {"digits", "prefix", "mixed"}),
    "username": (_person_free(username), _checked(c.is_username),
                 {"initial_last", "first_last", "initial_dot_last", "at"}),
    "password": (password, _checked(c.is_password), {"word_digits", "word_symbol", "random"}),
    "api_key": (api_key, _checked(c.is_api_key), {"mixed", "hex", "prefixed"}),
    "ipv4": (ipv4, _checked(c.is_ipv4), {"public", "private"}),
    "ipv6": (ipv6, _checked(c.is_ipv6), {"full", "shortened", "upper", "lower"}),
    "mac": (mac, _checked(c.is_mac), {"colons", "dashes", "dots", "upper", "lower"}),
    "imei": (imei, _checked(c.is_imei), {"plain", "dashes"}),
    "vin": (vin, _checked(c.is_vin), {"plain"}),
    "plate_us": (plate_us, _checked(c.is_plate_us, "where"),
                 set(c.US_PLATE_SHAPES) | {s for v in c.US_PLATE_SHAPES.values() for s in v}),
    "plate_ca": (plate_ca, _checked(c.is_plate_ca, "where"),
                 set(c.CA_PLATE_SHAPES) | {s for v in c.CA_PLATE_SHAPES.values() for s in v}),
}
