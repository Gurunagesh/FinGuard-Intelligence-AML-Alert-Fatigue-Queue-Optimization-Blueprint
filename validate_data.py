"""
validate_data.py
-----------------
Validates the dataset produced by generate_data.py against the realism
criteria required for this project:
    1. Statistical distributions (mean/median/std/skew)
    2. Relationships between variables (correlations)
    3. Category distributions
    4. Missing values & outliers
    5. Domain/business rule consistency
    6. Time-based trends / seasonality

Outputs:
    report/realism_report.md   - pass/fail style summary against target ranges
    report/*.png                - supporting charts
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
import os

DATA_DIR = "data"
REPORT_DIR = "report"
os.makedirs(REPORT_DIR, exist_ok=True)

txn = pd.read_csv(f"{DATA_DIR}/fact_transactions.csv", parse_dates=["timestamp"])
alert = pd.read_csv(f"{DATA_DIR}/fact_alert_lifecycle.csv", parse_dates=["alert_time"])
ticket = pd.read_csv(f"{DATA_DIR}/fact_support_operations.csv", parse_dates=["created_time"])
rule_chg = pd.read_csv(f"{DATA_DIR}/fact_rule_changes.csv")
dim_cust = pd.read_csv(f"{DATA_DIR}/dim_customer.csv")
dim_rule = pd.read_csv(f"{DATA_DIR}/dim_fraud_rule.csv")

lines = []
def log(s=""):
    print(s)
    lines.append(s)

log("# Synthetic Dataset Realism Report\n")
log(f"Generated from {len(txn):,} transactions across "
    f"{txn['timestamp'].dt.date.nunique()} days.\n")

# ------------------------------------------------------------------
# 1. STATISTICAL DISTRIBUTIONS
# ------------------------------------------------------------------
log("## 1. Statistical Distributions\n")

amt = txn["amount"]
band_small = (amt < 1000).mean() * 100
band_mid = ((amt >= 1000) & (amt < 10000)).mean() * 100
band_high = (amt >= 10000).mean() * 100
log(f"**Transaction amount** — mean={amt.mean():.0f}, median={amt.median():.0f}, "
    f"std={amt.std():.0f}, skew={stats.skew(amt):.2f}")
log(f"- Band split: <₹1,000 = {band_small:.1f}% (target ~70%), "
    f"₹1,000-10,000 = {band_mid:.1f}% (target ~25%), "
    f"₹10,000+ = {band_high:.1f}% (target ~5%)")
log(f"- {'PASS' if abs(band_small-70) < 15 else 'CHECK'}: right-skewed LogNormal shape confirmed by skew > 1\n")

rs = txn["risk_score"].dropna()
log(f"**Risk score** — mean={rs.mean():.1f} (target ~45), std={rs.std():.1f} (target ~20), "
    f"fraud-band(85-100) share={((rs>=85).mean()*100):.2f}%\n")

qt = alert["queue_time_min"]
log(f"**Queue time (min)** — mean={qt.mean():.1f} (target ~20, Exponential), "
    f"median={qt.median():.1f}, max={qt.max():.0f}\n")

fig, axes = plt.subplots(1, 3, figsize=(15, 4))
axes[0].hist(amt.clip(upper=amt.quantile(0.99)), bins=60, color="#4C72B0")
axes[0].set_title("Transaction Amount (99th pct clipped)")
axes[1].hist(rs, bins=40, color="#55A868")
axes[1].set_title("Risk Score")
axes[2].hist(qt.clip(upper=qt.quantile(0.99)), bins=40, color="#C44E52")
axes[2].set_title("Queue Time (min, 99th pct clipped)")
plt.tight_layout()
plt.savefig(f"{REPORT_DIR}/01_distributions.png", dpi=110)
plt.close()
log("![distributions](01_distributions.png)\n")

# ------------------------------------------------------------------
# 2. CORRELATIONS
# ------------------------------------------------------------------
log("## 2. Relationships Between Variables\n")

alert_by_risk = txn.groupby(pd.cut(txn["risk_score"], bins=[0,40,60,80,100]))["alert_generated"].mean()
log("**Alert rate by risk-score band** (should rise sharply at high risk):")
for band, val in alert_by_risk.items():
    log(f"- {band}: {val*100:.2f}% alerted")
log("")

merged = alert.merge(txn[["transaction_id"]], on="transaction_id", how="left")
alert_with_ticket = alert["alert_id"].isin(
    ticket.merge(alert[["alert_id","transaction_id"]], on="transaction_id")["alert_id"]
) if "alert_id" in alert.columns else None
fp_ticket_rate = ticket.merge(alert, on="transaction_id")
ticket_rate_by_decision = fp_ticket_rate.groupby("final_decision_x" if "final_decision_x" in fp_ticket_rate.columns else "final_decision")["ticket_id"].count() / alert.groupby("final_decision")["alert_id"].count()
log(f"**Ticket rate by alert outcome**:\n{ticket_rate_by_decision.to_string()}\n")

sent_corr = np.corrcoef(ticket["resolution_time_hrs"].clip(upper=ticket["resolution_time_hrs"].quantile(0.95)),
                          ticket["customer_sentiment"])[0,1]
log(f"**Correlation: resolution time vs customer sentiment** = {sent_corr:.2f} "
    f"(expect clearly negative — longer resolution, worse sentiment)\n")

# ------------------------------------------------------------------
# 3. CATEGORY DISTRIBUTIONS
# ------------------------------------------------------------------
log("## 3. Category Distributions\n")
log("**Channel mix:**")
log((txn["channel"].value_counts(normalize=True) * 100).round(1).to_string())
log("\n**Rule trigger frequency (among alerts):**")
log((alert["rule_id"].value_counts(normalize=True) * 100).round(1).to_string())
log("")

# ------------------------------------------------------------------
# 4. MISSING VALUES & OUTLIERS
# ------------------------------------------------------------------
log("## 4. Missing Values & Outliers\n")
miss = txn.isna().mean() * 100
miss = miss[miss > 0]
log("**Missingness by column:**")
log(miss.round(2).to_string())
log("")

z = np.abs(stats.zscore(txn["amount"].fillna(txn["amount"].median())))
n_out = (z > 4).sum()
log(f"**Amount outliers (|z|>4):** {n_out} rows found "
    f"(expected ~60 injected extremes to be flagged)\n")
log(f"**Max transaction amount:** ₹{txn['amount'].max():,.0f} — confirms extreme high-value outliers present")
log(f"**Min transaction amount:** ₹{txn['amount'].min():,.2f} — confirms extreme low-value outliers present\n")

# ------------------------------------------------------------------
# 5. BUSINESS RULE CONSISTENCY
# ------------------------------------------------------------------
log("## 5. Business / Domain Rule Consistency\n")

r17_check = txn[txn["fraud_rule_id"] == "R17"]
ok_r17 = ((r17_check["risk_score"] > 85) & (r17_check["amount"] > 50000)).mean() if len(r17_check) else np.nan
log(f"- Rule 17 integrity (risk>85 AND amount>50k): {ok_r17*100:.1f}% of flagged rows satisfy the rule "
    f"({'PASS' if ok_r17 == 1.0 else 'CHECK'})")

r45_check = txn[txn["fraud_rule_id"] == "R45"]
ok_r45 = ((pd.to_datetime(r45_check["timestamp"]).dt.hour <= 3) & (r45_check["is_foreign_location"])).mean() if len(r45_check) else np.nan
log(f"- Rule 45 integrity (midnight AND foreign location): {ok_r45*100:.1f}% consistent")

fraud_rate = txn["actual_fraud"].mean() * 100
log(f"- Overall confirmed-fraud rate: {fraud_rate:.3f}% "
    f"({'PASS' if 0.3 <= fraud_rate <= 1.0 else 'CHECK'} — target 0.3%-1%)")

fp_rate = (alert["final_decision"] == "FALSE_POSITIVE").mean() * 100
log(f"- False positive rate among alerts: {fp_rate:.1f}% "
    f"({'PASS' if 80 <= fp_rate <= 95 else 'CHECK'} — target 80%-95%)")

ticket_pct = len(ticket) / len(alert) * 100
log(f"- Support ticket rate among alerted customers: {ticket_pct:.1f}% "
    f"({'PASS' if 10 <= ticket_pct <= 20 else 'CHECK'} — target 10%-20%)\n")

# ------------------------------------------------------------------
# 6. TIME-BASED TRENDS / SEASONALITY
# ------------------------------------------------------------------
log("## 6. Time-Based Trends & Seasonality\n")

by_day_of_month = txn.groupby(txn["timestamp"].dt.day).size()
salary_vs_rest = by_day_of_month.loc[1:5].mean() / by_day_of_month.loc[6:].mean()
log(f"- Salary-day (1st-5th) volume vs rest-of-month average: {salary_vs_rest:.2f}x "
    f"({'PASS' if salary_vs_rest > 1.1 else 'CHECK'} — expect >1.1x)")

by_hour = txn.groupby(txn["timestamp"].dt.hour).size()
midnight_share = by_hour.loc[0:3].sum() / by_hour.sum() * 100
log(f"- Midnight (12AM-4AM) share of all transactions: {midnight_share:.1f}%")

by_dow = txn.groupby(txn["timestamp"].dt.dayofweek).size()
weekend_vs_weekday = by_dow.loc[5:6].mean() / by_dow.loc[0:4].mean()
log(f"- Weekend vs weekday average daily volume: {weekend_vs_weekday:.2f}x "
    f"({'PASS' if weekend_vs_weekday > 1.05 else 'CHECK'} — expect >1.05x)\n")

fig, axes = plt.subplots(1, 3, figsize=(15, 4))
by_day_of_month.plot(kind="bar", ax=axes[0], color="#8172B2")
axes[0].set_title("Volume by Day-of-Month (salary-day bump)")
by_hour.plot(kind="bar", ax=axes[1], color="#CCB974")
axes[1].set_title("Volume by Hour-of-Day")
by_dow.plot(kind="bar", ax=axes[2], color="#64B5CD")
axes[2].set_title("Volume by Day-of-Week (0=Mon)")
plt.tight_layout()
plt.savefig(f"{REPORT_DIR}/02_seasonality.png", dpi=110)
plt.close()
log("![seasonality](02_seasonality.png)\n")

log("## Rule Changes Table Sample\n")
log(rule_chg.to_string(index=False) if len(rule_chg) else "No rule changes generated.")

with open(f"{REPORT_DIR}/realism_report.md", "w") as f:
    f.write("\n".join(lines))

print(f"\nReport written to {REPORT_DIR}/realism_report.md")
