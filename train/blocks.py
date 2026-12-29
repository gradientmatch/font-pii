"""Made-up signature blocks and notice blocks of contracts.

Two users of one vocabulary, with a fixed part of it held back (docs/NAMES.md, "Signature and
notice blocks"):
  training_rows   lines for train/learn.py. They use only the TRAIN labels, titles, company forms,
                  separators and frames, and draw names from augment.Pool.
  measure_lines   lines for train/blocks_test.py. Half of them use the HELD lists, which no training
                  line uses, and their names are drawn by how common they are.
The layouts were read from contracts of CUAD's training part; no name of a person in them is here.
"""
import random

# Every list is (train, held).
T, H = "train", "held"


def _both(train, held):
    return {T: train, H: held}


# -- labels ---------------------------------------------------------------------
# A layout is named after its label, so each side has its own ways to write it.
BY_SLASH = _both(["By: /s/ ", "By: /s/ ", "By:  /s/  ", "By:/s/ ", "By: /s/", "BY: /s/ "],
                 ["By /s/ ", "By:   /s/   ", "By: //s// ", "Per: /s/ ", "BY:  /s/", "by: /s/ "])
SLASH = _both(["/s/ ", "/s/ ", "/s/  ", "/s/", "/S/ ", "AGREED AND ACCEPTED: /s/ ", "Signature /s/ "],
              ["//s// ", "/s/   ", "Accepted by: /s/ ", "PER /s/ ", "Signed: /s/ ", "/s / "])
NAME = _both(["Name: ", "Name: ", "Name:  ", "Name:", "NAME: "],
             ["Name:   ", "Name : ", "Name :  ", "Name  ", "NAME:  "])
PRINT = _both(["Print Name: ", "Printed Name: ", "Printed Name:  ", "PRINT NAME: ", "Name (printed): "],
              ["Print name: ", "Printed name: ", "PRINTED NAME: ", "Name (please print): ", "Name in Print: "])
WITNESS = _both(["Witness: ", "Witness: /s/ ", "WITNESS: ", "WITNESS: /s/ ", "Witness Name: "],
                ["Witnessed by: ", "In the presence of: ", "Witness:  /s/  ", "Name of witness ", "Attest: "])
# notice lines
ATTN = _both(["Attn: ", "Attn: ", "Attention: ", "Attention: ", "ATTN: ", "Attention:  ", "Attn:  ",
              "with a copy to: ", "With a copy to: ", "c/o ", "If to Licensee: ", "cc: ",
              "Notice Contact: Name: ", "Contact: "],
             ["Attn.: ", "ATTENTION: ", "Attention of: ", "For the attention of: ", "With copies to: ",
              "Copy to: ", "If to the Supplier: ", "If to Buyer, to: ", "FAO: ", "Care of: ",
              "Technical Contact: Name: ", "Marked for the attention of "])

# -- behind a name -----------------------------------------------------------------
FIELD_LABELS = _both(["Title: ", "Title: ", "Title:  ", "Its: ", "Date: ", "Title:"],
                     ["TITLE: ", "Title : ", "Its ", "Dated: ", "Position: ", "Capacity: "])
TITLES = _both(
    ["President", "Chief Executive Officer", "Vice President", "CEO", "Director", "Chief Financial Officer",
     "General Counsel", "Managing Director", "Secretary", "Authorized Signatory", "Senior Vice President",
     "President and CEO", "Manager", "President & CEO", "Chairman", "Member", "Partner", "COO", "CFO",
     "Treasurer", "Chief Operating Officer", "Executive Director", "VP, Business Development"],
    ["Executive Vice President", "Corporate Secretary", "Managing Member", "Founder", "Principal",
     "Controller", "VP Sales", "General Manager", "Head of Treasury", "Chief Legal Officer",
     "Attorney-in-Fact", "Owner", "Vice-President, Finance", "Chief Scientific Officer", "Co-Chairman",
     "Assistant Secretary", "Chief Commercial Officer", "SVP Operations"])
DEPARTMENTS = _both(["Finance", "Operations", "Marketing", "Business Development", "Research"],
                    ["Sales", "Licensing", "Manufacturing", "Human Resources", "Strategy"])
# Offices that a notice line names instead of a person.
OFFICES = _both(
    ["General Counsel", "Legal Department", "Chief Financial Officer", "Chief Executive Officer", "President",
     "Corporate Secretary", "Accounts Payable", "Contracts Manager", "Legal Affairs",
     "Corporate Trust Administration", "Business Development", "Managing Director", "Office of General Counsel"],
    ["Law Department", "Office of the Secretary", "Chief Operations Officer", "Treasury Department",
     "Director of Licensing", "Alliance Management", "Real Estate Department", "Investor Relations",
     "VP, Legal", "Syndicate Registration", "Head of Legal", "Contract Administration"])
SUFFIXES = _both(
    ["Inc.", "LLC", "Ltd.", "Corporation", "L.P.", "GP LLC", "LIMITED", "Co.", "Holdings LLC", "Limited",
     "Corp.", "Partners, L.P.", "Technologies, Inc.", "Company", "Pharmaceuticals, Inc.", "INC."],
    ["PLC", "GmbH", "AG", "S.A.", "PTY LTD", "B.V.", "N.V.", "LLP", "Group Inc.", "(UK) Limited",
     "Fund IV GP, L.P.", "Networks Corp.", "L.L.C."])
STEMS = _both(
    ["Acme", "Northgate", "Harbour Point", "Ridgeline", "Summit", "Keystone", "Atlas", "Pioneer", "Cascade",
     "Meridian", "Liberty", "Global", "United", "American", "Pacific", "Northern", "Digital", "Frontier",
     "Vertex", "Sterling", "Beacon", "Granite", "Evergreen", "National", "Advanced"],
    ["Zenith", "Cobalt", "Redwood", "Silverline", "Bluewater", "Crestview", "Lakeshore", "Ironwood",
     "Nova", "Orion", "Titan", "Vanguard", "Horizon", "Apex", "Westfield", "Eastern", "Premier"])
TRADES = _both(["Holdings", "Capital", "Freight", "Dairies", "Systems", "Energy", "Foods", "Media", "Bio",
                "Partners", "Networks", "Life Sciences"],
               ["Logistics", "Industries", "Therapeutics", "Labs", "Ventures", "Resources", "Mining",
                "Interactive", "Aerospace", "Instruments"])
ITS = _both(["its general partner", "its General Partner", "its sole member", "its Managing Member",
             "General Partner"],
            ["as general partner", "its manager", "Its Sole Member", "as its attorney-in-fact", "its investment manager"])
# Parties in capitals that stand over a column.
ROLES = _both(["LICENSOR", "LICENSEE", "COMPANY", "DISTRIBUTOR", "SUPPLIER", "CUSTOMER", "SELLER", "BUYER",
               "CONSULTANT", "EMPLOYEE"],
              ["FRANCHISOR", "FRANCHISEE", "PROVIDER", "RECIPIENT", "MANUFACTURER", "SPONSOR", "CARRIER",
               "SHIPPER", "DEVELOPER", "MANAGER"])
# Words of headings; several are also names.
HEADING_WORDS = _both(["GRANT", "TERM", "WILL", "MARK", "LICENSE", "RIGHTS", "OWNERSHIP", "PAYMENT", "WARRANTY",
                       "NOTICES", "MARKS", "PARTIES", "FEES", "ROYALTIES", "DEFINITIONS"],
                      ["BILL", "GRACE", "HOPE", "PRICE", "SCOPE", "TERMINATION", "EXCLUSIVITY", "SUPPLY",
                       "DELIVERY", "INDEMNITY", "AUDIT", "CHASE", "MAY", "FAITH", "BOND"])
HEADINGS = _both(["{n}.0 {a}; {b} OF {c}", "{n}. {a} OF {b}", "SECTION {n} {a}", "{a} AND {b}",
                  "ARTICLE {n} {a}; {b}"],
                 ["{n}.{n} {a}", "{n}) {a} {b}", "EXHIBIT {n} - {a} {b}", "SCHEDULE {n}: {a} & {b}",
                  "PART {n} {a}, {b} AND {c}"])
PHRASES = _both(
    ["IN WITNESS WHEREOF, the parties have executed this Agreement as of the Effective Date.",
     "IN WITNESS WHEREOF, the parties hereto have caused this Agreement to be duly executed.",
     "[Signature Page Follows]", "[Signature page to {what}]", "[Signature Page to {what}]",
     "ACKNOWLEDGED AND AGREED:", "AGREED AND ACCEPTED:", "ACCEPTED AND AGREED TO:",
     "the Licensed Mark shall remain the property of Licensor", "Name and Title of Authorised Officer",
     "Signature of Authorised Officer", "Exhibit B. Payment Schedule"],
    ["IN WITNESS WHEREOF, the undersigned have signed this Amendment.",
     "IN WITNESS WHEREOF, each party has executed this Agreement by its duly authorized officer.",
     "(signature page follows)", "[{what} Signature Page]", "Signature page - {what}",
     "AGREED TO AND ACCEPTED BY:", "ACKNOWLEDGED:", "For and on behalf of",
     "each Mark shall be used only as Licensor may direct", "duly authorised for and on behalf of",
     "Schedule A. Territory and Products"])
AGREEMENTS = _both(["Distribution Agreement", "License Agreement", "Services Agreement", "Amendment No. 1"],
                   ["Supply Agreement", "Franchise Agreement", "Joint Venture Agreement", "Hosting Agreement"])
CITIES = _both(["Toronto, ON M5H 2N2", "Palo Alto, CA 94304", "New York, NY 10036", "Austin, Texas 78701",
                "Vancouver, BC V6C 3E8"],
               ["Calgary, AB T2P 1J9", "Chicago, IL 60601", "Boston, Massachusetts 02110", "Montreal, QC H3B 2Y5",
                "Atlanta, GA 30309"])
STREETS = _both(["100 King Street West", "3175 Hanover Street", "4 Times Square", "1900 West Field Court"],
                ["745 Seventh Avenue", "5858 Horton Street", "80 Peachtree Park Drive", "25 York Street"])
# Separators: what stands between the parts of a line.
GAPS = _both([" ", " ", " ", "  ", "   ", "      ", "                 ", "                              "],
             [" ", " ", "    ", "       ", "            ", "                        ", " | ", "  "])
WIDE = _both((3, 40), (3, 40))  # the gap between two columns, in spaces
RULE_MARKS = _both(["-", "-", "_"], ["-", "_", "_"])
HONORIFICS = _both(["Mr.", "Mrs.", "Ms.", "Dr.", "Mr", "Dr"], ["Prof.", "Professor", "Miss", "Ms", "Mrs", "Sir"])
NAME_SUFFIXES = _both([", Jr.", " Jr.", " III", ", Esq.", ", Ph.D.", ", CPA"],
                      [", III", " II", ", Sr.", " Esq.", ", M.D.", ", CBE"])

LAYOUTS = ("by_slash", "slash", "name", "print", "witness", "flat", "columns", "rule", "reprint",
           "capco", "notice", "bare")
FORMS = ("first_last", "middle_dot", "middle_nodot", "two_given", "initials", "capitals", "suffix",
         "honorific")


def line_of(*pieces):
    """Joins strings and (text, persons) pieces to (line, persons). A person is (form, spans)."""
    out, persons = "", []
    for piece in pieces:
        text, inside = piece if isinstance(piece, tuple) else (piece, [])
        persons += [(form, [(a + len(out), b + len(out)) for a, b in spans]) for form, spans in inside]
        out += text
    return out, persons


class Maker:
    """One side of the split, with a source of names. draw(rng, kind) gives a first name (kind 0)
    or a surname (kind 1); part is "train" or "held"."""

    def __init__(self, draw, rng: random.Random):
        self.draw, self.rng = draw, rng
        self.part = T

    def pick(self, group):
        return self.rng.choice(group[self.part])

    def chance(self, p: float) -> bool:
        return self.rng.random() < p

    # -- names -------------------------------------------------------------

    def person(self, form: str, caps: float = 0.0):
        """(text, [(form, spans of the name words)])."""
        r = self.rng
        first, last = self.draw(r, 0), self.draw(r, 1)
        letters = "ABCDEFGHJKLMNPRSTW"
        upper = form == "capitals" or self.chance(caps)
        words: list[tuple[str, bool]] = []  # (text, is a name word)

        def add(text, name=False):
            words.append((text, name))

        kind = form
        if form == "capitals":
            kind = r.choice(("first_last", "first_last", "middle_dot", "middle_nodot"))
        if kind == "honorific":
            add(self.pick(HONORIFICS) + " ")
            kind = "first_last"
        if kind == "initials":
            x = r.random()
            if x < 0.4:
                add(r.choice(letters) + ". ")
            elif x < 0.6:
                add(r.choice(letters) + "." + r.choice(letters) + ". ")
            elif x < 0.7:
                add(r.choice(letters) + ". " + r.choice(letters) + ". ")
            else:
                add(r.choice(letters) + ". ")
                add(first, True)
                add(" ")
            add(last, True)
        else:
            add(first, True)
            add(" ")
            suffixed = kind == "suffix"
            if kind == "middle_dot" or (suffixed and r.random() < 0.3):
                add(r.choice(letters) + ". ")
            elif kind == "middle_nodot":
                add(r.choice(letters) + " ")
            elif kind == "two_given":
                add(self.draw(r, 0), True)
                add(" ")
            add(last, True)
            if suffixed:
                add(self.pick(NAME_SUFFIXES))
        out, spans = "", []
        for text, name in words:
            if upper and len(text.upper()) == len(text):
                text = text.upper()
            if name:
                spans.append((len(out), len(out) + len(text)))
            out += text
        return out, [(form, spans)]

    # -- companies and fields ------------------------------------------------

    def company(self, caps: float = 0.0):
        r = self.rng
        x = r.random()
        if x < 0.22:
            stem = self.draw(r, 1)
        elif x < 0.27:
            stem = f"{self.draw(r, 1)} & {self.draw(r, 1)}"
        elif x < 0.30:
            stem = self.draw(r, 0)
        else:
            stem = self.pick(STEMS)
        if self.chance(0.45):
            stem += " " + self.pick(TRADES)
        out = f"{stem}{',' if self.chance(0.15) else ''} {self.pick(SUFFIXES)}"
        return out.upper() if self.chance(caps) and len(out.upper()) == len(out) else out

    def title(self):
        t = self.pick(TITLES)
        x = self.rng.random()
        if x < 0.07:
            return f"{t} and {self.pick(TITLES)}"
        if x < 0.13:
            return f"{t}, {self.pick(DEPARTMENTS)}"
        return t.upper() if x > 0.95 else t

    def date(self):
        r = self.rng
        month = r.choice(("January", "March", "June", "August", "November"))
        return r.choice((f"{month} {r.randint(1, 28)}, {r.randint(2001, 2024)}", f"{r.randint(1, 12)}/{r.randint(1, 28)}/{r.randint(2001, 2024)}",
                         "____________", ""))

    def field(self, blank: float = 0.1):
        """"Title: President", or "Date: ..." and the like."""
        label = self.pick(FIELD_LABELS)
        if self.chance(blank):
            return label.rstrip()
        value = self.date() if label.startswith("Date") else self.title()
        return f"{label}{value}"

    def gap(self):
        return self.pick(GAPS)

    def wide(self):
        low, high = WIDE[self.part]
        return " " * self.rng.randint(low, high)

    def ruled(self, mark=None):
        mark = mark or self.pick(RULE_MARKS)
        out = mark * self.rng.randint(4, 34)
        if self.chance(0.25):
            out += " " + mark * self.rng.randint(4, 30)
        return out

    def behind(self, share: float = 0.6):
        """What may follow a name on its line."""
        if not self.chance(share):
            return ""
        out = self.gap() + self.field()
        if self.chance(0.25):
            out += self.gap() + self.field()
        return out

    def address(self):
        return f"{self.pick(STREETS)}, {self.pick(CITIES)}"

    def phone(self):
        r = self.rng
        a, b = r.choice((212, 312, 416, 514, 604, 617)), r.randint(100, 199)
        return r.choice((f"({a}) 555-0{b}", f"{a}-555-0{b}", "***", "[***]", ""))

    def contact(self):
        r = self.rng
        label = r.choice(("Fax: ", "FAX: ", "Facsimile: ", "Phone: ", "Telephone: ", "Email: ", "E-mail: ", "E-Mail: ",
                          "Facsimile No.: ", "Tel: ") if self.part == T else
                         ("Fax No.: ", "Facsimile Number: ", "Telephone No: ", "Cell: ", "Email address: "))
        if "mail" in label:
            return label + r.choice(("legal@example.com", "notices@example.com", "***", ""))
        return label + self.phone()


# -- layouts ---------------------------------------------------------------------

def _labelled(m: Maker, labels, form, caps=0.08):
    """A label and a name, with fields behind."""
    pieces = [m.pick(labels), m.person(form, caps)]
    x = m.rng.random()
    if x < 0.12:  # the labelled name again, then the title
        _, person = pieces[1]
        pieces += [m.gap() + m.pick(NAME), pieces[1]]
    pieces.append(m.behind())
    if m.chance(0.06):
        pieces.insert(0, m.pick(ROLES) + ":" + m.gap())
    return line_of(*pieces)


def _flat(m: Maker, form, other):
    """A whole block of two signers flattened to one line."""
    a, b = m.person(form, 0.08), m.person(other, 0.08)
    by = m.pick(BY_SLASH)
    name = m.pick(NAME)
    label = m.pick(FIELD_LABELS)
    s = " " if m.chance(0.7) else m.gap()
    pieces = []
    if m.chance(0.3):
        pieces += [m.company(0.5), s, m.company(0.5), s]
    x = m.rng.random()
    if x < 0.55:
        pieces += [by, a, s, by, b, s, name, a, s, name, b, s, label, m.title(), s, label, m.title()]
    elif x < 0.8:  # one signer after the other
        pieces += [by, a, s, name, a, s, label, m.title(), s, m.company(0.5), s, by, b, s, name, b, s,
                   label, m.title()]
    else:
        pieces += [by.replace("/s/", "Name: /s/") if m.chance(0.3) else by, a, s, a, s, m.title(), s, by, b, s, b, s,
                   m.title()]
    return line_of(*pieces)


def _columns(m: Maker, form, other):
    a, b = m.person(form, 0.1), m.person(other, 0.1)
    x = m.rng.random()
    if x < 0.35:
        label = m.pick(NAME)
        return line_of(label, a, m.wide(), label, b)
    if x < 0.55:
        label = m.pick(BY_SLASH)
        return line_of(label, a, m.wide(), label, b)
    if x < 0.65:
        return line_of(m.pick(SLASH), a, m.wide(), m.pick(SLASH), b)
    if x < 0.75:
        label = m.pick(PRINT)
        return line_of(label, a, m.wide(), label, b)
    if x < 0.85:  # a filled column beside an empty one
        label = m.pick(NAME)
        return line_of(label, a, m.wide(), label) if m.chance(0.5) else line_of(label, m.wide(), label, a)
    if x < 0.93:
        label, field = m.pick(NAME), m.pick(FIELD_LABELS)
        return line_of(label, a, m.wide(), field, m.title(), m.wide(), label, b)
    return line_of(m.pick(BY_SLASH), a, m.wide(), m.pick(NAME), b)


def _rule(m: Maker, form):
    person = m.person(form, 0.2)
    lead = m.rng.choice((m.pick(SLASH), m.pick(SLASH), m.pick(BY_SLASH), m.pick(NAME)))
    mark = m.pick(RULE_MARKS)
    x = m.rng.random()
    if x < 0.5:  # behind
        between = m.rng.choice((" ", "  ", " - ", "      ", "", "               "))
        out = [lead, person, between, m.ruled(mark)]
        if m.chance(0.25):
            out += [m.gap(), m.company(0.5) if m.chance(0.5) else m.ruled(mark)]
        return line_of(*out)
    if x < 0.65:  # in front
        return line_of("By: " + mark * m.rng.randint(3, 25) + m.rng.choice(("", " ")), m.pick(SLASH), person)
    if x < 0.8:  # both
        return line_of("By: " + mark * m.rng.randint(3, 12), "/s/ ", person, mark * m.rng.randint(3, 12))
    if x < 0.9:  # a name and its rule, no label
        return line_of(person, m.rng.choice((" ", "", "   ")), m.ruled(mark))
    return line_of(m.ruled(mark), m.rng.choice((" ", "   ")), m.pick(NAME), person, m.rng.choice((" ", "   ")),
                   m.ruled(mark))


def _reprint(m: Maker, form):
    """The name printed again without a label."""
    person = m.person(form, 0.25)
    lead = m.rng.choice((m.pick(SLASH), m.pick(SLASH), m.pick(BY_SLASH)))
    x = m.rng.random()
    if x < 0.55:
        middle = m.rng.choice((" ", "      ", "          ")) + m.ruled() + m.rng.choice((" ", "     ", "  "))
    elif x < 0.75:
        middle = m.gap()
    else:
        middle = m.rng.choice(("  ", "     ", "              "))
    out = [lead, person, middle, person]
    if m.chance(0.35):
        out += [m.rng.choice((" - ", ", ", "   ", " ")), m.title()]
    if m.chance(0.15):
        out += [m.gap(), m.company()]
    return line_of(*out)


def _capco(m: Maker, form):
    """A company in capitals in the other column."""
    person = m.person(form, 0.1)
    company = m.company(1.0)
    lead = m.rng.choice((m.pick(SLASH), m.pick(SLASH), m.pick(BY_SLASH), m.pick(NAME), ""))
    x = m.rng.random()
    if x < 0.55:
        out = [lead, person, m.wide(), company]
        if m.chance(0.4):
            out += [m.rng.choice(("    )", " )", "   ", ""))]
        return line_of(*out)
    if x < 0.75:
        return line_of(company, m.wide(), lead or m.pick(SLASH), person)
    if x < 0.85:
        return line_of(m.pick(ROLES), ":", m.wide(), m.pick(ROLES), ":", m.gap(), lead or m.pick(NAME), person)
    return line_of("duly authorised for and on behalf of    )    " if m.part == T else "for and on behalf of    )    ",
                   m.pick(SLASH), person, m.wide(), company, "    )")


def _notice(m: Maker, form):
    person = m.person(form, 0.03)
    label = m.pick(ATTN)
    pieces = [label, person]
    x = m.rng.random()
    if x < 0.3:
        pieces += [m.rng.choice((", ", ", ", " - ")), m.title()]
    elif x < 0.4:
        pieces += [m.wide(), m.title()]
    if m.chance(0.55):
        pieces += [m.rng.choice((" ", "      ", "   ", ", ")), m.contact()]
    elif m.chance(0.35):
        pieces += [m.rng.choice(("      ", " ", "  ")), m.company() if m.chance(0.6) else m.address()]
    y = m.rng.random()
    if y < 0.15:
        pieces = [m.company(), m.rng.choice((" ", "  ", ", ")), m.address(), m.rng.choice((" ", "   "))] + pieces
    elif y < 0.22:
        pieces = [m.contact(), m.rng.choice((" ", "   "))] + pieces
    return line_of(*pieces)


def _bare(m: Maker, form, other):
    a, b = m.person(form, 0.2), m.person(other, 0.2)
    x = m.rng.random()
    if x < 0.3:
        return line_of(a)
    if x < 0.45:
        return line_of(a, m.rng.choice((", ", " - ", "   ", " ")), m.title())
    if x < 0.85:
        return line_of(a, m.wide(), b)
    return line_of(a, m.wide(), m.company())


def _named(m: Maker, layout: str, form: str, other: str):
    if layout == "by_slash":
        return _labelled(m, BY_SLASH, form)
    if layout == "slash":
        return _labelled(m, SLASH, form)
    if layout == "name":
        return _labelled(m, NAME, form)
    if layout == "print":
        return _labelled(m, PRINT, form)
    if layout == "witness":
        return _labelled(m, WITNESS, form)
    if layout == "flat":
        return _flat(m, form, other)
    if layout == "columns":
        return _columns(m, form, other)
    if layout == "rule":
        return _rule(m, form)
    if layout == "reprint":
        return _reprint(m, form)
    if layout == "capco":
        return _capco(m, form)
    if layout == "notice":
        return _notice(m, form)
    if layout == "bare":
        return _bare(m, form, other)
    raise ValueError(layout)


# -- lines without a person -------------------------------------------------------

def _blank(m: Maker, labels):
    label = m.pick(labels).rstrip()
    if m.chance(0.5):
        return f"{label} {m.ruled()}"
    return label


def _empty_fields(m: Maker):
    r = m.rng
    x = r.random()
    if x < 0.3:
        return f"By:{m.gap()}{m.pick(NAME).rstrip()}{m.gap()}{m.pick(FIELD_LABELS).rstrip()}"
    if x < 0.5:
        return f"{m.pick(NAME).rstrip()} {m.ruled('_')}{m.gap()}{m.pick(FIELD_LABELS).rstrip()} {m.ruled('_')}"
    if x < 0.65:
        return f"By: {m.ruled()}{m.wide()}By: {m.ruled()}"
    if x < 0.8:
        label = m.pick(NAME).rstrip()
        return f"{label}{m.wide()}{label}"
    return _blank(m, r.choice((NAME, PRINT, WITNESS, BY_SLASH, SLASH)))


def _company_line(m: Maker):
    r = m.rng
    x = r.random()
    if x < 0.25:
        return f"By: {m.company(0.25)}, {m.pick(ITS)}"
    if x < 0.32:
        return f"{m.company(0.6)} By: {m.company(0.4)}, {m.pick(ITS)} By: {m.company(0.3)}, {m.pick(ITS)}"
    if x < 0.40:
        return f"By:{m.gap()}{m.company(0.4)}"
    if x < 0.50:
        return f"{m.pick(NAME)}{m.company(0.3)}"
    if x < 0.68:
        return f"{m.company(1.0)}{m.wide()}{m.company(1.0)}"
    if x < 0.76:
        return m.company(1.0)
    if x < 0.86:
        return f"{m.company(0.7)}{m.gap()}By:{m.gap()}{m.pick(NAME).rstrip()}{m.gap()}Title: {m.title()}"
    return f"{m.pick(ROLES)}:{m.wide()}{m.pick(ROLES)}:"


def _title_line(m: Maker):
    r = m.rng
    x = r.random()
    if x < 0.45:
        return f"{m.pick(FIELD_LABELS)}{m.title()}"
    if x < 0.6:
        return f"Its: {m.pick(ITS)}" if m.chance(0.5) else f"Its: {m.title()}"
    if x < 0.8:
        label = m.pick(FIELD_LABELS)
        return f"{label}{m.title()}{m.wide()}{label}{m.title()}"
    return f"{m.title()}{m.gap()}{m.company()}"


def _office_line(m: Maker):
    label = m.pick(ATTN)
    office = m.pick(OFFICES)
    x = m.rng.random()
    if x < 0.3:
        return f"{label}{office}"
    if x < 0.65:
        return f"{label}{office}{m.rng.choice((' ', '   ', ', '))}{m.contact()}"
    if x < 0.8:
        return f"{m.company()} {m.address()} {label}{office} {m.contact()}"
    if x < 0.9:
        return f"with a copy to: {m.company()}, {m.address()}, {label}{office}"
    return f"{m.company()}{m.wide()}{label}{office}"


def _phrase_line(m: Maker):
    r = m.rng
    x = r.random()
    if x < 0.55:
        line = m.pick(PHRASES).format(what=m.pick(AGREEMENTS))
        if m.chance(0.15):
            line += m.gap() + m.company(0.5)
        return line
    if x < 0.92:
        a, b, c = (m.pick(HEADING_WORDS) for _ in range(3))
        return m.pick(HEADINGS).format(n=r.randint(1, 12), a=a, b=b, c=c)
    return f"{m.pick(HEADING_WORDS)}{m.wide()}{m.pick(HEADING_WORDS)}"


_UNNAMED = (_empty_fields, _company_line, _title_line, _office_line, _phrase_line)
# How often each kind of line without a person stands beside a layout.
_WEIGHTS = {"notice": (1, 2, 1, 6, 1), "capco": (1, 6, 1, 1, 2), "bare": (1, 3, 3, 1, 4),
            "rule": (5, 2, 1, 1, 2), "columns": (4, 3, 2, 1, 1)}


def _unnamed(m: Maker, layout: str):
    make = m.rng.choices(_UNNAMED, _WEIGHTS.get(layout, (3, 3, 2, 2, 2)))[0]
    return make(m), []


def make(m: Maker, layout: str, named: bool, form: str, other: str):
    """(line, persons) of one layout."""
    return _named(m, layout, form, other) if named else _unnamed(m, layout)


# -- the two users ---------------------------------------------------------------

# Share of training lines per layout and per form of the name.
TRAIN_MIX = {"by_slash": 12, "slash": 8, "name": 14, "print": 4, "witness": 3, "flat": 10, "columns": 10,
             "rule": 10, "reprint": 6, "capco": 7, "notice": 14, "bare": 4}
TRAIN_FORMS = {"first_last": 30, "middle_dot": 22, "middle_nodot": 5, "two_given": 6, "initials": 14,
               "capitals": 12, "suffix": 6, "honorific": 6}


# Lines that only training has, for what the layouts above made the model mark by mistake: an
# underlined heading (a name has a rule behind it, a heading too), a fund's partners in a row, and a
# title written without a dot before an initial.
CONTRACT_WORDS = ("Agreement Client Party Price Fee Office Address Number Term Notices Indemnity Assigns "
                  "Confidentiality Counterparts Services Article Definitions Products Miscellaneous Payment "
                  "Warranties Representations Law Resolution Termination License Licensee Licensor Company "
                  "Subsidiary Code Patent Territory Options Promotion Description Rights Remedies Trademarks "
                  "Royalty Delivery Schedule Exhibit Section Appendix Investor Purchaser Supplier Seller Buyer "
                  "Consultant Distributor Manager Contract Page Date Title Data Time Funds Expiration Meter "
                  "Point Minimum Maximum Volume Capacity Incorporation Ownership Scope Grant Insurance Audit "
                  "Records Force Majeure Notice Choice Dispute Entire Successors Waiver Severability Assignment "
                  "Marketing Software System Support Maintenance Cooperation Compliance Processing").split()


def _underlined(m: Maker):
    r = m.rng

    def heading():
        words = r.sample(CONTRACT_WORDS, r.choice((1, 1, 1, 2, 2, 3)))
        if len(words) == 3:
            words[1] = r.choice(("and", "of", "&"))
        text = " ".join(words)
        return text.upper() if r.random() < 0.3 else text

    lead = r.choice(("", "", f"{r.randint(1, 20)}.      ", f"{r.randint(1, 9)}.{r.randint(1, 9)}  ",
                     "[***] ", "this ", "of the ", "The ", "No other "))
    line = lead + heading() + r.choice((" ", "   ", "         ", "                         ")) + m.ruled("-")
    if r.random() < 0.3:
        line += r.choice(("  ", "        ")) + r.choice(("This Agreement", "Each Party shall", "The fee", "shall be in writing"))
    return line, []


def _partners(m: Maker):
    r = m.rng
    stem = m.pick(STEMS) + (" " + m.pick(STEMS) if r.random() < 0.4 else "")
    if r.random() < 0.3:
        stem = "".join(r.choice("ABCEGIKLMPRSTVX") for _ in range(3))
    first = f"{stem} GP {r.choice(('L.P.', 'LLC', 'L.L.C.', 'Ltd.'))}"
    line = f"By: {first}, its general partner"
    if r.random() < 0.7:
        line += f" By: {stem} GP {r.choice(('L.L.C.', 'LLC'))}, its general partner"
    if r.random() < 0.3:
        line = f"{stem.upper()} ASSOCIATES L.P. {line}"
    return line, []


def _titled_initial(m: Maker):
    r = m.rng
    last = m.draw(r, 1)
    head = r.choice(("", "Attention: ", "by ", "represented by ", "The applicant, ", "a lawyer, "))
    head += r.choice(("Mr", "Mrs", "Ms", "Dr", "Judge", "Mr", "Mr")) + " "
    head += r.choice(("A", "B", "H", "J", "K", "M", "R", "S")) + r.choice((". ", ".", ". ", " "))
    if head.endswith("."):
        head += r.choice("ABCDEGHJKLM") + ". "
    tail = r.choice(("", ".", ", a lawyer practising in the city.", " of the Company", ", Title: Director"))
    line = head + last + tail
    return line, [("initials", [(len(head), len(head) + len(last))])]


def training_rows(count: int, draw, seed: int):
    """(line, [{"start", "end", "label"}]) lines, alternately with and without a person."""
    rng = random.Random(seed)
    m = Maker(draw, rng)
    layouts, weights = list(TRAIN_MIX), list(TRAIN_MIX.values())
    forms, shares = list(TRAIN_FORMS), list(TRAIN_FORMS.values())
    out = []
    for i in range(count):
        layout = rng.choices(layouts, weights)[0]
        form, other = rng.choices(forms, shares, k=2)
        line, persons = make(m, layout, i % 2 == 0, form, other)
        x = rng.random()
        if i % 2 and x < 0.3:
            line, persons = (_underlined if x < 0.22 else _partners)(m)
        elif not i % 2 and x < 0.06:
            line, persons = _titled_initial(m)
        labelled = [{"start": a, "end": b, "label": "last_name" if k == len(spans) - 1 else "first_name"}
                    for _, spans in persons for k, (a, b) in enumerate(spans)]
        out.append((line, labelled))
    return out


def measure_lines(per_layout: int, seed: int = 11, draw=None):
    """(layout, held, line, persons). Per layout, `per_layout` lines with a person and as many
    without. held: of the held-back lists (every other line). The forms of the name take turns."""
    if draw is None:
        from train.forms import Population

        draw = Population().draw
    rng = random.Random(seed)
    m = Maker(draw, rng)
    out = []
    for layout in LAYOUTS:
        for named in (True, False):
            for i in range(per_layout):
                m.part = H if i % 2 else T
                form = FORMS[i // 2 % len(FORMS)]
                other = FORMS[(i // 2 + 3) % len(FORMS)]
                line, persons = make(m, layout, named, form, other)
                out.append((layout, m.part == H, line, persons))
    return out
