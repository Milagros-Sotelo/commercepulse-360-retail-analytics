from __future__ import annotations

import unittest

import pandas as pd

from commercepulse.analytics import build_funnel, build_order_mart


class AnalyticsTests(unittest.TestCase):
    def test_net_revenue_and_margin(self):
        orders = pd.DataFrame({"order_id": [1], "customer_id": [1], "order_ts": ["2026-01-01"], "channel": ["web"], "store_id": [1], "campaign_id": [1], "promotion_id": [1], "status": ["completed"]})
        items = pd.DataFrame({"order_id": [1], "gross_sales": [100.0], "net_revenue": [90.0], "gross_margin": [40.0], "quantity": [2], "returned": [False]})
        mart = build_order_mart(orders, items)
        self.assertEqual(mart.loc[0, "net_revenue"], 90.0)
        self.assertEqual(mart.loc[0, "gross_margin"], 40.0)

    def test_funnel_counts_unique_sessions(self):
        events = pd.DataFrame([
            {"session_id": "s1", "event_type": "product_view", "event_ts": "2026-01-01 10:00"},
            {"session_id": "s1", "event_type": "add_to_cart", "event_ts": "2026-01-01 10:01"},
            {"session_id": "s1", "event_type": "checkout_start", "event_ts": "2026-01-01 10:02"},
            {"session_id": "s1", "event_type": "payment_attempt", "event_ts": "2026-01-01 10:03"},
            {"session_id": "s1", "event_type": "purchase", "event_ts": "2026-01-01 10:04"},
            {"session_id": "s2", "event_type": "product_view", "event_ts": "2026-01-01 10:00"},
        ])
        sessions = pd.DataFrame({"session_id": ["s1", "s2"]})
        funnel = build_funnel(events, sessions)
        self.assertEqual(int(funnel.loc[funnel["stage"].eq("product_view"), "sessions"].iloc[0]), 2)
        self.assertEqual(int(funnel.loc[funnel["stage"].eq("purchase"), "sessions"].iloc[0]), 1)

    def test_out_of_order_event_is_not_counted(self):
        events = pd.DataFrame([
            {"session_id": "s1", "event_type": "product_view", "event_ts": "2026-01-01 10:00"},
            {"session_id": "s1", "event_type": "add_to_cart", "event_ts": "2026-01-01 09:59"},
        ])
        funnel = build_funnel(events, pd.DataFrame({"session_id": ["s1"]}))
        self.assertEqual(int(funnel.loc[funnel["stage"].eq("add_to_cart"), "sessions"].iloc[0]), 0)


if __name__ == "__main__":
    unittest.main()
