"""Validators for the values of the set, and the tables they rest on.

Every function takes the value as written and returns True or False.  The rules
are those the issuing bodies publish; where a body publishes only a shape, only
the shape is checked.
"""

import datetime
import ipaddress
import re

# --- tables -----------------------------------------------------------------

# Geographic area codes in service (a subset of the NANPA list).
US_AREA_CODES = (
    "201 202 203 205 206 207 208 209 210 212 213 214 215 216 217 218 219 224 225 228 229 231 "
    "234 239 240 248 251 252 253 254 256 260 262 267 269 270 281 301 302 303 304 305 307 308 "
    "309 310 312 313 314 315 316 317 318 319 320 321 323 330 331 334 336 337 339 347 351 352 "
    "360 361 385 386 401 402 404 405 406 407 408 409 410 412 413 414 415 417 419 423 424 425 "
    "432 434 435 440 443 469 470 475 478 479 480 484 501 502 503 504 505 507 508 509 510 512 "
    "513 515 516 517 518 520 530 540 541 551 559 561 562 563 567 570 571 573 574 575 580 585 "
    "586 601 602 603 605 606 607 608 609 610 612 614 615 616 617 618 619 620 623 626 630 631 "
    "636 641 646 650 651 660 661 662 678 682 701 702 703 704 706 707 708 712 713 714 715 716 "
    "717 718 719 720 724 727 731 732 734 737 740 754 757 760 762 763 765 769 770 772 773 774 "
    "775 781 785 786 801 802 803 804 805 806 808 810 812 813 814 815 816 817 818 828 830 831 "
    "832 843 845 847 848 850 856 857 858 859 860 862 863 864 865 870 878 901 903 904 906 907 "
    "908 909 910 912 913 914 915 916 917 918 919 920 925 928 931 936 937 940 941 947 949 951 "
    "952 954 956 970 971 972 973 978 979 980 985 989"
).split()

CA_AREA_CODES = (
    "204 226 236 249 250 289 306 343 365 367 403 416 418 431 437 438 450 506 514 519 548 579 "
    "581 587 604 613 639 647 672 705 709 778 780 782 807 819 825 867 873 902 905"
).split()

# (city, state, first three digits of a ZIP code of that city)
US_CITIES = tuple(tuple(row.split(",")) for row in """
New York,NY,100;Brooklyn,NY,112;Buffalo,NY,142;Rochester,NY,146;Albany,NY,122;Syracuse,NY,132
Boston,MA,021;Worcester,MA,016;Springfield,MA,011;Providence,RI,029;Hartford,CT,061
New Haven,CT,065;Portland,ME,041;Manchester,NH,031;Burlington,VT,054;Newark,NJ,071
Jersey City,NJ,073;Trenton,NJ,086;Philadelphia,PA,191;Pittsburgh,PA,152;Harrisburg,PA,171
Allentown,PA,181;Baltimore,MD,212;Washington,DC,200;Wilmington,DE,198;Richmond,VA,232
Virginia Beach,VA,234;Arlington,VA,222;Charleston,WV,253;Charlotte,NC,282;Raleigh,NC,276
Columbia,SC,292;Charleston,SC,294;Atlanta,GA,303;Savannah,GA,314;Jacksonville,FL,322
Miami,FL,331;Orlando,FL,328;Tampa,FL,336;Birmingham,AL,352;Montgomery,AL,361
Nashville,TN,372;Memphis,TN,381;Knoxville,TN,379;Jackson,MS,392;Louisville,KY,402
Lexington,KY,405;Columbus,OH,432;Cleveland,OH,441;Cincinnati,OH,452;Toledo,OH,436
Indianapolis,IN,462;Detroit,MI,482;Grand Rapids,MI,495;Ann Arbor,MI,481;Milwaukee,WI,532
Madison,WI,537;Des Moines,IA,503;Minneapolis,MN,554;Saint Paul,MN,551;Sioux Falls,SD,571
Fargo,ND,581;Billings,MT,591;Chicago,IL,606;Springfield,IL,627;St. Louis,MO,631
Kansas City,MO,641;Wichita,KS,672;Omaha,NE,681;Lincoln,NE,685;New Orleans,LA,701
Baton Rouge,LA,708;Little Rock,AR,722;Oklahoma City,OK,731;Tulsa,OK,741;Dallas,TX,752
Fort Worth,TX,761;Houston,TX,770;San Antonio,TX,782;Austin,TX,787;El Paso,TX,799
Denver,CO,802;Colorado Springs,CO,809;Cheyenne,WY,820;Boise,ID,837;Salt Lake City,UT,841
Phoenix,AZ,850;Tucson,AZ,857;Albuquerque,NM,871;Las Vegas,NV,891;Reno,NV,895
Los Angeles,CA,900;San Diego,CA,921;San Jose,CA,951;San Francisco,CA,941;Oakland,CA,946
Sacramento,CA,958;Fresno,CA,937;Honolulu,HI,968;Portland,OR,972;Eugene,OR,974
Seattle,WA,981;Spokane,WA,992;Tacoma,WA,984;Anchorage,AK,995
""".replace("\n", ";").strip(";").split(";"))

# (city, province or territory, first letter of its postal codes)
CA_CITIES = tuple(tuple(row.split(",")) for row in """
St. John's,NL,A;Corner Brook,NL,A;Gander,NL,A;Halifax,NS,B;Dartmouth,NS,B;Sydney,NS,B
Truro,NS,B;Charlottetown,PE,C;Summerside,PE,C;Moncton,NB,E;Saint John,NB,E;Fredericton,NB,E
Bathurst,NB,E;Quebec City,QC,G;Saguenay,QC,G;Rimouski,QC,G;Montreal,QC,H;Laval,QC,H
Gatineau,QC,J;Sherbrooke,QC,J;Longueuil,QC,J;Trois-Rivieres,QC,G;Ottawa,ON,K;Kingston,ON,K
Peterborough,ON,K;Belleville,ON,K;Mississauga,ON,L;Brampton,ON,L;Hamilton,ON,L;Markham,ON,L
St. Catharines,ON,L;Oshawa,ON,L;Toronto,ON,M;London,ON,N;Kitchener,ON,N;Windsor,ON,N
Guelph,ON,N;Sudbury,ON,P;Thunder Bay,ON,P;North Bay,ON,P;Sault Ste. Marie,ON,P
Winnipeg,MB,R;Brandon,MB,R;Regina,SK,S;Saskatoon,SK,S;Moose Jaw,SK,S;Calgary,AB,T
Edmonton,AB,T;Red Deer,AB,T;Lethbridge,AB,T;Vancouver,BC,V;Victoria,BC,V;Kelowna,BC,V
Kamloops,BC,V;Surrey,BC,V;Burnaby,BC,V;Prince George,BC,V;Yellowknife,NT,X;Iqaluit,NU,X
Whitehorse,YT,Y
""".replace("\n", ";").strip(";").split(";"))

POSTAL_LETTERS = "ABCEGHJKLMNPRSTVWXYZ"  # never D F I O Q U
POSTAL_FIRST = "ABCEGHJKLMNPRSTVXY"  # nor W or Z first
PROVINCE_LETTERS = {
    "NL": "A", "NS": "B", "PE": "C", "NB": "E", "QC": "GHJ", "ON": "KLMNP", "MB": "R",
    "SK": "S", "AB": "T", "BC": "V", "NT": "X", "NU": "X", "YT": "Y",
}

# Driver's licence shapes: A is a letter, 9 a digit, X a letter or a digit.
US_LICENCE_SHAPES = {
    "CA": ("A9999999",),
    "TX": ("99999999",),
    "FL": ("A999999999999", "A999-999-99-999-9"),
    "NY": ("999999999", "999 999 999"),
    "IL": ("A99999999999", "A999-9999-9999"),
    "PA": ("99999999",),
    "OH": ("AA999999",),
    "MI": ("A999999999999", "A 999 999 999 999"),
    "NJ": ("A99999999999999", "A9999 99999 99999"),
    "WA": ("WDLXXXXXXXXX",),
    "MA": ("S99999999",),
    "GA": ("999999999",),
    "AZ": ("A99999999",),
    "VA": ("A99999999",),
    "CO": ("999999999",),
    "WI": ("A9999999999999", "A999-9999-9999-99"),
}
CA_LICENCE_SHAPES = {
    "ON": ("A99999999999999", "A9999-99999-99999"),
    "QC": ("A999999999999", "A9999-999999-99"),
    "BC": ("9999999",),
    "AB": ("999999999", "999999-999"),
    "SK": ("99999999",),
    "NS": ("AAAAA999999999",),
    "NL": ("A999999999",),
    "NB": ("99999", "999999", "9999999"),
}
US_PLATE_SHAPES = {
    "CA": ("9AAA999",),
    "NY": ("AAA-9999", "AAA 9999"),
    "TX": ("AAA-9999", "AAA 9999"),
    "PA": ("AAA-9999", "AAA 9999"),
}
CA_PLATE_SHAPES = {
    "ON": ("AAAA 999", "AAAA-999"),
    "QC": ("A99 AAA",),
    "BC": ("AA9 99A",),
    "MB": ("AAA 999",),
    "AB": ("AAA-9999",),
    "NS": ("AAA 999",),
}

ITIN_GROUPS = frozenset(range(50, 66)) | frozenset(range(70, 89)) | frozenset(range(90, 93)) | frozenset(range(94, 100))
INSTITUTIONS = ("001", "002", "003", "004", "006", "010", "016", "815")
MBI_LETTERS = "ACDEFGHJKMNPQRTUVWXY"  # not S L O I B Z
VIN_VALUES = dict(zip("ABCDEFGHJKLMNPRSTUVWXYZ",
                      (1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9)))
VIN_VALUES.update({str(d): d for d in range(10)})
VIN_WEIGHTS = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")


def _full(pattern, value):
    return re.fullmatch(pattern, value) is not None


def shape_regex(shape):
    """Turn a licence or plate shape into a regular expression."""
    classes = {"A": "[A-Z]", "9": "[0-9]", "X": "[A-Z0-9]"}
    if shape.startswith("WDL"):
        return "WDL" + "".join(classes[c] for c in shape[3:])
    return "".join(classes.get(c, re.escape(c)) for c in shape)


def _shapes(value, shapes):
    return any(_full(shape_regex(s), value) for s in shapes)


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def luhn_digit(body):
    """The digit that makes body + digit pass the Luhn check."""
    return next(str(d) for d in range(10) if luhn_ok(body + str(d)))


# --- identity ---------------------------------------------------------------

def _nine(value):
    m = re.fullmatch(r"(\d{3})([- ]?)(\d{2})\2(\d{4})", value)
    return (int(m[1]), int(m[3]), int(m[4])) if m else None


def is_ssn(value):
    parts = _nine(value)
    if not parts:
        return False
    area, group, serial = parts
    return 1 <= area <= 899 and area != 666 and group >= 1 and serial >= 1


def is_itin(value):
    parts = _nine(value)
    return bool(parts) and 900 <= parts[0] <= 999 and parts[1] in ITIN_GROUPS


def is_sin(value):
    # A first digit 0 is allowed here because the government's own specimen,
    # 046 454 286, starts with it; the generator never draws 0 or 8.
    m = re.fullmatch(r"(\d{3})([- ]?)(\d{3})\2(\d{3})", value)
    if not m:
        return False
    digits = m[1] + m[3] + m[4]
    return digits[0] != "8" and luhn_ok(digits)


def is_passport_us(value):
    return _full(r"\d{9}|[A-Z]\d{8}", value)


def is_passport_ca(value):
    return _full(r"[A-Z]{2}\d{6}", value)


def is_licence_us(value, state=None):
    states = [state] if state else US_LICENCE_SHAPES
    return any(_shapes(value, US_LICENCE_SHAPES[s]) for s in states)


def is_licence_ca(value, province=None):
    provinces = [province] if province else CA_LICENCE_SHAPES
    return any(_shapes(value, CA_LICENCE_SHAPES[p]) for p in provinces)


def parse_date(value):
    """Read a date in one of the written forms of the set, or return None."""
    short = {m[:3].lower(): i for i, m in enumerate(MONTHS, 1)}
    long = {m.lower(): i for i, m in enumerate(MONTHS, 1)}
    try:
        if m := re.fullmatch(r"([A-Z][a-z]+) (\d{1,2})(st|nd|rd|th)?, (\d{4})", value):
            month = long.get(m[1].lower()) or short.get(m[1].lower())
            day = int(m[2])
            suffix = "th" if 10 <= day % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
            if not month or (m[3] and (m[3] != suffix or m[1].lower() not in long)):
                return None
            return datetime.date(int(m[4]), month, day)
        if m := re.fullmatch(r"(\d{1,2}) ([A-Z][a-z]+) (\d{4})", value):
            return datetime.date(int(m[3]), long[m[2].lower()], int(m[1]))
        if m := re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value):
            return datetime.date(int(m[3]), int(m[1]), int(m[2]))
        if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", value):
            return datetime.date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.fullmatch(r"(\d{2})-([A-Z]{3})-(\d{4})", value):
            return datetime.date(int(m[3]), short[m[2].lower()], int(m[1]))
        if m := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2})", value):
            year = int(m[3]) + (1900 if int(m[3]) >= 30 else 2000)
            return datetime.date(year, int(m[1]), int(m[2]))
    except (KeyError, ValueError):
        return None
    return None


def is_date(value):
    return parse_date(value) is not None


def is_birth_date(value):
    date = parse_date(value)
    return date is not None and 1930 <= date.year <= 2015


def is_name(value):
    return bool(value.strip()) and value == value.strip() and not any(c.isdigit() for c in value)


# --- health -----------------------------------------------------------------

def mod10_ok_ontario(digits):
    """Ontario health number: the tenth digit is a mod 10 (Luhn) check digit."""
    return luhn_ok(digits)


def is_health_on(value):
    m = re.fullmatch(r"([1-9]\d{3})([- ]?)(\d{3})\2(\d{3})(?:\2?[A-Z]{2})?", value)
    return bool(m) and mod10_ok_ontario(m[1] + m[3] + m[4])


def is_health_qc(value):
    m = re.fullmatch(r"[A-Z]{4}( ?)(\d{2})(\d{2})\1(\d{2})\d{2}", value)
    if not m:
        return False
    year, month, day = int(m[2]), int(m[3]), int(m[4])
    if month > 50:
        month -= 50
    try:
        datetime.date(2000 + year, month, day)
    except ValueError:
        return False
    return True


def bc_check_digit(first_nine):
    """Check digit of a British Columbia PHN, or None when the number is unusable."""
    total = sum((int(d) * w) % 11 for d, w in zip(first_nine[1:9], (2, 4, 8, 5, 10, 9, 7, 3)))
    check = 11 - total % 11
    return None if check > 9 else str(check)


def is_health_bc(value):
    m = re.fullmatch(r"(9\d{3})( ?)(\d{3})\2(\d{3})", value)
    if not m:
        return False
    digits = m[1] + m[3] + m[4]
    return bc_check_digit(digits[:9]) == digits[9]


def is_health_ab(value):
    return _full(r"\d{5}-?\d{4}", value)


def _nine_grouped(value):
    return _full(r"\d{9}|\d{3} \d{3} \d{3}", value)


is_health_sk = is_health_mb = is_health_nb = _nine_grouped


def is_health_ns(value):
    return _full(r"\d{10}|\d{4} \d{3} \d{3}", value)


def is_health_nl(value):
    return _full(r"\d{12}|\d{3} \d{3} \d{3} \d{3}", value)


def is_health_pe(value):
    return _full(r"\d{8}", value)


def is_medicare_us(value):
    plain = value
    if "-" in value:
        if not _full(r".{4}-.{3}-.{4}", value):
            return False
        plain = value.replace("-", "")
    a = f"[{MBI_LETTERS}]"
    x = f"[{MBI_LETTERS}0-9]"
    return _full(rf"[1-9]{a}{x}\d{a}{x}\d{a}{a}\d\d", plain)


def is_health_plan_us(value):
    return _full(r"[A-Z]{3}\d{9}|[A-Z]\d{8}|\d{9,11}", value)


def is_mrn(value):
    return _full(r"\d{6,10}", value)


# --- contact ----------------------------------------------------------------

def phone_digits(value):
    """The ten digits of a phone number, without country code or extension."""
    base = re.split(r" (?:ext\. |x|extension )", value)[0]
    digits = re.sub(r"\D", "", base)
    return digits[-10:]


def is_phone(value, country=None):
    m = re.fullmatch(r"(.*?)(?: (?:ext\. |x|extension )\d{2,5})?", value)
    base = m[1]
    forms = (r"\(\d{3}\) \d{3}-\d{4}", r"\d{3}-\d{3}-\d{4}", r"\d{3}\.\d{3}\.\d{4}",
             r"\d{3} \d{3} \d{4}", r"\+1 \d{3} \d{3} \d{4}", r"1-\d{3}-\d{3}-\d{4}", r"\d{10}")
    if not any(_full(f, base) for f in forms):
        return False
    digits = re.sub(r"\D", "", base)[-10:]
    area, exchange = digits[:3], digits[3:6]
    codes = {"US": US_AREA_CODES, "CA": CA_AREA_CODES, None: US_AREA_CODES + CA_AREA_CODES}[country]
    return area in codes and exchange[0] >= "2" and exchange[1:] != "11" and exchange != "555"


def is_email(value):
    return _full(r"[A-Za-z0-9_%+-]+(\.[A-Za-z0-9_%+-]+)*@([a-z0-9-]+\.)+[a-z]{2,}", value)


def is_address(value):
    """A street line: it has a number and no line break.  Shape only."""
    return 4 <= len(value) <= 80 and "\n" not in value and any(c.isdigit() for c in value)


def is_zip(value, state=None):
    if not _full(r"\d{5}(-\d{4})?", value):
        return False
    prefixes = {p for _, s, p in US_CITIES if state in (None, s)}
    return value[:3] in prefixes


def is_postal_ca(value, province=None):
    value = value.upper() if value == value.lower() else value
    first, letters = POSTAL_FIRST, POSTAL_LETTERS
    if not _full(rf"[{first}]\d[{letters}] ?\d[{letters}]\d", value):
        return False
    return province is None or value[0] in PROVINCE_LETTERS[province]


# --- money ------------------------------------------------------------------

def is_card(value):
    m = re.fullmatch(r"\d{15,16}|\d{4}([ -])\d{4}\1\d{4}\1\d{4}|\d{4}([ -])\d{6}\2\d{5}", value)
    if not m:
        return False
    d = re.sub(r"\D", "", value)
    if len(d) == 15:
        brand = d[:2] in ("34", "37")
    else:
        brand = (d[0] == "4" or 51 <= int(d[:2]) <= 55 or 2221 <= int(d[:4]) <= 2720
                 or d.startswith("6011") or d.startswith("65"))
    return brand and luhn_ok(d)


def is_cvv(value):
    return _full(r"\d{3,4}", value)


def is_pin(value):
    return _full(r"\d{4,6}", value)


def is_bank_us(value):
    return _full(r"\d{8,12}", value)


def aba_ok(digits):
    return sum(int(d) * w for d, w in zip(digits, (3, 7, 1) * 3)) % 10 == 0


def is_routing_us(value):
    if not _full(r"\d{9}", value):
        return False
    lead = int(value[:2])
    return (1 <= lead <= 12 or 21 <= lead <= 32) and aba_ok(value)


def is_bank_ca(value):
    """An account number alone, or transit-institution-account in one string."""
    if _full(r"\d{7,12}", value):
        return True
    m = re.fullmatch(r"(\d{5}-\d{3})-\d{7,12}", value)
    return bool(m) and is_transit_ca(m[1])


def is_transit_ca(value):
    m = re.fullmatch(r"\d{5}-(\d{3})", value)
    return bool(m) and m[1] in INSTITUTIONS


def is_iban(value):
    plain = value.replace(" ", "")
    lengths = {"DE": 22, "FR": 27, "GB": 22}
    if lengths.get(plain[:2]) != len(plain) or not _full(r"[A-Z]{2}\d\d[A-Z0-9]+", plain):
        return False
    moved = plain[4:] + plain[:4]
    return int("".join(str(int(c, 36)) for c in moved)) % 97 == 1


def is_transit_branch(value):
    return _full(r"\d{5}", value)


def is_institution_ca(value):
    return value in INSTITUTIONS


def is_card_expiry(value):
    return _full(r"(0[1-9]|1[0-2])(/\d\d|/20\d\d|-\d\d)", value)


# --- records and logins -----------------------------------------------------

def is_record_id(value):
    return (_full(r"\d{6,10}|[A-Z]{1,4}-?\d{4,10}|[A-Z0-9]{6,12}", value)
            and any(c.isdigit() for c in value))


def is_username(value):
    return _full(r"@?[a-z][a-z0-9]*([._][a-z0-9]+)*", value) and 3 <= len(value) <= 40


def is_password(value):
    return 8 <= len(value) <= 20 and all(33 <= ord(c) <= 126 and c not in "\"'\\,<>" for c in value)


def is_api_key(value):
    return _full(r"(key_|zqk_|vxr_)?[A-Za-z0-9]{24,48}", value)


# --- devices and vehicles ---------------------------------------------------

def is_ipv4(value):
    try:
        ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return True


def is_ipv6(value):
    try:
        ipaddress.IPv6Address(value)
    except ValueError:
        return False
    return "%" not in value


def is_mac(value):
    pairs = r"[0-9A-F]{2}([:-])[0-9A-F]{2}(\1[0-9A-F]{2}){4}"
    dotted = r"[0-9A-F]{4}\.[0-9A-F]{4}\.[0-9A-F]{4}"
    if value != value.upper() and value != value.lower():
        return False
    return _full(pairs, value.upper()) or _full(dotted, value.upper())


def is_imei(value):
    if not _full(r"\d{15}|\d{2}-\d{6}-\d{6}-\d", value):
        return False
    return luhn_ok(value.replace("-", ""))


def vin_check_digit(vin):
    total = sum(VIN_VALUES[c] * w for c, w in zip(vin, VIN_WEIGHTS))
    return "X" if total % 11 == 10 else str(total % 11)


def is_vin(value):
    return _full(r"[A-HJ-NPR-Z0-9]{17}", value) and vin_check_digit(value) == value[8]


def is_plate_us(value, state=None):
    states = [state] if state else US_PLATE_SHAPES
    return any(_shapes(value, US_PLATE_SHAPES[s]) for s in states)


def is_plate_ca(value, province=None):
    provinces = [province] if province else CA_PLATE_SHAPES
    return any(_shapes(value, CA_PLATE_SHAPES[p]) for p in provinces)


# --- look-alikes with check digits ------------------------------------------

def gs1_check_digit(body):
    """Check digit of EAN-13 / ISBN-13 (12 digits) and UPC-A (11 digits)."""
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return str(-total % 10)


def is_isbn13(value):
    d = value.replace("-", "")
    return _full(r"97[89]\d{10}", d) and gs1_check_digit(d[:12]) == d[12]


def is_upc(value):
    d = value.replace(" ", "")
    return _full(r"\d{12}", d) and gs1_check_digit(d[:11]) == d[11]
