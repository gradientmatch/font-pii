"""Kinds and verdicts of section 1 of docs/BENCHMARK.md, and the label map of every source."""

_CORE = """name email phone address postal birth_date gov_id licence tax_id health_id card
card_code bank record_id username secret ip device vehicle biometric unspecified"""
_OPTIONAL = "place org date url bank_code trait title other"

KINDS = {**{k: "core" for k in _CORE.split()}, **{k: "optional" for k in _OPTIONAL.split()},
         # Ordinary text made to look like a detail: not scored, only counted when marked.
         "lookalike": "ordinary"}


def _by_kind(table: dict[str, str]) -> dict[str, str]:
    """{kind: "label label"} turned into {label: kind}."""
    return {label: kind for kind, labels in table.items() for label in labels.split()}


NEMOTRON = _by_kind({
    "name": "first_name last_name",
    "email": "email",
    "phone": "phone_number fax_number",
    "address": "street_address",
    "postal": "postcode",
    "birth_date": "date_of_birth",
    "gov_id": "ssn national_id",
    "tax_id": "tax_id",
    "licence": "certificate_license_number",
    "health_id": "medical_record_number health_plan_beneficiary_number",
    "card": "credit_debit_card",
    "card_code": "cvv pin",
    "bank": "account_number",
    "record_id": "customer_id employee_id unique_id",
    "username": "user_name",
    "secret": "password api_key",
    "ip": "ipv4 ipv6",
    "device": "mac_address device_identifier",
    "vehicle": "vehicle_identifier license_plate",
    "biometric": "biometric_identifier",
    "place": "city county state country coordinate",
    "org": "company_name",
    "date": "date time date_time age",
    "url": "url http_cookie",
    "bank_code": "bank_routing_number swift_bic",
    "trait": "occupation education_level employment_status gender race_ethnicity political_view "
             "religious_belief sexuality blood_type language",
})

GRETEL = {
    **NEMOTRON,
    "name": "name",
    "address": "address",
    "credit_card_number": "card",
    "unique_identifier": "record_id",
}

# The labels of PII-Tracer. It has no label for government numbers; "other_pii" is a detail
# to hide of a kind it does not say.
TRACER = _by_kind({
    "name": "private_person",
    "email": "private_email",
    "phone": "private_phone",
    "address": "private_address",
    "bank": "account_number",
    "secret": "secret",
    "unspecified": "other_pii",
    "url": "private_url",
    "date": "private_date",
})

# OpenAI's Privacy Filter: the same without "other_pii".
PRIVACY_FILTER = {k: v for k, v in TRACER.items() if k != "other_pii"}

# CobuildX's extractors.
COBUILDX = _by_kind({
    "name": "PERSON",
    "email": "EMAIL",
    "phone": "PHONE",
    "address": "ADDRESS",
    "birth_date": "DATE_OF_BIRTH",
    "gov_id": "NATIONAL_ID PASSPORT",
    "tax_id": "TAX_ID",
    "licence": "DRIVERS_LICENSE",
    "health_id": "PATIENT_ID",
    "card": "PAYMENT_CARD",
    "bank": "BANK_ACCOUNT",
    "record_id": "CUSTOMER_ID EMPLOYEE_ID",
    "username": "USERNAME",
    "secret": "SECRET",
    "ip": "IP_ADDRESS",
    "url": "URL",
})

# The 42 labels of Fastino's GLiNER2 privacy model.
FASTINO = _by_kind({
    "name": "person full_name first_name middle_name last_name",
    "email": "email",
    "phone": "phone_number",
    "address": "address street_address",
    "postal": "postal_code",
    "birth_date": "date_of_birth",
    "gov_id": "government_id national_id_number passport_number",
    "licence": "drivers_license_number license_number",
    "tax_id": "tax_id tax_number",
    "card": "payment_card card_number",
    "card_code": "card_cvv",
    "bank": "bank_account account_number iban",
    "record_id": "account_id sensitive_account_id",
    "username": "username",
    "secret": "password secret api_key access_token recovery_code",
    "ip": "ip_address",
    "place": "city state_or_region country",
    "bank_code": "routing_number",
    "date": "card_expiry sensitive_date document_date expiration_date transaction_date",
})

WNUT = {
    "person": "name", "location": "place", "corporation": "org", "group": "org",
    "product": "other", "creative-work": "other",
}

BTC = {"PER": "name", "LOC": "place", "ORG": "org"}

PRESIDIO = {
    "PERSON": "name", "STREET_ADDRESS": "address", "ZIP_CODE": "postal", "CREDIT_CARD": "card",
    "PHONE_NUMBER": "phone", "EMAIL_ADDRESS": "email", "US_SSN": "gov_id", "IP_ADDRESS": "ip",
    "US_DRIVER_LICENSE": "licence", "IBAN_CODE": "bank", "GPE": "place", "ORGANIZATION": "org",
    "DATE_TIME": "date", "AGE": "date", "TITLE": "title", "NRP": "trait", "DOMAIN_NAME": "url",
}

# RedactionBench says only whether a span must be hidden; "benign" spans are no detail.
REDACTIONBENCH = {"mandatory": "unspecified", "contextual": "other"}

HYPERBOTS = _by_kind({
    "name": "PERSON_NAME",
    "email": "EMAIL",
    "phone": "PHONE",
    "address": "ADDRESS",
    "birth_date": "DATE_OF_BIRTH",
    "gov_id": "NATIONAL_ID PASSPORT_NUMBER",
    "bank": "ACCOUNT_NUMBER IBAN",
})

OPENPII = _by_kind({
    "name": "GIVENNAME SURNAME",
    "email": "EMAIL",
    "phone": "TELEPHONENUM",
    "address": "STREET BUILDINGNUM",
    "postal": "ZIPCODE",
    "gov_id": "SOCIALNUM IDCARDNUM PASSPORTNUM",
    "licence": "DRIVERLICENSENUM",
    "tax_id": "TAXNUM",
    "card": "CREDITCARDNUMBER",
    "date": "DATE",
    "place": "CITY",
    "title": "TITLE",
    "trait": "AGE GENDER SEX",
})

# The corpus canpii's generator makes: five kinds of its own and Presidio's SIN.
CANPII = _by_kind({
    "health_id": "CA_HEALTH_NUMBER",
    "gov_id": "CA_PASSPORT CA_SIN",
    "tax_id": "CA_BN",
    "bank": "CA_BANK_ACCOUNT",
    "licence": "CA_DRIVER_LICENSE",
})

# pretendata's column ids, as its text documents and our tables name them.
PRETENDATA = _by_kind({
    "name": "firstName lastName",
    "email": "email",
    "phone": "phone",
    "postal": "zipCode",
    "birth_date": "dob",
    "gov_id": "ssn usItin canadaSin passportNumber aadhaar",
    "licence": "dlUS driversLicense",
    "tax_id": "pan",
    "health_id": "mrn healthInsuranceId nhsNumber",
    "card": "creditCard",
    "card_code": "cvv",
    "bank": "accountNumber iban upiId",
    "record_id": "crmId employeeId",
    "secret": "awsAccessKey awsSecretKey githubPAT jwt basicAuthUrl",
    "ip": "ipAddress",
    "device": "macAddress imei",
    "vehicle": "vin",
    "bank_code": "routingNumber ifsc",
    "place": "city",
    "url": "internalHostname",
    "trait": "diagnosisCode",
    "other": "ein npi userAgent sessionCookie",
    "lookalike": "transactionId chaosXss ssn_invalid canadaSin_invalid creditCard_invalid "
                 "creditCard_transposed routingNumber_invalid npi_invalid vin_invalid "
                 "imei_invalid epochSeconds epochMillis orderNumber trackingNumber skuCode",
})

# The Text Anonymization Benchmark, court judgments. The codes in them are application and file
# numbers in European forms, which are outside this benchmark's US and Canadian formats, so they
# are optional.
TAB = {"PERSON": "name", "LOC": "place", "ORG": "org", "DATETIME": "date", "DEM": "trait",
       "CODE": "other", "QUANTITY": "other", "MISC": "other"}

# Coarse types of Few-NERD, in the order of its tag numbers 1 to 8 (0 is "O").
FEWNERD_TYPES = ("art", "building", "event", "location", "organization", "other", "person",
                 "product")
FEWNERD = {
    "person": "name", "location": "place", "building": "place", "organization": "org",
    "art": "other", "event": "other", "other": "other", "product": "other",
}

MAPS = {
    "nemotron": NEMOTRON, "gretel": GRETEL, "wnut": WNUT, "btc": BTC, "presidio": PRESIDIO,
    "fewnerd": FEWNERD, "redactionbench": REDACTIONBENCH, "hyperbots": HYPERBOTS,
    "openpii": OPENPII, "canpii": CANPII, "tab": TAB,
    "pretendata": PRETENDATA, "tracer": TRACER, "privacy-filter": PRIVACY_FILTER,
    "cobuildx": COBUILDX, "fastino": FASTINO,
}
