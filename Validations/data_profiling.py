"""
data_profiling.py  (Day 3 sprint)
-----------------------------------
Systematic profile of every file in data/:
  1. Row and column counts per file
  2. Data types per column
  3. Missing-value counts/percentages per column
  4. Duplicate checks on the columns that SHOULD be unique per file
     (transaction_id, customer_id, alert_id, etc.)

Writes report/day3_data_profile_report.md
"""

import pandas as pd
import os

DATA_DIR = "data"
REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

# For each file: which column(s) SHOULD be unique (its grain / key).
# This is domain knowledge from the schema design -- not guessed.
FILES = {
    "dim_customer.csv":            {"keys": ["customer_id"]},
    "dim_analyst.csv":              {"keys": ["analyst_id"]},
    "dim_fraud_rule.csv":           {"keys": ["rule_id"]},
    "fact_transactions.csv":        {"keys": ["transaction_id"]},
    "fact_alert_lifecycle.csv":     {"keys": ["alert_id", "transaction_id"]},
    "fact_support_operations.csv":  {"keys": ["ticket_id", "transaction_id"]},
    "fact_rule_changes.csv":        {"keys": ["change_id"]},
    "flat_master_sanity_check.csv": {"keys": ["transaction_id"]},
}

lines = []
def log(s=""):
    print(s)
    lines.append(s)

log("# Day 3 Data Profiling Report\n")

for fname, meta in FILES.items():
    path = f"{DATA_DIR}/{fname}"
    df = pd.read_csv(path, low_memory=False)

    log(f"## {fname}")
    log("")

    # --- 1. Row / column counts ---
    log(f"- **Rows:** {len(df):,}")
    log(f"- **Columns:** {len(df.columns)}")
    log("")

    # --- 2 & 3. Dtypes + missing values, combined into one table ---
    log("| Column | Dtype | Missing (n) | Missing (%) |")
    log("|---|---|---|---|")
    for col in df.columns:
        n_missing = df[col].isna().sum()
        pct_missing = n_missing / len(df) * 100
        log(f"| {col} | {df[col].dtype} | {n_missing:,} | {pct_missing:.2f}% |")
    log("")

    # --- 4. Duplicate check on the expected key column(s) ---
    log("**Duplicate check (expected key columns):**")
    for key in meta["keys"]:
        if key not in df.columns:
            log(f"- `{key}`: column not found in this file")
            continue
        n_dupe = df[key].duplicated().sum()
        status = "PASS (no duplicates)" if n_dupe == 0 else f"FAIL -- {n_dupe:,} duplicate values found"
        log(f"- `{key}`: {status}")

    # Full-row duplicate check too (different from key duplication)
    n_full_dupe = df.duplicated().sum()
    log(f"- Fully duplicated rows (every column identical): {n_full_dupe:,}")
    log("")
    log("---\n")

with open(f"{REPORT_DIR}/day3_data_profile_report.md", "w") as f:
    f.write("\n".join(lines))

print(f"\nProfile written to {REPORT_DIR}/day3_data_profile_report.md")
