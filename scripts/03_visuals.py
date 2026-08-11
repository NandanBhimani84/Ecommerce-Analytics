import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

sns.set_style("whitegrid")
import os

# Resolve paths relative to this script's location, not a hardcoded
# machine-specific path -- makes the project runnable after a fresh
# git clone on any machine.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA = os.path.join(PROJECT_ROOT, "data", "processed")
OUT = os.path.join(PROJECT_ROOT, "visuals")

# ---- Monthly revenue trend ----
orders = pd.read_csv(f"{DATA}/order_level.csv")
monthly = orders.groupby("purchase_month").agg(revenue=("order_revenue", "sum"),
                                                  orders=("order_id", "nunique")).reset_index()
monthly = monthly[(monthly["purchase_month"] >= "2017-01") & (monthly["purchase_month"] <= "2018-08")]

fig, ax1 = plt.subplots(figsize=(11, 5))
ax1.bar(monthly["purchase_month"], monthly["revenue"] / 1000, color="#2563eb", alpha=0.85)
ax1.set_ylabel("Revenue (R$ thousands)", color="#2563eb")
ax1.set_xlabel("Month")
plt.xticks(rotation=60)
ax1.set_title("Monthly Revenue Trend (Jan 2017 - Aug 2018)")
plt.tight_layout()
plt.savefig(f"{OUT}/monthly_revenue_trend.png", dpi=150)
plt.close()

# ---- RFM segment revenue share ----
seg = pd.read_csv(f"{DATA}/rfm_segment_summary.csv")
seg = seg.sort_values("total_monetary", ascending=True)
fig, ax = plt.subplots(figsize=(9, 5))
colors = sns.color_palette("Blues_r", len(seg))
ax.barh(seg["segment"], seg["pct_revenue"], color=colors)
ax.set_xlabel("% of Total Revenue")
ax.set_title("Revenue Contribution by RFM Segment")
for i, (v, c) in enumerate(zip(seg["pct_revenue"], seg["customers"])):
    ax.text(v + 0.3, i, f"{v}%  ({c:,} customers)", va="center", fontsize=9)
plt.tight_layout()
plt.savefig(f"{OUT}/rfm_segment_revenue.png", dpi=150)
plt.close()

# ---- Top categories by revenue ----
items = pd.read_csv(f"{DATA}/master_order_items.csv")
cat = items.groupby("product_category_name_english")["item_revenue"].sum().sort_values(ascending=False).head(10)
fig, ax = plt.subplots(figsize=(9, 5))
cat.sort_values().plot(kind="barh", ax=ax, color="#2563eb")
ax.set_xlabel("Revenue (R$)")
ax.set_title("Top 10 Product Categories by Revenue")
plt.tight_layout()
plt.savefig(f"{OUT}/top_categories.png", dpi=150)
plt.close()

# ---- Delivery performance vs review score ----
d = orders.dropna(subset=["delivery_days"])
d["status"] = d["is_late"].map({True: "Late", False: "On-time/Early"})
summary = d.groupby("status")["avg_review_score"].mean()
fig, ax = plt.subplots(figsize=(6, 5))
bars = ax.bar(summary.index, summary.values, color=["#dc2626", "#16a34a"])
ax.set_ylabel("Average Review Score (1-5)")
ax.set_title("Delivery Timeliness vs. Customer Review Score")
ax.set_ylim(0, 5)
for b in bars:
    ax.text(b.get_x() + b.get_width()/2, b.get_height() + 0.1, f"{b.get_height():.2f}", ha="center", fontweight="bold")
plt.tight_layout()
plt.savefig(f"{OUT}/delivery_vs_reviews.png", dpi=150)
plt.close()

# ---- Revenue by state (top 10) ----
state = orders.groupby("customer_state")["order_revenue"].sum().sort_values(ascending=False).head(10)
fig, ax = plt.subplots(figsize=(9, 5))
state.sort_values().plot(kind="barh", ax=ax, color="#7c3aed")
ax.set_xlabel("Revenue (R$)")
ax.set_title("Top 10 States by Revenue")
plt.tight_layout()
plt.savefig(f"{OUT}/revenue_by_state.png", dpi=150)
plt.close()

print("All visuals saved to", OUT)
print(os.listdir(OUT))
