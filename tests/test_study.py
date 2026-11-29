import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import study


class StudyTests(unittest.TestCase):
    def test_hourly_selection_and_audit(self):
        # Artificial rows for a unit test only; not environmental observations.
        rows = [
            ["2023-06-01 00:00", 20, 2, 7, 4, 1, 4],
            ["2023-06-01 00:15", 20, 2, 7, 4, 1, 8],
            ["2023-06-01 01:00", 20, 2, 7, 4, 1, -1],
            ["2023-06-01 01:15", 20, 2, 7, 4, 1, 6],
            ["2026-01-01 00:00", 20, 2, 7, 4, 1, 6],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "unit_test.csv"
            pd.DataFrame(rows, columns=study.FIELDS).to_csv(path, index=False)
            clean, audit = study.prepare(path, {f: f for f in study.FIELDS})
        self.assertEqual(clean.do.tolist(), [4, 6])
        self.assertEqual(audit["raw_rows"], 5)
        self.assertEqual(audit["inadmissible_rows"], 1)
        self.assertEqual(audit["hourly_rows"], 2)
        self.assertAlmostEqual(audit["training_hourly_low_do_fraction"], 0.5)

    def test_chronological_split(self):
        frame = pd.DataFrame({"timestamp": pd.to_datetime(["2023-01-01", "2024-01-01", "2025-01-01"])})
        train, validation, test = study.split(frame)
        self.assertLess(train.timestamp.max(), validation.timestamp.min())
        self.assertLess(validation.timestamp.max(), test.timestamp.min())

    def test_metrics(self):
        result = study.metrics([4, 6, 3], [4.5, 4.5, 6])
        self.assertAlmostEqual(result["low_do_recall"], 0.5)
        self.assertAlmostEqual(result["low_do_precision"], 0.5)
        self.assertIsNone(study.metrics([6, 7], [6, 7])["low_do_recall"])

    def test_legacy_test_route_is_disabled(self):
        with self.assertRaisesRegex(ValueError, "Legacy test route disabled"):
            study.experiment(None, None, evaluate_test=True)
        with self.assertRaisesRegex(ValueError, "Legacy test route disabled"):
            study.run(None, None, None, evaluate_test=True)

    def test_feature_exclusion(self):
        self.assertNotIn(study.TARGET, study.MODEL_FEATURES)
        self.assertNotIn("do_saturation", study.MODEL_FEATURES)


if __name__ == "__main__":
    unittest.main()
