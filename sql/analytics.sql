-- Net sales, margin and rolling monthly trend
WITH monthly AS (
    SELECT date_trunc('month', order_ts) AS month,
           SUM(net_revenue) AS net_revenue,
           SUM(gross_margin) AS gross_margin,
           COUNT(DISTINCT order_id) AS orders
    FROM fact_orders WHERE status = 'completed' GROUP BY 1
)
SELECT *, net_revenue / NULLIF(orders, 0) AS average_order_value,
       SUM(net_revenue) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS rolling_3m_revenue
FROM monthly ORDER BY month;

-- Cohort retention
WITH first_order AS (
    SELECT customer_id, date_trunc('month', MIN(order_ts)) AS cohort_month
    FROM fact_orders WHERE status = 'completed' GROUP BY customer_id
), activity AS (
    SELECT o.customer_id, f.cohort_month, date_trunc('month', o.order_ts) AS activity_month
    FROM fact_orders o JOIN first_order f USING (customer_id) WHERE o.status = 'completed'
), cohort_activity AS (
    SELECT cohort_month,
           EXTRACT(YEAR FROM age(activity_month, cohort_month)) * 12 + EXTRACT(MONTH FROM age(activity_month, cohort_month)) AS period_number,
           COUNT(DISTINCT customer_id) AS customers
    FROM activity GROUP BY 1,2
)
SELECT *, customers / NULLIF(MAX(customers) OVER (PARTITION BY cohort_month), 0)::numeric AS retention_rate
FROM cohort_activity ORDER BY cohort_month, period_number;

-- Funnel with ordered stage timestamps
WITH session_stage AS (
    SELECT session_id,
      MIN(event_ts) FILTER (WHERE event_type='product_view') AS viewed_at,
      MIN(event_ts) FILTER (WHERE event_type='add_to_cart') AS carted_at,
      MIN(event_ts) FILTER (WHERE event_type='checkout_start') AS checkout_at,
      MIN(event_ts) FILTER (WHERE event_type='payment_attempt') AS payment_at,
      MIN(event_ts) FILTER (WHERE event_type='purchase') AS purchased_at
    FROM fact_digital_events GROUP BY session_id
)
SELECT COUNT(*) FILTER (WHERE viewed_at IS NOT NULL) AS product_views,
       COUNT(*) FILTER (WHERE carted_at >= viewed_at) AS add_to_cart,
       COUNT(*) FILTER (WHERE checkout_at >= carted_at) AS checkout_start,
       COUNT(*) FILTER (WHERE payment_at >= checkout_at) AS payment_attempt,
       COUNT(*) FILTER (WHERE purchased_at >= payment_at) AS purchases
FROM session_stage;

-- RFM with percentiles
WITH customer_value AS (
    SELECT customer_id, CURRENT_DATE - MAX(order_ts)::date AS recency,
           COUNT(DISTINCT order_id) AS frequency, SUM(net_revenue) AS monetary,
           SUM(gross_margin) AS margin
    FROM fact_orders WHERE status='completed' GROUP BY customer_id
)
SELECT *, NTILE(5) OVER (ORDER BY recency DESC) AS r_score,
          NTILE(5) OVER (ORDER BY frequency) AS f_score,
          NTILE(5) OVER (ORDER BY monetary) AS m_score
FROM customer_value;

-- Campaign economics
SELECT c.campaign_name, SUM(p.spend) AS spend, SUM(o.net_revenue) AS revenue,
       SUM(o.net_revenue) / NULLIF(SUM(p.spend),0) AS roas,
       SUM(o.gross_margin) - SUM(p.spend) AS margin_after_ad_spend
FROM dim_campaign c
LEFT JOIN fact_campaign_performance p USING(campaign_id)
LEFT JOIN fact_orders o USING(campaign_id)
GROUP BY c.campaign_name ORDER BY margin_after_ad_spend DESC;

-- Inventory risk
SELECT product_id, AVG(on_hand_units) AS avg_on_hand,
       AVG(units_sold) AS avg_units_sold,
       AVG((on_hand_units = 0)::int) AS stockout_rate,
       30 * AVG(on_hand_units) / NULLIF(AVG(units_sold),0) AS days_of_inventory
FROM fact_inventory GROUP BY product_id ORDER BY stockout_rate DESC;

