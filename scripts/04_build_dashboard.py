"""
04_build_dashboard.py
----------------------
Builds a self-contained, interactive HTML dashboard (Plotly) that can be
opened directly in a browser or hosted on GitHub Pages -- no server, no
Power BI Desktop license required to VIEW it.

Why Plotly/HTML instead of only a Power BI .pbix file: a .pbix file cannot
be viewed on GitHub or by a recruiter without Power BI Desktop installed.
This HTML dashboard is the "always viewable" portfolio artifact. The
project's README also documents exactly how to rebuild the same dashboard
in Power BI or Tableau (with DAX/calculated-field definitions) using the
cleaned CSVs in data/processed/, since the target roles expect hands-on
Power BI/Tableau fluency, not just Python charting.
"""
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

import os

# Resolve paths relative to this script's location, not a hardcoded
# machine-specific path -- makes the project runnable after a fresh
# git clone on any machine.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA = os.path.join(PROJECT_ROOT, "data", "processed")
OUT = os.path.join(PROJECT_ROOT, "dashboard", "index.html")

orders = pd.read_csv(f"{DATA}/order_level.csv")
items = pd.read_csv(f"{DATA}/master_order_items.csv")
rfm = pd.read_csv(f"{DATA}/rfm_segments.csv")
seg_summary = pd.read_csv(f"{DATA}/rfm_segment_summary.csv")

# ---- KPI values ----
total_revenue = orders["order_revenue"].sum()
total_orders = orders["order_id"].nunique()
unique_customers = orders["customer_unique_id"].nunique()
aov = orders["order_revenue"].mean()
repeat_rate = (rfm["frequency"] > 1).mean() * 100

# ---- Chart 1: Monthly revenue trend ----
monthly = orders.groupby("purchase_month").agg(revenue=("order_revenue", "sum"),
                                                  order_count=("order_id", "nunique")).reset_index()
monthly = monthly[(monthly["purchase_month"] >= "2017-01") & (monthly["purchase_month"] <= "2018-08")]
fig1 = go.Figure()
fig1.add_trace(go.Bar(x=monthly["purchase_month"], y=monthly["revenue"], name="Revenue (R$)",
                       marker_color="#2563eb"))
fig1.update_layout(title="Monthly Revenue Trend", xaxis_title="Month", yaxis_title="Revenue (R$)",
                    template="plotly_white", height=380)

# ---- Chart 2: RFM segment revenue share ----
seg_summary = seg_summary.sort_values("total_monetary", ascending=True)
fig2 = go.Figure(go.Bar(x=seg_summary["pct_revenue"], y=seg_summary["segment"], orientation="h",
                         marker_color="#7c3aed",
                         text=[f"{c:,} customers" for c in seg_summary["customers"]],
                         textposition="outside"))
fig2.update_layout(title="Revenue Contribution by RFM Segment", xaxis_title="% of Total Revenue",
                    template="plotly_white", height=380)

# ---- Chart 3: Top categories ----
cat = items.groupby("product_category_name_english")["item_revenue"].sum().sort_values(ascending=False).head(10)
fig3 = go.Figure(go.Bar(x=cat.values, y=cat.index, orientation="h", marker_color="#059669"))
fig3.update_layout(title="Top 10 Categories by Revenue", xaxis_title="Revenue (R$)",
                    template="plotly_white", height=380, yaxis=dict(autorange="reversed"))

# ---- Chart 4: Delivery vs review score ----
d = orders.dropna(subset=["delivery_days"]).copy()
d["status"] = d["is_late"].map({True: "Late", False: "On-time/Early"})
summary = d.groupby("status")["avg_review_score"].mean().reindex(["On-time/Early", "Late"])
fig4 = go.Figure(go.Bar(x=summary.index, y=summary.values, marker_color=["#16a34a", "#dc2626"],
                         text=[f"{v:.2f}" for v in summary.values], textposition="outside"))
fig4.update_layout(title="Delivery Timeliness vs. Avg Review Score", yaxis_title="Avg Review Score (1-5)",
                    template="plotly_white", height=380, yaxis_range=[0, 5])

# ---- Chart 5: Revenue by state ----
state = orders.groupby("customer_state")["order_revenue"].sum().sort_values(ascending=False).head(10)
fig5 = go.Figure(go.Bar(x=state.index, y=state.values, marker_color="#ea580c"))
fig5.update_layout(title="Top 10 States by Revenue", xaxis_title="State", yaxis_title="Revenue (R$)",
                    template="plotly_white", height=380)

def fig_html(fig, div_id):
    return fig.to_html(full_html=False, include_plotlyjs=False, div_id=div_id)

html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>E-Commerce Customer & Sales Performance Dashboard</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/plotly.js/2.27.0/plotly.min.js"></script>
<style>
  body {{ font-family: -apple-system, 'Segoe UI', Arial, sans-serif; background:#f8fafc; margin:0; padding:24px 32px 48px; color:#1e293b; }}
  h1 {{ font-size: 22px; margin-bottom:4px; }}
  .subtitle {{ color:#64748b; font-size:14px; margin-bottom:24px; }}
  .kpi-row {{ display:flex; gap:16px; flex-wrap:wrap; margin-bottom:24px; }}
  .kpi-card {{ background:white; border-radius:10px; padding:16px 20px; box-shadow:0 1px 3px rgba(0,0,0,0.08); flex:1; min-width:180px; }}
  .kpi-label {{ font-size:12px; color:#64748b; text-transform:uppercase; letter-spacing:0.5px; }}
  .kpi-value {{ font-size:26px; font-weight:700; color:#0f172a; margin-top:4px; }}
  .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
  .chart-card {{ background:white; border-radius:10px; padding:8px; box-shadow:0 1px 3px rgba(0,0,0,0.08); }}
  @media (max-width: 900px) {{ .grid {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
  <h1>E-Commerce Customer & Sales Performance Dashboard</h1>
  <div class="subtitle">Olist Brazilian E-Commerce dataset · 96,478 orders · Sep 2016 – Aug 2018 (delivered orders only)</div>

  <div class="kpi-row">
    <div class="kpi-card"><div class="kpi-label">Total Revenue</div><div class="kpi-value">R$ {total_revenue:,.0f}</div></div>
    <div class="kpi-card"><div class="kpi-label">Total Orders</div><div class="kpi-value">{total_orders:,}</div></div>
    <div class="kpi-card"><div class="kpi-label">Unique Customers</div><div class="kpi-value">{unique_customers:,}</div></div>
    <div class="kpi-card"><div class="kpi-label">Avg Order Value</div><div class="kpi-value">R$ {aov:,.2f}</div></div>
    <div class="kpi-card"><div class="kpi-label">Repeat Purchase Rate</div><div class="kpi-value">{repeat_rate:.1f}%</div></div>
  </div>

  <div class="grid">
    <div class="chart-card">{fig_html(fig1, 'chart1')}</div>
    <div class="chart-card">{fig_html(fig2, 'chart2')}</div>
    <div class="chart-card">{fig_html(fig3, 'chart3')}</div>
    <div class="chart-card">{fig_html(fig4, 'chart4')}</div>
    <div class="chart-card" style="grid-column: 1 / -1;">{fig_html(fig5, 'chart5')}</div>
  </div>
</body>
</html>
"""

with open(OUT, "w") as f:
    f.write(html)
print(f"Dashboard written to {OUT}")
