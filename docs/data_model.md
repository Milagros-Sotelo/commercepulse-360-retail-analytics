# Dimensional model

| Table | Grain |
|---|---|
| fact_orders | One row per order |
| fact_order_items | One row per product line in an order |
| fact_sessions | One row per digital session |
| fact_digital_events | One row per validated event |
| fact_campaign_performance | One row per campaign and month |
| fact_returns | One row per returned order line |
| fact_inventory | One row per product, store and month |
| fact_experiments | One row per experiment assignment |
| dim_customer | One canonical customer identity |
| dim_product | One sellable SKU |
| dim_category | One merchandise category |
| dim_channel | One commerce channel |
| dim_campaign | One marketing campaign |
| dim_date | One calendar date |
| dim_device | One standardized device family |
| dim_store | One store or operating center |
| dim_promotion | One promotion definition |
| dim_geography | One country geography |

All fact-to-dimension relationships are many-to-one. Customer unification preserves the source customer ID and adds a canonical key.

