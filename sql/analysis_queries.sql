-- ============================================================================
-- E-Commerce Customer & Sales Performance Analytics
-- SQL Analysis Queries (SQLite dialect, portable to PostgreSQL/MySQL with
-- minor date-function changes noted inline)
-- Tables: orders (order grain), order_items (order-item grain)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. CORE BUSINESS KPIs
-- Why: Every stakeholder conversation starts with "what's the topline number?"
-- These are the numbers a Data Analyst is expected to know cold.
-- ----------------------------------------------------------------------------
SELECT
    COUNT(DISTINCT order_id)              AS total_orders,
    COUNT(DISTINCT customer_unique_id)    AS unique_customers,
    ROUND(SUM(order_revenue), 2)          AS total_revenue,
    ROUND(AVG(order_revenue), 2)          AS avg_order_value,
    ROUND(SUM(order_revenue) * 1.0 / COUNT(DISTINCT customer_unique_id), 2) AS revenue_per_customer
FROM orders;

-- ----------------------------------------------------------------------------
-- 2. REPEAT PURCHASE RATE
-- Why: This is the single most important retention KPI for an e-commerce
-- business. It directly answers "are we building a loyal customer base or
-- burning acquisition spend on one-time buyers?"
-- ----------------------------------------------------------------------------
WITH customer_order_counts AS (
    SELECT customer_unique_id, COUNT(DISTINCT order_id) AS n_orders
    FROM orders
    GROUP BY customer_unique_id
)
SELECT
    COUNT(*)                                                   AS total_customers,
    SUM(CASE WHEN n_orders > 1 THEN 1 ELSE 0 END)              AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN n_orders > 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_purchase_rate_pct
FROM customer_order_counts;

-- ----------------------------------------------------------------------------
-- 3. MONTHLY REVENUE & ORDER TREND
-- Why: Time-series trend is the base layer of every executive dashboard —
-- growth direction, seasonality, and anomalies all start here.
-- ----------------------------------------------------------------------------
SELECT
    purchase_month,
    COUNT(DISTINCT order_id)   AS orders,
    ROUND(SUM(order_revenue),2) AS revenue,
    ROUND(AVG(order_revenue),2) AS aov
FROM orders
GROUP BY purchase_month
ORDER BY purchase_month;

-- ----------------------------------------------------------------------------
-- 4. RFM COMPONENT QUERY (Recency, Frequency, Monetary)
-- Why: RFM is the industry-standard way to segment customers for retention
-- and marketing targeting without needing a predictive model. This is the
-- SQL layer; Python computes the RFM scores/segments from this output.
-- Note: "today" is fixed to the day after the last purchase in this dataset
-- (2018-08-30) since this is historical data, not a live system.
-- ----------------------------------------------------------------------------
SELECT
    customer_unique_id,
    JULIANDAY('2018-08-30') - JULIANDAY(MAX(order_purchase_timestamp)) AS recency_days,
    COUNT(DISTINCT order_id)                                            AS frequency,
    ROUND(SUM(order_revenue), 2)                                        AS monetary
FROM orders
GROUP BY customer_unique_id;

-- ----------------------------------------------------------------------------
-- 5. TOP PRODUCT CATEGORIES BY REVENUE
-- Why: Merchandising/category managers need to know where revenue actually
-- comes from vs. where volume comes from -- these are often different.
-- ----------------------------------------------------------------------------
SELECT
    product_category_name_english AS category,
    COUNT(DISTINCT order_id)      AS orders,
    ROUND(SUM(item_revenue), 2)   AS revenue,
    ROUND(AVG(price), 2)          AS avg_item_price
FROM order_items
GROUP BY category
ORDER BY revenue DESC
LIMIT 15;

-- ----------------------------------------------------------------------------
-- 6. REVENUE & ORDER VOLUME BY STATE (Geographic performance)
-- Why: Regional performance drives logistics/marketing budget allocation
-- decisions -- a classic "where should we invest next" business question.
-- ----------------------------------------------------------------------------
SELECT
    customer_state,
    COUNT(DISTINCT order_id)     AS orders,
    ROUND(SUM(order_revenue), 2) AS revenue,
    ROUND(AVG(order_revenue), 2) AS aov
FROM orders
GROUP BY customer_state
ORDER BY revenue DESC;

-- ----------------------------------------------------------------------------
-- 7. DELIVERY PERFORMANCE (Operations KPI)
-- Why: Late delivery is a known driver of poor reviews / churn in
-- e-commerce. This connects operations data to the customer-experience
-- story, which is exactly the kind of cross-functional insight interviewers
-- look for.
-- ----------------------------------------------------------------------------
SELECT
    CASE WHEN is_late = 1 THEN 'Late' ELSE 'On-time/Early' END AS delivery_status,
    COUNT(*)                       AS n_orders,
    ROUND(AVG(avg_review_score),2) AS avg_review_score
FROM orders
WHERE delivery_days IS NOT NULL
GROUP BY delivery_status;

-- ----------------------------------------------------------------------------
-- 8. COHORT SIZE BASE (first-purchase month per customer)
-- Why: This is the SQL foundation for the cohort retention analysis done in
-- Python (pivoting month-over-month retention needs matrix reshaping that's
-- cleaner in pandas, but the cohort assignment itself belongs in SQL).
-- ----------------------------------------------------------------------------
WITH first_purchase AS (
    SELECT customer_unique_id, MIN(purchase_month) AS cohort_month
    FROM orders
    GROUP BY customer_unique_id
)
SELECT cohort_month, COUNT(*) AS cohort_size
FROM first_purchase
GROUP BY cohort_month
ORDER BY cohort_month;
