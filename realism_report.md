# Synthetic Dataset Realism Report

Generated from 500,000 transactions across 366 days.

## 1. Statistical Distributions

**Transaction amount** — mean=1242, median=493, std=33173, skew=121.55
- Band split: <₹1,000 = 73.1% (target ~70%), ₹1,000-10,000 = 26.5% (target ~25%), ₹10,000+ = 0.4% (target ~5%)
- PASS: right-skewed LogNormal shape confirmed by skew > 1

**Risk score** — mean=48.1 (target ~45), std=21.1 (target ~20), fraud-band(85-100) share=4.66%

**Queue time (min)** — mean=22.2 (target ~20, Exponential), median=14.1, max=582

![distributions](01_distributions.png)

## 2. Relationships Between Variables

**Alert rate by risk-score band** (should rise sharply at high risk):
- (0, 40]: 0.07% alerted
- (40, 60]: 0.35% alerted
- (60, 80]: 1.56% alerted
- (80, 100]: 8.43% alerted

**Ticket rate by alert outcome**:
final_decision
FALSE_POSITIVE     0.184002
FRAUD_CONFIRMED    0.091127

**Correlation: resolution time vs customer sentiment** = -0.63 (expect clearly negative — longer resolution, worse sentiment)

## 3. Category Distributions

**Channel mix:**
channel
ONLINE        30.0
UPI           29.9
POS           20.1
ATM           10.1
MOBILE_APP    10.0

**Rule trigger frequency (among alerts):**
rule_id
R45    63.5
R22    36.2
R31     0.3
R17     0.0

## 4. Missing Values & Outliers

**Missingness by column:**
city              1.53
device_type       1.18
risk_score        0.60
fraud_rule_id    98.93
alert_id         98.93

**Amount outliers (|z|>4):** 40 rows found (expected ~60 injected extremes to be flagged)

**Max transaction amount:** ₹4,993,300 — confirms extreme high-value outliers present
**Min transaction amount:** ₹1.79 — confirms extreme low-value outliers present

## 5. Business / Domain Rule Consistency

- Rule 17 integrity (risk>85 AND amount>50k): 100.0% of flagged rows satisfy the rule (PASS)
- Rule 45 integrity (midnight AND foreign location): 100.0% consistent
- Overall confirmed-fraud rate: 0.944% (PASS — target 0.3%-1%)
- False positive rate among alerts: 84.5% (PASS — target 80%-95%)
- Support ticket rate among alerted customers: 17.0% (PASS — target 10%-20%)

## 6. Time-Based Trends & Seasonality

- Salary-day (1st-5th) volume vs rest-of-month average: 1.48x (PASS — expect >1.1x)
- Midnight (12AM-4AM) share of all transactions: 7.6%
- Weekend vs weekday average daily volume: 1.18x (PASS — expect >1.05x)

![seasonality](02_seasonality.png)

## Rule Changes Table Sample

change_id rule_id  old_threshold  new_threshold changed_at     approved_by                                                          reason
   RC0001     R22           5.00           5.25 2024-03-28    Head-of-Risk                    FP rate 87.8% too high; tightening threshold
   RC0002     R22           5.25           5.51 2024-06-28  Risk-Committee                    FP rate 89.2% too high; tightening threshold
   RC0003     R22           5.51           5.79 2024-09-28  Risk-Committee                    FP rate 88.5% too high; tightening threshold
   RC0004     R22           5.79           6.08 2024-12-28    Head-of-Risk                    FP rate 90.1% too high; tightening threshold
   RC0005     R45           0.00           0.00 2024-03-28    Head-of-Risk FP rate 81.7% within target band; threshold reviewed, no change
   RC0006     R45           0.00           0.00 2024-06-28 Compliance-Lead FP rate 83.3% within target band; threshold reviewed, no change
   RC0007     R45           0.00           0.00 2024-09-28    Head-of-Risk FP rate 81.8% within target band; threshold reviewed, no change
   RC0008     R45           0.00           0.00 2024-12-28  Risk-Committee FP rate 80.9% within target band; threshold reviewed, no change