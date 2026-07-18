from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from commercepulse.experimentation import analyze_experiment, required_sample_size


class ExperimentationTests(unittest.TestCase):
    def test_sample_size_is_positive(self):
        self.assertGreater(required_sample_size(.10, .01), 1_000)

    def test_experiment_returns_decision_fields(self):
        rng = np.random.default_rng(7)
        n = 5_000
        variant = np.repeat(["control", "treatment"], n)
        rates = np.where(variant == "treatment", .12, .10)
        assignments = pd.DataFrame({
            "experiment_id": 1, "experiment_name": "test", "customer_id": np.arange(2*n),
            "variant": variant, "converted": rng.random(2*n) < rates,
            "revenue": 0.0, "returned": False,
        })
        summary, decision = analyze_experiment(assignments, 1)
        self.assertEqual(len(summary), 2)
        self.assertIn("p_value", decision)
        self.assertIn("recommendation", decision)


if __name__ == "__main__":
    unittest.main()

