from __future__ import annotations

import numpy as np
import pandas as pd


FUNNEL_STAGES = ["product_view", "add_to_cart", "checkout_start", "payment_attempt", "purchase"]


def build_order_mart(orders: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    totals = items.groupby("order_id", as_index=False).agg(
        gross_sales=("gross_sales", "sum"),
        net_revenue=("net_revenue", "sum"),
        gross_margin=("gross_margin", "sum"),
        units=("quantity", "sum"),
        returned_items=("returned", "sum"),
    )
    mart = orders.merge(totals, on="order_id", how="left", validate="one_to_one")
    numeric = ["gross_sales", "net_revenue", "gross_margin", "units", "returned_items"]
    mart[numeric] = mart[numeric].fillna(0)
    mart.loc[mart["status"].eq("cancelled"), ["net_revenue", "gross_margin"]] = 0
    mart["order_date"] = pd.to_datetime(mart["order_ts"]).dt.date
    mart["order_month"] = pd.to_datetime(mart["order_ts"]).dt.to_period("M").astype(str)
    return mart


def build_funnel(events: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    valid = events.loc[events["event_type"].isin(FUNNEL_STAGES), ["session_id", "event_type", "event_ts"]].copy()
    valid["event_ts"] = pd.to_datetime(valid["event_ts"])
    first_events = valid.groupby(["session_id", "event_type"], as_index=False)["event_ts"].min()
    journey = first_events.pivot(index="session_id", columns="event_type", values="event_ts").reindex(columns=FUNNEL_STAGES)
    for stage_name in FUNNEL_STAGES:
        journey[stage_name] = pd.to_datetime(journey[stage_name], errors="coerce")
    ordered_masks = []
    previous_mask = journey[FUNNEL_STAGES[0]].notna()
    ordered_masks.append(previous_mask)
    for previous_stage, stage in zip(FUNNEL_STAGES, FUNNEL_STAGES[1:]):
        current_mask = previous_mask & journey[stage].notna() & (journey[stage] >= journey[previous_stage])
        ordered_masks.append(current_mask)
        previous_mask = current_mask
    rows = []
    previous = None
    for index, (stage, mask) in enumerate(zip(FUNNEL_STAGES, ordered_masks)):
        count = int(mask.sum())
        step_conversion = 1.0 if previous is None else (count / previous if previous else 0.0)
        if index == 0 or count == 0:
            median_minutes = 0.0
        else:
            elapsed = (journey.loc[mask, stage] - journey.loc[mask, FUNNEL_STAGES[index - 1]]).dt.total_seconds() / 60
            median_minutes = float(elapsed.median())
        rows.append({"stage": stage, "sessions": count, "step_conversion": step_conversion, "dropoff": 1 - step_conversion, "median_minutes_from_previous": median_minutes})
        previous = count
    result = pd.DataFrame(rows)
    result["overall_conversion"] = result["sessions"] / max(1, result.iloc[0]["sessions"])
    return result


def build_cohorts(order_mart: pd.DataFrame) -> pd.DataFrame:
    completed = order_mart.loc[order_mart["net_revenue"] > 0, ["customer_id", "order_ts", "net_revenue"]].copy()
    completed["order_period"] = pd.to_datetime(completed["order_ts"]).dt.to_period("M")
    completed["cohort"] = completed.groupby("customer_id")["order_period"].transform("min")
    completed["period_number"] = (completed["order_period"].dt.year - completed["cohort"].dt.year) * 12 + (
        completed["order_period"].dt.month - completed["cohort"].dt.month
    )
    cohort = completed.groupby(["cohort", "period_number"], as_index=False).agg(
        customers=("customer_id", "nunique"), revenue=("net_revenue", "sum")
    )
    sizes = cohort.loc[cohort["period_number"].eq(0), ["cohort", "customers", "revenue"]].rename(
        columns={"customers": "cohort_size", "revenue": "cohort_revenue"}
    )
    cohort = cohort.merge(sizes, on="cohort", how="left")
    cohort["retention_rate"] = cohort["customers"] / cohort["cohort_size"].replace(0, np.nan)
    cohort["revenue_retention"] = cohort["revenue"] / cohort["cohort_revenue"].replace(0, np.nan)
    cohort["cohort"] = cohort["cohort"].astype(str)
    return cohort.fillna(0)


def build_rfm(customers: pd.DataFrame, order_mart: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    completed = order_mart.loc[order_mart["net_revenue"] > 0].copy()
    reference = pd.Timestamp("2026-07-01")
    rfm = completed.groupby("customer_id", as_index=False).agg(
        last_order=("order_ts", "max"), frequency=("order_id", "nunique"),
        monetary=("net_revenue", "sum"), margin=("gross_margin", "sum"), returns=("returned_items", "sum")
    )
    rfm["recency_days"] = (reference - pd.to_datetime(rfm["last_order"])).dt.days.clip(lower=0)
    digital = sessions.groupby("customer_id")["session_id"].nunique().rename("digital_activity")
    rfm = customers[["customer_id", "acquisition_channel", "country"]].merge(rfm, on="customer_id", how="left").merge(digital, on="customer_id", how="left")
    fill = ["frequency", "monetary", "margin", "returns", "digital_activity"]
    rfm[fill] = rfm[fill].fillna(0)
    rfm["recency_days"] = rfm["recency_days"].fillna(999)
    freq_high = rfm["frequency"].quantile(.75)
    money_high = rfm["monetary"].quantile(.8)
    money_mid = rfm["monetary"].quantile(.5)
    conditions = [
        (rfm["frequency"] >= freq_high) & (rfm["monetary"] >= money_high) & (rfm["recency_days"] <= 60),
        (rfm["frequency"] >= freq_high) & (rfm["recency_days"] <= 120),
        (rfm["frequency"] <= 1) & (rfm["recency_days"] <= 60),
        (rfm["frequency"].between(2, max(2, freq_high))) & (rfm["recency_days"] <= 120),
        (rfm["monetary"] >= money_high) & (rfm["recency_days"] > 180),
        (rfm["monetary"] >= money_mid) & (rfm["recency_days"] > 180),
    ]
    labels = ["Champions", "Loyal", "New", "Potential Loyalists", "High-Value At Risk", "At Risk"]
    rfm["segment"] = np.select(conditions, labels, default="Hibernating")
    return rfm


def build_campaign_performance(order_mart: pd.DataFrame, campaign_spend: pd.DataFrame, campaigns: pd.DataFrame) -> pd.DataFrame:
    attributed = order_mart.loc[order_mart["campaign_id"] > 0].groupby("campaign_id", as_index=False).agg(
        orders=("order_id", "nunique"), customers=("customer_id", "nunique"),
        revenue=("net_revenue", "sum"), gross_margin=("gross_margin", "sum")
    )
    spend = campaign_spend.groupby("campaign_id", as_index=False).agg(spend=("spend", "sum"), clicks=("clicks", "sum"))
    perf = campaigns.merge(spend, on="campaign_id", how="left").merge(attributed, on="campaign_id", how="left").fillna(0)
    perf["roas"] = perf["revenue"] / perf["spend"].replace(0, np.nan)
    perf["cac"] = perf["spend"] / perf["customers"].replace(0, np.nan)
    perf["margin_after_ad_spend"] = perf["gross_margin"] - perf["spend"]
    return perf.fillna(0).sort_values("roas", ascending=False)


def build_product_performance(items: pd.DataFrame, products: pd.DataFrame, categories: pd.DataFrame) -> pd.DataFrame:
    perf = items.groupby("product_id", as_index=False).agg(
        units=("quantity", "sum"), revenue=("net_revenue", "sum"), gross_margin=("gross_margin", "sum"),
        return_rate=("returned", "mean"), average_discount=("discount_rate", "mean")
    )
    perf = perf.merge(products, on="product_id", how="left").merge(categories, on="category_id", how="left")
    perf["margin_pct"] = perf["gross_margin"] / perf["revenue"].replace(0, np.nan)
    return perf.fillna(0).sort_values("revenue", ascending=False)


def build_inventory_performance(inventory: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    perf = inventory.groupby("product_id", as_index=False).agg(
        snapshots=("month", "size"), stockout_rate=("on_hand_units", lambda s: (s == 0).mean()),
        avg_on_hand=("on_hand_units", "mean"), avg_units_sold=("units_sold", "mean")
    )
    perf["days_of_inventory"] = 30 * perf["avg_on_hand"] / perf["avg_units_sold"].replace(0, np.nan)
    return perf.merge(products[["product_id", "product_name", "category_id"]], on="product_id", how="left").fillna(0)


def executive_kpis(order_mart: pd.DataFrame, customers: pd.DataFrame, sessions: pd.DataFrame, events: pd.DataFrame, campaign_performance: pd.DataFrame) -> dict[str, float]:
    completed = order_mart.loc[order_mart["net_revenue"] > 0]
    customer_orders = completed.groupby("customer_id")["order_id"].nunique()
    funnel = build_funnel(events, sessions)
    purchases = int(funnel.loc[funnel["stage"].eq("purchase"), "sessions"].sum())
    views = int(funnel.loc[funnel["stage"].eq("product_view"), "sessions"].sum())
    total_spend = float(campaign_performance["spend"].sum())
    total_revenue = float(completed["net_revenue"].sum())
    return {
        "net_revenue": total_revenue,
        "gross_margin": float(completed["gross_margin"].sum()),
        "gross_margin_pct": float(completed["gross_margin"].sum() / max(1, total_revenue)),
        "orders": int(completed["order_id"].nunique()),
        "customers": int(completed["customer_id"].nunique()),
        "average_order_value": float(total_revenue / max(1, completed["order_id"].nunique())),
        "conversion_rate": float(purchases / max(1, views)),
        "repeat_purchase_rate": float((customer_orders >= 2).mean()),
        "return_rate": float(completed["returned_items"].sum() / max(1, completed["units"].sum())),
        "roas": float(total_revenue / max(1, total_spend)),
        "active_customer_rate": float(completed["customer_id"].nunique() / max(1, len(customers))),
    }
