"""Writes the sets `mixed-pretendata` and `lookalikes-pretendata` with pretendata's command line.

    python3 -m bench.make.pretendata_sets

pretendata is run from its source folder with Node; `tsx` and `@faker-js/faker` 10.6.0 must be
in its `node_modules`. The text documents are kept as the program writes them. The tables are
put together here from its rows, with the header of a business export in place of its column
names, which would tell a tool which cells are controls.
"""
import csv
import io
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "external" / "pretendata"
OUT = ROOT / "data" / "pretendata"
PACKS = ("email", "ticket", "chat", "clinical", "log", "prompt")
DOCUMENTS = 300  # per pack
TEXT_SEED = 2026  # plus the place of the pack, so the packs do not repeat each other's people
TABLE_SEED = 2100  # plus the place of the layout
LOCALE = "en"  # English (US); pretendata has no Canadian locale
ROWS = 20  # per table
TABLES_PER_LAYOUT = 10

# pretendata's column id -> the header of the table.
HEADERS = {
    "firstName": "first_name", "lastName": "last_name", "email": "email", "phone": "phone",
    "dob": "date_of_birth", "zipCode": "zip", "city": "city", "ssn": "ssn", "usItin": "itin",
    "canadaSin": "sin", "ein": "ein", "npi": "npi", "creditCard": "card_number", "cvv": "cvv",
    "accountNumber": "account_number", "routingNumber": "routing_number",
    "passportNumber": "passport_number", "dlUS": "drivers_license",
    "driversLicense": "license_number", "mrn": "mrn", "healthInsuranceId": "insurance_id",
    "ipAddress": "ip_address", "macAddress": "mac_address", "vin": "vin", "imei": "imei",
    "employeeId": "employee_id",
    # The controls: nothing here is a detail of a person.
    "ssn_invalid": "reference_no", "canadaSin_invalid": "batch_id",
    "creditCard_invalid": "voucher_code", "creditCard_transposed": "receipt_no",
    "routingNumber_invalid": "ledger_code", "npi_invalid": "case_number",
    "vin_invalid": "part_serial", "imei_invalid": "asset_serial",
    "epochSeconds": "created_ts", "epochMillis": "updated_ms", "orderNumber": "order_number",
    "trackingNumber": "tracking_number", "skuCode": "sku",
}

# The kinds of table: every column is in at least one.
LAYOUTS = {
    "staff": ("employeeId", "firstName", "lastName", "email", "ssn", "dob", "epochSeconds",
              "orderNumber"),
    "customers": ("firstName", "lastName", "email", "phone", "city", "zipCode", "orderNumber",
                  "trackingNumber"),
    "bank": ("firstName", "lastName", "accountNumber", "routingNumber", "ssn",
             "routingNumber_invalid", "ssn_invalid", "epochMillis"),
    "payments": ("email", "creditCard", "cvv", "zipCode", "creditCard_invalid",
                 "creditCard_transposed", "orderNumber"),
    "canada": ("firstName", "lastName", "canadaSin", "phone", "city", "canadaSin_invalid",
               "epochSeconds"),
    "tax": ("firstName", "lastName", "usItin", "ein", "ssn", "ssn_invalid", "canadaSin_invalid",
            "skuCode"),
    "clinic": ("mrn", "healthInsuranceId", "firstName", "lastName", "dob", "npi", "npi_invalid",
               "epochMillis"),
    "travel": ("lastName", "passportNumber", "dlUS", "driversLicense", "dob", "trackingNumber",
               "ssn_invalid"),
    "devices": ("email", "ipAddress", "macAddress", "imei", "imei_invalid", "epochSeconds",
                "skuCode"),
    "fleet": ("driversLicense", "vin", "vin_invalid", "phone", "city", "trackingNumber",
              "skuCode"),
}


def table_text(columns, headers: dict, rows: list[dict]) -> tuple[str, list[dict]]:
    """A header line and the rows as CSV text, with the place of every cell's value in it."""
    text = ",".join(_field(headers[c]) for c in columns) + "\n"
    cells = []
    for row in rows:
        for number, column in enumerate(columns):
            if number:
                text += ","
            value = str(row[column])
            field = _field(value)
            quoted = field != value
            start = len(text) + quoted
            cells.append({"start": start, "end": start + len(field) - 2 * quoted,
                          "column": column})
            text += field
        text += "\n"
    return text, cells


def _field(value: str) -> str:
    """One CSV field, quoted where it must be."""
    out = io.StringIO()
    csv.writer(out, lineterminator="").writerow([value])
    return out.getvalue() if value else ""


def tables(generate) -> list[dict]:
    """All tables; `generate` gives the rows of some columns for a count and a seed."""
    made = []
    for place, (layout, columns) in enumerate(LAYOUTS.items()):
        rows = generate(columns, ROWS * TABLES_PER_LAYOUT, TABLE_SEED + place)
        for number in range(TABLES_PER_LAYOUT):
            text, cells = table_text(columns, HEADERS, rows[number * ROWS:(number + 1) * ROWS])
            made.append({"id": f"pretendata-{layout}-{number}", "layout": layout, "text": text,
                         "cells": cells})
    return made


def _run(*arguments) -> str:
    command = [str(SOURCE / "node_modules" / ".bin" / "tsx"), "bin/pretendata.ts", *arguments,
               "--locale", LOCALE]
    return subprocess.run(command, cwd=SOURCE, capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


def _rows(columns, count: int, seed: int) -> list[dict]:
    out = _run("--columns", ",".join(columns), "--rows", str(count), "--seed", str(seed),
               "--format", "ndjson")
    rows = [json.loads(line) for line in out.split("\n") if line]
    if len(rows) != count or set(rows[0]) != set(columns):
        raise RuntimeError(f"pretendata gave other rows than asked for: {sorted(rows[0])}")
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for place, pack in enumerate(PACKS):
        out = _run("text", "--pack", pack, "--count", str(DOCUMENTS), "--seed",
                   str(TEXT_SEED + place))
        (OUT / f"text-{pack}.ndjson").write_text(out, encoding="utf-8")
    made = tables(_rows)
    (OUT / "tables.jsonl").write_text(
        "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in made), encoding="utf-8")
    print(f"{OUT}: {len(PACKS)} text files, {len(made)} tables")


if __name__ == "__main__":
    main()
