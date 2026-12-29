import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import prevalence_analysis as pa


class PrevalenceTests(unittest.TestCase):
    def test_fixed_threshold_and_first_complete_missed_event(self):
        raw = pd.DataFrame({
            "timestamp": pd.to_datetime(["2025-01-01 00:00", "2025-01-01 00:15", "2025-01-01 01:00"]),
            "do": [5., 4., 4.],
            "temperature": [10., 10., 10.],
            "salinity": [1., 1., 1.],
            "ph": [7., 7., 7.],
            "turbidity": [2., 2., 2.],
            "depth": [1., 1., 1.],
        })
        hourly = raw.iloc[[0,2]]
        result = pa.summarize(raw, raw, hourly, 24)
        self.assertEqual(result["hourly_low"], 1)
        self.assertEqual(result["complete_any_low_hours"], 2)
        self.assertEqual(result["any_low_hours_missed_by_first_complete"], 1)
        self.assertAlmostEqual(result["hourly_prevalence"], .5)
        self.assertAlmostEqual(result["raw_nonnegative_do_prevalence"], 2/3)

    def test_month_decomposition_sums_to_observed_difference(self):
        train = [{"month": m, "hourly_n": 100, "hourly_low": 10 if m == 7 else 0}
                 for m in range(1, 13)]
        test = [{"month": m, "hourly_n": 200 if m == 7 else 100,
                 "hourly_low": 60 if m == 7 else 0} for m in range(1, 13)]
        d = pa.month_decomposition(train, test)
        self.assertAlmostEqual(d["training_rates_test_month_weights"], 20/1300)
        self.assertAlmostEqual(d["month_composition_difference"] +
                               d["within_month_difference"], d["observed_difference"])
        self.assertAlmostEqual(d["within_month_difference"], 40/1300)
        with self.assertRaises(ValueError):
            pa.month_decomposition(train, list(reversed(test)))

    def test_empty_divisors_and_hash_guard(self):
        self.assertIsNone(pa.frac(0, 0))
        with patch.object(pa, "digest", return_value="wrong"):
            with self.assertRaisesRegex(ValueError, "original raw"):
                pa.analyze("unavailable", "unavailable")


if __name__ == "__main__":
    unittest.main()
