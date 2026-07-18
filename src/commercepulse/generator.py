from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from .config import GenerationProfile


CATEGORIES = ["Living", "Kitchen", "Bedroom", "Bathroom", "Lighting", "Decor", "Storage", "Outdoor"]
CHANNELS = ["web", "mobile_app", "marketplace", "store"]
DEVICES = ["desktop", "mobile", "tablet", "pos"]
COUNTRIES = ["AR", "MX", "CL", "UY"]


def _dates(rng: np.random.Generator, size: int, months: int, end: pd.Timestamp) -> pd.DatetimeIndex:
    days = months * 30
    offsets = rng.integers(0, days, size=size)
    dates = end - pd.to_timedelta(offsets, unit="D")
    month = dates.month.to_numpy()
    seasonal_keep = np.where(np.isin(month, [5, 11, 12]), 0.94, 0.78)
    reroll = rng.random(size) > seasonal_keep
    dates = dates.where(~reroll, end - pd.to_timedelta(rng.integers(0, days, size=size), unit="D"))
    return pd.DatetimeIndex(dates).floor("min")


def generate(profile: GenerationProfile, seed: int = 20260717) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    end = pd.Timestamp("2026-06-30 23:59:00")

    channels = pd.DataFrame({"channel_id": range(1, 5), "channel_name": CHANNELS})
    stores = pd.DataFrame({
        "store_id": np.arange(1, profile.stores + 1),
        "store_name": [f"Luma Hub {i:03d}" for i in range(1, profile.stores + 1)],
        "country": rng.choice(COUNTRIES, profile.stores, p=[.52, .23, .17, .08]),
        "store_type": rng.choice(["store", "fulfillment_center", "dark_store"], profile.stores, p=[.6, .25, .15]),
    })
    categories = pd.DataFrame({"category_id": range(1, len(CATEGORIES) + 1), "category_name": CATEGORIES})
    products = pd.DataFrame({
        "product_id": np.arange(1, profile.products + 1),
        "sku": [f"LHM-{i:05d}" for i in range(1, profile.products + 1)],
        "product_name": [f"Luma {CATEGORIES[(i - 1) % len(CATEGORIES)]} {i:04d}" for i in range(1, profile.products + 1)],
        "category_id": rng.integers(1, len(CATEGORIES) + 1, profile.products),
        "list_price": np.round(rng.lognormal(4.25, .72, profile.products), 2),
    })
    products["unit_cost"] = np.round(products["list_price"] * rng.uniform(.38, .82, profile.products), 2)
    low_margin = rng.choice(products.index, max(1, profile.products // 12), replace=False)
    products.loc[low_margin, "unit_cost"] = np.round(products.loc[low_margin, "list_price"] * rng.uniform(.86, .97, len(low_margin)), 2)

    signup_dates = _dates(rng, profile.customers, profile.months, end)
    customers = pd.DataFrame({
        "customer_id": np.arange(1, profile.customers + 1),
        "email_hash": [f"cust_{i:07d}@masked.local" for i in range(1, profile.customers + 1)],
        "signup_date": signup_dates,
        "acquisition_channel": rng.choice(CHANNELS, profile.customers, p=[.38, .25, .22, .15]),
        "country": rng.choice(COUNTRIES, profile.customers, p=[.52, .23, .17, .08]),
        "age_band": rng.choice(["18-24", "25-34", "35-44", "45-54", "55+"], profile.customers, p=[.13, .31, .27, .18, .11]),
        "loyalty_tier": rng.choice(["none", "silver", "gold"], profile.customers, p=[.68, .24, .08]),
    })

    campaigns = pd.DataFrame({
        "campaign_id": np.arange(1, profile.campaigns + 1),
        "campaign_name": [f"Campaign {i:03d}" for i in range(1, profile.campaigns + 1)],
        "source": rng.choice(["google", "meta", "email", "affiliate", "retail_media"], profile.campaigns),
        "objective": rng.choice(["acquisition", "retention", "conversion"], profile.campaigns, p=[.48, .2, .32]),
    })
    spend_rows = profile.campaigns * profile.months
    month_index = pd.period_range(end=end, periods=profile.months, freq="M").astype(str)
    campaign_spend = pd.DataFrame({
        "campaign_id": np.repeat(campaigns["campaign_id"].to_numpy(), profile.months),
        "month": np.tile(month_index, profile.campaigns),
        "spend": np.round(rng.lognormal(9.05, .62, spend_rows), 2),
        "impressions": rng.integers(50_000, 2_500_000, spend_rows),
        "clicks": rng.integers(1_000, 85_000, spend_rows),
    })

    promotions = pd.DataFrame({
        "promotion_id": np.arange(1, 9),
        "promotion_name": ["Welcome 10", "Bundle Home", "Free Shipping", "Weekend 15", "App Exclusive", "Clearance", "Loyalty", "None"],
        "discount_rate": [.10, .12, .06, .15, .08, .25, .07, 0.0],
    })

    activity = rng.pareto(2.2, profile.customers) + .12
    activity /= activity.sum()
    order_ts = _dates(rng, profile.orders, profile.months, end)
    orders = pd.DataFrame({
        "order_id": np.arange(1, profile.orders + 1),
        "customer_id": rng.choice(customers["customer_id"], profile.orders, p=activity),
        "order_ts": order_ts,
        "channel": rng.choice(CHANNELS, profile.orders, p=[.36, .27, .19, .18]),
        "store_id": rng.integers(1, profile.stores + 1, profile.orders),
        "campaign_id": rng.choice(np.append(campaigns["campaign_id"].to_numpy(), [0]), profile.orders),
        "promotion_id": rng.choice(promotions["promotion_id"], profile.orders, p=[.08, .1, .13, .1, .09, .06, .09, .35]),
        "status": rng.choice(["completed", "cancelled", "refunded"], profile.orders, p=[.92, .045, .035]),
    })

    base_orders = np.arange(1, profile.orders + 1)
    extra = rng.integers(1, profile.orders + 1, max(0, profile.order_items - profile.orders))
    item_order_ids = np.concatenate([base_orders, extra])[: profile.order_items]
    rng.shuffle(item_order_ids)
    product_popularity = rng.pareto(1.8, profile.products) + .2
    product_popularity /= product_popularity.sum()
    item_product_ids = rng.choice(products["product_id"], profile.order_items, p=product_popularity)
    product_lookup = products.set_index("product_id")
    item_prices = product_lookup.loc[item_product_ids, "list_price"].to_numpy()
    item_costs = product_lookup.loc[item_product_ids, "unit_cost"].to_numpy()
    qty = rng.choice([1, 2, 3, 4], profile.order_items, p=[.72, .2, .06, .02])
    discount = rng.choice([0, .05, .10, .15, .25], profile.order_items, p=[.54, .13, .17, .1, .06])
    returned = rng.random(profile.order_items) < .075
    order_items = pd.DataFrame({
        "order_item_id": np.arange(1, profile.order_items + 1),
        "order_id": item_order_ids,
        "product_id": item_product_ids,
        "quantity": qty,
        "unit_price": np.round(item_prices, 2),
        "discount_rate": discount,
        "unit_cost": np.round(item_costs, 2),
        "returned": returned,
    })
    order_items["gross_sales"] = np.round(order_items["quantity"] * order_items["unit_price"], 2)
    order_items["net_revenue"] = np.round(order_items["gross_sales"] * (1 - order_items["discount_rate"]) * np.where(returned, 0, 1), 2)
    order_items["gross_margin"] = np.round(order_items["net_revenue"] - order_items["quantity"] * order_items["unit_cost"] * np.where(returned, 0, 1), 2)

    sessions = pd.DataFrame({
        "session_id": [f"S{i:09d}" for i in range(1, profile.sessions + 1)],
        "customer_id": rng.choice(np.append(customers["customer_id"].to_numpy(), [0]), profile.sessions),
        "session_start": _dates(rng, profile.sessions, profile.months, end),
        "device": rng.choice(DEVICES[:3], profile.sessions, p=[.33, .58, .09]),
        "source": rng.choice(["organic", "google", "meta", "email", "direct", "affiliate"], profile.sessions),
        "campaign_id": rng.choice(np.append(campaigns["campaign_id"].to_numpy(), [0]), profile.sessions),
    })
    session_positions = np.arange(profile.sessions)
    journey_depth = rng.choice([0, 1, 2, 3, 4], profile.sessions, p=[.45, .23, .14, .09, .09])
    position_parts = [session_positions[journey_depth >= stage_number] for stage_number in range(5)]
    stage_parts = [np.full(len(positions), stage_number, dtype=int) for stage_number, positions in enumerate(position_parts)]
    event_positions = np.concatenate(position_parts)
    stage = np.concatenate(stage_parts)
    if len(event_positions) < profile.digital_events:
        extras = profile.digital_events - len(event_positions)
        event_positions = np.concatenate([event_positions, rng.integers(0, profile.sessions, extras)])
        stage = np.concatenate([stage, np.zeros(extras, dtype=int)])
    event_positions = event_positions[: profile.digital_events]
    stage = stage[: profile.digital_events]
    shuffle = rng.permutation(profile.digital_events)
    event_positions, stage = event_positions[shuffle], stage[shuffle]
    event_sessions = sessions["session_id"].to_numpy()[event_positions]
    event_types = np.array(["product_view", "add_to_cart", "checkout_start", "payment_attempt", "purchase"])[stage]
    session_starts = pd.to_datetime(sessions["session_start"]).to_numpy()[event_positions]
    event_times = session_starts + pd.to_timedelta(stage * 4 + rng.integers(0, 3, profile.digital_events), unit="m")
    digital_events = pd.DataFrame({
        "event_id": [f"E{i:010d}" for i in range(1, profile.digital_events + 1)],
        "session_id": event_sessions,
        "event_ts": event_times,
        "event_type": event_types,
        "product_id": rng.integers(1, profile.products + 1, profile.digital_events),
    })
    missing_idx = rng.choice(digital_events.index, max(1, profile.digital_events // 250), replace=False)
    digital_events.loc[missing_idx, "session_id"] = None
    duplicate_rows = digital_events.sample(frac=.008, random_state=seed)
    digital_events = pd.concat([digital_events, duplicate_rows], ignore_index=True)

    completed_orders = orders.loc[orders["status"] == "completed", "order_id"]
    payments = pd.DataFrame({
        "payment_id": np.arange(1, len(completed_orders) + 1),
        "order_id": completed_orders.to_numpy(),
        "payment_method": rng.choice(["card", "wallet", "bank_transfer", "cash"], len(completed_orders), p=[.57, .2, .13, .1]),
        "payment_status": "captured",
    })
    returns = order_items.loc[order_items["returned"], ["order_item_id", "order_id", "product_id", "net_revenue"]].copy()
    returns.insert(0, "return_id", np.arange(1, len(returns) + 1))
    returns["return_reason"] = rng.choice(["damaged", "not_as_expected", "wrong_size", "late_delivery"], len(returns))

    inventory_rows = profile.products * profile.stores * profile.months
    inventory = pd.DataFrame({
        "month": np.tile(month_index, profile.products * profile.stores),
        "product_id": np.repeat(np.arange(1, profile.products + 1), profile.stores * profile.months),
        "store_id": np.tile(np.repeat(np.arange(1, profile.stores + 1), profile.months), profile.products),
        "on_hand_units": rng.poisson(18, inventory_rows),
        "units_sold": rng.poisson(14, inventory_rows),
    })
    stockouts = rng.random(inventory_rows) < .065
    inventory.loc[stockouts, "on_hand_units"] = 0

    experiment_names = ["Product Page", "Checkout Flow", "Free Shipping", "Recommendations"][: profile.experiments]
    assignments_per_exp = max(1_000, profile.customers // 2)
    assignment_parts = []
    for exp_id, name in enumerate(experiment_names, start=1):
        variant = rng.choice(["control", "treatment"], assignments_per_exp)
        base_rate = [.092, .16, .11, .075][exp_id - 1]
        lift = [.009, .018, .004, .012][exp_id - 1]
        converted = rng.random(assignments_per_exp) < (base_rate + np.where(variant == "treatment", lift, 0))
        assignment_parts.append(pd.DataFrame({
            "experiment_id": exp_id,
            "experiment_name": name,
            "customer_id": rng.choice(customers["customer_id"], assignments_per_exp, replace=True),
            "variant": variant,
            "converted": converted,
            "revenue": np.round(np.where(converted, rng.lognormal(4.5, .55, assignments_per_exp), 0), 2),
            "returned": converted & (rng.random(assignments_per_exp) < .07),
        }))
    ab_assignments = pd.concat(assignment_parts, ignore_index=True)
    ab_experiments = pd.DataFrame({
        "experiment_id": range(1, len(experiment_names) + 1),
        "experiment_name": experiment_names,
        "primary_metric": "conversion_rate",
        "guardrail_metric": "return_rate",
    })

    return {
        "customers": customers, "products": products, "categories": categories, "channels": channels,
        "stores": stores, "campaigns": campaigns, "campaign_spend": campaign_spend,
        "promotions": promotions, "orders": orders, "order_items": order_items, "sessions": sessions,
        "digital_events": digital_events, "payments": payments, "returns": returns,
        "inventory_snapshots": inventory, "ab_experiments": ab_experiments,
        "ab_assignments": ab_assignments,
        "generation_metadata": {"profile": asdict(profile), "seed": seed, "generated_at": datetime.utcnow().isoformat() + "Z"},
    }
