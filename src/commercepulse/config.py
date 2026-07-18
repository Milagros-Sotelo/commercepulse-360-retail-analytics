from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GenerationProfile:
    name: str
    customers: int
    products: int
    orders: int
    order_items: int
    sessions: int
    digital_events: int
    campaigns: int
    stores: int
    months: int = 24
    experiments: int = 4


PROFILES = {
    "sample": GenerationProfile("sample", 4_000, 180, 12_000, 36_000, 30_000, 90_000, 18, 20),
    "full": GenerationProfile("full", 100_000, 2_000, 500_000, 1_500_000, 900_000, 3_000_000, 150, 200),
}


def get_profile(name: str) -> GenerationProfile:
    try:
        return PROFILES[name]
    except KeyError as exc:
        raise ValueError(f"Unknown profile {name!r}. Choose from: {', '.join(PROFILES)}") from exc

