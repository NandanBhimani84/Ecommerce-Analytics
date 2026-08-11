# E-Commerce Customer & Sales Performance Analytics

**Author:** Nandan Bhimani
**Dataset:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (real, anonymized commercial data, ~100K orders, 2016–2018)
**Tools:** SQL (SQLite) · Python (Pandas, Matplotlib, Seaborn) · Plotly (interactive dashboard)

---

## 1. Business Problem

Olist is a Brazilian e-commerce marketplace connecting small businesses to major online channels. Like any growing e-commerce platform, leadership needs answers to four recurring questions:

1. **Where is revenue actually coming from** (which customers, categories, regions)?
2. **Are we retaining customers, or just acquiring new ones every month?**
3. **Which customers deserve retention investment vs. which are effectively lost?**
4. **Does operational performance (delivery speed) affect customer satisfaction — and therefore future revenue?**

This project answers all four using the same skill stack (SQL → Python → BI) a Data Analyst uses on the job.

## 2. Data

Raw data: 9 relational CSV tables (orders, order items, customers, payments, products, reviews, sellers, geolocation, category translations) — **99,441 orders**, **~100K customers**, spanning Sep 2016 – Aug 2018.

**Key cleaning decisions (see `scripts/01_clean_and_merge.py` for full reasoning):**
- Filtered to `order_status == 'delivered'` (96,478 of 99,441 orders / 97.0%) for revenue and behavioral analysis — cancelled/unavailable orders never generated real revenue and would distort AOV and delivery-time metrics.
- Grain: order-item level for revenue/category work (a single order can contain multiple products), rolled up to order-level for RFM and cohort analysis.
- Payments aggregated to order level first (an order can have multiple payment rows from installments/split payment methods) before merging.
- 8 delivered orders had a missing delivery timestamp — excluded only from delivery-time calculations, kept in revenue calculations.

## 3. Analysis Performed

| Layer | What | Where |
|---|---|---|
| SQL | Core KPIs, repeat purchase rate, monthly trend, RFM base table, category/state revenue, delivery-performance query, cohort base | `sql/analysis_queries.sql` |
| Python | RFM quantile scoring + business-rule segmentation, cohort retention matrix | `scripts/02_rfm_and_cohorts.py` |
| Python | Static visualizations | `scripts/03_visuals.py` → `visuals/` |
| Dashboard | Interactive KPI dashboard (Plotly, viewable with no install) | `dashboard/index.html` |

## 4. Key Findings (real, computed results — not illustrative)

**Revenue & orders**
- Total revenue: **R$ 15,419,773.75** across 96,478 delivered orders
- Average Order Value: **R$ 159.83**
- Top state by revenue: **São Paulo (SP)** — R$ 5.77M (37.4% of total revenue) from 40,501 orders
- Top category by revenue: **health_beauty** — R$ 1.41M

**Customer retention (the headline insight)**
- Repeat purchase rate: **3.0%** — only 2,801 of 93,358 customers ever placed a second order
- Median month-1 cohort retention: **0.49%** (range 0.18%–0.72% across stable monthly cohorts, excluding tiny 2016 cohorts with <100 customers)
- **Interpretation:** This is unusually low for e-commerce, and it's a real, defensible finding tied to Olist's business model — it's a multi-seller marketplace, not a direct retailer. Customers discover products through marketplace search rather than brand loyalty to "Olist," and delivery times (see below) often exceed the typical repurchase window. This is a genuine structural retention problem, not a data artifact.

**RFM segmentation** (93,358 customers)

| Segment | % Customers | % Revenue | Avg Monetary Value |
|---|---|---|---|
| New Customers | 38.9% | 38.7% | R$164.39 |
| At-Risk High Value | 15.4% | 29.0% | R$310.47 |
| Needs Attention | 19.7% | 17.9% | R$150.51 |
| Lost / One-Time | 24.0% | 10.6% | R$72.70 |
| Potential Loyalists | 1.8% | 3.3% | R$300.25 |
| Loyal / Champions | 0.1% | 0.4% | R$551.38 |

**Business read:** "At-Risk High Value" customers are only 15.4% of the base but drive 29.0% of revenue — this is the single highest-leverage segment for a win-back campaign, worth more than chasing the much larger "Lost/One-Time" segment.

**Operations → satisfaction link**
- Orders delivered **late** average a **2.27/5** review score vs. **4.29/5** for on-time/early delivery — a 2.02-point gap on a 5-point scale, and the strongest single driver of review score found in this dataset.
- 6,534 of 96,470 delivered orders with delivery data (6.8%) arrived late.

## 5. Business Recommendations (derived from findings above, not fabricated)

1. **Launch a win-back campaign targeted at "At-Risk High Value" customers** (14,414 customers, 29% of revenue) — highest ROI segment given size vs. revenue concentration.
2. **Investigate late-delivery root causes by state/carrier** — the 2-point review-score gap suggests delivery reliability is a bigger lever on customer experience than product assortment.
3. **Reframe "retention" strategy around marketplace mechanics**, not just email frequency — since repeat purchase is structurally low, consider whether cross-seller loyalty programs or Olist-branded post-purchase engagement (not seller-specific) could shift behavior.

## 6. Limitations & Honest Caveats

- Dataset covers Sep 2016–Aug 2018 only; no way to know if retention improved after this window.
- `customer_unique_id` re-identifies the same person across orders, but Olist itself notes this may undercount true repeat customers due to how IDs are anonymized — the 3.0% figure should be read as directionally low, not a precise ground truth.
- 2016 cohorts (Sep, Oct, Dec) have fewer than 300 customers each and were excluded from the retention headline stat to avoid small-sample distortion.

## 7. Repository Structure

```
ecommerce-analytics-project/
├── README.md
├── data/processed/          # Cleaned tables + RFM/cohort outputs (raw CSVs not included — see Data section for source link)
├── sql/analysis_queries.sql # All SQL analysis
├── scripts/                 # Python: cleaning, RFM/cohorts, visuals, dashboard
├── visuals/                 # Static PNG charts
├── dashboard/index.html     # Interactive Plotly dashboard
```

## 8. How to Reproduce

1. Download the raw CSVs from the [Kaggle dataset page](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) and place them in `data/raw/`
2. `pip install -r requirements.txt`
3. `python scripts/01_clean_and_merge.py`
4. `python scripts/02_rfm_and_cohorts.py`
5. `python scripts/03_visuals.py`
6. `python scripts/04_build_dashboard.py` → open `dashboard/index.html`
