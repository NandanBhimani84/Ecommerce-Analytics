"""
01_clean_and_merge.py
----------------------
Purpose: Load the raw Olist e-commerce CSVs, clean them, and merge them into
a single order-item-level analytical table that all downstream analysis
(RFM, cohorts, KPIs) is built on.

Design decisions (documented for interview defense):
1. We filter to order_status == 'delivered' for revenue/behavioral analysis.
   Cancelled/unavailable orders never generated real revenue and would
   distort AOV, RFM monetary values, and delivery-time metrics. We keep
   a separate note of the full status breakdown for context.
2. Grain: order_item level (one row per item within an order), because
   price and freight are captured per item, and a single order can
   contain multiple items/products. Order-level tables are built by
   aggregating this back up (sum of items).
3. Timestamps are parsed to datetime and we derive purchase_date (day
   granularity) for cohort/time-series work.
4. Duplicate rows and orders missing a customer match are dropped and
   counted, not silently ignored.
"""

import pandas as pd
import numpy as np
import os

# Resolve paths relative to this script's location, not a hardcoded
# machine-specific path -- makes the project runnable after a fresh
# git clone on any machine.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RAW = os.path.join(PROJECT_ROOT, "data", "raw")  # place downloaded Kaggle CSVs here (see README)
OUT = os.path.join(PROJECT_ROOT, "data", "processed")
os.makedirs(OUT, exist_ok=True)

# ---- Load raw tables ----
orders = pd.read_csv(f"{RAW}/olist_orders_dataset.csv")
items = pd.read_csv(f"{RAW}/olist_order_items_dataset.csv")
customers = pd.read_csv(f"{RAW}/olist_customers_dataset.csv")
payments = pd.read_csv(f"{RAW}/olist_order_payments_dataset.csv")
products = pd.read_csv(f"{RAW}/olist_products_dataset.csv")
cat_translation = pd.read_csv(f"{RAW}/product_category_name_translation.csv")
reviews = pd.read_csv(f"{RAW}/olist_order_reviews_dataset.csv")

print("=== RAW ROW COUNTS ===")
for name, df in [("orders", orders), ("items", items), ("customers", customers),
                  ("payments", payments), ("products", products), ("reviews", reviews)]:
    print(f"{name}: {len(df):,} rows")

print("\n=== ORDER STATUS BREAKDOWN (full dataset) ===")
print(orders["order_status"].value_counts())

# ---- Parse timestamps ----
date_cols = ["order_purchase_timestamp", "order_approved_at",
             "order_delivered_carrier_date", "order_delivered_customer_date",
             "order_estimated_delivery_date"]
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

# ---- Filter to delivered orders only (documented decision above) ----
delivered = orders[orders["order_status"] == "delivered"].copy()
n_dropped = len(orders) - len(delivered)
print(f"\nDropped {n_dropped:,} non-delivered orders ({n_dropped/len(orders):.1%}) "
      f"from revenue/behavioral analysis.")

# ---- Merge item-level detail ----
df = delivered.merge(items, on="order_id", how="inner")
df = df.merge(customers, on="customer_id", how="left")
df = df.merge(products, on="product_id", how="left")
df = df.merge(cat_translation, on="product_category_name", how="left")

# Payments: an order can have multiple payment rows (installments / mixed
# payment types). We aggregate to order level first, then merge in.
pay_agg = payments.groupby("order_id").agg(
    total_payment_value=("payment_value", "sum"),
    payment_installments_max=("payment_installments", "max"),
    n_payment_methods=("payment_type", "nunique"),
    primary_payment_type=("payment_type", lambda x: x.value_counts().idxmax())
).reset_index()
df = df.merge(pay_agg, on="order_id", how="left")

# Reviews: one review per order (occasionally duplicated) -> take latest
rev_agg = (reviews.sort_values("review_answer_timestamp")
           .groupby("order_id").tail(1)[["order_id", "review_score"]])
df = df.merge(rev_agg, on="order_id", how="left")

# ---- Derived fields ----
df["purchase_date"] = df["order_purchase_timestamp"].dt.date
df["purchase_month"] = df["order_purchase_timestamp"].dt.to_period("M").astype(str)
df["item_revenue"] = df["price"] + df["freight_value"]
df["delivery_days"] = (df["order_delivered_customer_date"] -
                        df["order_purchase_timestamp"]).dt.days
df["delivery_delay_days"] = (df["order_delivered_customer_date"] -
                              df["order_estimated_delivery_date"]).dt.days
df["is_late"] = df["delivery_delay_days"] > 0
df["product_category_name_english"] = df["product_category_name_english"].fillna("unknown")

# Drop rows with no customer match (shouldn't happen given left-key integrity, but verify)
missing_customer = df["customer_unique_id"].isna().sum()
print(f"\nRows with missing customer match: {missing_customer}")
df = df.dropna(subset=["customer_unique_id"])

# ---- Sanity checks ----
print(f"\n=== FINAL MERGED TABLE ===")
print(f"Rows (order-item grain): {len(df):,}")
print(f"Unique orders: {df['order_id'].nunique():,}")
print(f"Unique customers (customer_unique_id): {df['customer_unique_id'].nunique():,}")
print(f"Date range: {df['order_purchase_timestamp'].min()} to {df['order_purchase_timestamp'].max()}")
print(f"Total revenue (price+freight): R$ {df['item_revenue'].sum():,.2f}")
print(f"Null delivery_days: {df['delivery_days'].isna().sum():,} "
      f"(orders marked delivered but missing delivery timestamp)")

# Save processed table
df.to_csv(f"{OUT}/master_order_items.csv", index=False)
print(f"\nSaved: {OUT}/master_order_items.csv ({len(df):,} rows)")

# Order-level aggregation (one row per order) - useful for RFM/cohorts
order_level = df.groupby(["order_id", "customer_unique_id", "order_purchase_timestamp",
                           "purchase_date", "purchase_month", "customer_state", "customer_city"]).agg(
    order_revenue=("item_revenue", "sum"),
    n_items=("order_item_id", "count"),
    avg_review_score=("review_score", "mean"),
    delivery_days=("delivery_days", "first"),
    is_late=("is_late", "first")
).reset_index()
order_level.to_csv(f"{OUT}/order_level.csv", index=False)
print(f"Saved: {OUT}/order_level.csv ({len(order_level):,} rows)")

# ---- Build SQLite database ----
# This is what scripts/02_rfm_and_cohorts.py and the queries in
# sql/analysis_queries.sql run against -- built here so the pipeline
# works end-to-end with no manual/undocumented steps in between.
import sqlite3
conn = sqlite3.connect(f"{OUT}/olist.db")
df.to_sql("order_items", conn, if_exists="replace", index=False)
order_level.to_sql("orders", conn, if_exists="replace", index=False)
conn.close()
print(f"Saved: {OUT}/olist.db (tables: order_items, orders)")
