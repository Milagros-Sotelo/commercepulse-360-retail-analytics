from __future__ import annotations

import unittest

import pandas as pd

from commercepulse.analytics import build_campaign_performance, build_cohorts, build_rfm
from commercepulse.config import get_profile


class BusinessMetricTests(unittest.TestCase):
    def test_full_profile_meets_portfolio_scale(self):
        profile = get_profile("full")
        self.assertGreaterEqual(profile.customers, 100_000)
        self.assertGreaterEqual(profile.orders, 500_000)
        self.assertGreaterEqual(profile.order_items, 1_500_000)
        self.assertGreaterEqual(profile.digital_events, 3_000_000)

    def test_roas_and_cac(self):
        order_mart = pd.DataFrame({"campaign_id": [1, 1], "order_id": [1, 2], "customer_id": [10, 11], "net_revenue": [300.0, 200.0], "gross_margin": [120.0, 80.0]})
        spend = pd.DataFrame({"campaign_id": [1], "spend": [100.0], "clicks": [50]})
        campaigns = pd.DataFrame({"campaign_id": [1], "campaign_name": ["A"], "source": ["email"], "objective": ["conversion"]})
        result = build_campaign_performance(order_mart, spend, campaigns).iloc[0]
        self.assertEqual(result["roas"], 5.0)
        self.assertEqual(result["cac"], 50.0)
        self.assertEqual(result["margin_after_ad_spend"], 100.0)

    def test_cohort_retention(self):
        mart = pd.DataFrame({
            "customer_id": [1, 1, 2], "order_ts": ["2026-01-10", "2026-02-10", "2026-01-15"],
            "net_revenue": [100.0, 80.0, 60.0],
        })
        cohorts = build_cohorts(mart)
        month_one = cohorts.loc[cohorts["period_number"].eq(1), "retention_rate"].iloc[0]
        self.assertEqual(month_one, .5)


if __name__ == "__main__":
    unittest.main()
