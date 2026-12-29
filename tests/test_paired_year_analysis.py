"""Tests use artificial observations only; no private snapshot required."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import paired_year_analysis as analysis


def fixture():
    return pd.DataFrame([
        dict(timestamp=pd.Timestamp(f"{year}-06-01"), temperature=20,
             salinity=1, ph=7, turbidity=10, depth=1, do=4.0)
        for year in range(2003, 2026)
    ])


class PairedYearTests(unittest.TestCase):
    def test_heldout_target_isolation(self):
        frame = fixture()
        modified = frame.copy()
        modified.loc[modified.timestamp.dt.year == 2025, "do"] = np.nan
        pd.testing.assert_frame_equal(analysis.development_rows(frame),
                                      analysis.development_rows(modified))

    def test_folds_have_no_overlap_and_no_test_year(self):
        df = analysis.development_rows(fixture())
        validation = []
        for year in analysis.YEARS:
            train, val = analysis.annual_fold(df, year)
            self.assertEqual(len(train), year - 2003)
            self.assertLess(train.timestamp.max(), val.timestamp.min())
            self.assertEqual(set(val.timestamp.dt.year), {year})
            validation.extend(val.index)
        self.assertEqual(len(validation), len(set(validation)))
        self.assertEqual(len(validation), 10)
        with self.assertRaises(ValueError):
            analysis.annual_fold(df, 2025)
        with self.assertRaises(ValueError):
            analysis.annual_fold(fixture(), 2024)

    def test_features_differ_only_in_turbidity(self):
        self.assertEqual(len(analysis.FEATURE_SETS["HGB8"]), 8)
        self.assertEqual(len(analysis.FEATURE_SETS["HGB9"]), 9)
        self.assertEqual([x for x in analysis.FEATURE_SETS["HGB9"] if x != "turbidity"],
                         analysis.FEATURE_SETS["HGB8"])
        self.assertEqual(analysis.PARAMS, dict(learning_rate=.1, max_iter=150,
                         max_leaf_nodes=63, early_stopping=False, random_state=42))

    def test_confusion_and_strict_boundary(self):
        m = analysis.metrics([4, 4, 5, 6], [4, 5, 4, 6])
        self.assertEqual([m[k] for k in ("true_positive", "false_positive",
                                        "false_negative", "true_negative")], [1, 1, 1, 1])
        self.assertEqual(m["low_do_precision"], .5)
        self.assertEqual(m["low_do_recall"], .5)
        self.assertEqual(m["low_do_f1"], .5)
        self.assertIsNone(analysis.metrics([5, 6], [5, 6])["low_do_recall"])

    def test_paired_direction_and_descriptive_sd(self):
        a = analysis.metrics([4, 6], [4, 6])
        b = analysis.metrics([4, 6], [5, 5])
        d = analysis.paired_difference(a, b)
        self.assertEqual(d["rmse"], -1)
        self.assertEqual(d["low_do_recall"], 1)
        self.assertIsNone(d["low_do_precision"])
        self.assertAlmostEqual(analysis.describe([-1, 1])["sd"], np.sqrt(2))

    def test_pooled_metric_is_not_mean_of_annual_rmse(self):
        m = analysis.metrics([4, 4, 4, 6], [5, 5, 5, 6])
        self.assertAlmostEqual(m["rmse"], np.sqrt(.75))
        self.assertNotEqual(m["rmse"], .5)

    def test_invalid_snapshot_and_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fake.csv"
            fixture().to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, "snapshot"):
                analysis.load_development(path)
        frame = fixture()
        with self.assertRaises(ValueError):
            analysis.development_rows(pd.concat([frame, frame.iloc[[0]]]))


if __name__ == "__main__":
    unittest.main()
