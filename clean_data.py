"""
Data cleaning example for a data literacy course.

Reads messy_customers.csv, fixes common data problems step by step,
and writes clean_customers.csv.

Uses only Python's standard library (the csv module) -- no installs needed.

Run:  python3 clean_data.py

Teaching point: cleaning is not just "deleting bad rows". Every fix is
a decision, so this script keeps a log of what it changed and why,
and prints a before/after summary at the end.
"""

import csv
import statistics
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
INPUT_FILE = BASE / "messy_customers.csv"
OUTPUT_FILE = BASE / "clean_customers.csv"

# ---------------------------------------------------------------------------
# Small helper functions: one messy problem -> one clear rule
# ---------------------------------------------------------------------------


def parse_money(text):
    """
    '$2,500' -> 2500.0,  '85' -> 85.0
    Returns None if missing, not a number, or negative (a customer
    cannot have a negative income or spend a negative amount).
    """
    text = text.replace("$", "").replace(",", "").strip()
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    return value if value >= 0 else None


def parse_age(text):
    """
    '29' -> 29.  Anything that is not a whole number between 0 and 120
    (e.g. '-3', '150', 'twenty-eight', '') -> None (treated as missing).
    """
    try:
        value = int(float(text))  # int(float(...)) also accepts '29.0'
    except (ValueError, TypeError):
        return None
    return value if 0 <= value <= 120 else None


def parse_date(text):
    """
    Try the date formats we expect, return ISO format 'YYYY-MM-DD'.
    Returns None if no format matches (e.g. '2024-13-40').

    ASSUMPTION to discuss in class: '15/01/2024' is read as day/month/year.
    08/03/2024 would mean 8 March here -- but 8 August in US format.
    Date formats are a local convention, not a universal truth!
    """
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%b %d %Y", "%d %b %Y"):
        try:
            return datetime.strptime(text.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def standardize_gender(text):
    """'M', 'male', 'MALE' -> 'Male'.  'F', 'female' -> 'Female'."""
    mapping = {"m": "Male", "male": "Male", "f": "Female", "female": "Female"}
    return mapping.get(text.strip().lower(), text.strip().title())


def standardize_city(text):
    """'KL' and 'kuala lumpur' should mean the same city."""
    title = text.strip().title()
    return {"Kl": "Kuala Lumpur"}.get(title, title)


# ---------------------------------------------------------------------------
# Main cleaning steps
# ---------------------------------------------------------------------------


def main():
    log = []  # every decision we make, for the cleaning report

    # --- Step 0: load the raw CSV and look at it --------------------------
    with open(INPUT_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        raw_fieldnames = reader.fieldnames
        raw_rows = list(reader)

    print(f"Loaded {INPUT_FILE.name}: {len(raw_rows)} rows")
    print(f"Raw column names: {raw_fieldnames}\n")

    # --- Step 1: clean the column names -----------------------------------
    # ' Name ' -> 'name', 'Monthly_Income' -> 'monthly_income'
    fieldnames = [name.strip().lower() for name in raw_fieldnames]

    # --- Step 2: clean each row, field by field ---------------------------
    rows = []
    for raw in raw_rows:
        # Re-key the row with the cleaned column names, trim whitespace.
        row = {new: (raw[old] or "").strip()
               for old, new in zip(raw_fieldnames, fieldnames)}

        customer = row["customer_id"] or "(no id)"

        row["name"] = row["name"].title()
        row["city"] = standardize_city(row["city"])
        row["gender"] = standardize_gender(row["gender"])

        age = parse_age(row["age"])
        if age is None and row["age"]:
            log.append(f"{customer}: invalid age '{row['age']}' -> missing")
        row["age"] = age

        income = parse_money(row["monthly_income"])
        if income is None and row["monthly_income"]:
            log.append(f"{customer}: invalid income "
                       f"'{row['monthly_income']}' -> missing")
        row["monthly_income"] = income

        amount = parse_money(row["amount_spent"])
        if amount is None and row["amount_spent"]:
            log.append(f"{customer}: invalid amount "
                       f"'{row['amount_spent']}' -> missing")
        row["amount_spent"] = amount

        date = parse_date(row["purchase_date"])
        if date is None and row["purchase_date"]:
            log.append(f"{customer}: invalid date "
                       f"'{row['purchase_date']}' -> missing")
        row["purchase_date"] = date

        rows.append(row)

    # --- Step 3: remove duplicate rows -------------------------------------
    # Done AFTER standardising, so 'BOB LEE'/'male' and 'bob lee'/'MALE'
    # are recognised as the same customer.
    seen = set()
    unique_rows = []
    for row in rows:
        key = tuple(row[name] for name in fieldnames)
        if key in seen:
            log.append(f"{row['customer_id']}: duplicate row removed")
        else:
            seen.add(key)
            unique_rows.append(row)
    rows = unique_rows

    # --- Step 4: drop rows missing essential information -------------------
    # We cannot invent a customer name, a purchase date, or how much
    # they spent -- so those rows are dropped, and logged.
    kept_rows = []
    for row in rows:
        missing = [name for name in ("name", "purchase_date", "amount_spent")
                   if row[name] in (None, "")]
        if missing:
            log.append(f"{row['customer_id'] or '(no id)'}: row dropped, "
                       f"missing {', '.join(missing)}")
        else:
            kept_rows.append(row)
    rows = kept_rows

    # --- Step 5: fill the remaining gaps with the median -------------------
    # Age and income are *predictors*: filling them with the median of the
    # other customers keeps the row usable. (We do NOT do this for
    # amount_spent -- inventing how much someone spent would be making
    # up results.) Median is used instead of mean because it is not
    # pulled up/down by extreme values.
    for column in ("age", "monthly_income"):
        values = [row[column] for row in rows if row[column] is not None]
        median = statistics.median(values)
        filled = 0
        for row in rows:
            if row[column] is None:
                row[column] = median
                filled += 1
        log.append(f"Filled {filled} missing '{column}' value(s) "
                   f"with the median ({median})")

    # --- Step 6: write the clean CSV ---------------------------------------
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "customer_id": row["customer_id"],
                "name": row["name"],
                "city": row["city"],
                "gender": row["gender"],
                "age": int(row["age"]),
                "monthly_income": f"{row['monthly_income']:.2f}",
                "purchase_date": row["purchase_date"],
                "amount_spent": f"{row['amount_spent']:.2f}",
            })

    # --- Step 7: report -----------------------------------------------------
    print("Cleaning log (what was changed, and why):")
    for entry in log:
        print(f"  - {entry}")
    print()
    print(f"Before: {len(raw_rows)} rows")
    print(f"After:  {len(rows)} rows  ->  {OUTPUT_FILE.name}")
    print(f"Removed: {len(raw_rows) - len(rows)} row(s) "
          f"(duplicates / missing essential fields)")


if __name__ == "__main__":
    main()
