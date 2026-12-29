"""Made-up training text, so that the rules lean on context and not only on the word list.

Two kinds, both added beside the real rows:
  replaced  copies of training documents with the labelled names replaced by other names
  everyday  single lines from our own templates, half with names and half without

    PYTHONPATH=src:. .venv/bin/python -m train.augment     # builds the cache and prints samples

Names come from the census and Quebec lists and from the FEED half of the Canadian names. A
word of the held-out Canadian half is never used. The templates are not those of the two
report sets (train/canadian_test.py, train/everyday_test.py).
"""
import hashlib
import multiprocessing
import pickle
import random
import re
from functools import cached_property
from itertools import accumulate
from pathlib import Path

import numpy as np

from pii_font import names
from train import blocks, data, forms, legal, sources, templates as casual
from train.canadian_test import halves
from train.scoring import merge_gold

SEED = 17
MAX_REPLACED = 0.6  # the largest share of documents a run may ask for
MAX_EVERYDAY = 120_000  # lines

# Names that are also ordinary words.
ORDINARY_FIRST = (
    "Will Mark Grace Rose Grant May Hope Faith Bill Frank Art Sunny Summer Autumn Daisy Violet "
    "April June Joy Penny Chase Drew Jack Pat Sue Dawn Skye Reed Lane Cliff Miles Melody Hunter "
    "Angel Star Precious Honey River Rich Guy Norm Chip Buck Carol Holly Ivy Iris Olive Ruby "
    "Pearl Amber Crystal Destiny Charity Patience Victor Major Ray Wade Roman Max Don Sandy Gay"
).split()
ORDINARY_LAST = (
    "Harris Young Rose Grant Long West Brown Green White Black Price King Church Hunter Bell Rice "
    "Wood Stone Banks Page Park Best Ford Cook Baker Hill Day Field Fox Wolf Bird Fish Little "
    "Short Small Strong Armstrong Power Love Good Sharp Swift Read May Winter Summers Frost Snow "
    "Moon Waters Rivers Street House Hall Bridge Castle Knight Bishop Pope Mason Carpenter "
    "Shepherd Gardner Parsons Law Justice Case Court Marsh Lake Forest Woods Field Bush Branch"
).split()

_PARTICLES = ("de la ", "de ", "del ", "van ", "van der ", "Van ", "da ", "dos ", "Le ", "St-", "Al-", "El ", "bin ", "O'", "Mac", "Mc", "D'")
_SOUTH_ASIAN_MIDDLE = "Singh Kaur Kumar Lal Devi Chand".split()
_VIET_FAMILY = "Nguyen Tran Le Pham Hoang Vo Dang Bui Do Ngo Duong Ly".split()
_VIET_MIDDLE = "Van Thi Duc Minh Quoc Ngoc Thanh Huu".split()
_VIET_GIVEN = "An Anh Binh Chi Dung Ha Hai Hoa Hung Lan Linh Long Mai Nam Phuc Quan Son Tam Thao Trang Tuan Vy".split()


def _title(word: str) -> str:
    word = "".join(p.capitalize() if p not in "- '" else p for p in re.split(r"([- '])", word.lower()))
    if word.startswith("Mc") and len(word) > 3:
        word = "Mc" + word[2].upper() + word[3:]
    return word


def _held_words() -> set[str]:
    held = halves()[1]
    return {w.lower() for both in held.values() for part in both for n in part for w in re.split("[-']", n) if len(w) > 1}


class Pool:
    """Names to draw from, with the shares of common, rare, ordinary-word and multi-part ones."""

    def __init__(self, statcan: bool = False, places: bool = False):
        self.held = _held_words()
        census_first = data.census()[0]
        census_last = {w: n / 2_950_000 for w, n in data.census2010().items() if n >= 500}
        quebec = _quebec_full()
        # Ontario names of today, on the scale of the Quebec births.
        for w, n in data.ontario().items():
            quebec[w] = quebec.get(w, 0) + n // 2
        if statcan:  # births in Canada since 1991, on the same scale
            for w, n in data.statcan().items():
                quebec[w] = quebec.get(w, 0) + n // 2
        feed = halves()[0]

        def clean(words):
            return [w for w in words if not self.is_held(w)]

        alive = data.ssa()
        common_first = {w: n / 1_000_000 for w, n in alive.items() if n >= 1000}
        for w, n in quebec.items():
            common_first[w] = common_first.get(w, 0) + n / 3000
        self.common = [self._weighted(clean(common_first), common_first), self._weighted(clean(census_last), census_last)]
        self.rare = [clean(sorted(set(census_first) | set(quebec) | set(common_first))), clean(sorted(census_last))]
        self.feed = [clean([n for both in feed.values() for n in both[kind]]) for kind in (0, 1)]
        self.ordinary = [clean(ORDINARY_FIRST), clean(ORDINARY_LAST)]
        self.compounds = clean(sorted(w for w in quebec if "-" in w))
        self.world = [clean(casual.WORLD_FIRST), clean(casual.WORLD_LAST)]
        self.places = places

    @cached_property
    def cities(self):
        """(Canadian places with 1,000 people, the large ones more often; US places), for {city} and,
        with places, for {town} too. Read only when a template asks."""
        return ([name for name, people in data.canadian_places(1000) for _ in range(min(1 + people // 50_000, 10))],
                data.us_places())

    @staticmethod
    def _weighted(words, weight):
        words = sorted(words)
        return words, list(accumulate(weight[w] for w in words))

    def is_held(self, name: str) -> bool:
        return any(w in self.held for w in re.split(r"[-' ]", name.lower()) if len(w) > 1)

    def draw(self, rng: random.Random, kind: int) -> str:
        """kind 0: a first name, 1: a last name."""
        x = rng.random()
        if x < 0.14:
            return rng.choice(self.ordinary[kind])
        if x < 0.28:
            return rng.choice(self.feed[kind])
        if x < 0.46:
            return _title(rng.choice(self.rare[kind]))
        if x < 0.64:
            return rng.choice(self.world[kind])
        if x < 0.74:
            for _ in range(20):
                name = self.multi(rng, kind)
                if not self.is_held(name):
                    return name
        words, cumulative = self.common[kind]
        return _title(rng.choices(words, cum_weights=cumulative)[0])

    def multi(self, rng: random.Random, kind: int) -> str:
        last = lambda: _title(rng.choice(self.rare[1] if rng.random() < 0.5 else self.ordinary[1]))
        first = lambda: _title(rng.choices(self.common[0][0], cum_weights=self.common[0][1])[0])
        if kind == 0:
            x = rng.random()
            if x < 0.45:
                return _title(rng.choice(self.compounds))
            if x < 0.65:
                return f"{rng.choice(_VIET_FAMILY)} {rng.choice(_VIET_MIDDLE)}"
            if x < 0.85:
                return f"{first()} {rng.choice(_SOUTH_ASIAN_MIDDLE)}"
            return f"{first()} {first()}"
        x = rng.random()
        if x < 0.55:
            particle = rng.choice(_PARTICLES)
            return particle + last()
        if x < 0.70:
            return rng.choice(_VIET_GIVEN)
        if x < 0.85:
            return f"{rng.choice(_SOUTH_ASIAN_MIDDLE)} {last()}"
        return f"{last()}-{last()}"


def _quebec_full() -> dict[str, int]:
    """{first name, compound names whole: births}, names with at least 5 births."""
    import csv

    counts: dict[str, int] = {}
    for name in ("filles", "garcons"):
        with open(data.DATA / "quebec-first-names" / f"{name}.csv", encoding="utf-8-sig") as handle:
            for row in csv.reader(handle):
                if row[0] == "PRENOMS" or " " in row[0]:
                    continue
                total = sum(int(x) for x in row[1:] if x.isdigit())
                if total >= 5 and len(row[0]) > 1:
                    key = row[0].lower()
                    counts[key] = counts.get(key, 0) + total
    return counts


def _cased(new: str, old: str) -> str:
    if old.isupper() and len(old) > 1:
        return new.upper()
    if old.islower():
        return new.lower()
    return new


def replace_names(text: str, spans: list[dict], pool: Pool, rng: random.Random):
    """The document with each labelled name replaced, the same name by the same name."""
    mapping: dict[tuple[str, str], str] = {}
    out, new_spans, at = [], [], 0
    length = 0
    for span in sorted(spans, key=lambda s: (s["start"], s["end"])):
        start, end, label = span["start"], span["end"], span["label"]
        if start < at:  # overlapping labels: leave the second as it is
            continue
        out.append(text[at:start])
        length += start - at
        value = text[start:end]
        if label in ("first_name", "last_name") and len(value) > 1:
            key = (label, value.lower())
            if key not in mapping:
                mapping[key] = pool.draw(rng, label == "last_name")
            value = _cased(mapping[key], value)
        out.append(value)
        new_spans.append({"start": length, "end": length + len(value), "label": label})
        length += len(value)
        at = end
    out.append(text[at:])
    return "".join(out), new_spans


# -- everyday lines ------------------------------------------------------------
# {f} a first name, {l} a last name, {n} a full name. A second name: {f2}, {n2}.

WITH = """
hi {f}, got a sec?
hey {f}!
yo {f} where are you
morning {f}, coffee?
thanks {f}!
ok {f}, sounds good
{f}: on my way
{f}: did you see my message?
did {f} reply yet?
can you text {f} the address?
i'll ask {f} tonight
{f} and {f2} are coming over
waiting for {f} at the door
tell {f} I said hi
have you met {f}?
{f} just left
this is {f}'s charger
it's {n}'s turn to drive
{f} will bring dessert
{f} can't make it today
{f} says the meeting is off
{f} is running late.
{f} wants to know if you're free.
When does {f} get in?
I saw {n} downtown yesterday.
We had dinner with {n} and {n2}.
I'm meeting {f} for lunch on Thursday.
Let me introduce {n}, our new intern.
This is {n}.
I am {n}, nice to meet you.
I'm {f}.
It's {f} from next door.
My name is {n}.
My name is {l}.
My name's {f}, I called earlier.
His name is {n}.
Her name was {f}.
The man's name is {l}.
Everyone calls me {f}.
Allow me to introduce myself: {n}.
Please meet {f}, who joins us in {month}.
Good morning {f},
Good evening Mr. {l},
Hello Mrs. {l},
Hi {f} and {f2},
Greetings {n},
Dear {f} and family,
To {n},
Allô {f} !
Coucou {f}
Bonsoir Madame {l},
Merci {f} !
Bien à vous, {n}
Amitiés, {f}
Cheers, {f}
Take care, {f}
Warmly, {n}
Kind regards, {f} {l}
Yours truly, {n}
Talk soon, {f}
- {f}
~ {n}
Love, {f}
xo {f}
Thank you, {n}
Sent by {f} from my phone
Lunch with {f}
Call with {n}
Call {f} re: {thing}
1:1 {f} / {f2}
{f} <> {f2} sync
Dentist - {f}
Pick up {f} from {place}
{n} birthday party, {month} {day}
Dinner @ {f}'s
{f} on holiday
Review with {l} at 2pm
Meet {n} at {place}
Drop {f} off at school
{weekday}: {n} visiting
Name: {l}
Name: {f}
Name: {n} (member)
Name: {l}, {f}
Client: {n}
Client: {l}
Client : {n}
Patient: {l}
Patient : {l}, {f}
Patient: {n} (follow-up)
Customer: {n}
Contact person: {n}
Recipient: {f} {l}
Sender: {n}
Owner: {n}
Buyer: {n}
Seller: {n}
Tenant name: {l}
Guest: {n}
Driver: {f}
Agent: {f}
Manager: {n}
Author: {n}
Assignee: {f}
Reporter: {n}
Requested by: {n}
Approved by {n}
Reviewed: {n}
Attendees: {n}, {n2}
Speaker: {n}
Host: {f}
Submitted by {n} on {month} {day}
Surname: {l}
Given name: {f}
Full name (print): {n}
Mother: {n}
Father: {n}
Spouse: {f}
Next of kin: {n}
Physician: Dr. {n}
Teacher: Ms. {l}
Your driver {f} is on the way.
{f} has sent you a message.
{n} added you to the group.
{n} left a comment.
{f} shared a photo with you.
You have a new voicemail from {n}.
Appointment with Dr. {l} on {weekday}.
Your advisor, {n}, will call you.
Please ask for {f} at reception.
Send it to {n} by {weekday}.
Give the keys to {f}.
{n} will be your instructor.
Congratulations {f}!
Congrats to {n} on the new role.
Get well soon, {f}.
Sorry for your loss, {f}.
RIP {n}
In memory of {n}
Special thanks to {n} and {n2}.
Winner: {n}
Table for {l}, 7pm
Reservation under {l}.
Package for {n} at the front desk.
Order ready for {f}!
Now serving: {f}
{l} family reunion
The {l}s are away this week.
Ask {f} about the {thing}.
{f}, can you check the {thing}?
{n} fixed the {thing}.
""".strip().splitlines()

WITHOUT = """
hi all, got a sec?
hey there!
yo where are you
morning, coffee?
thanks a lot!
ok, sounds good
on my way
did you see my message?
did the bank reply yet?
can you text me the address?
i'll ask tonight
Will and testament documents are ready.
Will this work for you?
May I ask a question?
May is our busiest month.
Mark as read
Mark the date: {month} {day}
Grace under pressure is a rare skill.
Grant funding for {thing} was renewed.
Rose gold is back this season.
Hope to see you soon!
Faith and patience will get us there.
Bill is attached, due {weekday}.
Frank feedback is welcome.
Art class starts {weekday}.
Sunny with a high of 22 today.
Summer camp registration is open.
Autumn colours are lovely in {place}.
June and July are booked.
Joy to the world
Chase the invoice on {weekday}.
Drew a blank on that one.
Hunter safety course in {place}
Young drivers pay more.
Long weekend ahead!
West entrance closed for repairs.
Brown bread or white?
Green bins go out {weekday}.
Price list updated in {month}.
King size bed, sea view
Park by the side door.
Best before {month} {day}
Ford the river at low water only.
Cook on low heat for an hour.
Baker's dozen for ten dollars
The hill is icy, drive slowly.
Field trip to {place} on {weekday}.
Winter tires are required by {month}.
Snow removal starts in {month}.
Banks are closed on {weekday}.
Read the manual first.
Power outage on {street} tonight.
Love this song!
Good morning everyone,
Good evening and welcome,
Hello team,
Hi there,
Greetings from {place}!
Dear valued member,
To whom it may concern,
Bonjour à tous,
Merci et à bientôt !
Cheers,
Take care and stay warm,
Kind regards,
Talk soon,
Sent from my iPhone
Lunch with the team
Call with {company}
Call re: {thing}
Dentist appointment
Pick up {thing} from {place}
Year-end party, {month} {day}
Meet at {place}
{weekday}: inventory count
Name: ______
Name: Not provided
Name of company: {company}
Client: {company}
Patient: see chart
Patient portal is now open
Customer: {company}
Owner: {company} Holdings
Driver: unassigned
Agent: automated system
Manager: vacant
Author: unknown
Approved by the Board
Speaker: to be announced
Host: {company}
Submitted on {month} {day}
Surname:
Full name (print):
Your {company} order is on the way.
{company} has sent you a message.
{product} was added to your cart.
Your {product} subscription renews in {month}.
I love my new {product}.
Is the {product} still under warranty?
We switched from {product} to {product2} last {month}.
The {product} update is installing.
{company} is closed on {weekday}.
The new {company} on {street} opens {weekday}.
Meet me at {company} on {street}.
Turn left on {street} after the lights.
Road work on {street} until {month}.
Flights from {place} to {place2} are cheap in {month}.
The {place} office moved to {street}.
Weather alert for {place} and area.
Shipping to {place} takes five days.
Now serving number {day}
Table for two, 7pm
Reservation confirmed for {weekday}.
Package at the front desk
Order ready for pickup!
Family day is {weekday}.
Please check the {thing} before {weekday}.
Who fixed the {thing}?
The {thing} is broken again.
Can we move the {thing} to {weekday}?
Don't forget the {thing}.
New {thing} policy starts {month} {day}.
Total due: ${day}.00
See section {day} of the guide.
Press Start to continue.
Click Save to keep your changes.
Thank You For Shopping With Us
No Smoking
Staff Only
Happy Holidays From All Of Us
IMPORTANT NOTICE TO ALL RESIDENTS
""".strip().splitlines()

PLACES = (
    "Toronto, Montreal, Vancouver, Calgary, Ottawa, Halifax, Regina, Victoria, London, Kingston, "
    "Laval, Gatineau, Barrie, Windsor, Hamilton, Nelson, Sydney, Paris, Austin, Charlotte, Jackson, "
    "Lincoln, Madison, Aurora, Georgetown, Chatham, Stratford, Cambridge, Waterloo, Milton, "
    "Brandon, Lloydminster, Grande Prairie, Red Deer, Boston, Denver, Phoenix, Dallas"
).split(", ")
STREETS = (
    "Main Street, King Street, Queen Street, Victoria Road, Albert Street, Church Street, "
    "Elm Avenue, Park Lane, Hudson Drive, Franklin Boulevard, Lincoln Avenue, Carter Road, "
    "Simcoe Street, Brock Road, Talbot Street, rue Principale, chemin des Érables, Wilson Avenue"
).split(", ")
COMPANIES = (
    "Costco, Walmart, IKEA, Staples, Loblaws, Sobeys, Metro, Rogers, Telus, Fido, Videotron, "
    "Purolator, FedEx, Netflix, Amazon, Best Buy, Lee Valley, Giant Tiger, Mark's, Harvey's, "
    "Tim Hortons, McDonald's, Starbucks, Wendy's, Home Depot, Canada Post, Hydro One, Enbridge"
).split(", ")
PRODUCTS = (
    "iPhone, iPad, Kindle, Roomba, Instant Pot, PlayStation, Windows, Office, Photoshop, Slack, "
    "Zoom, Teams, Chrome, Outlook, Dyson, KitchenAid, Fitbit, Echo, Galaxy, ThinkPad"
).split(", ")
THINGS = (
    "printer, report, schedule, invoice, router, budget, contract, heater, door, projector, form, "
    "garage, fence, dishwasher, account, order, website, alarm, parking pass, timesheet"
).split(", ")
MONTHS = "January February March April May June July August September October November December".split()
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()

_SLOT = re.compile(r"\{(\w+)\}")
_LABELS = {
    **dict.fromkeys(("f", "f2", "f3"), ("first_name",)),
    **dict.fromkeys(("l", "l2"), ("last_name",)),
    **dict.fromkeys(("n", "n2", "n3"), ("first_name", "last_name")),
}
_CASUAL = {
    "shop": casual.SHOPS, "company": casual.COMPANIES, "team": casual.TEAMS, "cup": casual.CUPS,
    "school": casual.SCHOOLS, "hospital": casual.HOSPITALS, "park": casual.PARKS,
    "holiday": casual.HOLIDAYS, "town": casual.TOWNS, "street": casual.STREETS,
}


def fill(template: str, pool: Pool, rng: random.Random):
    """One line from a template, with its name spans. {n} gives a first and a last name span."""
    fixed = {
        "month": MONTHS, "weekday": WEEKDAYS, "place": PLACES, "place2": PLACES, "street": STREETS,
        "company": COMPANIES, "product": PRODUCTS, "product2": PRODUCTS, "thing": THINGS,
        **_CASUAL,
    }
    # Chat is often typed without capitals, and some forms are all capitals.
    x = rng.random()
    case = str.lower if x < 0.08 else str.upper if x < 0.12 else None
    if template.startswith("lc:"):
        template, case = template[3:], str.lower
    out, spans, at = "", [], 0
    for match in _SLOT.finditer(template):
        out += template[at:match.start()]
        key = match.group(1)
        if key in _LABELS:
            for i, label in enumerate(_LABELS[key]):
                value = pool.draw(rng, label == "last_name")
                if case:
                    value = case(value)
                out += " " if i else ""
                spans.append({"start": len(out), "end": len(out) + len(value), "label": label})
                out += value
        elif key == "day":
            out += str(rng.randint(2, 28))
        elif key == "city" or (key == "town" and pool.places and rng.random() < 0.7):
            name = rng.choice(pool.cities[rng.random() < 0.5])
            out += case(name) if case else name
        else:
            out += rng.choice(fixed[key])
        at = match.end()
    return out + template[at:], spans


HELD_BACK = 5  # every fifth template is never trained on: the "template dev" set


def _new(group: str, old: list[str]) -> list[str]:
    """The round 3 templates of one group that are not already among the older ones."""
    lines = (line for line in getattr(casual, group).splitlines() if line.strip())
    seen = {t.lower() for t in old}
    return [t for t in lines if not (t.lower() in seen or seen.add(t.lower()))]


NEW_WITH, NEW_WITHOUT = _new("WITH", WITH), _new("WITHOUT", WITHOUT)


def templates(held_back: bool, new_only: bool = False) -> tuple[list[str], list[str]]:
    """(with names, without names): the training templates or the held-back ones."""
    def part(group):
        return [t for i, t in enumerate(group) if (i % HELD_BACK == HELD_BACK - 1) == held_back]

    old = ([], []) if new_only else (part(WITH), part(WITHOUT))
    return old[0] + part(NEW_WITH), old[1] + part(NEW_WITHOUT)


def everyday_rows(count: int, pool: Pool, seed: int = SEED, held_back: bool = False, new_only: bool = False,
                  extra=((), ())):
    """`count` lines, alternately with and without names. extra: more (with, without) templates."""
    rng = random.Random(seed)
    groups = [old + list(more) for old, more in zip(templates(held_back, new_only), extra)]
    return [fill(rng.choice(groups[i % 2]), pool, rng) for i in range(count)]


def casual_dev(count: int = 3000):
    """(texts, expected spans) from the held-back round 3 templates: the second casual set."""
    out = [], []
    for text, spans in everyday_rows(count, Pool(), seed=SEED + 2, held_back=True, new_only=True):
        out[0].append(text)
        out[1].append(merge_gold(text, spans))
    return out


def lower_negatives(count: int = 6000) -> list[str]:
    """Lower-cased development lines without a name, for false alarms on lower-case text."""
    out = []
    for text, spans in data.dev_rows("dev_us"):
        gold = merge_gold(text, spans)
        for offset, line in data.lines(text):
            if len(line.split()) >= 3 and not any(a < offset + len(line) and b > offset for a, b in gold):
                out.append(line.lower())
        if len(out) >= count // 2:
            break
    pool = Pool()
    held = [t for t, s in everyday_rows(count * 2, pool, seed=SEED + 3, held_back=True, new_only=True) if not s]
    return out[: count // 2] + [t.lower() for t in held[: count // 2]]


def template_dev(count: int = 4000):
    """(texts, expected spans) from the held-back templates, names merged as in scoring."""
    out = [], []
    for text, spans in everyday_rows(count, Pool(), seed=SEED + 1, held_back=True):
        out[0].append(text)
        out[1].append(merge_gold(text, spans))
    return out


# -- legal and business lines ---------------------------------------------------

_PARTIES = (
    "Company, Distributor, Licensor, Licensee, Supplier, Customer, Client, Consultant, Contractor, "
    "Employee, Employer, Executive, Buyer, Seller, Purchaser, Vendor, Landlord, Tenant, Lessor, "
    "Lessee, Borrower, Lender, Agent, Principal, Franchisor, Franchisee, Reseller, Shipper, Carrier, "
    "Sponsor, Manufacturer, Developer, Publisher, Guarantor, Trustee, Investor, Provider, Recipient, "
    "Disclosing Party, Receiving Party, Party, Affiliate, Releases, Releasor, Indemnitee, Promoter, "
    "Messenger, Member, Manager, Partner, Owner, Operator, Producer, Adviser, Fund, Bank, Parent, "
    "Subsidiary, Marketer, Integrator, Host, Advertiser, Allottee, Grantee, Servicer, Depositor"
).split(", ")
_ROLES = (
    "Chief Executive Officer, President, Vice President, Chief Financial Officer, General Counsel, "
    "Secretary, Treasurer, Managing Director, Director, Manager, Chairman, Partner, Member, Owner, "
    "Chief Operating Officer, Senior Vice President, Executive Vice President, Corporate Secretary, "
    "Authorized Signatory, VP Business Development, Controller, Associate, Legal Counsel, "
    "President and CEO, Managing Member, General Manager, Founder, Chief Accounting Officer"
).split(", ")
_COURTS = [
    "Supreme Court of Canada", "Court of Appeal for Ontario", "Superior Court of Justice",
    "Federal Court of Appeal", "Tax Court of Canada", "Supreme Court of British Columbia",
    "Court of King's Bench of Alberta", "United States District Court for the Southern District of New York",
    "United States Court of Appeals for the Ninth Circuit", "Court of Chancery of the State of Delaware",
    "Superior Court of California", "United States Bankruptcy Court", "Supreme Court of the United States",
    "European Court of Human Rights", "City Court", "High Court", "Regional Court", "Court of Appeal",
]
_SUFFIXES = (
    "Inc., Corp., LLC, Ltd., Corporation, Company, Co., L.P., Limited, Holdings, Holdings Inc., Group, "
    "Group Inc., Partners, Capital Partners LLC, Industries, Technologies, Technologies Inc., Networks, "
    "Systems, Solutions, Pharmaceuticals, Pharmaceuticals Inc., Therapeutics, Biosciences, Energy Corp., "
    "Foods, Media, Entertainment Corporation, Film and Entertainment Corporation, Products Corporation, "
    "Tobacco Company, Micro Inc., Labs, Logistics, Financial, Bank, Insurance Company, Motors, "
    "Ventures, Enterprises, Services Inc., Communications, International, & Co., LLP, Trust"
).split(", ")
_BUSINESS = (
    "Apollo Premier Constellation Harpoon Pinnacle Summit Atlas Pioneer Horizon Vanguard Keystone "
    "Meridian Sterling Liberty Northern Pacific Global United American National Allied Integrated "
    "Electric Digital Advanced Applied General Consolidated Frontier Beacon Cascade Evergreen Titan "
    "Nova Orion Vertex Zenith Cobalt Granite Redwood Silver Golden Blue Red Green Capital Heritage"
).split()
_ONSET = "B C D F G K L M N P R S T V Z Br Cr Dr Gr Kr Pr Tr Xy Qu Sh Th".split()
_VOWEL = "a e i o u ai ea io".split()
_MIDDLE = "b d g l m n r s t v x z nd nt rm rs st".split()
_END = "a ix ex on ia um is os or ant ent ica ara eon ify io ogen ira".split()


def _made_up(rng: random.Random) -> str:
    out = rng.choice(_ONSET) + rng.choice(_VOWEL) + rng.choice(_MIDDLE)
    return out + (rng.choice(_END) if rng.random() < 0.7 else rng.choice(_VOWEL) + rng.choice(_MIDDLE))


def _brand(pool: Pool, rng: random.Random) -> str:
    x = rng.random()
    if x < 0.45:
        return _made_up(rng)
    if x < 0.65:
        return rng.choice(_BUSINESS)
    if x < 0.75:
        return rng.choice(PLACES)
    return pool.draw(rng, 1)


def _company(pool: Pool, rng: random.Random) -> str:
    x = rng.random()
    if x < 0.30:
        stem = pool.draw(rng, 1)
    elif x < 0.36:
        stem = f"{pool.draw(rng, 1)} & {pool.draw(rng, 1)}"
    elif x < 0.42:  # "Henry Film", "Jasper Networks"
        stem = pool.draw(rng, 0)
    else:
        stem = _brand(pool, rng)
    if rng.random() < 0.25:
        stem += " " + rng.choice(_BUSINESS)
    suffix = rng.choice(_SUFFIXES)
    return f"{stem}{',' * (suffix in ('Inc.', 'LLC', 'L.P.') and rng.random() < 0.4)} {suffix}"


LEGAL_SEED = SEED + 40


def legal_templates(held_back: bool) -> list[list[str]]:
    """[with names, without names]; every fifth of each is never trained on."""
    return [[t for i, t in enumerate(line for line in group.splitlines() if line.strip())
             if (i % HELD_BACK == HELD_BACK - 1) == held_back]
            for group in (casual.LEGAL_WITH, casual.LEGAL_WITHOUT)]


def _legal_line(template: str, pool: Pool, rng: random.Random):
    x = rng.random()
    case = str.upper if x < 0.07 else None
    out, spans, at = "", [], 0
    for match in _SLOT.finditer(template):
        out += template[at:match.start()]
        key = match.group(1)
        if key in _LABELS or key == "nm":
            labels = ("first_name", "last_name") if key == "nm" else _LABELS[key]
            upper = rng.random() < 0.05
            for i, label in enumerate(labels):
                value = pool.draw(rng, label == "last_name")
                if case or upper:
                    value = value.upper()
                out += " " if i else ""
                if key == "nm" and i:
                    out += rng.choice("ABCDEFGHJKLMNPRSTW") + (". " if rng.random() < 0.85 else " ")
                spans.append({"start": len(out), "end": len(out) + len(value), "label": label})
                out += value
        else:
            if key in ("co", "CO"):
                value = _company(pool, rng)
            elif key == "brand":
                value = _brand(pool, rng)
            elif key in ("party", "PARTY"):
                value = rng.choice(_PARTIES)
            elif key == "role":
                value = rng.choice(_ROLES)
            elif key == "court":
                value = rng.choice(_COURTS)
            elif key in ("town", "city"):
                value = rng.choice(PLACES)
            elif key == "street":
                value = rng.choice(STREETS)
            elif key == "month":
                value = rng.choice(MONTHS)
            elif key == "weekday":
                value = rng.choice(WEEKDAYS)
            elif key == "day":
                value = str(rng.randint(1, 28))
            elif key == "year":
                value = str(rng.randint(1995, 2025))
            elif key == "num":
                value = str(rng.randint(1, 30))
            elif key == "money":
                value = f"${rng.randint(1, 900)},{rng.randint(0, 999):03d}"
            else:
                raise KeyError(key)
            if case or key in ("CO", "PARTY"):
                value = value.upper()
            out += value
        at = match.end()
    tail = template[at:]
    out += tail.upper() if case else tail
    return out, spans


def legal_rows(count: int, pool: Pool, seed: int = LEGAL_SEED, held_back: bool = False):
    """`count` lines, alternately with and without names."""
    rng = random.Random(seed)
    groups = legal_templates(held_back)
    return [_legal_line(rng.choice(groups[i % 2]), pool, rng) for i in range(count)]


def legal_dev(count: int = 4000):
    """(texts, expected spans) from the held-back legal templates."""
    out = [], []
    for text, spans in legal_rows(count, Pool(), seed=LEGAL_SEED + 1, held_back=True):
        out[0].append(text)
        out[1].append(merge_gold(text, spans))
    return out


MAX_LEGAL, MAX_CUAD = 80_000, 80_000  # lines
TAB_COPIES = 3  # copies of TAB with other names that the cache holds


def cache_legal() -> dict:
    """Arrays of the legal and business text, with a vocabulary of their own: "templates" (our
    legal lines), "tab" (TAB training lines), "tabswap" (the same with US and Canadian names in
    place of the labelled ones), "cuad" (contract lines without a person)."""
    def build():
        assert not check_templates(), check_templates()
        pool, rng = Pool(), random.Random(LEGAL_SEED + 2)

        def wrapped(rows):
            """Judgments' paragraphs are long: half of them are wrapped."""
            return [(t, s, rng.randint(30, 100) if rng.random() < 0.5 else None) for t, s in rows]

        tab = legal.tab_lines()
        swapped = []
        for number in range(TAB_COPIES):
            swapped += [replace_names(t, s, pool, rng) for t, s in tab if s]
        sets = {
            "templates": [(t, s, None) for t, s in legal_rows(MAX_LEGAL, pool)],
            "tab": wrapped(tab),
            "tabswap": wrapped(swapped),
            "cuad": [(t, s, None) for t, s in legal.cuad_lines(MAX_CUAD)],
        }
        words: dict[str, int] = {}
        with multiprocessing.Pool() as workers:
            out = {name: _collect(words, jobs, workers) for name, jobs in sets.items()}
        out["vocab"] = list(words)
        return out

    return _kept("legal.pkl", build)


def add_legal(corpus: dict, templates: int = 0, tab: int = 0, tabswap: int = 0, cuad: int = 0,
              counted: int = 0) -> dict:
    """The corpus with legal and business text: so many of our legal lines, so many copies of the
    TAB training lines, as they are and with other names, and so many contract lines. The rules and
    starting flags learn from it. counted: the word list and the classes count the contract lines
    too (and with 2, everything else here)."""
    from train.limits import keep
    from train.wordlist import joined

    if not (templates or tab or tabswap or cuad):
        return corpus
    assert templates <= MAX_LEGAL and cuad <= MAX_CUAD and tabswap <= TAB_COPIES
    extra = cache_legal()
    words = {w: i for i, w in enumerate(corpus["vocab"])}
    remap = np.array([words.setdefault(w, len(words)) for w in extra["vocab"]], np.int32)

    def part(name, number, lines=None):
        arrays = extra[name]
        if lines is not None:
            arrays = keep(arrays, arrays["doc"] < lines)
        word = arrays["word"]
        return dict(arrays, word=np.where(word >= 0, remap[np.maximum(word, 0)], word).astype(np.int32),
                    doc=arrays["doc"] + number * 1_000_000)

    wanted = []  # (arrays, counted from this level on)
    if templates:
        wanted.append((part("templates", 101, templates), 2))
    wanted += [(part("tab", 102 + i), 2) for i in range(tab)]
    if tabswap:
        a = extra["tabswap"]
        lines = int(a["doc"].max() + 1) * tabswap // TAB_COPIES
        wanted.append((part("tabswap", 110, lines), 2))
    if cuad:
        wanted.append((part("cuad", 120, cuad), 1))
    out = dict(corpus, vocab=list(words))
    for arrays, level in wanted:
        key = "sources" if counted >= level else "extra"
        out[key] = arrays if out.get(key) is None else joined(out[key], arrays)
    return out


MAX_FORMS = 80_000  # lines
FORMS_SEED = SEED + 60


def cache_forms() -> dict:
    """Arrays of the made-up form lines (train/forms.py), with a vocabulary of their own. The file
    is named after the text of forms.py, so a change there makes new lines."""
    def build():
        pool = Pool()
        rows = [(t, s, None) for t, s in forms.training_rows(MAX_FORMS, pool.draw, FORMS_SEED)]
        words: dict[str, int] = {}
        with multiprocessing.Pool() as workers:
            out = {"forms": _collect(words, rows, workers)}
        out["vocab"] = list(words)
        return out

    digest = hashlib.sha256(Path(forms.__file__).read_bytes()).hexdigest()[:8]
    return _kept(f"forms-{digest}.pkl", build)


def add_forms(corpus: dict, lines: int = 0, counted: int = 0) -> dict:
    """The corpus with so many made-up form lines. The rules and starting flags learn from them;
    with counted the word list and the classes count them too."""
    from train.limits import keep
    from train.wordlist import joined

    if not lines:
        return corpus
    assert lines <= MAX_FORMS
    extra = cache_forms()
    words = {w: i for i, w in enumerate(corpus["vocab"])}
    remap = np.array([words.setdefault(w, len(words)) for w in extra["vocab"]], np.int32)
    arrays = keep(extra["forms"], extra["forms"]["doc"] < lines)
    word = arrays["word"]
    arrays = dict(arrays, word=np.where(word >= 0, remap[np.maximum(word, 0)], word).astype(np.int32),
                  doc=arrays["doc"] + 130 * 1_000_000)
    key = "sources" if counted else "extra"
    out = dict(corpus, vocab=list(words))
    out[key] = arrays if out.get(key) is None else joined(out[key], arrays)
    return out


MAX_BLOCKS = 80_000  # lines
BLOCKS_SEED = SEED + 80


def cache_blocks() -> dict:
    """Arrays of the made-up signature and notice block lines (train/blocks.py), with a vocabulary
    of their own. The file is named after the text of blocks.py, so a change there makes new lines."""
    def build():
        pool = Pool()
        rows = [(t, s, None) for t, s in blocks.training_rows(MAX_BLOCKS, pool.draw, BLOCKS_SEED)]
        words: dict[str, int] = {}
        with multiprocessing.Pool() as workers:
            out = {"blocks": _collect(words, rows, workers)}
        out["vocab"] = list(words)
        return out

    digest = hashlib.sha256(Path(blocks.__file__).read_bytes()).hexdigest()[:8]
    return _kept(f"blocks-{digest}.pkl", build)


def add_blocks(corpus: dict, lines: int = 0, counted: int = 0) -> dict:
    """The corpus with so many made-up block lines. The rules and starting flags learn from them;
    with counted the word list and the classes count them too."""
    from train.limits import keep
    from train.wordlist import joined

    if not lines:
        return corpus
    assert lines <= MAX_BLOCKS
    extra = cache_blocks()
    words = {w: i for i, w in enumerate(corpus["vocab"])}
    remap = np.array([words.setdefault(w, len(words)) for w in extra["vocab"]], np.int32)
    arrays = keep(extra["blocks"], extra["blocks"]["doc"] < lines)
    word = arrays["word"]
    arrays = dict(arrays, word=np.where(word >= 0, remap[np.maximum(word, 0)], word).astype(np.int32),
                  doc=arrays["doc"] + 140 * 1_000_000)
    key = "sources" if counted else "extra"
    out = dict(corpus, vocab=list(words))
    out[key] = arrays if out.get(key) is None else joined(out[key], arrays)
    return out


def check_templates():
    """No training template is a report-set template, and no training line a report-set line."""
    from train import canadian_test, everyday_test

    kinds = {"full": "n", "full2": "n", "n2": "n", "first": "f", "first2": "f", "f2": "f", "last": "l"}

    def shape(t):
        # The same words around the same kind of name: {first} and {f} count as one.
        return re.sub(r"\{(\w+)\}", lambda m: "{%s}" % kinds.get(m.group(1), m.group(1)), t).strip().lower()

    theirs = {shape(t) for t in canadian_test.WITH_NAMES + canadian_test.WITHOUT_NAMES}
    ours = WITH + WITHOUT + NEW_WITH + NEW_WITHOUT
    ours += [t.removeprefix("lc:") for t in casual.WITH4 + casual.WITHOUT4] + casual.PLACES_LOWER
    ours += [t for group in (casual.LEGAL_WITH, casual.LEGAL_WITHOUT) for t in group.splitlines() if t]
    same = sorted(t for t in ours if shape(t) in theirs)
    lines = {t.lower() for t in everyday_test.generate()[0]}
    same += sorted(t for t in ours if t.lower() in lines)
    return same


def cache(corpus: dict) -> dict:
    """Arrays of both kinds, sharing one vocabulary that extends the corpus vocabulary."""
    path = data.WORK / "augment.pkl"
    if path.exists():
        with open(path, "rb") as handle:
            return pickle.load(handle)
    assert not check_templates(), check_templates()
    pool = Pool()
    rows = data.train_rows()
    rng = random.Random(SEED)
    jobs, docs, chance = [], [], []
    for i, (text, spans) in enumerate(rows):
        u = rng.random()
        if u < MAX_REPLACED and any(s["label"] in ("first_name", "last_name") for s in spans):
            new_text, new_spans = replace_names(text, spans, pool, rng)
            width = data.width_for(SEED, i) if rng.random() < data.WRAP_SHARE else None
            jobs.append((new_text, new_spans, width))
            docs.append(i)
            chance.append(u)
    vocab = {w: i for i, w in enumerate(corpus["vocab"])}
    out = {}
    with multiprocessing.Pool() as workers:
        replaced = data.Corpus(vocab)
        for number, segments in enumerate(workers.imap(data._tokens_of, jobs, chunksize=64)):
            replaced.add(number, segments)
        everyday = data.Corpus(vocab)
        lines = [(t, s, None) for t, s in everyday_rows(MAX_EVERYDAY, pool)]
        for number, segments in enumerate(workers.imap(data._tokens_of, lines, chunksize=256)):
            everyday.add(number, segments)
    out["replaced"], out["everyday"] = replaced.arrays(), everyday.arrays()
    with multiprocessing.Pool() as workers:
        for name, read in sources.TRAIN.items():
            out[name] = data.build_corpus(read(), vocab, pool=workers)
        for part in data.EXTRA_DEV:
            out[part] = data.build_corpus(data.extra_dev(part)[0], vocab, pool=workers)
    out["docs"], out["chance"] = np.array(docs), np.array(chance)
    out["vocab"] = list(vocab)
    with open(path, "wb") as handle:
        pickle.dump(out, handle, protocol=5)
    return out


def _replaced_jobs(pool: Pool, seed: int):
    rng = random.Random(seed)
    jobs, docs, chance = [], [], []
    for i, (text, spans) in enumerate(data.train_rows()):
        u = rng.random()
        if u < MAX_REPLACED and any(s["label"] in ("first_name", "last_name") for s in spans):
            new_text, new_spans = replace_names(text, spans, pool, rng)
            width = data.width_for(seed, i) if rng.random() < data.WRAP_SHARE else None
            jobs.append((new_text, new_spans, width))
            docs.append(i)
            chance.append(u)
    return jobs, docs, chance


def _collect(vocab, jobs, workers):
    corpus = data.Corpus(vocab)
    for number, segments in enumerate(workers.imap(data._tokens_of, jobs, chunksize=64)):
        corpus.add(number, segments)
    return corpus.arrays()


def _kept(name: str, build):
    path = data.WORK / name
    if path.exists():
        with open(path, "rb") as handle:
            return pickle.load(handle)
    out = build()
    with open(path, "wb") as handle:
        pickle.dump(out, handle, protocol=5)
    return out


def cache4(corpus: dict, seed: int, statcan: bool, places: bool, templates4: bool) -> dict:
    """As cache, in two files: the other data sets, which no seed changes, and the made-up text."""
    def read_sources():
        vocab = {w: i for i, w in enumerate(corpus["vocab"])}
        out = {}
        with multiprocessing.Pool() as workers:
            for name, read in sources.TRAIN.items():
                out[name] = data.build_corpus(read(), vocab, pool=workers)
            for part in data.EXTRA_DEV:
                out[part] = data.build_corpus(data.extra_dev(part)[0], vocab, pool=workers)
        out["vocab"] = list(vocab)
        return out

    first = _kept("sources4.pkl", read_sources)

    def make_up():
        assert not check_templates(), check_templates()
        shift = 1000 * (seed - 1)
        pool = Pool(statcan, places)
        jobs, docs, chance = _replaced_jobs(pool, SEED + shift)
        more = (casual.WITH4, casual.WITHOUT4) if templates4 else ((), ())
        lines = [(t, s, None) for t, s in everyday_rows(MAX_EVERYDAY, pool, seed=SEED + shift + 5 * (shift > 0),
                                                          extra=more)]
        vocab = {w: i for i, w in enumerate(first["vocab"])}
        with multiprocessing.Pool() as workers:
            out = {"replaced": _collect(vocab, jobs, workers), "everyday": _collect(vocab, lines, workers)}
        out.update(docs=np.array(docs), chance=np.array(chance), vocab=list(vocab))
        return out

    name = f"madeup-{seed}{'-s' * statcan}{'-p' * places}{'-t' * templates4}.pkl"
    return {**first, **_kept(name, make_up)}


NEGATIVE_LINES, PLACE_LINES = 6000, 4000


def lower_rows(share: float, negatives: bool, everyday_lines: int, pool: Pool, seed: int, extra=((), ())):
    """(rows, fold number of each): lower-case copies of a share of the made-up lines, and, with
    negatives, of training lines without a name and of sentences about a place."""
    rng = random.Random(seed + 7)
    shift = seed - SEED
    everyday = everyday_rows(MAX_EVERYDAY, pool, seed=seed + 5 * (shift > 0), extra=extra)[:everyday_lines]
    rows, docs = [], []
    for i, (text, spans) in enumerate(everyday):
        if rng.random() < share:
            rows.append((names.fold(text), spans))
            docs.append(i)
    if negatives:
        lines = []
        for i, (text, spans) in enumerate(data.train_rows()):
            gold = merge_gold(text, spans)
            for offset, line in data.lines(text):
                if len(line.split()) >= 3 and not any(a < offset + len(line) and b > offset for a, b in gold):
                    lines.append((i, line))
        for i, line in rng.sample(lines, NEGATIVE_LINES):
            rows.append((names.fold(line), []))
            docs.append(i)
        for i in range(PLACE_LINES):
            city = rng.choice(pool.cities[rng.random() < 0.5])
            rows.append((names.fold(rng.choice(casual.PLACES_LOWER).replace("{city}", city)), []))
            docs.append(i)
    return rows, docs


def cache_lower(vocab: list, share: float, negatives: bool, everyday_lines: int, seed: int,
                statcan: bool, places: bool, templates4: bool) -> dict:
    def build():
        pool = Pool(statcan, places)
        more = (casual.WITH4, casual.WITHOUT4) if templates4 else ((), ())
        rows, docs = lower_rows(share, negatives, everyday_lines, pool, SEED + 1000 * (seed - 1), more)
        words = {w: i for i, w in enumerate(vocab)}
        with multiprocessing.Pool() as workers:
            out = {"lower": _collect(words, [(t, s, None) for t, s in rows], workers)}
        out.update(lower_docs=np.array(docs), vocab=list(words))
        return out

    name = (f"lower-{seed}-{round(share * 100)}{'-n' * negatives}-{everyday_lines}"
            f"{'-s' * statcan}{'-p' * places}{'-t' * templates4}.pkl")
    return _kept(name, build)


def add(corpus: dict, replaced_share: float, everyday_lines: int, wnut: int = 0,
        gretel: int = 0, us_only: bool = False, btc: int = 0, multiconer: int = 0, seed: int = 1,
        statcan: bool = False, places: bool = False, templates4: bool = False,
        lowercase: float = 0, lower_negatives: bool = False) -> dict:
    """The corpus with made-up text in corpus["extra"]."""
    from train.limits import US_DOCS, keep
    from train.wordlist import joined

    assert replaced_share <= MAX_REPLACED and everyday_lines <= MAX_EVERYDAY
    extra = cache(corpus) if data.ROUND3 else cache4(corpus, seed, statcan, places, templates4)
    a = extra["replaced"]
    part = keep(a, extra["chance"][a["doc"]] < replaced_share)
    # A replaced copy stays in the fold of its document.
    part["doc"] = extra["docs"][part["doc"]].astype(np.int32)
    if us_only:  # the international rows come after the US ones
        corpus = dict(corpus, train=keep(corpus["train"], corpus["train"]["doc"] < US_DOCS))
        part = keep(part, part["doc"] < US_DOCS)
    lines = keep(extra["everyday"], extra["everyday"]["doc"] < everyday_lines)
    real = None
    others = () if data.ROUND3 else (("btc", btc, None), ("multiconer", 1 if multiconer else 0, multiconer))
    for number, (name, times, documents) in enumerate(
            (("wnut", wnut, None), ("gretel", 1 if gretel else 0, gretel), *others), 1):
        if not times:
            continue
        arrays = extra[name]
        if documents is not None and (data.ROUND3 or seed == 1):
            arrays = keep(arrays, arrays["doc"] < documents)
        elif documents is not None:  # another seed: other documents of the same number
            total = int(arrays["doc"].max()) + 1
            chosen = np.random.default_rng(seed).permutation(total)[:documents]
            arrays = keep(arrays, np.isin(arrays["doc"], chosen))
        for _ in range(times):
            copy = dict(arrays, doc=arrays["doc"] + number * 10_000_000)
            real = copy if real is None else joined(real, copy)
    vocab, made_up = extra["vocab"], joined(part, lines)
    if lowercase or lower_negatives:
        low = cache_lower(vocab, lowercase, lower_negatives, everyday_lines, seed, statcan, places, templates4)
        a = low["lower"]
        a = dict(a, doc=low["lower_docs"][a["doc"]].astype(np.int32))
        vocab, made_up = low["vocab"], joined(made_up, a)
    out = dict(corpus, vocab=vocab, extra=made_up,
               parts=(*data.PARTS, *data.EXTRA_DEV))
    out.update({p: extra[p] for p in data.EXTRA_DEV})
    if real is not None:
        out["sources"] = real
    return out


if __name__ == "__main__":
    print("templates shared with a report set:", check_templates())
    print("templates with names", len(WITH), "without", len(WITHOUT))
    pool = Pool()
    for text, spans in everyday_rows(30, pool, 1):
        print("   ", text, [text[s["start"]:s["end"]] for s in spans])
    rng = random.Random(2)
    print([pool.draw(rng, 0) for _ in range(30)])
    print([pool.draw(rng, 1) for _ in range(30)])
