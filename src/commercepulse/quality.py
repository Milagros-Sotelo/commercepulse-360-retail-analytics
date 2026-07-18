from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class QualityResult:
    clean_events: pd.DataFrame
    rejected_events: pd.DataFrame
    duplicate_events: pd.DataFrame
    report: pd.DataFrame


def clean_digital_events(events: pd.DataFrame) -> QualityResult:
    required = {"event_id", "session_id", "event_ts", "event_type"}
    missing = required.difference(events.columns)
    if missing:
        raise ValueError(f"digital_events is missing columns: {sorted(missing)}")

    working = events.copy()
    working["event_ts"] = pd.to_datetime(working["event_ts"], errors="coerce", utc=False)
    duplicate_mask = working.duplicated(subset=["event_id"], keep="first")
    duplicate_events = working.loc[duplicate_mask].assign(rejection_reason="technical_duplicate")
    working = working.loc[~duplicate_mask].copy()
    invalid_mask = working["session_id"].isna() | working["event_ts"].isna() | ~working["event_type"].isin(
        ["product_view", "add_to_cart", "checkout_start", "payment_attempt", "purchase"]
    )
    rejected = working.loc[invalid_mask].copy()
    rejected["rejection_reason"] = "missing_key_or_invalid_event"
    clean = working.loc[~invalid_mask].copy()

    report = pd.DataFrame([
        {"check": "input_rows", "value": len(events), "status": "info"},
        {"check": "technical_duplicates", "value": len(duplicate_events), "status": "documented"},
        {"check": "rejected_rows", "value": len(rejected), "status": "documented"},
        {"check": "clean_rows", "value": len(clean), "status": "passed"},
        {"check": "event_id_unique", "value": int(clean["event_id"].is_unique), "status": "passed" if clean["event_id"].is_unique else "failed"},
    ])
    return QualityResult(clean, rejected, duplicate_events, report)


def unify_customer_identity(customers: pd.DataFrame) -> pd.DataFrame:
    required = {"customer_id", "email_hash"}
    if not required.issubset(customers.columns):
        raise ValueError("customers requires customer_id and email_hash")
    unified = customers.copy()
    normalized = unified["email_hash"].fillna("").str.strip().str.lower()
    fallback = unified["customer_id"].map(lambda value: f"customer:{int(value)}")
    unified["customer_key"] = normalized.where(normalized.ne(""), fallback)
    if unified["customer_key"].duplicated().any():
        canonical = unified.groupby("customer_key")["customer_id"].transform("min")
        unified["canonical_customer_id"] = canonical
    else:
        unified["canonical_customer_id"] = unified["customer_id"]
    return unified

