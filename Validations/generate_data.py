"""
generate_data.py
-----------------
Reusable synthetic data generator for the "Risk Operations Optimization Engine"
project (Digital Banking Fraud / Alert-Fatigue Analytics).

Produces a 7-table star schema:
    dim_customer, dim_analyst, dim_fraud_rule
    fact_transactions, fact_alert_lifecycle,
    fact_support_operations, fact_rule_changes

Design principles followed (do not change without re-reading the notes):
  - Tables are generated in causal order: a transaction can only produce an
    alert if its risk score crosses a rule threshold; an alert can only
    produce a support ticket if it existed; etc. No table is independently
    randomised.
  - Distributions are chosen to match real-world banking behaviour
    (LogNormal amounts, Normal risk scores, Exponential queue times).
  - Missingness, outliers, and seasonality are injected deliberately (not
    left to chance) so validate_data.py can check that they exist.

Run:  python generate_data.py
Config (scale, seed, date range) is all at the top of this file.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import os

# ----------------------------------------------------------------------
# CONFIG  (change these to rescale the whole dataset)
# ----------------------------------------------------------------------
SEED = 42
N_CUSTOMERS = 25_000
N_TRANSACTIONS = 500_000
N_ANALYSTS = 50
N_MERCHANTS = 2_000
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2024, 12, 31)
OUT_DIR = "data"

rng = np.random.default_rng(SEED)
N_DAYS = (END_DATE - START_DATE).days + 1

os.makedirs(OUT_DIR, exist_ok=True)

CITIES = ["Hyderabad", "Mumbai", "Delhi", "Bengaluru", "Chennai", "Pune",
          "Kolkata", "Ahmedabad", "Jaipur", "Lucknow"]
CHANNELS = ["POS", "ONLINE", "UPI", "ATM", "MOBILE_APP"]
DEVICE_TYPES = ["ANDROID", "IOS", "WEB", "POS_TERMINAL", "ATM_TERMINAL"]
SEGMENTS = ["Mass", "Premium", "Wealth", "Student", "Senior"]
OCCUPATIONS = ["Salaried", "Self-Employed", "Business Owner", "Student", "Retired"]

# Festival day-of-year ranges for 2024 (approx, for seasonality realism)
FESTIVAL_DOY = list(range(75, 79)) + list(range(298, 306)) + list(range(359, 365))  # Holi, Diwali window, year-end

print("=== STEP 1/7: dim_customer ===")
customer_ids = [f"C{str(i).zfill(6)}" for i in range(1, N_CUSTOMERS + 1)]
join_days_ago = rng.integers(30, 3000, N_CUSTOMERS)
dim_customer = pd.DataFrame({
    "customer_id": customer_ids,
    "age": rng.integers(18, 75, N_CUSTOMERS),
    "segment": rng.choice(SEGMENTS, N_CUSTOMERS, p=[0.55, 0.20, 0.05, 0.12, 0.08]),
    "city": rng.choice(CITIES, N_CUSTOMERS),
    "occupation": rng.choice(OCCUPATIONS, N_CUSTOMERS, p=[0.5, 0.2, 0.1, 0.12, 0.08]),
    "join_date": [START_DATE - timedelta(days=int(d)) for d in join_days_ago],
})
# risk_profile correlated with segment (Wealth/Premium slightly higher avg txn -> slightly higher baseline risk exposure)
seg_risk_base = dim_customer["segment"].map({"Mass": 0, "Premium": 3, "Wealth": 5, "Student": -2, "Senior": -1})
dim_customer["risk_profile"] = np.clip(rng.normal(30, 12, N_CUSTOMERS) + seg_risk_base, 0, 100).round(1)
dim_customer.to_csv(f"{OUT_DIR}/dim_customer.csv", index=False)
print(f"  {len(dim_customer):,} customers")

print("=== STEP 2/7: dim_analyst ===")
analyst_ids = [f"ANL{str(i).zfill(3)}" for i in range(1, N_ANALYSTS + 1)]
experience = rng.choice(["Junior", "Mid", "Senior"], N_ANALYSTS, p=[0.4, 0.4, 0.2])
cases_per_day = pd.Series(experience).map({"Junior": 20, "Mid": 35, "Senior": 50}).values
dim_analyst = pd.DataFrame({
    "analyst_id": analyst_ids,
    "shift": rng.choice(["Morning", "Evening", "Night"], N_ANALYSTS, p=[0.4, 0.4, 0.2]),
    "experience_level": experience,
    "team": rng.choice(["Team-A", "Team-B", "Team-C"], N_ANALYSTS),
    "cases_per_day_capacity": cases_per_day,
})
dim_analyst.to_csv(f"{OUT_DIR}/dim_analyst.csv", index=False)
print(f"  {len(dim_analyst):,} analysts")

print("=== STEP 3/7: dim_fraud_rule ===")
dim_fraud_rule = pd.DataFrame([
    {"rule_id": "R17", "rule_name": "High Risk + High Amount", "rule_category": "Threshold",
     "base_threshold": 85, "description": "Risk score > 85 AND amount > 50,000"},
    {"rule_id": "R22", "rule_name": "Velocity Breach", "rule_category": "Velocity",
     "base_threshold": 5, "description": "5+ transactions within 3 minutes"},
    {"rule_id": "R31", "rule_name": "New Device High Amount", "rule_category": "Device",
     "base_threshold": 20000, "description": "New/unrecognised device AND amount > 20,000"},
    {"rule_id": "R45", "rule_name": "Midnight Foreign Location", "rule_category": "Geo-Time",
     "base_threshold": 0, "description": "Transaction between 12AM-4AM AND foreign/unusual location"},
])
dim_fraud_rule.to_csv(f"{OUT_DIR}/dim_fraud_rule.csv", index=False)
print(f"  {len(dim_fraud_rule)} rules")

print("=== STEP 4/7: fact_transactions ===")
N = N_TRANSACTIONS

# --- Seasonal day sampling ---
day_weights = np.ones(N_DAYS)
for d in range(N_DAYS):
    date = START_DATE + timedelta(days=d)
    if date.day <= 5:
        day_weights[d] *= 1.5          # salary days
    if date.weekday() >= 5:
        day_weights[d] *= 1.2          # weekend shopping bump
    if d in FESTIVAL_DOY:
        day_weights[d] *= 1.8          # festival bump
day_weights /= day_weights.sum()
day_idx = rng.choice(N_DAYS, size=N, p=day_weights)

# --- Hour-of-day sampling (business hours peak, small midnight tail) ---
hour_weights = np.array([
    2.5, 2.0, 1.5, 1.2,      # 0-3 (midnight fraud tail)
    0.8, 0.8, 1.0, 2.0,      # 4-7
    4.0, 5.5, 6.0, 6.5,      # 8-11
    6.5, 6.0, 5.5, 5.5,      # 12-15
    6.0, 6.5, 6.0, 5.0,      # 16-19
    4.0, 3.5, 3.0, 2.8       # 20-23
])
hour_weights = hour_weights / hour_weights.sum()
hour_idx = rng.choice(24, size=N, p=hour_weights)
minute_idx = rng.integers(0, 60, N)
second_idx = rng.integers(0, 60, N)

timestamps = pd.to_datetime(START_DATE) + pd.to_timedelta(day_idx, unit="D") \
    + pd.to_timedelta(hour_idx, unit="h") + pd.to_timedelta(minute_idx, unit="m") \
    + pd.to_timedelta(second_idx, unit="s")

is_midnight = (hour_idx >= 0) & (hour_idx <= 3)

# --- Amount: LogNormal, calibrated so ~70% < 1000, ~25% 1000-10000, ~5% >10000 ---
amount = rng.lognormal(mean=6.2, sigma=1.15, size=N)
amount = np.round(amount, 2)

# --- customer / merchant assignment ---
txn_customer = rng.choice(customer_ids, N)
merchant_ids = [f"M{str(i).zfill(5)}" for i in range(1, N_MERCHANTS + 1)]
txn_merchant = rng.choice(merchant_ids, N)

channel = rng.choice(CHANNELS, N, p=[0.20, 0.30, 0.30, 0.10, 0.10])
device_type = rng.choice(DEVICE_TYPES, N)
city = rng.choice(CITIES, N)

# device_is_new: ~5% baseline, higher for ONLINE/MOBILE_APP
device_new_prob = np.where(np.isin(channel, ["ONLINE", "MOBILE_APP"]), 0.08, 0.03)
device_is_new = rng.random(N) < device_new_prob

# foreign/unusual location flag: ~3% baseline, 3x more likely at midnight
foreign_prob = np.where(is_midnight, 0.09, 0.03)
is_foreign_location = rng.random(N) < foreign_prob

# --- velocity breach flag (simulates Rule 22 bursts): small % of ONLINE/UPI txns ---
velocity_prob = np.where(np.isin(channel, ["ONLINE", "UPI"]), 0.006, 0.0005)
velocity_breach = rng.random(N) < velocity_prob

# --- Risk score: Normal(45, 20) + correlated adjustments, clipped 0-100 ---
risk_score = rng.normal(45, 20, N)
risk_score += np.where(is_midnight, 15, 0)
risk_score += np.where(device_is_new, 20, 0)
risk_score += np.where(amount > 50000, 10, 0)
risk_score += np.where(is_foreign_location, 25, 0)
risk_score += np.where(velocity_breach, 30, 0)
risk_score = np.clip(risk_score, 0, 100).round(1)

# --- Rule triggers (business rules from the design doc) ---
r17 = (risk_score > 85) & (amount > 50000)
r22 = velocity_breach
r31 = device_is_new & (amount > 20000)
r45 = is_midnight & is_foreign_location

fraud_rule_id = np.where(r17, "R17",
                  np.where(r22, "R22",
                  np.where(r31, "R31",
                  np.where(r45, "R45", None))))
alert_generated = fraud_rule_id != None  # noqa: E711

# --- Ground-truth fraud label: probability rises steeply with risk score,
#     rescaled so the OVERALL fraud rate lands in the realistic 0.3-1% band ---
raw_p = 1 / (1 + np.exp(-(risk_score - 96) / 3))
fraud_p = raw_p * 0.55  # calibration constant tuned so overall rate ~0.5-0.8%
actual_fraud = rng.random(N) < fraud_p

transaction_status = np.where(actual_fraud, "BLOCKED",
                       np.where(alert_generated, "HELD_FOR_REVIEW", "COMPLETED"))

fact_transactions = pd.DataFrame({
    "transaction_id": [f"TX{str(i).zfill(8)}" for i in range(1, N + 1)],
    "timestamp": timestamps,
    "customer_id": txn_customer,
    "merchant_id": txn_merchant,
    "amount": amount,
    "channel": channel,
    "city": city,
    "device_type": device_type,
    "device_is_new": device_is_new,
    "is_foreign_location": is_foreign_location,
    "transaction_status": transaction_status,
    "risk_score": risk_score,
    "fraud_rule_id": fraud_rule_id,
    "alert_generated": alert_generated,
    "actual_fraud": actual_fraud,
})
fact_transactions["alert_id"] = None
alert_mask = fact_transactions["alert_generated"].values
n_alerts = alert_mask.sum()
fact_transactions.loc[alert_mask, "alert_id"] = [f"A{str(i).zfill(7)}" for i in range(1, n_alerts + 1)]

# --- Inject missingness (~1.5%) into a few columns ---
for col, pct in [("city", 0.015), ("device_type", 0.012), ("risk_score", 0.006)]:
    mask = rng.random(N) < pct
    fact_transactions.loc[mask, col] = np.nan

# --- Inject explicit outliers ---
outlier_idx = rng.choice(N, size=60, replace=False)
fact_transactions.loc[outlier_idx[:40], "amount"] = rng.uniform(2_000_000, 5_000_000, 40).round(2)
fact_transactions.loc[outlier_idx[40:], "amount"] = rng.uniform(1, 9, 20).round(2)

fact_transactions.to_csv(f"{OUT_DIR}/fact_transactions.csv", index=False)
print(f"  {len(fact_transactions):,} transactions | {n_alerts:,} alerts "
      f"({n_alerts/N*100:.2f}%) | {actual_fraud.sum():,} confirmed fraud "
      f"({actual_fraud.sum()/N*100:.3f}%)")

print("=== STEP 5/7: fact_alert_lifecycle ===")
alerts_df = fact_transactions.loc[alert_mask, ["alert_id", "transaction_id", "fraud_rule_id",
                                                "timestamp", "actual_fraud"]].reset_index(drop=True)
n_a = len(alerts_df)

assigned_analyst = rng.choice(dim_analyst["analyst_id"], n_a)
analyst_exp_map = dim_analyst.set_index("analyst_id")["experience_level"].to_dict()
assigned_exp = pd.Series(assigned_analyst).map(analyst_exp_map).values

queue_time = rng.exponential(scale=20, size=n_a)  # mean 20 min
# investigation time: junior slower, senior faster
inv_base = pd.Series(assigned_exp).map({"Junior": 25, "Mid": 15, "Senior": 9}).values
investigation_time = rng.exponential(scale=inv_base)

sla_breached = (queue_time + investigation_time) > 60

# decision: mostly matches ground truth, with ~3% analyst error either way
error = rng.random(n_a) < 0.03
final_decision = np.where(alerts_df["actual_fraud"].values ^ error, "FRAUD_CONFIRMED", "FALSE_POSITIVE")

fact_alert_lifecycle = pd.DataFrame({
    "alert_id": alerts_df["alert_id"],
    "transaction_id": alerts_df["transaction_id"],
    "rule_id": alerts_df["fraud_rule_id"],
    "alert_time": alerts_df["timestamp"],
    "analyst_id": assigned_analyst,
    "queue_time_min": queue_time.round(1),
    "investigation_time_min": investigation_time.round(1),
    "case_status": "CLOSED",
    "final_decision": final_decision,
    "sla_breached": sla_breached,
})
# a few extreme queue-time outliers (system backlog days)
out_idx = rng.choice(n_a, size=min(30, n_a), replace=False)
fact_alert_lifecycle.loc[out_idx, "queue_time_min"] = rng.uniform(300, 600, len(out_idx)).round(1)

fact_alert_lifecycle.to_csv(f"{OUT_DIR}/fact_alert_lifecycle.csv", index=False)
fp_rate = (fact_alert_lifecycle["final_decision"] == "FALSE_POSITIVE").mean()
print(f"  {n_a:,} alerts processed | FP rate {fp_rate*100:.1f}% | "
      f"SLA breach rate {fact_alert_lifecycle['sla_breached'].mean()*100:.1f}%")

print("=== STEP 6/7: fact_support_operations ===")
# 10-20% of alerted transactions generate a ticket; more likely if FALSE_POSITIVE (customer annoyed)
ticket_prob = np.where(fact_alert_lifecycle["final_decision"] == "FALSE_POSITIVE", 0.18, 0.10)
ticket_mask = rng.random(n_a) < ticket_prob
tickets_src = fact_alert_lifecycle.loc[ticket_mask].reset_index(drop=True)
n_t = len(tickets_src)

txn_customer_map = fact_transactions.set_index("transaction_id")["customer_id"].to_dict()
issue_type = np.where(tickets_src["final_decision"] == "FALSE_POSITIVE",
                       rng.choice(["Payment Blocked", "Account Frozen", "Delay Complaint"], n_t),
                       "Fraud Dispute")

resolution_hours = rng.lognormal(mean=1.5, sigma=0.9, size=n_t)  # hours
escalation_level = np.where(resolution_hours > 24, rng.integers(2, 4, n_t), 1)
# sentiment worsens with resolution time
sentiment_score = np.clip(5 - resolution_hours / 10 + rng.normal(0, 0.7, n_t), 1, 5).round(1)

fact_support_operations = pd.DataFrame({
    "ticket_id": [f"ST{str(i).zfill(6)}" for i in range(1, n_t + 1)],
    "customer_id": [txn_customer_map[t] for t in tickets_src["transaction_id"]],
    "transaction_id": tickets_src["transaction_id"],
    "issue_type": issue_type,
    "created_time": tickets_src["alert_time"] + pd.to_timedelta(tickets_src["queue_time_min"], unit="m"),
    "resolution_time_hrs": resolution_hours.round(2),
    "escalation_level": escalation_level,
    "customer_sentiment": sentiment_score,
})
# outlier: a handful of tickets stuck unresolved for weeks
out_idx = rng.choice(n_t, size=min(15, n_t), replace=False)
fact_support_operations.loc[out_idx, "resolution_time_hrs"] = rng.uniform(400, 720, len(out_idx)).round(2)

fact_support_operations.to_csv(f"{OUT_DIR}/fact_support_operations.csv", index=False)
print(f"  {n_t:,} support tickets ({n_t/n_a*100:.1f}% of alerts)")

print("=== STEP 7/7: fact_rule_changes ===")
# Quarterly-ish reviews per rule: if that period's FP rate for the rule is high, tighten threshold
records = []
change_id = 1
review_months = [3, 6, 9, 12]
rule_current_threshold = dim_fraud_rule.set_index("rule_id")["base_threshold"].to_dict()
alt_fal = fact_alert_lifecycle.copy()
alt_fal["month"] = pd.to_datetime(alt_fal["alert_time"]).dt.month

for rule_id in dim_fraud_rule["rule_id"]:
    for m in review_months:
        subset = alt_fal[(alt_fal["rule_id"] == rule_id) & (alt_fal["month"] <= m) & (alt_fal["month"] > m - 3)]
        if len(subset) < 8:
            continue
        fp_rate_r = (subset["final_decision"] == "FALSE_POSITIVE").mean()
        old_t = rule_current_threshold[rule_id]
        if fp_rate_r > 0.85:
            new_t = old_t * 1.05
            reason = f"FP rate {fp_rate_r*100:.1f}% too high; tightening threshold"
        elif fp_rate_r < 0.80:
            new_t = old_t * 0.97
            reason = f"FP rate {fp_rate_r*100:.1f}% acceptable; slightly relaxing to reduce alert fatigue"
        else:
            new_t = old_t
            reason = f"FP rate {fp_rate_r*100:.1f}% within target band; threshold reviewed, no change"
        records.append({
            "change_id": f"RC{str(change_id).zfill(4)}",
            "rule_id": rule_id,
            "old_threshold": round(old_t, 2),
            "new_threshold": round(new_t, 2),
            "changed_at": datetime(2024, m, 28),
            "approved_by": rng.choice(["Risk-Committee", "Head-of-Risk", "Compliance-Lead"]),
            "reason": reason,
        })
        rule_current_threshold[rule_id] = new_t
        change_id += 1

fact_rule_changes = pd.DataFrame(records)
fact_rule_changes.to_csv(f"{OUT_DIR}/fact_rule_changes.csv", index=False)
print(f"  {len(fact_rule_changes)} rule-change events")

print("\nAll 7 tables written to ./data/")
