"""Hand-written cases for the reference detector. These masks are the final authority."""
import unittest

from pii_font.oracle import find_spans, mask

NB = "\u00a0"  # no-break space
NH = "\u2011"  # non-breaking hyphen

# (text before, matched text, text after): exactly the middle part must be detected.
MATCHES = [
    ("email", "", "maya.chen+x@mail.example.co.uk", ""),
    ("email", "Write to ", "a@b.com", "."),
    ("phone", "", "(416) 555-0199", ""),
    ("phone", "", "416-555-0199", ""),
    ("phone", "", "416.555.0199", ""),
    ("phone", "", "4165550199", ""),
    ("phone", "", "1 416 555 0199", ""),
    ("phone", "", "+1-416-555-0199", ""),
    ("phone", "", "+14165550199", ""),
    ("phone", "", "+44 20 7946 0958", ""),
    ("phone", "", "+44 (0)20 7946 0958", ""),
    ("phone", "", "+64 21 555 0123", ""),
    ("phone", "", "+52 555 234 5678", ""),
    ("card", "", "4111 1111 1111 1111", ""),
    ("card", "", "4111111111111111", ""),
    ("card", "", "3782-822463-10005", ""),
    ("ssn", "", "000-33-1234", ""),
    ("sin", "", "046 454 286", ""),
    ("sin", "", "046-454-286", ""),
    ("sin", "SIN: ", "046454286", ""),
    ("ssn", "SSN ", "123456789", ""),
    ("sin", "SIN ", "046454287", ""),  # behind its label no checksum is needed
    # U+00A0 and U+2011 behave as space and hyphen
    ("phone", "", f"(416){NB}555{NH}0199", ""),
    ("phone", "", f"416{NH}555{NH}0199", ""),
    ("phone", "", f"+44{NB}20{NB}7946{NB}0958", ""),
    ("card", "", f"4111{NB}1111{NB}1111{NB}1111", ""),
    ("card", "", f"3782{NH}822463{NH}10005", ""),
    ("ssn", "", f"000{NH}33{NH}1234", ""),
    ("sin", "", f"046{NB}454{NB}286", ""),
    ("sin", "", f"046{NH}454{NH}286", ""),
    ("sin", f"SIN:{NB}", "046454286", ""),
    # was "no match" before "Line edges", later the first two groups only
    ("edge", "", "4111 1111-1111 1111", ""),
    # start and end of the text
    ("email", "", "a@b.com", " is the address"),
    ("email", "the address is ", "a@b.com", ""),
    ("phone", "", "416-555-0199", " is the number"),
    ("phone", "call ", "416-555-0199", ""),
]

# Court case numbers (round 6).
MATCHES += [
    ("case", "Case No. ", "2:19-cv-01234-JAK", ""),
    ("case", "Docket: ", "18-1234", ""),
    ("case", "Court File No. ", "T-1234-19", ""),
    ("case", "case no. ", "2021 CV 000123", ""),
    ("case", "Index No. ", "652345/2019", " filed"),
]

# Half a detail at the start or end of the text (design, "Line edges").
EDGE_MATCHES = [
    # end of the text
    ("edge", "Card number ", "4111 1111", ""),
    ("edge", "Card number ", "4111 1111 ", ""),
    ("edge", "pay ", "4111-1111-1111-", ""),
    ("edge", "SIN ", "046 454", ""),
    ("edge", "call ", "(416) 555-", ""),
    ("edge", "call ", "+1 416-555-", ""),
    ("phone", "call ", "+44 20 7946", ""),  # eight digits: already a whole number
    ("edge", "call ", "+44 20 79", ""),
    ("edge", "id ", "000-33-", ""),
    ("edge", "mail ", "maya-chen@mail-", ""),
    ("edge", "", "a@b", ""),
    ("edge", "", "+44 123", ""),
    ("edge", "amex ", "3782 822463", ""),
    ("edge", "call ", "(416)555", ""),
    ("edge", "call ", "1 416 555", ""),
    ("edge", "call ", "+1416 555", ""),  # the space after the prefix is optional
    ("edge", "mail ", "maya@", ""),
    ("edge", "mail ", "maya@mail. ", ""),
    ("edge", "", "x@4111-1111", ""),  # both an address and a card half
    ("edge", "ref 12 ", "bob@mai", ""),  # an address may follow a digit
    ("edge", "a@", "b@c", ""),
    ("edge", "", "44.co@", ""),  # ".co" in front of the @ is part of the local part
    ("edge", "(80-", "+670-075", ""),
    # start of the text
    ("edge", "", "1111 1111", " and"),
    ("edge", "", "1111 1111 1111", " ok"),
    ("edge", "", "454 286", " then"),
    ("edge", "", "555-0199", " and"),
    ("edge", "", "33-1234", " is"),
    ("edge", "", "7946 0958", " or"),
    ("edge", "", "822463 10005", "."),
    ("edge", "", "33-1234-5678", " is"),
    # start of the text: a long row of digits
    ("edge", "", "(0)20 7946 0958", " today"),
    ("edge", "", "21 555 0123", " today"),
    ("edge", "", "1 23 45 67 89", " today"),
    ("edge", "", "98765 43210", " today"),
    ("edge", "", "30 901820", " today"),
    ("edge", "", "3-1234-5678", " now"),
    ("edge", "", "412 345 678", " now"),
    ("edge", "", "2026-12-245", " was"),  # a digit follows, so this is not a date
    # start of the text: nine bare digits, the label may be on the line before
    ("edge", "", "046454286", " today"),
    ("edge", "", "123456789", " today"),
    # These were "no match" until the long row replaced the list of shapes. With a
    # word in front they still are (see NO_MATCH).
    ("edge", "", "046 454 287", ""),
    ("edge", "", "046454286", ""),
    ("edge", "", "123-456-7890", ""),
    ("edge", "", "416-555-01999", ""),
    ("edge", "", "12 345 678", ""),
    ("edge", "", "454 286 123", " then"),
]

NO_MATCH = [
    "at 046 454 287",
    "a@b now",
    "@b.com",
    "x416-555-0199",
    "2026-12-24",
    "+44 123 now",
    "2026-12-24 was",
    "due 2026-12-24",
    "0199 and",
    "call 416",
    "in 2026",
    "no 12 345 678",
    "x 4111 1111 y",
    "no 454 286 123 then",
    "x+44 123",
    "+4+423",
    "mail a@b,",
    "card 4111 1111-1111 1111",
    # start of the text: dates, and numbers that are not rows
    "24-12-2026 was",
    "2026 12 24 was",
    "2026-12-24 10:30",
    "1234567.89 total",
    "1234567 items",
    "order 046454286 x",
    "45 67 89 x",
    "901820 x",
]


def expected_mask(before, hit, after):
    return "." * len(before) + "X" * len(hit) + "." * len(after)


MATCHES += EDGE_MATCHES

CASES = [(b + h + a, expected_mask(b, h, a)) for _, b, h, a in MATCHES] + [
    (t, "." * len(t)) for t in NO_MATCH
]


class OracleTest(unittest.TestCase):
    def test_matches(self):
        for kind, before, hit, after in MATCHES:
            text = before + hit + after
            with self.subTest(text=text):
                self.assertEqual(
                    find_spans(text), [(len(before), len(before) + len(hit), kind)]
                )
                self.assertEqual(mask(text), expected_mask(before, hit, after))

    def test_no_match(self):
        for text in NO_MATCH:
            with self.subTest(text=text):
                self.assertEqual(find_spans(text), [])
                self.assertEqual(mask(text), "." * len(text))

    def test_failed_candidate_is_consumed_for_its_kind_only(self):
        # "a@b" has no dot; its domain cannot be the local part of the next address.
        self.assertEqual(mask("a@b@c.de"), "........")
        self.assertEqual(mask("a@b_x@c.de"), "...XXXXXXX")


# -- birth dates, IP addresses, postal codes, street addresses and grouped cards (DETAILS.md) --

# Each entry is a line with the parts that must be masked between « and », by kind.
MORE = {
    "card": [
        "card «4111 1111 1111 1112» ok",  # card groups and prefix, checksum fails
        "card «5500-1234-5678-9012».",
        "amex «3782 822463 10006» ok",
        "card «4111 1111 1111 1111» 5 times",  # passes the checksum: still a card
    ],
    "ip": [
        "::ffff:«192.168.1.1»",
        "host «192.168.2.12» up", "«0.0.0.0»", "at «255.255.255.255».", "(«10.0.0.1»)",
        "ip:«12.34.56.78»/24", "v «1.2.3.4».x",
        "«2001:0db8:85a3:0000:0000:8a2e:0370:7334»", "«2001:db8:85a3:0:0:8a2e:370:7334»",
        "addr «2001:db8::1» up", "«::ffff:1»", "«2a02:4d60:1031::85e1»,", "«fe80::1»",
        "net «2a02:202:200e::»/64",
    ],
    "postal": [
        "Toronto «K1A 0B1»", "«k1a 0b1» ok", "Code «M5V3L9».", "«V6B 4Y8», BC", "(«H2Y 1C6»)",
    ],
    "birth": [
        "born «1986-03-04»", "born «1986/3/4» ok", "born «1986.03.04».",
        "DOB: «04/03/1986»", "dob «4-3-1986»", "d.o.b. «04.03.1986»", "D.O.B «04/03/86»",
        "Born «March 4, 1986» in Laval", "born «Mar. 4th 1986»", "born «4 March 1986»",
        "born «4th of March, 1986».", "birthday is «March 4»", "bday «4 March»",
        "birthdate:«MARCH 4»", "date_of_birth: «1986-03-04»", "dateofbirth «sept. 9»",
        "born on a very cold day «1986-03-04»",  # five words
        "born (in Laval, QC) «1986-03-04»",
        "born «1986-03-04»T10:30:00", "birth «25/12/1986»", "birth «12/25/1986»",
        # a cue and the start of a date at the end of the text
        "born on «1986-03-»", "born on «1986-»", "born «March»", "born «March »",
        "born «4»", "born «4th of »", "born «04/»", "born «04/03»", "born «4-3-»",
        # "<3" is a heart, other starts of a date are still masked
        "born <«March 4»", "born <«3rd»", "born <«1986-»",
    ],
    "address": [
        "lives at «12 Oak Street».", "«127 East 24th Street»", "«87 Avalon Avenue»",
        "«116 Thatcher Brook Ln»", "«196 N West St»", "«5 St. James Place»",
        "«12-14 King Road»", "«12/3 King Road»", "«12B Baker Street»", "«12 1/2 Main Street»",
        "«42 Elm Drive»", "«9 NORTH MAIN STREET»", "«10 Gate of the Sun Road»",
        "«12 Main Street North», Ottawa", "«12 Main St. NW»", "«315 Hulmeville Road Apartment 1»",
        "«311 Oak Ave, Apt 4», Erie", "«12 Oak St Unit 12B»", "«12 Oak St., Suite 500»",
        "«12 Oak St #4»", "«5 Jean-Talon Street»", "«7 O'Brien Court»", "«12 Côté Street»",
        "«7 Highway 7»", "«41 Hwy 41 West»", "«100 County Road 12»", "«3 Route 9»",
        "PO: «PO Box 123», Ajax", "«P.O. Box 123»",
        # the street types kept, also the Canadian ones
        "«18 Maple Cres»", "«4 Elm Gate»", "«30 Cedar Grove»", "«7 Huron Heights»",
        "«2 Rose Gardens»", "«11 Bay Mews»", "«4500 Perth Sideroad»", "«22 Broadway Way»",
        "«1234 Concession Line», Perth", "«12 CONCESSION LINE»",
        # a blocked word only blocks its own types, and only as a whole word
        "«12 County Road 4»", "«8 Orchard Drive»", "«5 City Road»", "«12 Oak Way» County Court",
        "«9 Supreme Way»", "«3 Old-Test Drive»",
        # a unit is enough without a street type
        "«1050 Bewick Apt 4»", "«145 Blazier Trce Apt 4»", "«860 Peterson Island Suite 12»",
        "«4 Oak Hills Ste 9»", "«25 Canwest Center, Suite 200»", "«7 N. Vista Apartment #12B»",
        "«7 Elm APT. # 4b»", "«12-14 Bewick Ste. 12345»", "«9 Big Pine Sky View APT #4»",
        "«88 St. James Apt 4»", "«31 5th Apt 2»", "lives at «5 Elm Apt 4 Oak Ste 2», Ajax",
        "«6 Supreme Court Apt 4»",
    ],
    # Round 2. A phone number's extension is part of it.
    "phone": [
        "«398-225-1585 x362»", "«871.224.7473x307»", "Call «(416) 555-0199, ext. 22».",
        "«416-555-0199 extension 4410»", "«416-555-0199» x", "«416-555-0199» ext 1234567",
    ],
    "zip": [
        "Stafford, Virginia «22554»", "CA, «92647»",
        "Austin TEXAS «78701-1234»", "Charleston, West Virginia «25301»", "zip code «90210-1234»",
        "postal code: «10001»", "the postcode is «30301»",
    ],
    "mac": ["MAC «00:1A:2B:3C:4D:5E»", "«aa-bb-cc-00-11-22»."],
    "vin": ["«1HGCM82633A004352»", "VIN: «AAAAAAAAAAAAAAAAA»"],
    "health": [
        "«1EG4-TE5-MK73»", "health card «1234-567-890-AB»", "medical record number «MRN-567234»",
        "beneficiary number: «FL-356478962»", "policy no. «88812345»",
    ],
    "taxid": ["«123456789 RT0001»", "EIN «12-3456789»", "tax id is «123456789»"],
    "routing": [
        "routing number: «021000021»", "ABA «021000021»", "transit number «12345-003»",
        "institution number «003»",
    ],
    "account": [
        "account_number is «1234-5678-9012»", "accountNumber=«88812345»", "acct # «CA77-3509-2617»",
    ],
    "cvv": ["CVV: «123»", "the security code is «1234»", "cvv2 «456»"],
    "pin": ["the PIN is «4821»", "PIN code: «625372»"],
    "passport": ["passport no. «AB123456»"],
    "licence": ["driver's license no. «D1234-5678»", "license number «WA-ENG-237169»"],
    "plate": ["license plate «ABC-1234»", "plate: «7ABC123»", "Plate «KXP7239»."],
    "id": ["employee ID: «E4567J»", "customerId «CUS874512»", "member id «0021987»"],
    "login": ["username: «jsmith»", "user name is «molly.hudson»", "userId=«vikas_p»",
              "login «jdoe42»"],
    "secret": ["password is «Hunter2!».", "api key: «sk_live_4eC39HqLyjWZpT»",
               "Password: «River95@»"],
}

NOT_MORE = [
    # Round 2: the "Not matched" examples of docs/DETAILS.md.
    "order number 046454286", "invoice no. 20231107", "tracking number 1Z999AA10123456784",
    "page 2 of 12", "PIN the note", "account opened in 2019",
    "password must be at least 8 characters", "Username and password are required",
    "plate 4 of 12", "policy of 2019", "institution of 150 years", "Last login: Monday",
    "Winning numbers: 05-12-23-34-41-49", "LA 90210",
    # and more of round 2
    "ID 12345", "OR 12345", "IN 20240", "login jsmith", "00:1A:2B:3C:4D", "ref 05-12-23-34-41-49-",
    "password: abc", "cvv 12", "routing 12345678",
    "card 4111 1111 1111 1112 5", "no 4111 1111 1111 1112-3",
    # ip
    "256.1.1.1", "01.2.3.4", "1.2.3", "1.2.3.4.5", "v1.2.3.4", "1.2.3.4a", "1.2.3.400",
    "at 10:30:45", "std::add", "add::bad", "a::", "1:2::3:4:5:6:7:8",
    "x2001:db8::1", "2001:db8::1:", "2001:db8::12345", "1::2::3",
    # postal
    "D1A 0B1", "W1A 0B1", "K1D 0B1", "k1a0b1", "K1A  0B1", "XK1A 0B1", "K1A 0B12",
    # birth
    "opened on May 2, 1975", "updated 1975-05-02", "born in 1975", "born in 1975.",
    "1986-03-04 born", "born. 1986-03-04", "born; then 1986-03-04",
    "born 7 times 1986-03-04", "born one two three four five six 1986-03-04",
    "happy birthday florence <3", "born <3 ", "born <12-",
    "born 1986-13-04 x", "born 13/13/1986 x", "born 1986-03-045", "born March 1986 x",
    "unborn 1986-03-04", "born 4 Marchand", "né le 1986-03-04",
    # address
    "42, Elm Drive", "55372, Prior Lake",
    # dropped street types, and plurals
    "8 Full Life Time Key", "12 Cue The Lonely Island", "25 Canwest Center", "4 Oak Hills",
    "6 Green Valley", "3 Smith Streets", "9 Lake Drives", "2 Sunset Park", "12 Line",
    "12 County Line",    "7 Concession Lines",
    # blocked words, with and without a house number in front
    "8 Supreme Court", "12 District Court", "3 Superior Court", "9 Federal Court",
    "2 County Court", "4 Provincial Court", "6 Appeals Court", "1 SUPREME COURT", "5 County Ct",
    "10 Annual Drive", "2 Annual Food Drive", "3 Toy Drive", "4 Blood Drive", "5 Fund Drive",
    "6 Test Drive", "7 Hard Drive", "8 Flash Drive", "9 Pledge Drive", "10 Membership Drive",
    "35 MPG Highway", "20 City Hwy",
    # a unit needs a number, one to four capitalised words and one of four unit words
    "Grade 4 Math Unit 3", "1050 Bewick Unit 4", "1050 Bewick #4", "1050 Bewick Apt A",
    "1050 Bewick Apt", "1050 Bewick apt 4", "1050 Bewick Floor 4", "1050 bewick Apt 4",
    "1050 Bewick Apt 123456", "1050 Bewick Apt 123456B", "1050 Bewick Apt 4BC",
    "1050 Bewick Apt 4th", "1050 One Two Three Four Five Apt 4", "Bewick Apt 4",
    "1050, Bewick Apt 4", "12 of Bewick Apt 4",
    "Maple Street", "in 2024 the Street was closed", "12 oak street", "12 Oak Streetcar",
    "$1,500 Park Avenue", "on 2024-01-15 Court", "1234567 Oak Street",
    "12 One Two Three Four Five Road", "12 of the Court", "Highway 7", "Box 123",
]


def _split_marks(line):
    text, spans, start = "", [], None
    for c in line:
        if c == "«":
            start = len(text)
        elif c == "»":
            spans.append((start, len(text)))
        else:
            text += c
    return text, spans


# Round 7: clause numbers are no IP addresses, and a ZIP code further from its state.
MORE["ip"] = MORE.get("ip", []) + [
    "«10.1.2.3»", "«10.1.2.3»:8080 is the proxy", "«10.0.0.1» is the gateway",
    "«192.168.1.10» printer", "Server «10.1.2.3» is the gateway", "(a) «6.3.2.1» applies",
    "The intersection «10.1.2.3» responded", "Section 2.1 applies to host «10.1.2.3»",
    "Host:  «10.4.5.6» is up", "IP Address: «24.48.12.7» (office)", "blocked. «10.0.0.1» was",
    "blocked. «10.1.2.3», then", "A.«5.3.1.1» Single Tones",
]
MORE["zip"] += [
    "Mountain View, California  «94043»", "IN  «46204» units",
]
# Round 9: a town, a state and a code are an address, with or without a street.
MORE["address"] += [
    "«Columbus, OH 43228»", "«Irvine, CA  92614»", "«Louisville, KY   40202»",
    "«Mount Laurel, NJ. 08054»", "«Fort Lauderdale, FL.  33324»", "«Boston, MA,  02210»",
]
NOT_MORE += [
    "6.3.2.1.  $500 for Placements", "            7.4.2.1   All kinds of fee income",
    "pursuant to this Section 14.2.4.1.", "as set out in clause 13.1.2.1 of the Agreement",
    "§ 5.4.4.1", "§§5.4.4.1", "Sections 7.7.7.1, 7.7.7.2 and 7.7.7.11 (excluding Liens)",
    "Clauses 3.1.1.1-3.1.1.4 survive", "CA    92614", "CA.92614",
    "California. 94043", "NJ. 90210",
    "as follows:     8.1.2.1 The first day", "see below. 6.3.4.4 We have",
    "legal name; 9.2.7.2 as part of it", "apply.   6.3.2.1 through 6.3.2.4 survive",
]


class MoreKindsTest(unittest.TestCase):
    def test_matches(self):
        for kind, lines in MORE.items():
            for line in lines:
                text, spans = _split_marks(line)
                with self.subTest(text=text):
                    self.assertEqual(find_spans(text), [(a, b, kind) for a, b in spans])

    def test_no_match(self):
        for text in NOT_MORE:
            with self.subTest(text=text):
                self.assertEqual(find_spans(text), [])


# -- round 10: toll-free numbers, trade words, codes by shape, long numbers, expiry and tail -----

# Part by part, as MORE: (kind of the parts in « », lines). A line without « » has no mark.
ROUND10 = {
    "toll-free": ("phone", [
        "call 1-800-555-0142 today", "call (888) 555-0142", "+1 877 555 0142, ext. 22",
        "fax 866.555.0142",
        # any other area code, and a toll-free one with nothing behind it, are numbers as before
        "call «416-555-0142» today", "call «801-555-0142»",
        "call 8005550142", "call 18005550142", "call +18005550142", "(800)555-0142",
        "(800) 555-0142", "800 555 0142", "800.555.0142", "1-800-555-0142", "1.800.555.0142",
        "1 800 555 0142", "+1 800 555 0142", "+1.800.555.0142", "+1 (833) 555-0142",
        "1(844)555-0142", "8555550142 ext. 22", "(866)555-0142 x310",
        # a country code is no area code
        "call «+855 23 555 012»", "call «+86 662 555 0142»",
    ]),
    "blockers": ("number", [
        "order 4471203995", "Invoice No. 4471203995", "tracking number: 4471203995 sent",
        "Ref. no. 4471203995", "Part | RX-204-88157 |", "serial is ZT482197K",
        "see INV-204-88157 attached", "PO-4471-203-9958", "border «4471203995»",
        "order of the day «4471203995»",
        "Booking ref: 4471-203-9958", "invoice ref 123456789",
        "purchase order number 730155208841", "work order 4471203995", "Ref order 447120399",
        "PO reference 4471203995", "claim file 4471203995", "order ID ref: K4829175",
        "shipment tracking no. 4471203995512", "case reference number RX-204-88157",
        "order placed «730155208841»", "invoice sent «4471203995»",
    ]),
    "codes": ("code", [
        "see «K4829175» now", "«RX204881577»", "«AB482917K».", "«RX-204-88157»",
        "«M-482917-K»", "«2024-CV-AB-48291»", "x «4471-203-9958»", "x «48-291755-07»",
        "«ZT 48 21 97 K»", "«ZT 482197 K»",
        # glued, it is a token; half glued, only a token in front is one
        "«ZT482197K»", "«ZT482197» K", "ZT 482197K", "ZT 48 21 97K",
        "K48291", "ABCD4829175", "k4829175", "RX-20-48", "x 4471-203-99", "#K4829175",
        "K4829175-2", "v.K4829175", "INV2048815",
    ]),
    "number": ("number", [
        "id «447120399» ok", "«4471203995512» ok", "x «1234567890123456789».", "(«447120399»)",
        "x 44712039", "x 12345678901234567890", "$447120399", "#447120399", "1.447120399",
        "x 447120399.5", "x 447120399-2", "a447120399", "447120399a", "x_447120399",
    ]),
    "expiry": ("expiry", [
        "Exp: «09/27»", "Expires «09 / 2027»", "exp. «12/2028»", "Exp. date: «01/29»",
        "expiration date is «01 /29»", "valid thru «03/27».", "Good thru | «11/30» |",
        "expDate=«04/31»",
        "Exp: 13/27", "Exp: 9/27", "Exp: 09/275", "Exp: 09/27/2027", "due 09/27", "Exp: 09  /27",
    ]),
    "tail": ("tail", [
        "card ending «4821»", "ending in ****«4821».", "the last four digits are «4821»",
        "Last 4: «4821»", "card ending with #«4821»", "ending no. «4821»",
        "year ending 2027", "months ending 2027", "card ending 48215", "card ending 4821-7",
        "pending 4821", "card ending: 482",
    ]),
    "spaced ssn": ("ssn", [
        "no «123 - 45 - 6789» ok", "SSN: «123 - 45 - 6789»", "order «123 - 45 - 6789»",
        "x123 - 45 - 6789", "123 - 45 - 67890", "123  - 45 - 6789",
    ]),
}


# Lines that had no mark before round 10: a long number, or a code known by its shape.
ROUND10["number"][1].extend([
    "number «046454286»", "BASIN «046454286»", "«0464542861» x", "«12345678901234567»",
    "no «123456789» RX0001", "card «4111111111111112»",
])
ROUND10["codes"][1].extend(["no «123-456-7890»", "no «416-555-01999»"])


class Round10Test(unittest.TestCase):
    def check(self, part):
        kind, lines = ROUND10[part]
        for line in lines:
            text, spans = _split_marks(line)
            with self.subTest(text=text):
                self.assertEqual(find_spans(text), [(a, b, kind) for a, b in spans])

    def test_toll_free(self):
        self.check("toll-free")

    def test_blockers(self):
        self.check("blockers")

    def test_codes(self):
        self.check("codes")

    def test_number(self):
        self.check("number")

    def test_expiry(self):
        self.check("expiry")

    def test_tail(self):
        self.check("tail")

    def test_spaced_ssn(self):
        self.check("spaced ssn")

    def test_what_is_found_already_stays(self):
        self.assertEqual(find_spans("account ending 4821 ok"), [(8, 19, "account")])

    def test_line_edges(self):
        # A half row that reaches further than the number stays one edge mark.
        self.assertEqual(find_spans("447120399 1111 ok"), [(0, 14, "edge")])
        # A line edge keeps its kind, also where the value has a shape of round 10.
        self.assertEqual(find_spans("447120399 ok"), [(0, 9, "edge")])
        # A trade word leaves a value visible, but does not take a line edge away.
        self.assertEqual(find_spans("Ref 416-555-"), [(4, 12, "edge")])


if __name__ == "__main__":
    unittest.main()
