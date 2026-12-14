# Data Cleaning with a CSV File — Teaching Example

A small, classroom-ready example for a data literacy course. Students open one
messy CSV, spot what's wrong, then run a short Python script that fixes it —
step by step, with a log explaining every decision.

**No libraries to install.** The script uses only Python's built-in `csv`
module, so it runs anywhere Python 3 runs.

## Files

| File | What it is |
|---|---|
| `messy_customers.csv` | The "dirty" data — 13 rows, with deliberate problems (see answer key below) |
| `clean_data.py` | The cleaning script (≈200 lines, heavily commented for teaching) |
| `clean_customers.csv` | The output the script produces — 9 clean rows |

## Run it

```bash
python3 clean_data.py
```

## Suggested classroom flow (≈15 minutes)

1. **Spot the problems first (5 min).** Open `messy_customers.csv` in a
   spreadsheet or text editor. Ask: *"What would go wrong if we averaged
   the Age column right now?"* Let students list problems before seeing code.
2. **Run the script (2 min).** Point out the printed *cleaning log* — every
   fix is recorded, nothing is silently deleted.
3. **Compare before/after (3 min).** Open `clean_customers.csv` side by side
   with the messy file. Same customers, now consistent.
4. **Discuss the decisions (5 min).** Use the questions below — the point of
   the lesson is that cleaning involves *judgement*, not just code.

## The six problems — and the rule for each

| # | Problem | Example in the data | Cleaning rule | Why / trade-off |
|---|---|---|---|---|
| 1 | Inconsistent text | `BOB LEE`, `bob lee`, `  alice tan  `, `KL` vs `Kuala Lumpur`, `M` / `male` / `MALE` | Trim whitespace, standardise case, map abbreviations (`KL → Kuala Lumpur`, `M → Male`) | The same thing must be written the same way, or counts and groupings break |
| 2 | Numbers stored as text | `$2,500`, `$4,100.00` | Strip `$` and `,`, convert to a number | A spreadsheet/Python reads `$2,500` as *text*, not a number — averages fail |
| 3 | Impossible values | Age `-3`, age `150`, income `-500` | Treat as *missing*, then fill (see #5) | Clearly impossible ≠ merely unusual; the value can't be trusted |
| 4 | Mixed date formats | `2024-01-15`, `15/01/2024`, `Jan 20 2024`, `2024-13-40` | Parse each known format → ISO `YYYY-MM-DD`; unparseable → missing | One format makes sorting/comparing dates reliable. **Assumption:** `08/03/2024` = 8 March (day/month/year) — in US format it would be 8 August! |
| 5 | Missing values | Blank age (C003), blank income (C007) | Fill age/income gaps with the **median** of the other rows | Median (not mean) isn't pulled by extreme values; keeps the row usable for analysis |
| 6 | Rows we cannot fix | Duplicate customer C002, no name (C009), invalid date (C010), no amount spent (C011) | **Drop the row — and log it** | We must not invent a purchase amount: that would be fabricating results |

**Key principle to stress:** *keep the original file untouched, clean a copy,
and keep a log.* That is what makes cleaning reproducible and defensible.

## Answer key — what's wrong in each row

| Row | Problem |
|---|---|
| C001 | Extra spaces, lowercase name/city, `F`, income as `$2,500` text |
| C002 | Uppercase name, `male`, date as `15/01/2024`, amount `$85.00` |
| C003 | `KL` abbreviation, `M`, **blank age**, date as `Jan 20 2024` |
| C004 | Extra spaces, `female`, income `$4,100.00` |
| C002 (again) | **Duplicate** — only looks different (`bob lee`, `MALE`) *before* standardising; this is why de-duplication happens after step 1 fixes |
| C005 | Age `-3` (impossible) |
| C006 | Age `150` (impossible), `KL` |
| C007 | **Blank income** |
| C008 | Income `-500` (negative = invalid) |
| C009 | **Blank name** → row dropped |
| C010 | **Invalid date** `2024-13-40` → row dropped |
| C011 | **Blank amount spent** → row dropped |
| C012 | (The "control" row — only `$` formatting to fix) |

Result: **13 rows in → 9 rows out.** 1 duplicate and 3 unfixable rows removed;
3 ages and 2 incomes filled with the median (age 36, income 3100) — all logged.

## Discussion questions for students

1. Why fill missing *age* with the median, but drop a row with missing
   *amount spent* instead of filling that too? What's the difference?
2. Is age `150` "missing", or could it be a real (if unusual) value? Where
   would you draw the line — and who decides?
3. The script assumes `08/03/2024` is 8 March. How could that assumption
   silently corrupt an analysis? How would you check which convention a
   dataset uses?
4. We dropped 4 of 13 rows (31%). Could dropping rows bias the results?
   (e.g. what if missing amounts mostly happen for expensive purchases?)
5. Why is median better than mean for filling income here?

## Extension exercises

1. **Add a new column** `age_group` (`Under 30`, `30–44`, `45+`) to the clean
   output.
2. **Find the average spend per city** in the clean data (with the stdlib
   `csv` module this is a small `collections.defaultdict` exercise; with
   pandas it's one `groupby` line — see below).
3. **Break it on purpose:** delete the date-parsing fallback for one format
   and see what the log reports. Which customers disappear, and was that fair?
4. **Re-clean differently:** fill missing values with the mean instead of the
   median. How do the results change?

## Next lesson preview: the same ideas in pandas

Once students understand the *steps*, the pandas equivalents are one-liners.
This snippet is illustrative (requires `pip install pandas`):

```python
import pandas as pd

df = pd.read_csv("messy_customers.csv")
df.columns = df.columns.str.strip().str.lower()
df["name"] = df["name"].str.strip().str.title()
df["city"] = df["city"].str.strip().str.title().replace(
    {"Kl": "Kuala Lumpur"})
df["gender"] = df["gender"].str.lower().map(
    {"m": "Male", "male": "Male", "f": "Female", "female": "Female"})
df["age"] = pd.to_numeric(df["age"], errors="coerce")
df.loc[~df["age"].between(0, 120), "age"] = None
for col in ("monthly_income", "amount_spent"):
    cleaned = df[col].astype(str).str.replace(r"[$,]", "", regex=True)
    df[col] = pd.to_numeric(cleaned, errors="coerce")
    df.loc[df[col] < 0, col] = None  # negative money cannot be real
# Parse ISO dates first, then day-first dates for the rest.
# (Applying dayfirst=True to everything would silently turn
#  2024-02-01 into 2 January! Keep the raw strings in a separate
#  variable -- once the column is overwritten, the masked rows
#  are already NaT and the original text is gone.)
raw_dates = df["purchase_date"]
df["purchase_date"] = pd.to_datetime(raw_dates, format="%Y-%m-%d",
                                     errors="coerce")
mask = df["purchase_date"].isna()
df.loc[mask, "purchase_date"] = pd.to_datetime(
    raw_dates[mask], format="mixed", dayfirst=True, errors="coerce")
df = df.drop_duplicates().dropna(subset=["name", "purchase_date",
                                         "amount_spent"])
df[["age", "monthly_income"]] = df[["age", "monthly_income"]].fillna(
    df[["age", "monthly_income"]].median())
```
