from __future__ import annotations

import unittest

import pandas as pd

from commercepulse.quality import clean_digital_events, unify_customer_identity


class QualityTests(unittest.TestCase):
    def test_duplicate_and_rejection_are_documented(self):
        events = pd.DataFrame([
            {"event_id": "1", "session_id": "s1", "event_ts": "2026-01-01", "event_type": "product_view"},
            {"event_id": "1", "session_id": "s1", "event_ts": "2026-01-01", "event_type": "product_view"},
            {"event_id": "2", "session_id": None, "event_ts": "2026-01-01", "event_type": "purchase"},
        ])
        result = clean_digital_events(events)
        self.assertEqual(len(result.clean_events), 1)
        self.assertEqual(len(result.duplicate_events), 1)
        self.assertEqual(len(result.rejected_events), 1)

    def test_customer_identity_is_stable(self):
        frame = pd.DataFrame({"customer_id": [1, 2], "email_hash": [" A@X.COM ", None]})
        result = unify_customer_identity(frame)
        self.assertEqual(result.loc[0, "customer_key"], "a@x.com")
        self.assertEqual(result.loc[1, "customer_key"], "customer:2")


if __name__ == "__main__":
    unittest.main()

