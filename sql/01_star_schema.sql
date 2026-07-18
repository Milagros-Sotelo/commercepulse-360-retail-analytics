CREATE TABLE dim_customer (
    customer_key TEXT PRIMARY KEY, customer_id BIGINT NOT NULL, signup_date DATE,
    acquisition_channel TEXT, country TEXT, age_band TEXT, loyalty_tier TEXT
);
CREATE TABLE dim_product (
    product_id BIGINT PRIMARY KEY, sku TEXT UNIQUE, product_name TEXT,
    category_id BIGINT, list_price NUMERIC(14,2), unit_cost NUMERIC(14,2)
);
CREATE TABLE dim_category (category_id BIGINT PRIMARY KEY, category_name TEXT NOT NULL);
CREATE TABLE dim_channel (channel_id BIGINT PRIMARY KEY, channel_name TEXT UNIQUE NOT NULL);
CREATE TABLE dim_campaign (campaign_id BIGINT PRIMARY KEY, campaign_name TEXT, source TEXT, objective TEXT);
CREATE TABLE dim_date (date_key DATE PRIMARY KEY, year INTEGER, quarter INTEGER, month INTEGER, month_name TEXT, week INTEGER);
CREATE TABLE dim_device (device_id BIGSERIAL PRIMARY KEY, device_name TEXT UNIQUE NOT NULL);
CREATE TABLE dim_store (store_id BIGINT PRIMARY KEY, store_name TEXT, country TEXT, store_type TEXT);
CREATE TABLE dim_promotion (promotion_id BIGINT PRIMARY KEY, promotion_name TEXT, discount_rate NUMERIC(7,4));
CREATE TABLE dim_geography (geography_id BIGSERIAL PRIMARY KEY, country_code TEXT UNIQUE NOT NULL);

CREATE TABLE fact_orders (
    order_id BIGINT PRIMARY KEY, customer_id BIGINT NOT NULL, order_ts TIMESTAMP NOT NULL,
    channel TEXT, store_id BIGINT, campaign_id BIGINT, promotion_id BIGINT, status TEXT,
    gross_sales NUMERIC(18,2), net_revenue NUMERIC(18,2), gross_margin NUMERIC(18,2), units BIGINT
);
CREATE TABLE fact_order_items (
    order_item_id BIGINT PRIMARY KEY, order_id BIGINT NOT NULL, product_id BIGINT NOT NULL,
    quantity INTEGER, unit_price NUMERIC(14,2), discount_rate NUMERIC(7,4), unit_cost NUMERIC(14,2),
    returned BOOLEAN, gross_sales NUMERIC(18,2), net_revenue NUMERIC(18,2), gross_margin NUMERIC(18,2)
);
CREATE TABLE fact_sessions (session_id TEXT PRIMARY KEY, customer_id BIGINT, session_start TIMESTAMP, device TEXT, source TEXT, campaign_id BIGINT);
CREATE TABLE fact_digital_events (event_id TEXT PRIMARY KEY, session_id TEXT, event_ts TIMESTAMP, event_type TEXT, product_id BIGINT);
CREATE TABLE fact_campaign_performance (campaign_id BIGINT, month TEXT, spend NUMERIC(18,2), impressions BIGINT, clicks BIGINT);
CREATE TABLE fact_returns (return_id BIGINT PRIMARY KEY, order_item_id BIGINT, order_id BIGINT, product_id BIGINT, return_reason TEXT);
CREATE TABLE fact_inventory (month TEXT, product_id BIGINT, store_id BIGINT, on_hand_units BIGINT, units_sold BIGINT);
CREATE TABLE fact_experiments (experiment_id BIGINT, customer_id BIGINT, variant TEXT, converted BOOLEAN, revenue NUMERIC(18,2), returned BOOLEAN);

CREATE INDEX idx_orders_customer_ts ON fact_orders(customer_id, order_ts);
CREATE INDEX idx_events_session_type ON fact_digital_events(session_id, event_type, event_ts);
CREATE INDEX idx_items_product_order ON fact_order_items(product_id, order_id);

