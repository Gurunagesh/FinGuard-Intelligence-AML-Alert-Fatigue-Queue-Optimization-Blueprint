# Day 3 Data Profiling Report

## dim_customer.csv

- **Rows:** 25,000
- **Columns:** 7

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| customer_id | str | 0 | 0.00% |
| age | int64 | 0 | 0.00% |
| segment | str | 0 | 0.00% |
| city | str | 0 | 0.00% |
| occupation | str | 0 | 0.00% |
| join_date | str | 0 | 0.00% |
| risk_profile | float64 | 0 | 0.00% |

**Duplicate check (expected key columns):**
- `customer_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---

## dim_analyst.csv

- **Rows:** 50
- **Columns:** 5

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| analyst_id | str | 0 | 0.00% |
| shift | str | 0 | 0.00% |
| experience_level | str | 0 | 0.00% |
| team | str | 0 | 0.00% |
| cases_per_day_capacity | int64 | 0 | 0.00% |

**Duplicate check (expected key columns):**
- `analyst_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---

## dim_fraud_rule.csv

- **Rows:** 4
- **Columns:** 5

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| rule_id | str | 0 | 0.00% |
| rule_name | str | 0 | 0.00% |
| rule_category | str | 0 | 0.00% |
| base_threshold | int64 | 0 | 0.00% |
| description | str | 0 | 0.00% |

**Duplicate check (expected key columns):**
- `rule_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---

## fact_transactions.csv

- **Rows:** 500,000
- **Columns:** 16

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| transaction_id | str | 0 | 0.00% |
| timestamp | str | 0 | 0.00% |
| customer_id | str | 0 | 0.00% |
| merchant_id | str | 0 | 0.00% |
| amount | float64 | 0 | 0.00% |
| channel | str | 0 | 0.00% |
| city | str | 7,655 | 1.53% |
| device_type | str | 5,917 | 1.18% |
| device_is_new | bool | 0 | 0.00% |
| is_foreign_location | bool | 0 | 0.00% |
| transaction_status | str | 0 | 0.00% |
| risk_score | float64 | 3,004 | 0.60% |
| fraud_rule_id | str | 494,628 | 98.93% |
| alert_generated | bool | 0 | 0.00% |
| actual_fraud | bool | 0 | 0.00% |
| alert_id | str | 494,628 | 98.93% |

**Duplicate check (expected key columns):**
- `transaction_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---

## fact_alert_lifecycle.csv

- **Rows:** 5,372
- **Columns:** 10

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| alert_id | str | 0 | 0.00% |
| transaction_id | str | 0 | 0.00% |
| rule_id | str | 0 | 0.00% |
| alert_time | str | 0 | 0.00% |
| analyst_id | str | 0 | 0.00% |
| queue_time_min | float64 | 0 | 0.00% |
| investigation_time_min | float64 | 0 | 0.00% |
| case_status | str | 0 | 0.00% |
| final_decision | str | 0 | 0.00% |
| sla_breached | bool | 0 | 0.00% |

**Duplicate check (expected key columns):**
- `alert_id`: PASS (no duplicates)
- `transaction_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---

## fact_support_operations.csv

- **Rows:** 893
- **Columns:** 8

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| ticket_id | str | 0 | 0.00% |
| customer_id | str | 0 | 0.00% |
| transaction_id | str | 0 | 0.00% |
| issue_type | str | 0 | 0.00% |
| created_time | str | 0 | 0.00% |
| resolution_time_hrs | float64 | 0 | 0.00% |
| escalation_level | int64 | 0 | 0.00% |
| customer_sentiment | float64 | 0 | 0.00% |

**Duplicate check (expected key columns):**
- `ticket_id`: PASS (no duplicates)
- `transaction_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---

## fact_rule_changes.csv

- **Rows:** 8
- **Columns:** 7

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| change_id | str | 0 | 0.00% |
| rule_id | str | 0 | 0.00% |
| old_threshold | float64 | 0 | 0.00% |
| new_threshold | float64 | 0 | 0.00% |
| changed_at | str | 0 | 0.00% |
| approved_by | str | 0 | 0.00% |
| reason | str | 0 | 0.00% |

**Duplicate check (expected key columns):**
- `change_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---

## flat_master_sanity_check.csv

- **Rows:** 500,000
- **Columns:** 46

| Column | Dtype | Missing (n) | Missing (%) |
|---|---|---|---|
| transaction_id | str | 0 | 0.00% |
| timestamp | str | 0 | 0.00% |
| customer_id | str | 0 | 0.00% |
| merchant_id | str | 0 | 0.00% |
| amount | float64 | 0 | 0.00% |
| channel | str | 0 | 0.00% |
| city | str | 7,655 | 1.53% |
| device_type | str | 5,917 | 1.18% |
| device_is_new | bool | 0 | 0.00% |
| is_foreign_location | bool | 0 | 0.00% |
| transaction_status | str | 0 | 0.00% |
| risk_score | float64 | 3,004 | 0.60% |
| fraud_rule_id | str | 494,628 | 98.93% |
| alert_generated | bool | 0 | 0.00% |
| actual_fraud | bool | 0 | 0.00% |
| alert_id | str | 494,628 | 98.93% |
| age | int64 | 0 | 0.00% |
| segment | str | 0 | 0.00% |
| city_customer | str | 0 | 0.00% |
| occupation | str | 0 | 0.00% |
| join_date | str | 0 | 0.00% |
| risk_profile | float64 | 0 | 0.00% |
| alert_id_alert | str | 494,628 | 98.93% |
| rule_id | str | 494,628 | 98.93% |
| alert_time | str | 494,628 | 98.93% |
| analyst_id | str | 494,628 | 98.93% |
| queue_time_min | float64 | 494,628 | 98.93% |
| investigation_time_min | float64 | 494,628 | 98.93% |
| alert_case_status | str | 494,628 | 98.93% |
| final_decision | str | 494,628 | 98.93% |
| sla_breached | object | 494,628 | 98.93% |
| shift | str | 494,628 | 98.93% |
| experience_level | str | 494,628 | 98.93% |
| team | str | 494,628 | 98.93% |
| cases_per_day_capacity | float64 | 494,628 | 98.93% |
| rule_name | str | 494,628 | 98.93% |
| rule_category | str | 494,628 | 98.93% |
| base_threshold | float64 | 494,628 | 98.93% |
| description | str | 494,628 | 98.93% |
| ticket_id | str | 499,107 | 99.82% |
| ticket_customer_id | str | 499,107 | 99.82% |
| issue_type | str | 499,107 | 99.82% |
| created_time | str | 499,107 | 99.82% |
| resolution_time_hrs | float64 | 499,107 | 99.82% |
| escalation_level | float64 | 499,107 | 99.82% |
| customer_sentiment | float64 | 499,107 | 99.82% |

**Duplicate check (expected key columns):**
- `transaction_id`: PASS (no duplicates)
- Fully duplicated rows (every column identical): 0

---
