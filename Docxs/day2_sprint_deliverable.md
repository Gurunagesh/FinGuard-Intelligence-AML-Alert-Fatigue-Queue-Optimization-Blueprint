# Day 2 Sprint Deliverable — Risk Operations Optimization Engine

---

## 1. Problem Restatement

**One-sentence vision:**
> The Risk Operations Optimization Engine is a decision-analytics platform that
> investigates how the fraud-prevention system *itself* impacts customers,
> analysts, and business operations — by measuring false positives, alert
> fatigue, and organizational efficiency inside a simulated digital banking
> ecosystem.

**The real problem (not the obvious one):**
The bank is not primarily suffering from fraud. It is suffering from the
*cost of catching* fraud — a large share of alerts turn out to be false
positives, which drains analyst time, delays legitimate customers, and
generates complaints. The project's job is to quantify that cost and
recommend where to intervene (which rule, which team, which threshold).

**Decision chain being studied:**
```
Transaction → Risk Score → Alert → Queue → Investigation → Decision
→ Customer Impact → Support Ticket → Rule Change → (loop)
```

---

## 2. Success Metrics (Top 10 KPIs)

These are the KPIs the final dashboard must be able to answer. Current
baseline values are from the validated synthetic dataset (Day 1 output),
shown so you know what "normal" looks like before you start slicing by
segment/rule/analyst.

| # | KPI | Definition | Current Baseline |
|---|---|---|---|
| 1 | False Positive Rate | % of alerts that turn out NOT to be fraud | 80.6% |
| 2 | Alert Precision | % of alerts that ARE confirmed fraud (1 − FP rate) | 19.4% |
| 3 | Avg Investigation Time | Mean minutes an analyst spends per case | ~15 min (varies by experience) |
| 4 | SLA Compliance | % of alerts resolved within the 60-min SLA | 81.4% (18.6% breach) |
| 5 | Queue Backlog | Avg / max minutes an alert waits before pickup | mean ~20 min, max 600 min (outliers) |
| 6 | Customer Friction Index | Support tickets ÷ alerted customers | 16.6% |
| 7 | Revenue Leakage | ₹ value blocked from legitimate customers (false positives) + investigation/support cost | to be computed |
| 8 | Analyst Productivity | Cases closed per analyst per day vs. capacity | capacity: Junior 20 / Mid 35 / Senior 50 |
| 9 | Rule Effectiveness | FP rate and volume contribution per rule (R17/R22/R31/R45) | R45 & R22 currently dominate alert volume |
| 10 | Support Ticket Rate | % of alerted transactions that generate a complaint | 16.6% |

**Definition of success for the project overall:** the dashboard should let a
"Head of Risk Operations" persona identify, within a few clicks, *which
rule* is causing the most customer friction and *whether tightening or
loosening it* would help — backed by the numbers above.

---

## 3. Dataset File Enumeration

| File | Rows | Size | Grain (1 row =) | Purpose |
|---|---|---|---|---|
| `dim_customer.csv` | 25,000 | 1.3 MB | 1 customer | Customer reference data |
| `dim_analyst.csv` | 50 | 4 KB | 1 analyst | Analyst reference data |
| `dim_fraud_rule.csv` | 4 | 4 KB | 1 rule | Rule reference data |
| `fact_transactions.csv` | 500,000 | 56 MB | 1 transaction | **Primary fact table** — every transaction, its risk evaluation and outcome |
| `fact_alert_lifecycle.csv` | 5,372 | 464 KB | 1 alert | Every alert's investigation journey |
| `fact_support_operations.csv` | 893 | 68 KB | 1 support ticket | Customer complaints triggered by alerts |
| `fact_rule_changes.csv` | 8 | 4 KB | 1 threshold-review event | Quarterly rule threshold adjustments |
| `flat_master_sanity_check.csv` | 500,000 | 89 MB | 1 transaction (wide) | **Not for analysis.** Pre-joined flat table (6 of 7 tables merged, `fact_rule_changes` excluded — different grain) used only for manual spot-checking and this data dictionary. |



---

## 4. Column-to-Business-Meaning Map & Data Dictionary v1

All 46 columns of `flat_master_sanity_check.csv`, in file order. **Nullable
= Yes** means blank values are *expected* (e.g. a non-alerted transaction
has no alert data) — not a data quality issue.

⚠️ **ML-leakage flag** = do not use as a predictive feature if you later
build a model to predict fraud *at transaction time* — these are only known
after the fact.

| # | Column | Type | Source Table | Nullable | Business Meaning | Notes |
|---|---|---|---|---|---|---|
| 1 | transaction_id | string | fact_transactions | No | Unique transaction identifier (primary key) | |
| 2 | timestamp | datetime | fact_transactions | No | Date/time the transaction occurred | |
| 3 | customer_id | string | fact_transactions | No | Customer who made the transaction (FK → dim_customer) | |
| 4 | merchant_id | string | fact_transactions | No | Merchant/vendor receiving the payment | |
| 5 | amount | float | fact_transactions | No | Transaction value in ₹ | Contains intentional outliers (₹1.79 to ₹49L) |
| 6 | channel | string | fact_transactions | No | POS / ONLINE / UPI / ATM / MOBILE_APP | |
| 7 | city | string | fact_transactions | Yes (~1.5%) | City where transaction occurred | Intentional missingness |
| 8 | device_type | string | fact_transactions | Yes (~1.2%) | ANDROID / IOS / WEB / POS_TERMINAL / ATM_TERMINAL | Intentional missingness |
| 9 | device_is_new | bool | fact_transactions | No | Whether device was new/unrecognized for this customer | Fraud risk signal |
| 10 | is_foreign_location | bool | fact_transactions | No | Whether location is unusual for this customer | Fraud risk signal |
| 11 | transaction_status | string | fact_transactions | No | COMPLETED / HELD_FOR_REVIEW / BLOCKED | |
| 12 | risk_score | float | fact_transactions | Yes (~0.6%) | Model risk score, 0–100 (higher = riskier) | ⚠️ ML-leakage: borderline — see note below |
| 13 | fraud_rule_id | string | fact_transactions | Yes | Rule that fired for this transaction, if any | ⚠️ ML-leakage |
| 14 | alert_generated | bool | fact_transactions | No | Whether this transaction triggered an alert | ⚠️ ML-leakage |
| 15 | actual_fraud | bool | fact_transactions | No | Ground truth — was this genuinely fraud | This is your model TARGET, never a feature |
| 16 | alert_id | string | fact_transactions | Yes | FK → fact_alert_lifecycle, if alerted | ⚠️ ML-leakage |
| 17 | age | int | dim_customer | No | Customer age | |
| 18 | segment | string | dim_customer | No | Mass / Premium / Wealth / Student / Senior | |
| 19 | city_customer | string | dim_customer | No | Customer's home city (may differ from txn city) | Renamed on merge to avoid clashing with col 7 |
| 20 | occupation | string | dim_customer | No | Customer's occupation | |
| 21 | join_date | date | dim_customer | No | Date customer joined the bank | |
| 22 | risk_profile | float | dim_customer | No | Customer's baseline risk profile score | |
| 23 | alert_id_alert | string | fact_alert_lifecycle | Yes | Duplicate of alert_id from the join | 🧹 **Cleanup needed in v2** — artifact of the merge, drop or rename |
| 24 | rule_id | string | fact_alert_lifecycle | Yes | Rule that triggered this alert (should match col 13) | ⚠️ ML-leakage |
| 25 | alert_time | datetime | fact_alert_lifecycle | Yes | When the alert was raised | ⚠️ ML-leakage |
| 26 | analyst_id | string | fact_alert_lifecycle | Yes | Analyst who investigated (FK → dim_analyst) | ⚠️ ML-leakage |
| 27 | queue_time_min | float | fact_alert_lifecycle | Yes | Minutes alert waited before pickup | ⚠️ ML-leakage; contains outliers (300–600 min) |
| 28 | investigation_time_min | float | fact_alert_lifecycle | Yes | Minutes analyst spent investigating | ⚠️ ML-leakage |
| 29 | alert_case_status | string | fact_alert_lifecycle | Yes | Case status (always CLOSED in v1) | Simplification — no open/in-progress states yet |
| 30 | final_decision | string | fact_alert_lifecycle | Yes | FRAUD_CONFIRMED / FALSE_POSITIVE | ⚠️ ML-leakage — this is the analyst's answer, not an input |
| 31 | sla_breached | bool | fact_alert_lifecycle | Yes | Whether total handling time exceeded 60 min | ⚠️ ML-leakage |
| 32 | shift | string | dim_analyst | Yes | Analyst's shift (Morning/Evening/Night) | ⚠️ ML-leakage |
| 33 | experience_level | string | dim_analyst | Yes | Junior / Mid / Senior | ⚠️ ML-leakage |
| 34 | team | string | dim_analyst | Yes | Analyst's team | ⚠️ ML-leakage |
| 35 | cases_per_day_capacity | float | dim_analyst | Yes | Analyst's expected daily case capacity | ⚠️ ML-leakage |
| 36 | rule_name | string | dim_fraud_rule | Yes | Human-readable rule name | |
| 37 | rule_category | string | dim_fraud_rule | Yes | Threshold / Velocity / Device / Geo-Time | |
| 38 | base_threshold | float | dim_fraud_rule | Yes | Rule's configured threshold value | |
| 39 | description | string | dim_fraud_rule | Yes | Text description of the rule logic | |
| 40 | ticket_id | string | fact_support_operations | Yes (~83%) | Support ticket ID, if customer complained | ⚠️ ML-leakage |
| 41 | ticket_customer_id | string | fact_support_operations | Yes | Duplicate of customer_id from the join | 🧹 **Cleanup needed in v2** — merge artifact, drop or rename |
| 42 | issue_type | string | fact_support_operations | Yes | Payment Blocked / Account Frozen / Delay Complaint / Fraud Dispute | ⚠️ ML-leakage |
| 43 | created_time | datetime | fact_support_operations | Yes | When the ticket was created | ⚠️ ML-leakage |
| 44 | resolution_time_hrs | float | fact_support_operations | Yes | Hours to resolve the ticket | ⚠️ ML-leakage; contains outliers (400–720 hrs) |
| 45 | escalation_level | float | fact_support_operations | Yes | Escalation tier, 1–3 | ⚠️ ML-leakage |
| 46 | customer_sentiment | float | fact_support_operations | Yes | Sentiment score, 1 (angry) – 5 (happy) | ⚠️ ML-leakage |

**Known issues to fix in Data Dictionary v2:**
- Columns 23 (`alert_id_alert`) and 41 (`ticket_customer_id`) are duplicate
  columns created as a side effect of the merge — drop them or rename
  cleanly (they don't carry any information not already in columns 16/3).
- `alert_case_status` (col 29) is always `CLOSED` — no real variation yet;
  either populate open/in-progress states in the generator or drop the
  column since it currently adds no analytical value.

---
