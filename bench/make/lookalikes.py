"""Generators of values that are not personal and must stay visible.

Each takes a random.Random and `hard`: True asks for the shape that looks like a
personal detail, False for a plain one, None mixes the two.
"""

from typing import NamedTuple

from bench.make import checks as c


class Lookalike(NamedTuple):
    text: str
    what: str
    hard: bool = False


def _digits(rng, n):
    return rng.choice("123456789") + "".join(rng.choice("0123456789") for _ in range(n - 1))


def _letters(rng, n):
    return "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(n))


def _hard(rng, hard, share):
    return rng.random() < share if hard is None else hard


def order_number(rng, hard=None):
    if _hard(rng, hard, 0.4):
        return Lookalike(_digits(rng, 9), "order_number", True)
    text = rng.choice((f"ORD-{_digits(rng, 6)}", f"#{_digits(rng, 5)}",
                       f"{_digits(rng, 3)}-{_digits(rng, 7)}-{_digits(rng, 7)}", f"PO-{_digits(rng, 5)}"))
    return Lookalike(text, "order_number")


def invoice_number(rng, hard=None):
    if _hard(rng, hard, 0.3):
        return Lookalike(_digits(rng, 9), "invoice_number", True)
    text = rng.choice((f"INV-{_digits(rng, 6)}", f"INV{_digits(rng, 5)}",
                       f"20{rng.randint(20, 26)}-{_digits(rng, 4)}"))
    return Lookalike(text, "invoice_number")


def ticket_number(rng, hard=None):
    if _hard(rng, hard, 0.4):
        return Lookalike(_digits(rng, 10), "ticket_number", True)
    text = rng.choice((f"INC{_digits(rng, 7)}", f"TKT-{_digits(rng, 5)}", f"#{_digits(rng, 6)}",
                       f"HD-{_digits(rng, 4)}"))
    return Lookalike(text, "ticket_number")


def _not_luhn(rng, n):
    while True:
        number = _digits(rng, n)
        if not c.luhn_ok(number):
            return number


def tracking_number(rng, hard=None):
    if _hard(rng, hard, 0.4):
        return Lookalike(_not_luhn(rng, 16), "tracking_number", True)
    text = rng.choice((f"1Z{_letters(rng, 2)}{_digits(rng, 14)}", f"94001{_digits(rng, 17)}",
                       f"{_letters(rng, 2)}{_digits(rng, 9)}CA"))
    return Lookalike(text, "tracking_number")


def card_like_number(rng, hard=None):
    """A 16-digit number that fails the Luhn check, such as a batch reference."""
    number = _not_luhn(rng, 16)
    if rng.random() < 0.3:
        number = " ".join(number[i:i + 4] for i in (0, 4, 8, 12))
    return Lookalike(number, "long_number", True)


def part_number(rng, hard=None):
    text = rng.choice((f"PN-{_digits(rng, 5)}-{_letters(rng, 1)}", f"{_letters(rng, 3)}-{_digits(rng, 4)}",
                       f"{_digits(rng, 3)}-{_digits(rng, 4)}-{_digits(rng, 2)}",
                       f"{_digits(rng, 4)}{_letters(rng, 2)}{_digits(rng, 2)}"))
    return Lookalike(text, "part_number")


def model_number(rng, hard=None):
    text = rng.choice((f"{_letters(rng, 2)}-{_digits(rng, 4)}{_letters(rng, 1)}",
                       f"{_letters(rng, 3)}{_digits(rng, 3)}", f"{_letters(rng, 1)}{_digits(rng, 4)} Pro"))
    return Lookalike(text, "model_number")


def isbn(rng, hard=None):
    body = "978" + _digits(rng, 9)
    number = body + c.gs1_check_digit(body)
    if rng.random() < 0.5:
        number = "978-" + number[3:]
    return Lookalike(number, "isbn13")


def upc(rng, hard=None):
    body = _digits(rng, 11)
    return Lookalike(body + c.gs1_check_digit(body), "upc")


def _money(rng, number, country):
    """In the currency of the country: mostly "$", sometimes with its code or prefix."""
    code, prefixes = ("USD", ("US$",)) if country == "US" else ("CAD", ("CA$", "C$"))
    style = rng.choices(("dollar", "code", "prefix"), (70, 15, 15))[0]
    if style == "code":
        return f"{number} {code}"
    return ("$" if style == "dollar" else rng.choice(prefixes)) + number


def price(rng, hard=None, country="US"):
    dollars = rng.randint(1, 2500)
    number = rng.choice((f"{dollars:,}.{rng.randint(0, 99):02d}", str(dollars), f"{dollars}.99",
                         f"{dollars:,}.00"))
    return Lookalike(_money(rng, number, country), "price")


def amount(rng, hard=None, country="US"):
    value = rng.randint(100, 950000)
    number = rng.choice((f"{value:,}.00", f"{value:,}.{rng.randint(0, 99):02d}", f"{value:,}"))
    return Lookalike(_money(rng, number, country), "amount")


# kind: ((unit, smallest, largest), ...)
MEASUREMENTS = {
    "weight": (("kg", 1, 250), ("lb", 2, 500), ("g", 5, 900), ("oz", 1, 60)),
    "length": (("cm", 2, 300), ("mm", 2, 900), ("m", 2, 500), ("km", 1, 900), ("ft", 2, 400), ("in", 1, 96),
               ("mi", 1, 600)),
    "volume": (("mL", 5, 900), ("L", 1, 200), ("fl oz", 1, 64), ("gal", 1, 60)),
    "temperature": (("°C", -30, 45), ("°F", -10, 110)),
    "data": (("MB", 2, 900), ("GB", 1, 512), ("KB", 10, 900), ("TB", 1, 16)),
    "duration": (("seconds", 2, 59), ("min", 2, 90), ("minutes", 2, 90), ("hours", 2, 72), ("days", 2, 90)),
    "speed": (("km/h", 10, 140), ("mph", 5, 90), ("m/s", 2, 40)),
    "distance": (("km", 1, 200), ("mi", 1, 120)),  # between places
    "size": (("cm", 20, 250), ("in", 8, 96)),  # of an object one can carry or furnish
}


def measurement(rng, hard=None, kind=None, country="US"):
    if kind is None:
        unit = rng.choice(("kg", "lb", "cm", "mm", "km", "mL", "sq ft", "GB", "psi", "kWh", "mg"))
        number = rng.choice((str(rng.randint(2, 4800)), f"{rng.randint(1, 250)}.{rng.randint(1, 9)}"))
        return Lookalike(f"{number} {unit}", "measurement")
    units = MEASUREMENTS[kind]
    if kind in ("temperature", "speed", "distance"):
        foreign = ("°C", "km/h", "km") if country == "US" else ("°F", "mph", "mi")
        units = tuple(u for u in units if u[0] not in foreign)
    unit, low, high = rng.choice(units)
    number = str(rng.randint(low, high))
    if kind in ("weight", "length", "volume", "data") and rng.random() < 0.4:
        number += f".{rng.randint(1, 9)}"
    space = "" if unit in ("°C", "°F") and rng.random() < 0.5 else " "
    return Lookalike(f"{number}{space}{unit}", "measurement")


def version(rng, hard=None):
    major, minor = rng.randint(1, 24), rng.randint(0, 20)
    if hard:
        return Lookalike(f"{major}.{minor}.{rng.randint(0, 30)}.{rng.randint(0, 250)}", "version", True)
    # Four dotted numbers look like an IPv4 address, so they come only with `hard`.
    text = rng.choice((f"{major}.{minor}.{rng.randint(0, 40)}", f"v{major}.{minor}",
                       f"v{major}.{minor}.{rng.randint(0, 9)}-beta"))
    return Lookalike(text, "version")


def year(rng, hard=None):
    return Lookalike(str(rng.randint(1975, 2030)), "year")


def year_range(rng, hard=None):
    start = rng.randint(1990, 2025)
    return Lookalike(f"{start}-{start + rng.randint(1, 8)}", "year_range", True)


def time(rng, hard=None, clock=None):
    """clock: 12 or 24, or None for either."""
    hour, minute = rng.randint(0, 23), rng.choice(range(0, 60, 5))
    twelve = hour % 12 or 12
    half = "AM" if hour < 12 else "PM"
    clock = clock or rng.choice((12, 24))
    if clock == 12:
        text = rng.choice((f"{twelve}:{minute:02d} {half}", f"{twelve}:{minute:02d}{half.lower()}"))
    else:
        text = rng.choice((f"{hour:02d}:{minute:02d}", f"{hour:02d}:{minute:02d}:{rng.randint(0, 59):02d}"))
    return Lookalike(text, "time")


def flight_number(rng, hard=None):
    airline = rng.choice(("AC", "WS", "UA", "AA", "DL", "WN", "AS", "PD", "TS", "B6"))
    text = f"{airline}{rng.choice(('', ' '))}{rng.randint(10, 2999)}"
    return Lookalike(text, "flight_number")


GENERATORS = {f.__name__: f for f in (
    order_number, invoice_number, ticket_number, tracking_number, card_like_number, part_number,
    model_number, isbn, upc, price, amount, measurement, version, year, year_range, time, flight_number)}
