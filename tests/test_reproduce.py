import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from reproduce import compare_hourly
from study import FIELDS


class ReproductionTests(unittest.TestCase):
    def setUp(self):
        # Artificial unit-test observations; not environmental measurements.
        self.frame = pd.DataFrame([
            ["2023-01-01 00:00", 20, 1, 7, 4, 1, 6],
            ["2023-01-01 01:15", 21, 1, 7, 5, 1, 5],
        ], columns=FIELDS)

    def test_column_order_does_not_change_values(self):
        self.assertTrue(compare_hourly(self.frame, self.frame[FIELDS[::-1]]))

    def test_changed_measurement_is_rejected(self):
        other = self.frame.copy()
        other.loc[0, "do"] = 7
        with self.assertRaises(AssertionError):
            compare_hourly(self.frame, other)

    def test_duplicate_hour_is_rejected(self):
        other = self.frame.copy()
        other.loc[1, "timestamp"] = "2023-01-01 00:15"
        with self.assertRaises(ValueError):
            compare_hourly(self.frame, other)


if __name__ == "__main__":
    unittest.main()
