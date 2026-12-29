"""Write the set: python -m bench.make.build [--names PATH] [--seed N] [--templates PATH]

Every written context is filled five times with fresh values.  A value belongs
to one half by a hash of its letters and digits, so the development half and the
test half can never share one, whatever contexts are added later.
"""

import argparse
import collections
import csv
import hashlib
import json
import random
import re
import sys
import unicodedata
from pathlib import Path
from typing import NamedTuple

from bench.make import checks as c
from bench.make import lookalikes as look
from bench.make import people
from bench.make import values as v

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_NAMES = people.OUT
DEFAULT_TEMPLATES = ROOT / "data" / "presidio-research" / "templates.txt"
CONTEXTS = Path(__file__).resolve().parent / "contexts"
OUT = ROOT / "bench" / "data" / "formats-us-ca"

HALVES = ("dev", "test")
WAYS = ("label_before", "sentence", "form_row", "key_value", "label_after", "no_label")
WAY_SHARES = dict(zip(WAYS, (4, 2, 2, 2, 1, 1)))  # out of 12 contexts of a group and half
LOOKALIKE = "lookalike"  # the group without personal details; its way is "none"
FILLS = 5
MINIMUM_PEOPLE = 20  # of each source, per half and country
DEFAULT_SEED = 20261225
# Optional kinds are shared vocabulary (places, organisations, titles): not split.
SHARED_KINDS = {"place", "org", "date", "url", "bank_code", "trait", "title", "other"}

SLOT = re.compile(r"\{\{([a-z0-9_]+)((?:\.[a-z_0-9]+)*)(?:#(\d+))?\}\}")

REGION_NAMES = {
    "US": {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
           "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
           "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
           "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
           "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
           "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
           "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
           "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
           "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
           "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
           "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming"},
    "CA": {"AB": "Alberta", "BC": "British Columbia", "MB": "Manitoba", "NB": "New Brunswick",
           "NL": "Newfoundland and Labrador", "NS": "Nova Scotia", "NT": "Northwest Territories",
           "NU": "Nunavut", "ON": "Ontario", "PE": "Prince Edward Island", "QC": "Quebec",
           "SK": "Saskatchewan", "YT": "Yukon"},
}
COUNTRY_NAMES = {"US": ("United States", "USA", "US"), "CA": ("Canada",)}


class BuildError(Exception):
    pass


class Context(NamedTuple):
    id: str
    group: str
    main: tuple
    half: str
    way: str
    country: str
    region: str
    body: str
    source: str = "written"


# --- reading ----------------------------------------------------------------

def bucket(text):
    """The half a string belongs to."""
    return HALVES[hashlib.sha256(text.encode("utf-8")).digest()[0] & 1]


def value_key(text, kind):
    """What makes two written values the same value."""
    if kind == "phone":
        return c.phone_digits(text)
    if kind == "birth_date":
        return c.parse_date(text).isoformat()
    if kind == "health_id" and c.is_health_on(text):
        return re.sub(r"\D", "", text)
    return "".join(ch for ch in text.lower() if ch.isalnum())


# Words of a surname that many names share; they do not decide the half.
PARTICLES = frozenset(("de", "la", "van", "der", "del", "den", "st", "le", "du", "von", "da", "di", "los"))


def name_words(name):
    """The words of a name that tell it apart: no accents, apostrophes, periods or particles."""
    plain = unicodedata.normalize("NFKD", name.lower())
    words = ["".join(ch for ch in word if ch.isalpha()) for word in re.split(r"[\s-]+", plain)]
    words = [word for word in words if word]
    return [word for word in words if word not in PARTICLES] or words


def name_half(given, surname):
    """The half a person is in, or None: every word of both names must belong to it."""
    halves = {bucket(word) for word in name_words(given) + name_words(surname)}
    return halves.pop() if len(halves) == 1 else None


def read_names(path):
    """{(half, country): [row, ...]} of the people whose names all belong to the half."""
    path = Path(path)
    if not path.is_file():
        raise BuildError(f"names file not found: {path}\nMake it with python -m bench.make.people, or give a "
                         "list with --names PATH (a CSV with Title, GivenName, MiddleInitial, Surname, Gender "
                         "and, if it has them, Country and Source).")
    needed = ("Title", "GivenName", "MiddleInitial", "Surname", "Gender")
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = set(needed) - set(reader.fieldnames or ())
        if missing:
            raise BuildError(f"names file {path} lacks columns: {', '.join(sorted(missing))}")
        pools = {(half, country): [] for half in HALVES for country in ("US", "CA")}
        present = set()
        for row in reader:
            row = {k: (row.get(k) or "").strip() for k in needed + ("Country", "Source")}
            if not row["GivenName"] or not row["Surname"]:
                continue
            countries = (row["Country"],) if row["Country"] else ("US", "CA")
            if row["Source"]:
                present.update((country, row["Source"]) for country in countries)
            half = name_half(row["GivenName"], row["Surname"])
            for country in countries:
                if half and (half, country) in pools:
                    pools[half, country].append(row)
    for (half, country), rows in pools.items():
        if not rows:
            raise BuildError(f"names file {path} is too small: no {country} person for the {half} half")
        counts = collections.Counter(row["Source"] for row in rows)
        for source in sorted(s for c_, s in present if c_ == country):
            if counts[source] < MINIMUM_PEOPLE:
                raise BuildError(f"names file {path}: only {counts[source]} {country} people of source "
                                 f"{source} in the {half} half, need {MINIMUM_PEOPLE}")
    return pools


# --- filling ----------------------------------------------------------------

NAME_SHAPES = tuple(f for f in v.NAME_FORMS if f not in ("upper", "lower")) + ("chat",)
ADDRESS_KINDS = ("street", "pobox", "rural")


def modifier_kinds(slot):
    """The kinds of modifier a slot takes; a slot may have one of each."""
    if slot == "name":
        return (NAME_SHAPES, ("upper", "lower"))
    if slot == "birth_date":
        return (tuple(v.AGES), v.DATE_FORMS)
    if slot == "username":
        return (("handle", "corp"), ("at",))
    if slot == "measurement":
        return (tuple(look.MEASUREMENTS) + ("plain", "hard"),)
    if slot in look.GENERATORS:
        return (("hard", "plain"),)
    if slot.startswith("address"):
        return (ADDRESS_KINDS,)
    return {"date": (v.DATE_FORMS,), "card": (v.BRANDS,), "bank_ca": (("account", "full"),),
            "transit_ca": (("branch",),), "ipv4": (("private", "public"),), "ipv6": (("linklocal",),),
            "licence_region": (("code",),), "plate_region": (("code",),)}.get(slot, ())


def check_modifier(slot, mods, where):
    """Refuse a modifier or a combination that a slot does not take, so a slip cannot pass silently."""
    if not mods:
        return
    kinds = modifier_kinds(slot)
    if not kinds:
        raise BuildError(f"{where}: slot {slot} does not take .{mods[0]}; it takes no modifier")
    allowed = " and one of ".join(f"({', '.join(kind)})" for kind in kinds)
    used = []
    for mod in mods:
        found = [i for i, kind in enumerate(kinds) if mod in kind]
        if not found:
            raise BuildError(f"{where}: slot {slot} does not take .{mod}; it takes one of {allowed}")
        used.append(found[0])
    if len(used) != len(set(used)):
        raise BuildError(f"{where}: slot {slot} takes only one of {allowed}")
    if "chat" in mods and len(mods) > 1:
        raise BuildError(f"{where}: .chat chooses the case itself and takes no other modifier")


def modifiers(match):
    return tuple(match[2].split(".")[1:])


def wanted_ages(matches):
    """({person: age group}, [problem, ...]) from the birth_date slots of one context."""
    ages, clashes = {}, []
    for m in matches:
        if m[1] != "birth_date":
            continue
        for mod in modifiers(m):
            if mod in v.AGES and ages.setdefault(int(m[3] or 1), mod) != mod:
                clashes.append(f"{m[0]}: one person cannot have two ages")
    return ages, clashes


class Fill:
    """The values of one filling of one context."""

    def __init__(self, rng, half, country, region, pools):
        self.rng, self.half, self.country, self.region, self.pools = rng, half, country, region, pools
        self.people, self.places, self.cards, self.same, self.licences, self.plates = {}, {}, {}, {}, {}, {}
        self.ages, self.expiries, self.clock = {}, {}, None

    def person(self, index, gender=None):
        key = (index, gender)
        if key not in self.people:
            row = self.rng.choice(self.others(index, gender))
            for _ in range(500):
                birth = v.birth_of_age(self.rng, self.ages.get(index))
                if bucket(value_key(birth.isoformat(), "birth_date")) == self.half:
                    break
            title = row["Title"]
            if title and not title.endswith("."):
                title += "."
            self.people[key] = v.Person(row["GivenName"], row["MiddleInitial"].rstrip("."), row["Surname"],
                                        row["Gender"].lower(), title or "Mx.", birth,
                                        row.get("Source", ""))
        return self.people[key]

    def others(self, index, gender):
        """Rows for a new person: no name shared with a person of another number, if possible."""
        everyone = self.pools.get((self.half, self.country)) or self.pools[self.half]
        rows = everyone
        if gender:
            rows = [r for r in rows if r["Gender"].lower() == gender] or rows
        taken = [p for (n, _), p in self.people.items() if n != index]
        if not taken:
            return rows
        given, surnames = {p.given.lower() for p in taken}, {p.surname.lower() for p in taken}
        full = {(p.given.lower(), p.surname.lower()) for p in taken}
        fresh = [r for r in rows if r["GivenName"].lower() not in given and r["Surname"].lower() not in surnames]
        if not fresh:  # a small list, or a gender with few rows
            fresh = [r for r in everyone
                     if (r["GivenName"].lower(), r["Surname"].lower()) not in full]
        if not fresh:
            raise BuildError("the names list is too small for two different people")
        return fresh

    def place(self, index):
        """(city, region, postal prefix or first letter)"""
        if index not in self.places:
            table = c.US_CITIES if self.country == "US" else c.CA_CITIES
            rows = [r for r in table if self.region in ("", r[1])]
            if not rows:
                raise BuildError(f"no city for region {self.region} in {self.country}")
            self.places[index] = self.rng.choice(rows)
        return self.places[index]

    def jurisdiction(self, cache, index, shapes):
        if index not in cache:
            cache[index] = self.region if self.region in shapes else self.rng.choice(sorted(shapes))
        return cache[index]

    def mine(self, make, skip=False):
        """Draw until the value belongs to this half."""
        for _ in range(500):
            value = make()
            kind = getattr(value, "kind", None)
            if skip or kind in SHARED_KINDS or bucket(value_key(value.text, kind)) == self.half:
                return value
        raise BuildError(f"could not draw a {self.half} value like {value.text!r}")


def _optional(text, kind, sub):
    return v.Value(text, kind, sub)


# Slots that name one of the generators of values.py directly.
DIRECT = ("ssn", "sin", "itin", "passport_us", "passport_ca", "health_on", "health_bc", "health_ab",
          "health_sk", "health_mb", "health_nb", "health_ns", "health_nl", "health_pe", "medicare_us",
          "health_plan_us", "mrn", "phone_us", "phone_ca", "address_us", "address_ca", "routing_us",
          "bank_us", "transit_ca", "bank_ca", "customer_id", "employee_id", "student_id", "member_id",
          "password", "api_key", "ipv4", "ipv6", "mac", "imei", "vin", "org", "url", "ein",
          "business_number", "pin", "institution_ca")
# Slots whose sub-kind depends on the country of the context.
BY_COUNTRY = {"phone": ("phone_us", "phone_ca"), "address": ("address_us", "address_ca"),
              "passport": ("passport_us", "passport_ca"), "licence": ("licence_us", "licence_ca"),
              "postal": ("zip", "postal_ca"), "bank": ("bank_us", "bank_ca"), "plate": ("plate_us", "plate_ca")}
SHAPES = {"licence": (c.US_LICENCE_SHAPES, c.CA_LICENCE_SHAPES),
          "plate": (c.US_PLATE_SHAPES, c.CA_PLATE_SHAPES)}
# What a name in %% main: stands for, when it is not the sub-kind itself.
ALIASES = {**BY_COUNTRY, "ip": ("ipv4", "ipv6"), "health_plan": ("health_plan_us",)}


def resolved(slot, country):
    """The sub-kinds a slot can give in a context of that country."""
    if slot in BY_COUNTRY:
        return (BY_COUNTRY[slot][country == "CA"],)
    return ALIASES.get(slot, (slot,))


PERSON_SLOTS = ("name", "title", "birth_date", "email", "username", "health_qc")
OTHER_SLOTS = ("city", "region", "region_name", "country", "licence_us", "licence_ca", "licence_region",
               "plate_us", "plate_ca", "plate_region", "zip", "postal_ca", "card", "cvv", "ip", "date",
               "health_plan", "card_expiry")
SLOT_NAMES = frozenset(DIRECT) | frozenset(BY_COUNTRY) | frozenset(PERSON_SLOTS) | frozenset(OTHER_SLOTS) \
    | frozenset(look.GENERATORS)


def slot_value(fill, slot, mods, index):
    """A Value or a Lookalike for {{slot.mod#index}} in a written context."""
    rng = fill.rng
    n = index or 1
    mod = mods[0] if mods else None
    if slot in BY_COUNTRY:
        slot = BY_COUNTRY[slot][fill.country == "CA"]
    if slot in look.GENERATORS:
        hard = True if mod == "hard" else False if mod == "plain" else None
        extra = {}
        if slot in ("price", "amount"):
            extra = {"country": fill.country}
        elif slot == "measurement" and mod in look.MEASUREMENTS:
            extra = {"kind": mod, "country": fill.country}
        elif slot == "time":
            fill.clock = fill.clock or rng.choice((12, 24))
            extra = {"clock": fill.clock}
        return fill.mine(lambda: look.GENERATORS[slot](rng, hard, **extra))
    if slot in ("name", "title", "birth_date", "email", "username", "health_qc"):
        if slot == "username" and ("handle" in mods or "corp" in mods):
            made = fill.mine(lambda: v.username(rng, None, "handle" if "handle" in mods else "corp"))
            return made._replace(text="@" + made.text) if "at" in mods else made
        person = fill.person(n)
        if slot == "name":
            case = next((m for m in mods if m in ("upper", "lower")), None)
            shape = next((m for m in mods if m in NAME_SHAPES), None)
            if shape is None or case is None:
                return v.name(rng, person, shape or case)
            made = v.name(rng, person, shape)
            return made._replace(text=made.text.upper() if case == "upper" else made.text.lower())
        if slot == "title":
            return _optional(person.title, "title", "title")
        if slot == "birth_date":
            return v.birth_date(rng, person, next((m for m in mods if m in v.DATE_FORMS), None))
        if slot == "health_qc":
            return fill.mine(lambda: v.health_qc(rng, person))
        if slot == "username":
            forms = {None: {"initial_last": 4, "first_last": 3, "initial_dot_last": 3}, "at": {"at": 1}}[mod]
            return v.username(rng, person, v.pick(rng, forms))
        made = v.email(rng, person)
        # Addresses that do not carry the name must be split like other values.
        return fill.mine(lambda: v.email(rng, person, "handle")) if made.tags[0] == "handle" else made
    if slot == "card_expiry":
        if n not in fill.expiries:
            fill.expiries[n] = v.card_expiry(rng)
        return fill.expiries[n]
    if slot in ("address_us", "address_ca"):
        make = getattr(v, slot)
        return fill.mine(lambda: make(rng, only=mod))
    if slot in ("ipv4", "ipv6", "bank_ca", "transit_ca"):
        make = getattr(v, slot)
        return fill.mine(lambda: make(rng, mod))
    if slot in ("city", "region", "region_name"):
        city, region, _ = fill.place(n)
        text = {"city": city, "region": region, "region_name": REGION_NAMES[fill.country][region]}[slot]
        return _optional(text, "place", slot)
    if slot == "country":
        return _optional(rng.choice(COUNTRY_NAMES[fill.country]), "place", "country")
    if slot in ("zip", "postal_ca"):
        _, region, start = fill.place(n)
        if slot == "zip":
            return fill.mine(lambda: v.zip_code(rng, start, region))
        return fill.mine(lambda: v.postal_ca(rng, start, region))
    if slot in ("licence_us", "licence_ca"):
        shapes = c.US_LICENCE_SHAPES if slot == "licence_us" else c.CA_LICENCE_SHAPES
        where = fill.jurisdiction(fill.licences, n, shapes)
        make = v.licence_us if slot == "licence_us" else v.licence_ca
        person = fill.person(n)
        return fill.mine(lambda: make(rng, where, person))
    if slot in ("plate_us", "plate_ca"):
        shapes = c.US_PLATE_SHAPES if slot == "plate_us" else c.CA_PLATE_SHAPES
        where = fill.jurisdiction(fill.plates, n, shapes)
        make = v.plate_us if slot == "plate_us" else v.plate_ca
        return fill.mine(lambda: make(rng, where))
    if slot in ("licence_region", "plate_region"):
        us, ca = ((c.US_LICENCE_SHAPES, c.CA_LICENCE_SHAPES) if slot == "licence_region"
                  else (c.US_PLATE_SHAPES, c.CA_PLATE_SHAPES))
        cache = fill.licences if slot == "licence_region" else fill.plates
        where = fill.jurisdiction(cache, n, us if fill.country == "US" else ca)
        if mod == "code":
            return _optional(where, "place", "region")
        return _optional(REGION_NAMES[fill.country][where], "place", "region_name")
    if slot == "card":
        made = fill.mine(lambda: v.card(rng, mod or fill.cards.get(n)))
        fill.cards[n] = made.tags[0]
        return made
    if slot == "cvv":
        fill.cards.setdefault(n, v.pick(rng, {"visa": 45, "mastercard": 30, "amex": 15, "discover": 10}))
        return fill.mine(lambda: v.cvv(rng, fill.cards[n]))
    if slot == "ip":
        return fill.mine(lambda: rng.choice((v.ipv4, v.ipv4, v.ipv4, v.ipv6))(rng))
    if slot == "date":
        return v.other_date(rng, mod)  # 2022 or later, so never before a date of birth (2015 at latest)
    if slot == "health_plan":
        slot = "health_plan_us"
    make = getattr(v, slot)
    return fill.mine(lambda: make(rng))


def context_parts(context, fill):
    """The text of a written context as a list of strings, Values and Lookalikes."""
    parts, at = [], 0
    matches = list(SLOT.finditer(context.body))
    for m in matches:
        if m[1] not in SLOT_NAMES:
            raise BuildError(f"{context.id}: unknown slot {m[0]}")
        check_modifier(m[1], modifiers(m), f"{context.id}: {m[0]}")
    fill.ages, clashes = wanted_ages(matches)
    if clashes:
        raise BuildError(f"{context.id}: {clashes[0]}")
    for m in matches:
        if m[1] == "card" and m[2]:
            fill.cards.setdefault(int(m[3] or 1), modifiers(m)[0])
    for m in matches:
        slot, mod, index = m[1], modifiers(m), int(m[3]) if m[3] else None
        # A slot with #n is the same value wherever it recurs; names and dates of birth
        # come from the person, so only their written form may differ.
        key = (slot, mod, index)
        if index is not None and slot not in ("name", "title", "birth_date"):
            if key not in fill.same:
                fill.same[key] = slot_value(fill, slot, mod, index)
            value = fill.same[key]
        else:
            value = slot_value(fill, slot, mod, index)
        parts += [context.body[at:m.start()], value]
        at = m.end()
    parts.append(context.body[at:])
    return parts


# --- templates of another project: {{name}} slots, one template per line ----

NATIONALITIES = ("American", "Canadian", "Mexican", "Indian", "Filipino", "French", "Korean", "Brazilian")
NATION_WOMEN = ("Canadian woman", "American woman", "Frenchwoman", "Indian woman", "Irishwoman")
NATION_PLURALS = ("Canadians", "Americans", "Mexicans", "Indians", "Italians", "Koreans")
JOBS = ("nurse", "electrician", "accountant", "teacher", "software developer", "truck driver", "chef",
        "pharmacist")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

_NAME_SLOTS = {
    # slot: (gender, part)
    "person": (None, None), "name": (None, None), "name_male": ("male", None),
    "name_female": ("female", None), "first_name": (None, "first"), "last_name": (None, "last"),
    "first_name_male": ("male", "first"), "first_name_female": ("female", "first"),
    "first_name_nonbinary": (None, "first"), "last_name_male": ("male", "last"),
    "last_name_female": ("female", "last"), "prefix": (None, "title"), "prefix_male": ("male", "title"),
    "prefix_female": ("female", "title"),
}


def template_parts(slot, fill, seen, bare=False):
    """The strings and Values that replace {{slot}} of a template."""
    rng, country = fill.rng, fill.country
    seen[slot] += 1
    nth = seen[slot]
    if slot in _NAME_SLOTS:
        gender, part = _NAME_SLOTS[slot]
        # The n-th use of a slot is person n; a gendered slot shares the person of that gender.
        person = fill.person(nth, gender)
        if part == "title":
            return [_optional(person.title, "title", "title")]
        return [v.name(rng, person, part or "full")]
    if slot == "address":
        street = slot_value(fill, "address", (), nth)
        return [street, ", ", slot_value(fill, "city", (), nth), ", ",
                slot_value(fill, "region", (), nth), " ", slot_value(fill, "postal", (), nth)]
    if slot in ("street_name", "building_number", "secondary_address"):
        def make():
            if slot == "street_name":
                text = v.street_name(rng, country, bare)
            elif slot == "building_number":
                text = v.building_number(rng)
            else:
                text = v.unit(rng, country)[0]
            return v.Value(text, "address", slot)
        return [fill.mine(make)]
    simple = {"city": "city", "state_abbr": "region", "country": "country", "postcode": "postal",
              "zipcode": "postal", "phone_number": "phone", "email": "email", "credit_card_number": "card",
              "url": "url", "organization": "org", "ip_address": "ip"}
    if slot in simple:
        return [slot_value(fill, simple[slot], (), nth)]
    if slot == "ssn":
        return [slot_value(fill, "ssn" if country == "US" else "sin", (), None)]
    if slot == "us_driver_license":
        return [slot_value(fill, "licence", (), nth)]
    if slot == "date_of_birth":
        return [slot_value(fill, "birth_date", (), nth)]
    if slot == "date_time":
        return [v.other_date(rng)]
    plain = {
        "year": ("date", lambda: str(rng.randint(1975, 2030))),
        "day_of_week": ("date", lambda: rng.choice(DAYS)),
        "age": ("date", lambda: str(rng.randint(18, 90))),
        "job": ("trait", lambda: rng.choice(JOBS)),
        "nationality": ("trait", lambda: rng.choice(NATIONALITIES)),
        "nation_woman": ("trait", lambda: rng.choice(NATION_WOMEN)),
        "nation_plural": ("trait", lambda: rng.choice(NATION_PLURALS)),
    }
    if slot in plain:
        kind, make = plain[slot]
        return [_optional(make(), kind, slot)]
    raise BuildError(f"unknown template slot {{{{{slot}}}}}")


# slot of a template: what fills it
TEMPLATE_SLOTS = {
    "person": "name (kind name)", "name": "name", "name_male": "name of a man", "name_female": "name of a woman",
    "first_name": "name.first", "last_name": "name.last", "first_name_male": "name.first of a man",
    "first_name_female": "name.first of a woman", "first_name_nonbinary": "name.first of anyone",
    "last_name_male": "name.last of a man", "last_name_female": "name.last of a woman",
    "prefix": "title", "prefix_male": "title of a man", "prefix_female": "title of a woman",
    "address": "address, city, region postal (address, place, place, postal)",
    "street_name": "street name of the country, without its type before \"St.\" or \"street\" (address)",
    "building_number": "building number (address)", "secondary_address": "unit such as Apt 5B (address)",
    "city": "city (place)", "state_abbr": "region (place)", "country": "country (place)",
    "postcode": "postal (ZIP or postal code)", "zipcode": "postal (ZIP or postal code)",
    "phone_number": "phone", "email": "email", "credit_card_number": "card",
    "ssn": "ssn in the US, sin in Canada (gov_id)",
    "us_driver_license": "licence of a state or province", "date_of_birth": "birth_date",
    "date_time": "date (date)", "year": "year (date)", "day_of_week": "day of the week (date)",
    "age": "age (date)", "ip_address": "ip", "url": "url", "organization": "org", "job": "occupation (trait)",
    "nationality": "nationality (trait)", "nation_woman": "a woman of a nation (trait)",
    "nation_plural": "people of a nation (trait)",
}
TEMPLATE_SLOT = re.compile(r"\{\{([a-z0-9_]+)\}\}")
# Slots whose value neither country has.
FOREIGN_SLOTS = ("iban",)
# A template whose own words name the US number is filled for the US only.
US_ONLY = re.compile(r"\bSSN\b|social security", re.IGNORECASE)
# Words that mark a template as being about somewhere else.
ELSEWHERE = ("European Union", "Border Force", "salarymen")


def read_templates(path):
    """(contexts, skipped): the usable templates, and (line, reason, text) of the others.

    A template is one line; \\n in it is a line break.  Usable ones alternate between the halves.
    """
    path = Path(path)
    if not path.is_file():
        raise BuildError(f"templates file not found: {path}")
    contexts, skipped, seen = [], [], set()
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").split("\n"), 1):
        line = line.strip()
        if not line:
            continue
        slots = TEMPLATE_SLOT.findall(line)
        residue = TEMPLATE_SLOT.sub("", line)
        foreign = [f"{{{{{slot}}}}}" for slot in FOREIGN_SLOTS if slot in slots]
        unknown = sorted({f"{{{{{slot}}}}}" for slot in slots
                          if slot not in TEMPLATE_SLOTS and slot not in FOREIGN_SLOTS})
        elsewhere = [word for word in ELSEWHERE if word in line]
        if re.search(r"\{\{|\}\}|\{[a-z_]+\}", residue):
            reason = "a slot that cannot be read"
        elif not slots:
            reason = "no slot, so no detail"
        elif foreign:
            reason = f"not a US or Canadian value ({', '.join(foreign)})"
        elif unknown:
            reason = f"unknown slot {', '.join(unknown)}"
        elif elsewhere:
            reason = f"not North American ({elsewhere[0]})"
        elif line in seen:
            reason = "the same as an earlier line"
        else:
            seen.add(line)
            body = line.replace("\\n", "\n").replace("\\,", ",").strip()
            country = "US" if US_ONLY.search(residue) else ""
            contexts.append(Context(f"tpl-{number:04d}", "template", (), HALVES[len(contexts) % 2], "",
                                    country, "", body, "presidio-template"))
            continue
        skipped.append((number, reason, line))
    return contexts, skipped


def filled_template(context, fill):
    parts, at, seen = [], 0, collections.Counter()
    for m in TEMPLATE_SLOT.finditer(context.body):
        parts.append(context.body[at:m.start()])
        bare = re.match(r"\s+(St\.|St\b|[Ss]treet\b)", context.body[m.end():]) is not None
        parts += template_parts(m[1], fill, seen, bare)
        at = m.end()
    parts.append(context.body[at:])
    return parts


# --- reading the written contexts and checking them --------------------------

# Slots that give no core detail: all that a look-alike context may hold.
OPTIONAL_SLOTS = frozenset(look.GENERATORS) | {
    "card_expiry", "institution_ca",
    "city", "region", "region_name", "country", "licence_region", "plate_region", "org", "date", "url",
    "ein", "business_number", "routing_us", "transit_ca", "title"}
# Used by --check and --show only, so that writers need no names file.
PLACEHOLDER_PEOPLE = [dict(zip(("Title", "GivenName", "MiddleInitial", "Surname", "Gender"), row)) for row in (
    ("Ms.", "Ada", "Q", "Sample", "female"), ("Mr.", "Ben", "R", "Example", "male"),
    ("Dr.", "Cora", "T", "Specimen", "female"), ("Mr.", "Dev", "W", "Placeholder", "male"))]


class Problem(NamedTuple):
    level: str  # "error" or "warning"
    file: str
    line: int
    context: str
    message: str

    def __str__(self):
        who = f"{self.context}: " if self.context else ""
        return f"{self.level}: {self.file}:{self.line}: {who}{self.message}"


def split_file(path):
    """(head, records, stray): the %% settings, one record per === line, text before the first."""
    head, records, stray = {}, [], []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").split("\n"), 1):
        if line.startswith("%%"):
            key, colon, value = line[2:].partition(":")
            if colon and key.strip() in ("group", "main") and not records:
                head[key.strip()] = value.strip()
        elif line.startswith("==="):
            records.append({"header": line[3:], "line": number, "body": []})
        elif records:
            records[-1]["body"].append((number, line.rstrip()))
        elif line.strip():
            stray.append(number)
    return head, records, stray


def _header(record):
    """(id, fields, problems of the === line)."""
    parts = [p.strip() for p in record["header"].split("|")]
    fields, problems = {}, []
    for part in parts[1:]:
        key, equals, value = part.partition("=")
        key, value = key.strip(), value.strip()
        if not equals or key not in ("half", "way", "country", "region"):
            problems.append(f"wrong header field: {part!r}")
        else:
            fields[key] = value
    if not parts[0] or "=" in parts[0]:
        problems.append("missing header field: id")
    return parts[0], fields, problems


def check_record(record, group, main):
    """(Context or None, [(level, line, message)]) for one context of a file."""
    name, fields, wrong = _header(record)
    at = record["line"]
    found = [("error", at, message) for message in wrong]

    def error(message, line=at):
        found.append(("error", line, message))

    lookalike = group == LOOKALIKE
    ways = ("none",) if lookalike else WAYS
    for key, allowed in (("half", HALVES), ("way", ways), ("country", ("US", "CA"))):
        if key not in fields:
            error(f"missing header field: {key}")
        elif fields[key] not in allowed:
            error(f"wrong header field: {key}={fields[key]} (need {' or '.join(allowed)})")
    country, region = fields.get("country"), fields.get("region", "")
    if region and country in ("US", "CA"):
        table = c.US_CITIES if country == "US" else c.CA_CITIES
        if region not in {row[1] for row in table}:
            error(f"wrong header field: region={region} is not a state or province of {country}")

    body = list(record["body"])
    while body and not body[0][1]:
        body.pop(0)
    while body and not body[-1][1]:
        body.pop()
    if not body or len(body) > 8:
        error(f"must have 1 to 8 lines, has {len(body)}")

    wanted = {sub for m in main for sub in ALIASES.get(m, (m,))}
    slots, has_main = 0, False
    for number, line in body:
        if "{{" in SLOT.sub("", line):
            error("has a slot that cannot be read", number)
        for m in SLOT.finditer(line):
            slot, mods = m[1], modifiers(m)
            slots += 1
            if slot not in SLOT_NAMES:
                error(f"unknown slot {m[0]}", number)
                continue
            try:
                check_modifier(slot, mods, m[0])
            except BuildError as problem:
                error(str(problem), number)
            if lookalike and slot not in OPTIONAL_SLOTS:
                error(f"{m[0]} is a personal detail; a look-alike context may not hold one", number)
            if (slot, country) in (("zip", "CA"), ("postal_ca", "US")):
                error(f"{m[0]} does not fit country={country}; use {{{{postal}}}}", number)
            if slot.startswith(("licence", "plate")) and region:
                family = "licence" if slot.startswith("licence") else "plate"
                us, ca = SHAPES[family]
                table = {"_us": us, "_ca": ca}.get(slot[-3:], us if country == "US" else ca)
                if region not in table:
                    found.append(("warning", number, f"{m[0]}: no {family} shape for region={region}, "
                                                     "another one is drawn"))
            if wanted & set(resolved(slot, country)):
                has_main = True
    for clash in wanted_ages(SLOT.finditer("\n".join(line for _, line in body)))[1]:
        error(clash)
    if not slots:
        error("has no slot")
    elif main and not has_main:
        error(f"has no main slot ({', '.join(main)})")

    if any(level == "error" for level, _, _ in found):
        return None, found, name, fields
    context = Context(name, group, main, fields["half"], "" if lookalike else fields["way"], country, region,
                      "\n".join(line for _, line in body), LOOKALIKE if lookalike else "written")
    return context, found, name, fields


def parse_contexts(paths, others=()):
    """Read context files.

    Returns (contexts, problems, records): the usable contexts, what is wrong with
    the files of `paths`, and (file, line, group, half, way) of every header.
    Ids are also compared with those of `others`, files that are not reported on.
    """
    paths = [Path(p) for p in paths]
    contexts, problems, records, seen = [], [], [], {}
    chosen = {p.resolve() for p in paths}
    for path in others:
        if Path(path).resolve() not in chosen:
            for record in split_file(path)[1]:
                name = _header(record)[0]
                seen.setdefault(name, f"{Path(path).name}:{record['line']}")
    for path in paths:
        if not path.is_file():
            problems.append(Problem("error", str(path), 0, "", "no such file"))
            continue
        head, found, stray = split_file(path)
        group = head.get("group") or path.stem
        main = tuple(m.strip() for m in head.get("main", "").split(",") if m.strip())

        def report(message, line=1, context="", level="error"):
            problems.append(Problem(level, path.name, line, context, message))

        if stray:
            report("text before the first === line", stray[0])
        if "main" not in head:
            report("missing header field: %% main:")
        elif group == LOOKALIKE and main:
            report("the look-alike group takes an empty %% main:")
        elif group != LOOKALIKE and not main:
            report("%% main: names no slot")
        for m in main:
            if m not in SLOT_NAMES or m in look.GENERATORS:
                report(f"%% main: unknown slot {m}")
        if not found:
            report("holds no context")
        for record in found:
            context, wrong, name, fields = check_record(record, group, main)
            for level, line, message in wrong:
                report(message, line, name, level)
            where = f"{path.name}:{record['line']}"
            if name in seen:
                report(f"duplicate id, first used at {seen[name]}", record["line"], name)
                context = None
            seen.setdefault(name, where)
            records.append((path.name, record["line"], group, fields.get("half"), fields.get("way")))
            if context:
                contexts.append(context)
    return contexts, problems, records


def read_contexts(folder=CONTEXTS):
    contexts, problems, _ = parse_contexts(sorted(Path(folder).glob("*.txt")))
    errors = [str(p) for p in problems if p.level == "error"]
    if errors:
        raise BuildError("\n".join(errors))
    return contexts


def example(context, pools, seed=DEFAULT_SEED):
    """One filled (text, details, visible) of a written context."""
    rng = random.Random(f"{seed}|{context.source}|{context.id}|0")
    fill = Fill(rng, context.half, context.country, context.region, pools)
    return assemble(context_parts(context, fill), context)


def check(files=(), folder=CONTEXTS, names=None, show=False):
    """Print what is wrong with the context files; return 1 if there is an error."""
    every = sorted(Path(folder).glob("*.txt"))
    paths = [Path(f) for f in files] or every
    contexts, problems, records = parse_contexts(paths, every)
    placeholders = {half: PLACEHOLDER_PEOPLE for half in HALVES}
    pools = placeholders
    if show and (names or DEFAULT_NAMES.is_file()):
        pools = read_names(names or DEFAULT_NAMES)
    elif show:
        print("note: no names file; the examples use placeholder people")

    where = {(f, i): (f, line) for f, line, i in _ids(paths)}
    files_of = {i: f for f, i in where}
    examples = []
    for context in contexts:
        file = files_of.get(context.id, "")
        line = where.get((file, context.id), (file, 0))[1]
        try:
            text, details, visible = example(context, placeholders)
            if context.main and not any("way" in d for d in details):
                raise BuildError("no detail gets the way; check %% main:")
            if show:
                examples.append((file, context, *example(context, pools)))
        except Exception as problem:  # a writer's mistake must be listed, not end the run
            problems.append(Problem("error", file, line, context.id, f"cannot be filled: {problem}"))

    counts = collections.Counter((group, half, way) for _, _, group, half, way in records)
    lines = []
    first = {}
    for file, line, group, _, _ in records:
        first.setdefault(group, (file, line))
    for group, (file, line) in sorted(first.items()):
        for half in HALVES:
            total = sum(n for (g, h, _), n in counts.items() if (g, h) == (group, half))
            if group == LOOKALIKE:
                lines.append(f"{group} {half}: {total} contexts")
                continue
            have = {way: counts[group, half, way] for way in WAYS}
            lines.append(f"{group} {half}: {total} contexts; "
                         + ", ".join(f"{way} {n}" for way, n in have.items()))
            for way, share in WAY_SHARES.items():
                # Up to 12 contexts the counts themselves are wanted; above, the same shares.
                target = share * max(total, 12) / 12
                if abs(have[way] - target) >= 1:
                    scaled = f" ({target:.1f} of {total})" if total > 12 else ""
                    problems.append(Problem("warning", file, line, "",
                                            f"group {group}, {half}: {have[way]} of way {way}, wanted "
                                            f"{share} of 12{scaled}"))

    for file, context, text, details, visible in examples:
        marks = ", ".join(f"{d['sub']}={text[d['start']:d['end']]!r}" + (f" [{d['way']}]" if "way" in d else "")
                          for d in details)
        kept = ", ".join(f"{s['what']}={text[s['start']:s['end']]!r}" for s in visible)
        print(f"\n--- {file} {context.id} ({context.half}, {context.country})\n{text}")
        print(f"    details: {marks or 'none'}" + (f"\n    visible: {kept}" if kept else ""))
    if show:
        print()
    for problem in problems:
        print(problem)
    print("\n".join(lines))
    errors = sum(p.level == "error" for p in problems)
    print(f"{len(records)} contexts in {len(paths)} files: {errors} errors, {len(problems) - errors} warnings")
    return 1 if errors else 0


def _ids(paths):
    for path in paths:
        if path.is_file():
            for record in split_file(path)[1]:
                yield path.name, record["line"], _header(record)[0]


# --- assembling -------------------------------------------------------------

def assemble(parts, context):
    """(text, details, visible) with character offsets into text."""
    text, details, visible = "", [], []
    for part in parts:
        if isinstance(part, str):
            text += part
            continue
        span = {"start": len(text), "end": len(text) + len(part.text)}
        text += part.text
        if isinstance(part, look.Lookalike):
            visible.append({**span, "what": part.what, "hard": part.hard})
            continue
        detail = {**span, "kind": part.kind, "sub": part.sub}
        if part.kind == "name" and "source" in part.check:
            detail["source"] = part.check["source"]
        if _is_main(part.sub, context.main):
            detail["way"] = context.way
        details.append(detail)
    return text, details, visible


def _is_main(sub, main):
    return any(sub == m or sub in ALIASES.get(m, ()) for m in main)


def build(names, seed=DEFAULT_SEED, out=OUT, templates=None, contexts=CONTEXTS):
    """Write dev.jsonl, test.jsonl and README.md; return {half: [item, ...]}."""
    pools = read_names(names)
    written = read_contexts(contexts)
    extra, skipped = read_templates(templates) if templates else ([], [])
    items = {half: [] for half in HALVES}
    template_fills = collections.Counter()
    for context in written + extra:
        for number in range(FILLS):
            rng = random.Random(f"{seed}|{context.source}|{context.id}|{number}")
            country = context.country
            if context.source == "presidio-template" and not country:
                country = ("US", "CA")[template_fills[context.half] % 2]
                template_fills[context.half] += 1
            fill = Fill(rng, context.half, country, context.region, pools)
            parts = (filled_template if context.source == "presidio-template" else context_parts)(context, fill)
            text, details, visible = assemble(parts, context)
            items[context.half].append({
                "id": f"f-{context.half}-{len(items[context.half]) + 1:05d}", "text": text,
                "details": details, "visible": visible, "context": context.id,
                "source": context.source, "country": country})
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for half in HALVES:
        lines = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items[half])
        (out / f"{half}.jsonl").write_text(lines, encoding="utf-8", newline="\n")
    (out / "README.md").write_text(readme(items, written, extra, skipped, seed, Path(names).name, pools),
                                   encoding="utf-8", newline="\n")
    return items


def _table(title, counts):
    rows = [f"| {title} | dev | test |", "|---|---|---|"]
    rows += [f"| `{key}` | {counts['dev'][key]} | {counts['test'][key]} |"
             for key in sorted(set(counts["dev"]) | set(counts["test"]))]
    return "\n".join(rows)


def _names_section(items, pools, names_file):
    """How the people were made; only said of a table that has sources."""
    drawn = {h: collections.Counter() for h in HALVES}
    listed = {h: collections.Counter() for h in HALVES}
    for half in HALVES:
        for item in items[half]:
            for d in item["details"]:
                if "source" in d:
                    drawn[half][f"{item['country']} {d['source']}"] += 1
        for country in ("US", "CA"):
            listed[half].update(f"{country} {row['Source']}" for row in pools[half, country] if row["Source"])
    if not any(listed.values()):
        return f"Names come from `{names_file}`."
    shares = "\n".join(f"| `{source}` | " + " | ".join(
        f"{people.SHARES[c_][source]}%" if source in people.SHARES[c_] else "-" for c_ in ("US", "CA")) + " |"
        for source in ("common", "french", "rare"))
    sources = "\n".join(f"- {line};" for line in people.SOURCES).rstrip(";") + "."
    return f"""## People

Given names and surnames are paired at random, so every person is made up. The table of people is
`{names_file}`, from `python -m bench.make.people`. Only years of birth 1940 to 2007 are counted in
the name lists. Canada's non-French surnames are drawn from the US Census
list.

| source | US | Canada |
|---|---|---|
{shares}

`common`: given name and surname by frequency. `rare`: given name evenly from names borne by 200 to
2,000 people, surname evenly from Census ranks 20,000 to 150,000. `french`: Quebec given name by
frequency, French-Canadian surname.

A person is in a half only if every word of both names belongs to it, so the halves share no name.
Each name detail says its `source`.

Name sources:

{sources}

{_table('people of the table usable', listed)}

{_table('name details', drawn)}"""


def readme(items, written, extra, skipped, seed, names_file, pools):
    kinds, subs, ways, what = ({h: collections.Counter() for h in HALVES} for _ in range(4))
    origin = {h: collections.Counter(item["source"] for item in items[h]) for h in HALVES}
    for half in HALVES:
        for item in items[half]:
            for d in item["details"]:
                kinds[half][d["kind"]] += 1
                subs[half][d["sub"]] += 1
                if "way" in d:
                    ways[half][d["way"]] += 1
            for seen in item["visible"]:
                what[half][seen["what"] + (" (hard)" if seen["hard"] else "")] += 1
    return f"""# formats-us-ca

Written contexts filled with made-up US and Canadian values, with look-alikes that must stay
visible. It is the set of section 5 of `docs/BENCHMARK.md`. No value is a real person's; a match
with a real number is chance.

Made by `python -m bench.make.build --seed {seed}` from {len(written)} written contexts and
{len(extra)} templates, each filled {FILLS} times. The same seed, contexts and names give the same
bytes. Do not edit these files by hand.

Templates: Presidio research, `templates.txt` (MIT, Microsoft); {len(skipped)} of its lines are left
out (no slot, a broken slot, a value neither country has, or a subject outside North America). Lines
that name a social security number are filled for the US only. Their items have `source`
`presidio-template`.

`dev.jsonl`: {len(items['dev'])} items. `test.jsonl`: {len(items['test'])} items. Tools may be
tuned on the development half; only the test half is reported. No context and no core value or
look-alike is in both halves (places, organisations, dates and other optional words may be).

One JSON object per line: `id`, `text`, `details` (`start`, `end`, `kind`, `sub`, and `way` on the
detail the context is about), `visible` (`start`, `end`, `what`, `hard`), `context`, `source`,
`country`. Offsets count characters.

{_table('items by source', origin)}

{_names_section(items, pools, names_file)}

## Details by kind

{_table('kind', kinds)}

## Details by sub-kind

{_table('sub-kind', subs)}

## Main details by way of writing

{_table('way', ways)}

## Look-alikes

{_table('what', what)}
"""


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m bench.make.build", description=__doc__.split("\n")[0])
    parser.add_argument("--names", help="CSV of made-up people")
    parser.add_argument("--check", nargs="*", metavar="FILE",
                        help="only check the context files (all, or the ones named)")
    parser.add_argument("--show", action="store_true", help="with --check, print one filled example of each")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--templates", help="templates with {{slot}}s, one per line")
    parser.add_argument("--out", default=OUT, help="output folder")
    args = parser.parse_args(argv)
    if args.show and args.check is None:
        args.check = []
    try:
        if args.check is not None:
            return check(args.check, names=args.names, show=args.show)
        templates = args.templates or (DEFAULT_TEMPLATES if DEFAULT_TEMPLATES.is_file() else None)
        items = build(args.names or DEFAULT_NAMES, args.seed, args.out, templates)
        skipped = read_templates(templates)[1] if templates else []
    except BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for line, reason, text in skipped:
        print(f"skipped template line {line}: {reason}: {text[:60]}")
    print(f"wrote {len(items['dev'])} dev and {len(items['test'])} test items to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
