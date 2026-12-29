"""Made-up form pages: applications, intake forms, claims, bank and loan forms, HR forms,
invoices, pay slips, cheques and receipts.

Two users of one vocabulary, with a fixed part of it held back (docs/NAMES.md, "Form pages"):
  training_rows   lines for train/learn.py. They use only the TRAIN labels, value lists, separators
                  and sentence frames, and draw names from augment.Pool.
  measure_lines   lines for train/forms_test.py. Half of its labels, values and frames come from the
                  HELD lists, which no training line uses, and it draws names by how common they are.
"""
import csv
import random
import re
from itertools import accumulate

from pii_font import names
from train import data

# -- labels that announce a person ---------------------------------------------

PERSON = {
    "train": [
        "Name", "Full Name", "Applicant Name", "Applicant", "Co-Applicant", "Insured", "Name of Insured",
        "Policyholder", "Claimant", "Claimant Name", "Patient", "Patient Name", "Account Holder",
        "Account Holder Name", "Cardholder Name", "Cardholder", "Payee", "Beneficiary", "Emergency Contact",
        "Next of Kin", "Spouse", "Spouse Name", "Parent/Guardian", "Parent or Guardian", "Reference",
        "Reference 1", "Reference 2", "Family Physician", "Physician", "Adjuster", "Prepared By",
        "Prepared by", "Approved By", "Witness", "Printed Name", "Print Name", "Bill To", "Ship To",
        "Attention", "Attn", "Customer", "Customer Name", "Client Name", "Employee", "Employee Name",
        "Borrower", "Borrower Name", "Guarantor", "Member Name", "Student Name", "Contact", "Contact Name",
        "Contact Person", "Supervisor", "Manager", "Tenant Name", "Driver", "Owner", "Authorized Signer",
        "Received From", "Cashier", "Served By", "Pay To", "Dentist", "Pharmacist", "Teller",
    ],
    "held": [
        "Legal Name", "Name of Applicant", "Joint Applicant", "Subscriber Name", "Insured Person",
        "Plan Member", "Name of Claimant", "Account Owner", "Primary Account Holder", "Card Member",
        "Beneficial Owner", "Primary Beneficiary", "Contingent Beneficiary", "In Case of Emergency Notify",
        "Nearest Relative", "Spouse or Partner", "Guardian Name", "Personal Reference", "Referring Doctor",
        "Attending Physician", "Claims Examiner", "Processed By", "Authorized By", "Verified By",
        "Witnessed By", "Remit To", "Deliver To", "Consignee", "Responsible Party", "Co-Borrower",
        "Co-Signer", "Employee's Name", "Resident", "Client", "Payer", "Primary Care Provider",
        "Interviewer", "Recruiter", "Nurse", "Technician", "Sold To", "Signatory",
    ],
}
# Labels of the two halves of a name, in front of one word each.
SPLIT_LABELS = {
    "train": [("First Name", "Last Name"), ("Given Name", "Surname"), ("First", "Last")],
    "held": [("Given Names", "Family Name"), ("Forename", "Last Name")],
}
MIDDLE_LABELS = {"train": ["Middle Initial", "MI"], "held": ["Middle Name Initial", "Initial"]}

# -- other fields ---------------------------------------------------------------
# kind of page: (label, kind of value)

FIELDS = {
    "train": {
        "kyc": [("Date of Birth", "date"), ("DOB", "date"), ("SIN", "sin"), ("Phone", "phone"),
                ("Address", "address"), ("Email", "email"), ("Occupation", "occupation"),
                ("Employer", "employer"), ("Nationality", "nationality"), ("Account Type", "account_type"),
                ("Currency", "currency"), ("Country of Birth", "country"), ("Marital Status", "marital"),
                ("Branch", "branch"), ("Customer ID", "id"), ("City", "city"), ("Province", "province"),
                ("Postal Code", "postal"), ("Date", "date"), ("Title", "occupation"), ("Gender", "gender")],
        "patient": [("Date of Birth", "date"), ("Sex", "sex"), ("Gender", "gender"), ("Health Card No", "id"),
                    ("Phone", "phone"), ("Address", "address"), ("Allergies", "allergy"), ("Admission Date", "date"),
                    ("Age", "small"), ("Relationship", "relation"), ("NPI", "longid"), ("MRN", "id"),
                    ("Clinic", "clinic"), ("Visit Type", "visit"), ("Insurer", "insurer"), ("Diagnosis", "diagnosis")],
        "insurance": [("Policy No", "policy"), ("Policy Number", "policy"), ("Claim No", "policy"),
                      ("Date of Loss", "date"), ("Phone", "phone"), ("Plan", "plan"), ("Coverage", "coverage"),
                      ("Amount Claimed", "amount"), ("Status", "status"), ("Group Number", "id"),
                      ("Address", "address"), ("Effective Date", "date"), ("Occupation", "occupation")],
        "bank": [("Account No", "longid"), ("Account Number", "longid"), ("Transit No", "id"),
                 ("Institution No", "small"), ("Bank Name", "bank"), ("Branch", "branch"), ("Account Type", "account_type"),
                 ("Phone", "phone"), ("Currency", "currency"), ("Routing Number", "longid"), ("Date", "date"),
                 ("Amount", "amount"), ("Email", "email")],
        "loan": [("Loan Amount", "amount"), ("Purpose", "purpose"), ("Employer", "employer"), ("Occupation", "occupation"),
                 ("Annual Income", "amount"), ("Date of Birth", "date"), ("SIN", "sin"), ("Phone", "phone"),
                 ("Relationship", "relation"), ("Term", "term"), ("Address", "address"), ("Application No", "id")],
        "hr": [("Department", "department"), ("Position", "occupation"), ("Job Title", "occupation"),
               ("Start Date", "date"), ("Employee ID", "id"), ("Salary", "amount"), ("Phone", "phone"),
               ("Email", "email"), ("Location", "city"), ("Status", "status"), ("Relationship", "relation"),
               ("Company Name", "company"), ("Contact Phone", "phone"), ("Manager ID", "id")],
        "invoice": [("Invoice No", "id"), ("Invoice Date", "date"), ("Due Date", "date"), ("PO Number", "id"),
                    ("Terms", "term"), ("Amount Due", "amount"), ("Phone", "phone"), ("Account No", "longid"),
                    ("Total", "amount"), ("Company Name", "company"), ("Address", "address"), ("Qty", "small")],
        "payslip": [("Employee No", "id"), ("Pay Period", "period"), ("Pay Date", "date"), ("Gross Pay", "amount"),
                    ("Net Pay", "amount"), ("Department", "department"), ("Hours", "small"), ("Rate", "amount"),
                    ("Deductions", "amount"), ("Employer", "employer"), ("SIN", "sin")],
        "cheque": [("Date", "date"), ("Amount", "amount"), ("Memo", "purpose"), ("Cheque No", "id"),
                   ("Receipt No", "id"), ("Total", "amount"), ("Method", "method"), ("Reference No", "id")],
    },
    "held": {
        "kyc": [("Birth Date", "date"), ("Telephone", "phone"), ("Mailing Address", "address"),
                ("Source of Funds", "purpose"), ("Citizenship", "nationality"), ("Tax Residency", "country"),
                ("Account Purpose", "purpose"), ("ID Type", "idtype"), ("Expiry Date", "date"), ("Segment", "plan")],
        "patient": [("Blood Type", "blood"), ("Cell", "phone"), ("Ward", "department"), ("Medication", "diagnosis"),
                    ("Room", "small"), ("Preferred Language", "language"), ("Hospital", "clinic"),
                    ("Chart Number", "id"), ("Height", "small")],
        "insurance": [("Certificate No", "policy"), ("Loss Type", "purpose"), ("Deductible", "amount"),
                      ("Premium", "amount"), ("Renewal Date", "date"), ("Vehicle", "vehicle"),
                      ("Broker", "company"), ("File Number", "id")],
        "bank": [("IBAN", "longid"), ("Financial Institution", "bank"), ("Branch Address", "address"),
                 ("Transfer Amount", "amount"), ("Frequency", "period"), ("SWIFT", "id"), ("Effective", "date")],
        "loan": [("Credit Limit", "amount"), ("Years at Address", "small"), ("Monthly Rent", "amount"),
                 ("Interest Rate", "small"), ("Collateral", "vehicle"), ("Employer Phone", "phone")],
        "hr": [("Division", "department"), ("Hire Date", "date"), ("Work Location", "city"), ("Badge Number", "id"),
               ("Grade", "small"), ("Shift", "shift"), ("Union Local", "small"), ("Organization", "company")],
        "invoice": [("Order Number", "id"), ("Ship Date", "date"), ("Ship Via", "carrier"), ("Balance Forward", "amount"),
                    ("Statement Date", "date"), ("Vendor", "company"), ("Sales Tax", "amount")],
        "payslip": [("Cost Centre", "id"), ("Vacation Balance", "small"), ("Year to Date", "amount"),
                    ("Tax Code", "id"), ("Overtime", "amount"), ("Company", "company")],
        "cheque": [("Till", "small"), ("Store", "branch"), ("Tender", "method"), ("Change", "amount"),
                   ("Transaction", "id")],
    },
}
KINDS = list(FIELDS["train"])

# -- value lists -----------------------------------------------------------------

VALUES = {
    "train": {
        "occupation": ["Teacher", "Software Engineer", "Dispatcher", "Accountant", "Registered Nurse", "Electrician",
                       "Sales Associate", "Project Manager", "Truck Driver", "Cook", "Retired", "Student", "Analyst",
                       "Mechanic", "Office Administrator", "Carpenter", "Consultant", "Pharmacy Technician", "Welder",
                       "Social Worker", "Bookkeeper", "Machine Operator", "Self-Employed", "Financial Advisor"],
        "department": ["Finance", "Human Resources", "Operations", "Marketing", "Sales", "Information Technology",
                       "Legal", "Shipping", "Customer Service", "Maintenance", "Accounting", "Cardiology"],
        "employer_stem": ["Northfield", "Maple Leaf", "Lakeside", "Summit", "Harbour", "Prairie", "Riverside",
                          "Granite", "Northern", "Cedar", "Beacon", "Highland", "Atlantic", "Pioneer", "Golden"],
        "suffix": ["Inc.", "Ltd.", "Corp.", "LLC", "Logistics Inc.", "Foods", "Holdings Ltd.", "Services Inc.",
                   "Group", "Manufacturing", "Construction Ltd.", "Consulting", "Solutions Inc.", "& Sons", "Co."],
        "bank": ["First National Bank", "Royal Bank of Canada", "TD Canada Trust", "Scotiabank", "Wells Fargo",
                 "Chase Bank", "Bank of Montreal", "National Bank", "Citizens Bank", "Desjardins", "Vancity"],
        "branch": ["Main Street", "Downtown", "King Street West", "Eastgate", "North York", "Centre Mall",
                   "Lakeshore", "Westside", "University Avenue", "Market Square"],
        "clinic": ["Riverside Family Clinic", "St. Mary's Hospital", "Lakeview Medical Centre", "Mount Sinai Hospital",
                   "Cedar Health Clinic", "General Hospital", "Hillcrest Medical Group"],
        "insurer": ["Sun Life", "Manulife", "Blue Cross", "Great-West Life", "Aetna", "Cigna", "Green Shield",
                    "Desjardins Insurance", "Intact Insurance", "State Farm"],
        "plan": ["Gold Family", "Silver", "Basic", "Premium Plus", "Standard Single", "Bronze", "Platinum",
                 "Extended Health", "Term Life", "Student Plan"],
        "coverage": ["Dental", "Vision", "Health", "Collision", "Comprehensive", "Liability", "Travel", "Drug"],
        "status": ["Active", "Pending", "Approved", "Closed", "Open", "Declined", "Full-Time", "Part-Time",
                   "Under Review", "Paid", "Overdue", "New"],
        "marital": ["Single", "Married", "Divorced", "Widowed", "Common-Law", "Separated"],
        "gender": ["Female", "Male", "Other", "Prefer not to say"],
        "sex": ["M", "F", "X"],
        "relation": ["Friend", "Spouse", "Mother", "Father", "Sister", "Brother", "Employer", "Neighbour",
                     "Daughter", "Son", "Partner", "Colleague"],
        "account_type": ["Savings", "Chequing", "Checking", "TFSA", "RRSP", "Joint Savings", "Business Chequing"],
        "currency": ["CAD", "USD", "Canadian Dollar", "US Dollar"],
        "nationality": ["Canadian", "American", "Indian", "Filipino", "British", "French", "Mexican", "Chinese"],
        "country": ["India", "Canada", "United States", "Philippines", "Mexico", "France", "China", "Nigeria"],
        "allergy": ["Penicillin", "None", "Peanuts", "Latex", "Sulfa Drugs", "Shellfish", "No Known Allergies"],
        "visit": ["Follow-Up", "New Patient", "Annual Physical", "Walk-In", "Emergency"],
        "diagnosis": ["Hypertension", "Type 2 Diabetes", "Asthma", "Lower Back Pain", "Migraine", "Influenza"],
        "purpose": ["Home Renovation", "Vehicle Purchase", "Salary", "Debt Consolidation", "Tuition", "Rent",
                    "Consulting Services", "Water Damage", "Monthly Fee", "Business Expenses"],
        "term": ["Net 30", "60 months", "Due on Receipt", "Net 15", "36 months", "2/10 Net 30"],
        "period": ["Monthly", "Bi-Weekly", "June 1 - June 15", "Weekly", "Semi-Monthly"],
        "method": ["Cash", "Visa", "Debit", "Cheque", "E-Transfer", "Mastercard"],
        "product": ["Office Chair", "Printer Paper", "Oil Change", "Consulting Hours", "Laptop Stand", "Brake Pads",
                    "Monthly Service", "Delivery Fee", "Safety Gloves", "Toner Cartridge"],
        "month": ["January", "March", "April", "May", "June", "August", "October", "December"],
        "heading": ["PATIENT INTAKE FORM", "APPLICATION FOR CREDIT", "EMPLOYMENT DETAILS", "PERSONAL INFORMATION",
                    "CLAIM FORM", "ACCOUNT OPENING FORM", "STATEMENT OF ACCOUNT", "PAY STATEMENT", "INVOICE",
                    "BANKING INFORMATION", "DIRECT DEPOSIT AUTHORIZATION", "EMERGENCY CONTACT", "CUSTOMER COPY",
                    "OFFICE USE ONLY", "DECLARATION AND CONSENT", "REFERENCES", "INSURANCE INFORMATION"],
        "section": ["SECTION {n}: {h}", "PART {n} - {h}", "{n}. {h}", "Section {n}: {t}", "Step {n}: {t}"],
        "idtype": ["Passport", "Driver's Licence", "Health Card"],
        "note": ["Please print clearly", "For office use only", "See reverse side", "Thank you for your business",
                 "Please retain for your records", "All fields are required", "Attach a void cheque"],
    },
    "held": {
        "occupation": ["Plumber", "Data Scientist", "Flight Attendant", "Paralegal", "Barber", "Civil Servant",
                       "Warehouse Supervisor", "Graphic Designer", "Dental Hygienist", "Unemployed", "Line Cook",
                       "Security Guard", "Physiotherapist", "Real Estate Agent"],
        "department": ["Procurement", "Research", "Facilities", "Payroll", "Engineering", "Quality Assurance",
                       "Radiology", "Public Relations"],
        "employer_stem": ["Westbrook", "Silver Creek", "Fairview", "Ironwood", "Bluewater", "Aurora", "Crescent",
                          "Red River", "Stonegate", "Polaris"],
        "suffix": ["Limited", "Incorporated", "Transport Ltd.", "Industries", "& Associates", "Partners LLP",
                   "Enterprises", "Supply Co.", "Technologies", "Clinic"],
        "bank": ["Bank of America", "CIBC", "HSBC Canada", "Laurentian Bank", "PNC Bank", "Tangerine",
                 "ATB Financial", "Coast Capital Savings"],
        "branch": ["Yonge and Bloor", "Harbourfront", "Southland", "Old Town", "Airport Road", "Queensway"],
        "clinic": ["Northview Walk-In Clinic", "Children's Hospital", "Parkside Dental", "Valley Regional Health"],
        "insurer": ["Canada Life", "Allstate", "Humana", "Belair Direct", "Co-operators", "Wawanesa"],
        "plan": ["Family Choice", "Economy", "Value", "Executive", "Senior Advantage"],
        "coverage": ["Fire", "Theft", "Disability", "Critical Illness", "Home Contents"],
        "status": ["On Hold", "Rejected", "Submitted", "Complete", "Temporary", "Contract"],
        "marital": ["Never Married", "Engaged", "Domestic Partnership"],
        "gender": ["Non-binary", "Woman", "Man"],
        "sex": ["Female", "Male"],
        "relation": ["Cousin", "Landlord", "Former Manager", "Guardian", "Aunt", "Roommate"],
        "account_type": ["GIC", "Money Market", "Line of Credit", "US Savings"],
        "currency": ["CDN", "Euro", "GBP"],
        "nationality": ["German", "Korean", "Brazilian", "Pakistani", "Vietnamese"],
        "country": ["Germany", "Korea", "Brazil", "Vietnam", "Jamaica"],
        "allergy": ["Aspirin", "Bee Stings", "Dairy", "Ibuprofen"],
        "visit": ["Consultation", "Vaccination", "Telehealth"],
        "diagnosis": ["Fracture", "Anxiety", "Bronchitis", "Eczema", "Arthritis"],
        "purpose": ["Pension", "Inheritance", "Medical Expenses", "Wedding", "Roof Repair", "Gift"],
        "term": ["5 years", "Net 45", "Payable Upon Delivery", "12 months"],
        "period": ["Quarterly", "Annual", "July 16 - July 31"],
        "method": ["Money Order", "Wire", "American Express"],
        "product": ["Window Cleaning", "Filing Cabinet", "Tire Rotation", "Hosting Fee", "Office Supplies"],
        "month": ["February", "July", "September", "November"],
        "heading": ["KNOW YOUR CLIENT", "MEDICAL HISTORY", "LOAN DETAILS", "PAYROLL SUMMARY", "OFFICIAL RECEIPT",
                    "PROOF OF LOSS", "DIRECT DEBIT REQUEST", "APPLICANT DECLARATION", "BILLING SUMMARY"],
        "section": ["SECTION {n} {h}", "PART {n}: {h}", "{n}) {t}", "{t} (Section {n})"],
        "idtype": ["Permanent Resident Card", "Birth Certificate"],
        "note": ["Do not write below this line", "Keep this copy", "Mandatory fields are marked",
                 "Return within 30 days", "Payment is due upon receipt"],
    },
}

# -- frames -----------------------------------------------------------------------
# {n} a full name, {f} a first name, {amt} an amount, {d} a date, {co} a company, {job} an occupation.

FRAMES = {
    "train": {
        "with": [
            "Signature: ______________   Printed Name: {n}   Date: {d}",
            "Printed Name: {n}   Signature: ______________",
            "Signature of Applicant: {n}",
            "Signed: {n}   Date: {d}",
            "/s/ {n}",
            "{n}   Date: {d}",
            "Name (please print): {n}",
            "Applicant's Signature ______________ {n}",
            "Witness Name: {n}   Witness Signature: ______",
            "Pay to the order of {n}   {amt}",
            "PAY TO THE ORDER OF {n}   {amt}",
            "Pay to the Order of {n} ______ {amt}",
            "Received from {n} the sum of {amt}",
            "Thank you, {n}!",
            "Cashier: {f}   Till: 3",
            "Attention: {n}, {job}",
            "c/o {n}",
        ],
        "without": [
            "Signature: ______________   Date: ______________",
            "Printed Name: ______________   Date: {d}",
            "Signature of Applicant",
            "Pay to the order of {co}   {amt}",
            "PAY TO THE ORDER OF {co}",
            "Received from {co} the sum of {amt}",
            "Thank you for your business!",
            "Authorized Signature ______________",
            "Name (please print):",
            "Signed at {city} on {d}",
            "Please make cheques payable to {co}",
            "Attention: {job}",
            "Amount in words: One Thousand Two Hundred Dollars",
        ],
    },
    "held": {
        "with": [
            "Authorized Signature ______   Name (print) {n}",
            "Signature ______________ Name: {n}",
            "Signed by: {n}",
            "Electronically signed by {n} on {d}",
            "I, {n}, certify that the above is correct.",
            "PAY {n}   {amt}",
            "Received with thanks from {n}",
            "Your cashier today was {f}",
            "Sold to: {n}   Terms: Net 30",
            "Payable to {n}   {amt}",
            "Certified correct: {n}, {job}",
        ],
        "without": [
            "Signature ______________ Title ______________",
            "I certify that the above information is correct.",
            "Electronically signed on {d}",
            "Payable to {co}   {amt}",
            "Your total today was {amt}",
            "Sold by {co}",
            "Date signed: {d}",
        ],
    },
}

# -- values -----------------------------------------------------------------------

_STREETS = ["Main", "King", "Queen", "Maple", "Oak", "Cedar", "Victoria", "Elm", "Park", "Church"]
_STREET_TYPES = ["Street", "Avenue", "Road", "Drive", "Crescent", "Boulevard", "Lane", "Court"]
_CITIES = ["Hamilton", "Ottawa", "Toronto", "Calgary", "Halifax", "Winnipeg", "Victoria", "Regina", "London",
           "Kitchener", "Austin", "Denver", "Portland", "Columbus", "Phoenix", "Kingston", "Surrey", "Laval"]
_PROVINCES = ["ON", "QC", "BC", "AB", "MB", "NS", "NY", "CA", "TX", "Ontario", "Alberta", "Quebec"]
_VEHICLES = ["2019 Honda Civic", "2021 Ford F-150", "2017 Toyota Camry", "2022 Mazda CX-5"]
_LANGUAGES = ["English", "French", "Spanish", "Punjabi", "Mandarin"]
_MONTHS3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class Maker:
    """One side of the split, with a source of names. draw(rng, kind) gives a first name (kind 0)
    or a surname (kind 1); part is "train" or "held"."""

    def __init__(self, draw, rng: random.Random):
        self.draw, self.rng = draw, rng
        self.part = "train"

    # values ---------------------------------------------------------------

    def pick(self, group: str) -> str:
        return self.rng.choice(VALUES[self.part][group])

    def company(self) -> str:
        r = self.rng
        x = r.random()
        if x < 0.25:
            stem = self.draw(r, 1)
        elif x < 0.32:
            stem = f"{self.draw(r, 1)} {r.choice(['&', 'and'])} {self.draw(r, 1)}"
        else:
            stem = self.pick("employer_stem")
        return f"{stem} {self.pick('suffix')}"

    def value(self, kind: str) -> str:
        r = self.rng
        if kind == "date":
            y, m, d = r.randint(1945, 2026), r.randint(1, 12), r.randint(1, 28)
            return r.choice([f"{y}-{m:02d}-{d:02d}", f"{m:02d}/{d:02d}/{y}", f"{_MONTHS3[m - 1]} {d}, {y}",
                             f"{d} {_MONTHS3[m - 1]} {y}"])
        if kind == "phone":
            a, b = r.choice([416, 604, 905, 613, 514, 403, 212, 512]), r.randint(0, 9999)
            return r.choice([f"({a}) 555-{b:04d}", f"{a}-555-{b:04d}", f"{a} 555 {b:04d}"])
        if kind == "amount":
            v = f"{r.randint(1, 98)},{r.randint(0, 999):03d}" if r.random() < 0.5 else str(r.randint(5, 999))
            return r.choice(["$", "$", ""]) + v + ".00"
        if kind == "id":
            return r.choice([f"{r.randint(1000, 99999)}", f"{r.randint(0, 9999999):07d}",
                             f"{r.choice('ABCEHKMPR')}{r.choice('ABCEHKMPRX')}-{r.randint(1000, 999999)}",
                             f"{r.randint(10, 99)}-{r.randint(10000, 99999)}"])
        if kind == "policy":
            return r.choice([f"{r.choice(['HX', 'PL', 'CL', 'GP'])}-{r.randint(10000, 999999)}",
                             f"{r.randint(10, 99)}-{r.randint(10000, 99999)}", str(r.randint(100000, 9999999))])
        if kind == "longid":
            return str(r.randint(10 ** 6, 10 ** 11))
        if kind == "sin":
            return f"{r.randint(0, 999):03d} {r.randint(0, 999):03d} {r.randint(0, 999):03d}"
        if kind == "small":
            return str(r.randint(1, 120))
        if kind == "email":
            return f"info{r.randint(1, 99)}@example.com"
        if kind == "city":
            return r.choice(_CITIES)
        if kind == "province":
            return r.choice(_PROVINCES)
        if kind == "postal":
            if r.random() < 0.6:
                return f"{r.choice('KLMNTV')}{r.randint(0, 9)}{r.choice('ABCEHJ')} {r.randint(0, 9)}{r.choice('KLMNPR')}{r.randint(0, 9)}"
            return f"{r.randint(10000, 99999)}"
        if kind == "address":
            street = f"{r.randint(1, 4000)} {r.choice(_STREETS)} {r.choice(_STREET_TYPES)}"
            return street if r.random() < 0.5 else f"{street}, {r.choice(_CITIES)}, {r.choice(_PROVINCES[:9])}"
        if kind == "vehicle":
            return r.choice(_VEHICLES)
        if kind == "language":
            return r.choice(_LANGUAGES)
        if kind == "blood":
            return r.choice(["O+", "A-", "B+", "AB+"])
        if kind == "shift":
            return r.choice(["Days", "Nights", "Evenings", "Rotating"])
        if kind == "carrier":
            return r.choice(["FedEx", "Purolator", "UPS", "Canada Post"])
        if kind == "company":
            return self.company()
        if kind == "employer":
            return self.company()
        return self.pick(kind)

    # names ----------------------------------------------------------------

    def person(self, forms=("first_last",), initial: float = 0.0, honorific: float = 0.0, caps: bool = False):
        """A piece: (text, [spans of name words]). Forms: first_last, first, last, last_first."""
        r = self.rng
        form = r.choice(forms)
        first, last = self.draw(r, 0), self.draw(r, 1)
        if caps:
            first, last = first.upper(), last.upper()
        mid = r.choice("ABCDEFGHJKLMNPRSTW") + (". " if r.random() < 0.75 else " ") if r.random() < initial else ""
        out, spans = "", []

        def name(word):
            nonlocal out
            spans.append((len(out), len(out) + len(word)))
            out += word

        if r.random() < honorific:
            title = r.choice(["Dr.", "Mr.", "Mrs.", "Ms.", "Dr", "Mr", "Ms", "Mrs", "Miss", "Prof."])
            out += (title.upper() if caps else title) + " "
        if form == "first":
            name(first)
        elif form == "last":
            name(last)
        elif form == "last_first":
            name(last)
            out += ", "
            name(first)
            if mid:
                out += " " + mid.strip()
        else:
            name(first)
            out += " "
            out += mid
            name(last)
        return out, spans


def line_of(*pieces):
    """Joins strings and (text, spans) pieces to (line, spans)."""
    out, spans = "", []
    for piece in pieces:
        text, inside = piece if isinstance(piece, tuple) else (piece, [])
        spans += [(a + len(out), b + len(out)) for a, b in inside]
        out += text
    return out, spans


def _upper(piece):
    text, spans = piece
    up = text.upper()
    return (up, spans) if len(up) == len(text) else piece


# -- layouts -------------------------------------------------------------------------

LAYOUTS = ("single", "multi", "bare", "table_pipe", "table_plain", "capitals", "last_first",
           "initial", "honorific", "leaders", "nocolon", "signature")

_GAPS = {"train": ["  ", "   ", "    ", "      ", "\t", " ", " ", "  |  "],
         "held": ["  ", "     ", "\t", " ", " | ", "\t\t", ", ", "; "]}
_COLONS = {"train": [": ", ": ", ": ", ":", " : "], "held": [": ", ":  ", " # : ", ": "]}


def _person_label(m: Maker) -> str:
    return m.rng.choice(PERSON[m.part])


def _field(m: Maker, kind: str, colon: str | None = None) -> str:
    label, what = m.rng.choice(FIELDS[m.part][kind])
    if colon is None:
        colon = m.rng.choice(_COLONS[m.part])
    return f"{label}{colon}{m.value(what)}"


def _join(m: Maker, pieces):
    """The pieces with gaps between them."""
    out = []
    gap = m.rng.choice(_GAPS[m.part])
    for i, piece in enumerate(pieces):
        if i:
            out.append(gap if m.rng.random() < 0.8 else m.rng.choice(_GAPS[m.part]))
        out.append(piece)
    return line_of(*out)


def _named_field(m: Maker, **person):
    """A field whose value is a name."""
    colon = m.rng.choice(_COLONS[m.part])
    return line_of(_person_label(m), colon, m.person(**person))


def _multi(m: Maker, kind: str, named: bool, **person):
    """Two to four fields; with a name, one of them (the first more often) or a split name."""
    r = m.rng
    count = r.choice((2, 2, 3, 3, 4))
    fields = [_field(m, kind) for _ in range(count)]
    if named:
        if r.random() < 0.15:
            first_label, last_label = r.choice(SPLIT_LABELS[m.part])
            colon = r.choice(_COLONS[m.part])
            caps = person.get("caps", False)
            fields = [line_of(first_label, colon, m.person(("first",), caps=caps)),
                      line_of(last_label, colon, m.person(("last",), caps=caps))]
            if r.random() < 0.5:
                fields.append(f"{r.choice(MIDDLE_LABELS[m.part])}{colon}{r.choice('ABCDEJKLMR')}")
        else:
            at = 0 if r.random() < 0.65 else r.randrange(count)
            fields[at] = _named_field(m, **person)
            if r.random() < 0.06:
                fields[(at + 1) % count] = _named_field(m, **person)
    elif r.random() < 0.25:  # an empty name field beside others
        fields[0] = f"{_person_label(m)}{r.choice([':', ': ______', ': N/A'])}"
    return _join(m, fields)


def _single(m: Maker, kind: str, named: bool, **person):
    r = m.rng
    if named:
        if r.random() < 0.12:
            first_label, last_label = r.choice(SPLIT_LABELS[m.part])
            which = r.randrange(2)
            return line_of((first_label, last_label)[which], r.choice(_COLONS[m.part]),
                           m.person(("first",) if which == 0 else ("last",), caps=person.get("caps", False)))
        return _named_field(m, **person)
    x = r.random()
    if x < 0.12:
        return line_of(_person_label(m), r.choice([":", ": ______________", ": N/A", "", ": None", ": Same as above"]))
    if x < 0.3:
        label = r.choice(["Company Name", "Employer", "Bank Name", "Clinic", "Insurer"] if m.part == "train"
                         else ["Organization", "Vendor", "Financial Institution", "Hospital", "Broker"])
        what = {"Bank Name": "bank", "Financial Institution": "bank", "Clinic": "clinic", "Hospital": "clinic",
                "Insurer": "insurer"}.get(label, "company")
        return line_of(label, r.choice(_COLONS[m.part]), m.value(what))
    return line_of(_field(m, kind))


def _cell(m: Maker) -> str:
    r = m.rng
    x = r.choice(("id", "date", "amount", "status", "account_type", "city", "product", "department", "small",
                  "occupation", "plan", "method", "relation", "phone", "company"))
    if x == "city" and r.random() < 0.5:
        return f"{r.choice(_CITIES)}, {r.choice(_PROVINCES[:9])}"
    return m.value(x)


def _table(m: Maker, pipe: bool, named: bool, **person):
    r = m.rng
    cells = [_cell(m) for _ in range(r.randint(2, 5))]
    if named:
        person.setdefault("forms", ("first_last",))
        x = r.random()
        cells.insert(0 if x < 0.4 else 1 if x < 0.75 else r.randrange(len(cells) + 1), m.person(**person))
    elif r.random() < 0.3:
        cells.insert(r.randrange(len(cells) + 1), m.value(r.choice(("company", "bank", "clinic", "branch"))))
    if pipe:
        line = line_of(*[p for i, c in enumerate(cells) for p in ([" | ", c] if i else [c])])
        if r.random() < 0.2:
            line = line_of("| ", line, " |")
        return line
    gaps = ["   ", "  ", "    ", " ", "\t"]
    gap = r.choice(gaps)
    return line_of(*[p for i, c in enumerate(cells) for p in ([gap, c] if i else [c])])


def _heading(m: Maker) -> str:
    r = m.rng
    x = r.random()
    if x < 0.5:
        return m.pick("heading")
    if x < 0.8:
        head = m.pick("heading")
        return m.pick("section").format(n=r.randint(1, 9), h=head, t=head.title())
    return m.pick("note")


def _bare(m: Maker, kind: str, named: bool):
    """A value alone on its line (its label stood on the line above), or such a line without a person."""
    r = m.rng
    if named:
        caps = r.random() < 0.35
        return m.person(("first_last",) * 8 + ("last_first",), initial=0.15, caps=caps)
    x = r.random()
    if x < 0.2:
        out = _heading(m)
    elif x < 0.32:
        out = m.value(r.choice(("company", "bank", "clinic", "insurer")))
    elif x < 0.45:
        out = _person_label(m) + r.choice(["", ":"])
    elif x < 0.55:
        label = r.choice(FIELDS[m.part][kind])[0]
        out = label + r.choice(["", ":"])
    else:
        out = m.value(r.choice(("occupation", "department", "city", "status", "marital", "plan", "coverage",
                                "account_type", "month", "country", "nationality", "product", "relation",
                                "purpose", "branch", "allergy", "diagnosis", "method", "gender")))
    return (out.upper() if r.random() < 0.25 else out), []


def _frame(m: Maker, named: bool, caps: bool = False):
    r = m.rng
    frame = r.choice(FRAMES[m.part]["with" if named else "without"])
    pieces, at = [], 0
    for match in re.finditer(r"\{(\w+)\}", frame):
        pieces.append(frame[at:match.start()])
        key = match.group(1)
        if key == "n":
            pieces.append(m.person(initial=0.1, honorific=0.08, caps=caps or r.random() < 0.1))
        elif key == "f":
            pieces.append(m.person(("first",), caps=caps))
        else:
            pieces.append(m.value({"amt": "amount", "d": "date", "co": "company", "job": "occupation",
                                   "city": "city"}[key]))
        at = match.end()
    pieces.append(frame[at:])
    return line_of(*pieces)


def make(m: Maker, layout: str, kind: str, named: bool):
    """(line, spans of name words) of one layout."""
    r = m.rng
    if layout == "single":
        return _single(m, kind, named)
    if layout == "multi":
        return _multi(m, kind, named)
    if layout == "bare":
        return _bare(m, kind, named)
    if layout in ("table_pipe", "table_plain"):
        return _table(m, layout == "table_pipe", named,
                      **({"caps": r.random() < 0.1, "forms": ("first_last",) * 9 + ("last_first",),
                          "initial": 0.1} if named else {}))
    if layout == "capitals":
        x = r.random()
        if x < 0.4:
            return _upper(_single(m, kind, named, caps=True))
        if x < 0.75:
            return _upper(_multi(m, kind, named, caps=True))
        if x < 0.85:
            return _upper(_frame(m, named, caps=True))
        if x < 0.93 and named:
            return m.person(initial=0.15, caps=True)
        if not named:
            return _upper((_heading(m), []))
        return _upper(_table(m, r.random() < 0.5, named, caps=True))
    if layout in ("last_first", "initial", "honorific"):
        person = {"last_first": {"forms": ("last_first",), "initial": 0.25},
                  "initial": {"initial": 1.0},
                  "honorific": {"honorific": 1.0, "forms": ("first_last", "first_last", "first_last", "last")}}[layout]
        x = r.random()
        if x < 0.6:
            return _single(m, kind, named, **person) if not named else _named_field(m, **person)
        if x < 0.9:
            return _multi(m, kind, named, **person)
        return _table(m, r.random() < 0.5, named, **(person if named else {}))
    if layout == "leaders":
        mark = r.choice([".", ".", "_"])
        fill = mark * r.randint(4, 20)
        if mark == "." and r.random() < 0.3:
            fill = " ".join(fill[:8])
        if named:
            behind = r.choice(["", "", " " + mark * r.randint(3, 8)])
            line = line_of(_person_label(m), r.choice(["", " ", ":"]), fill, r.choice([" ", ""]),
                           m.person(initial=0.1, caps=r.random() < 0.08), behind)
        else:
            label, what = r.choice(FIELDS[m.part][kind])
            line = line_of(r.choice([label, _person_label(m)]), " ", fill, " ",
                           m.value(what) if r.random() < 0.8 else "")
            if label not in line[0]:  # a person's label with nothing behind it
                line = line_of(_person_label(m), " ", mark * 20)
        if r.random() < 0.35:
            line = _join(m, [line, _field(m, kind)])
        return line
    if layout == "nocolon":
        gap = r.choice(["   ", "  ", "    ", " ", "\t"])
        if named:
            line = line_of(_person_label(m), gap, m.person(initial=0.1, caps=r.random() < 0.08))
        else:
            label, what = r.choice(FIELDS[m.part][kind])
            line = line_of(label, gap, m.value(what))
        if r.random() < 0.3:
            line = _join(m, [line, _field(m, kind, colon=gap)])
        return line
    if layout == "signature":
        return _frame(m, named)
    raise ValueError(layout)


# -- names by how common they are ------------------------------------------------------


def _births(path, years, name_at, count_at):
    out = {}
    with open(path, encoding="utf-8-sig") as handle:
        for row in csv.reader(handle):
            if row[0].isdigit() and int(row[0]) in years:
                out[row[name_at]] = out.get(row[name_at], 0) + int(row[count_at])
    return out


class Population:
    """Names drawn by how common they are: first names of births of 1945 to 2005 (four in five
    from US Social Security, one in five from Quebec, 1980 on, and Ontario), surnames of the 2010
    US census."""

    def __init__(self, share_canada: float = 0.2):
        from train.augment import _title

        years = range(1945, 2006)
        us: dict[str, int] = {}
        for year in years:
            with open(data.DATA / "ssa-first-names" / f"yob{year}.txt", encoding="ascii") as handle:
                for row in handle:
                    name, _, count = row.strip().split(",")
                    us[name] = us.get(name, 0) + int(count)
        canada: dict[str, int] = {}
        for sex in ("female", "male"):
            found = _births(data.DATA / "ontario-first-names" / f"{sex}.csv", years, 1, 2)
            for name, count in found.items():
                canada[_title(name)] = canada.get(_title(name), 0) + count
        for sex in ("filles", "garcons"):
            with open(data.DATA / "quebec-first-names" / f"{sex}.csv", encoding="utf-8-sig") as handle:
                rows = csv.reader(handle)
                head = next(rows)
                columns = [i for i, h in enumerate(head) if h.startswith("A_") and int(h[2:]) in years]
                for row in rows:
                    count = sum(int(row[i]) for i in columns if row[i].isdigit())
                    if count and " " not in row[0] and len(row[0]) > 1:
                        canada[_title(row[0])] = canada.get(_title(row[0]), 0) + count
        surnames = {_title(w): n for w, n in data.census2010().items() if len(w) > 1}
        self.share = share_canada
        self.us, self.canada, self.last = (self._weighted(x) for x in (us, canada, surnames))

    @staticmethod
    def _weighted(counts):
        words = sorted(w for w in counts if all(c in names.LETTERS or c in "-'" for c in w))
        return words, list(accumulate(counts[w] for w in words))

    def draw(self, rng: random.Random, kind: int) -> str:
        words, weights = self.last if kind else (self.canada if rng.random() < self.share else self.us)
        return rng.choices(words, cum_weights=weights)[0]


# -- the two users ---------------------------------------------------------------------

# Share of training lines per layout.
_TRAIN_MIX = {"single": 12, "multi": 30, "bare": 10, "table_pipe": 7, "table_plain": 9, "capitals": 12,
              "last_first": 4, "initial": 3, "honorific": 3, "leaders": 4, "nocolon": 3, "signature": 5}


# Fields that ask for a name that is not a person's. Training only: they keep "... Name:" from
# meaning that a person follows.
_OTHER_NAMES = ["Company Name", "Business Name", "Employer Name", "Bank Name", "Clinic Name", "Product Name",
                "Project Name", "Campaign Name", "Brand Name", "Event Name", "Plan Name", "Branch Name",
                "Trade Name", "Item Name", "File Name", "Vehicle Name"]


def _other_name(m: Maker):
    """A line with one or two such fields."""
    r = m.rng

    def field():
        label = r.choice(_OTHER_NAMES)
        x = r.random()
        if x < 0.35:
            value = m.company()
        elif x < 0.5:
            value = m.value(r.choice(("bank", "clinic", "insurer", "plan", "product", "branch")))
        elif x < 0.75:
            value = f"{m.draw(r, r.randrange(2))} {r.choice(('Sale', 'Series', 'Project', 'Collection', 'Plus', 'Care'))}"
        else:
            value = f"{m.pick('month')} {m.pick('product')}"
        line = f"{label}{r.choice(_COLONS['train'])}{value}"
        return line.upper() if r.random() < 0.15 else line

    return _join(m, [field() for _ in range(r.choice((1, 1, 2)))])


def training_rows(count: int, draw, seed: int):
    """(line, [{"start", "end", "label"}]) lines, alternately with and without a person."""
    rng = random.Random(seed)
    m = Maker(draw, rng)
    layouts, weights = list(_TRAIN_MIX), list(_TRAIN_MIX.values())
    out = []
    for i in range(count):
        layout = rng.choices(layouts, weights)[0]
        if i % 2 and rng.random() < 0.08:
            line, spans = _other_name(m)
        else:
            line, spans = make(m, layout, rng.choice(KINDS), named=i % 2 == 0)
        labelled = [{"start": a, "end": b, "label": _label_of(spans, k, line)} for k, (a, b) in enumerate(spans)]
        out.append((line, labelled))
    return out


def _label_of(spans, k, line) -> str:
    """first_name or last_name of a name word, for the training counts."""
    a, b = spans[k]
    if line[b:b + 2] == ", " and k + 1 < len(spans) and spans[k + 1][0] == b + 2:
        return "last_name"
    after = k + 1 < len(spans) and spans[k + 1][0] - b <= 4 and re.fullmatch(r" (?:[A-Z]\.? )?", line[b:spans[k + 1][0]])
    return "first_name" if after else "last_name"


def measure_lines(per_layout: int, seed: int = 11):
    """(layout, kind of page, held, line, spans of name words). Per layout, `per_layout` lines with
    a person and as many without. held: the line's labels, values and frames are of the held-back
    lists (every other line)."""
    rng = random.Random(seed)
    m = Maker(Population().draw, rng)
    out = []
    for layout in LAYOUTS:
        for named in (True, False):
            for i in range(per_layout):
                m.part = "held" if i % 2 else "train"
                kind = KINDS[i // 2 % len(KINDS)]
                line, spans = make(m, layout, kind, named)
                out.append((layout, kind, m.part == "held", line, spans))
    return out
