"""
02_rfm_and_cohorts.py
----------------------
Purpose: Two of the most requested Data Analyst deliverables for an
e-commerce business:
  1. RFM (Recency, Frequency, Monetary) customer segmentation
  2. Cohort retention analysis

Why Python instead of SQL for these two: RFM quantile-scoring and cohort
matrix pivoting both involve row-wise ranking/reshaping logic that is far
more readable and maintainable in pandas than in raw SQL window functions.
The underlying aggregation (recency/frequency/monetary values, cohort
assignment) was done in SQL (see sql/analysis_queries.sql) -- this script
picks up from that SQL output and adds the analytical layer on top.
"""

import pandas as pd
import numpy as np
import sqlite3
import os

# Resolve paths relative to this script's location, not a hardcoded
# machine-specific path -- makes the project runnable after a fresh
# git clone on any machine.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DB = os.path.join(PROJECT_ROOT, "data", "processed", "olist.db")
OUT = os.path.join(PROJECT_ROOT, "data", "processed")

conn = sqlite3.connect(DB)
orders = pd.read_sql("SELECT * FROM orders", conn)
conn.close()

orders["order_purchase_timestamp"] = pd.to_datetime(orders["order_purchase_timestamp"])

# ============================================================================
# PART 1: RFM SEGMENTATION
# ============================================================================
snapshot_date = pd.Timestamp("2018-08-30")  # day after last order in dataset

rfm = orders.groupby("customer_unique_id").agg(
    recency_days=("order_purchase_timestamp", lambda x: (snapshot_date - x.max()).days),
    frequency=("order_id", "nunique"),
    monetary=("order_revenue", "sum")
).reset_index()

print(f"RFM base table: {len(rfm):,} customers")
print(rfm[["recency_days", "frequency", "monetary"]].describe())

# Quantile-based scoring (1=worst, 5=best). Recency is inverted (lower=better).
# Decision: qcut with duplicates='drop' handles the fact that ~97% of
# customers have frequency=1, which breaks a clean 5-way split on frequency.
rfm["R_score"] = pd.qcut(rfm["recency_days"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm["M_score"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

# Frequency is heavily skewed (median customer = 1 order). Use explicit
# business-rule bucketing instead of qcut, since a quantile split is
# meaningless when 97% of values are identical.
def freq_score(f):
    if f == 1:
        return 1
    elif f == 2:
        return 3
    else:
        return 5
rfm["F_score"] = rfm["frequency"].apply(freq_score)

rfm["RFM_score"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]

def segment(row):
    if row["F_score"] >= 5 and row["R_score"] >= 4:
        return "Loyal / Champions"
    elif row["F_score"] >= 3 and row["R_score"] >= 3:
        return "Potential Loyalists"
    elif row["R_score"] >= 4 and row["F_score"] == 1:
        return "New Customers"
    elif row["R_score"] <= 2 and row["M_score"] >= 4:
        return "At-Risk High Value"
    elif row["R_score"] <= 2 and row["F_score"] == 1:
        return "Lost / One-Time"
    else:
        return "Needs Attention"

rfm["segment"] = rfm.apply(segment, axis=1)

print("\n=== RFM SEGMENT DISTRIBUTION ===")
seg_summary = rfm.groupby("segment").agg(
    customers=("customer_unique_id", "count"),
    avg_monetary=("monetary", "mean"),
    total_monetary=("monetary", "sum"),
    avg_frequency=("frequency", "mean"),
    avg_recency=("recency_days", "mean")
).round(2).sort_values("total_monetary", ascending=False)
seg_summary["pct_customers"] = (seg_summary["customers"] / len(rfm) * 100).round(1)
seg_summary["pct_revenue"] = (seg_summary["total_monetary"] / rfm["monetary"].sum() * 100).round(1)
print(seg_summary)

rfm.to_csv(f"{OUT}/rfm_segments.csv", index=False)
seg_summary.to_csv(f"{OUT}/rfm_segment_summary.csv")

# ============================================================================
# PART 2: COHORT RETENTION ANALYSIS
# ============================================================================
orders["order_month"] = orders["order_purchase_timestamp"].dt.to_period("M")
cohort_map = orders.groupby("customer_unique_id")["order_month"].min().rename("cohort_month")
orders = orders.join(cohort_map, on="customer_unique_id")

orders["cohort_index"] = (
    (orders["order_month"].dt.year - orders["cohort_month"].dt.year) * 12 +
    (orders["order_month"].dt.month - orders["cohort_month"].dt.month)
)

cohort_data = orders.groupby(["cohort_month", "cohort_index"])["customer_unique_id"].nunique().reset_index()
cohort_pivot = cohort_data.pivot(index="cohort_month", columns="cohort_index", values="customer_unique_id")
cohort_size = cohort_pivot.iloc[:, 0]
retention = cohort_pivot.divide(cohort_size, axis=0).round(4)

print("\n=== COHORT RETENTION MATRIX (% of cohort still active, month 0-6) ===")
print((retention.iloc[:, 0:7] * 100).round(2))

retention.to_csv(f"{OUT}/cohort_retention_matrix.csv")
cohort_pivot.to_csv(f"{OUT}/cohort_size_matrix.csv")

# Overall month-1 retention (the single most-quoted cohort stat)
month1_retention = retention[1].dropna()
print(f"\nAverage Month-1 retention across all cohorts: {month1_retention.mean()*100:.2f}%")
print(f"(Range: {month1_retention.min()*100:.2f}% - {month1_retention.max()*100:.2f}%)")
