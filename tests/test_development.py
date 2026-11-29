"""Regression checks for chronology, target isolation and model round trips."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import study
import tune


def fixture():
    # Artificial test fixtures only. No environmental data are used in CI.
    rows = []
    for year in (2022, 2023, 2024, 2025):
        for hour in range(24):
            rows.append([f"{year}-06-01 {hour:02d}:00", 15 + hour / 2,
                         .2, 7 + hour / 100, 10 + hour, 1, 10 - hour / 4])
    return pd.DataFrame(rows, columns=study.FIELDS)


class DevelopmentTests(unittest.TestCase):
    def test_held_out_targets_cannot_affect_development(self):
        frame = fixture()
        changed = frame.copy()
        changed.loc[changed.timestamp.str.startswith("2025"), "do"] = 9999
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ("original.csv", "changed.csv")]
            for data, path in zip((frame, changed), paths):
                data.to_csv(path, index=False)
            first, second = [tune.development_splits(path) for path in paths]
            for a, b in zip(first, second):
                pd.testing.assert_frame_equal(a, b)
            self.assertEqual([len(p) for p in first], [24, 24, 48, 24])
            self.assertEqual([set(p.timestamp.dt.year) for p in first],
                             [{2022}, {2023}, {2022, 2023}, {2024}])

    def test_duplicate_development_hour_is_rejected(self):
        frame = fixture()
        frame = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "duplicate.csv"
            frame.to_csv(path, index=False)
            with self.assertRaises(ValueError):
                tune.development_splits(path)

    def test_features_ignore_target_and_saturation(self):
        frame = fixture()
        frame["timestamp"] = pd.to_datetime(frame.timestamp)
        modified = frame.assign(do=9999, do_saturation=9999)
        a, b = [study.add_features(x)[study.MODEL_FEATURES] for x in (frame, modified)]
        pd.testing.assert_frame_equal(a, b)
        self.assertEqual(len(study.MODEL_FEATURES), 9)
        for name in ("season", "hour"):
            np.testing.assert_allclose(a[f"{name}_sin"]**2 + a[f"{name}_cos"]**2, 1)

    def test_seasonal_reference_ignores_validation_targets(self):
        frame = fixture()
        frame["timestamp"] = pd.to_datetime(frame.timestamp)
        train = frame.loc[frame.timestamp.dt.year == 2022]
        validation = frame.loc[frame.timestamp.dt.year == 2024]
        expected = np.full(len(validation), train.do.median())
        np.testing.assert_allclose(study.seasonal_prediction(train, validation.assign(do=9999)), expected)

    def test_all_model_families_fit_predict_and_reload(self):
        frame = fixture()
        frame["timestamp"] = pd.to_datetime(frame.timestamp)
        frame = study.add_features(frame)
        train = frame.loc[frame.timestamp.dt.year <= 2023]
        val = frame.loc[frame.timestamp.dt.year == 2024]
        with tempfile.TemporaryDirectory() as tmp, threadpool_limits(limits=2):
            for family, candidates in tune.CANDIDATES.items():
                with self.subTest(family=family):
                    model = tune.make_model(family, candidates[0])
                    model.fit(train[study.MODEL_FEATURES], train.do)
                    prediction = model.predict(val[study.MODEL_FEATURES])
                    self.assertEqual(prediction.shape, (len(val),))
                    self.assertTrue(np.isfinite(prediction).all())
                    if family == "ridge":
                        scaler = model.named_steps["standardscaler"]
                        np.testing.assert_allclose(scaler.mean_, train[study.MODEL_FEATURES].mean(), atol=1e-12)
                    path = Path(tmp) / (family + ".joblib")
                    joblib.dump(model, path)
                    np.testing.assert_allclose(joblib.load(path).predict(val[study.MODEL_FEATURES]), prediction)

    def test_preparation_rejects_conflicts_and_keeps_first_complete(self):
        frame = fixture().iloc[:4].copy()
        frame.loc[0, "temperature"] = np.nan
        recovered = frame.iloc[[0]].copy()
        recovered["timestamp"] = "2022-06-01 00:15"
        recovered["temperature"] = 16
        conflict = frame.iloc[[1]].assign(do=99)
        frame = pd.concat([frame, recovered, conflict, frame.iloc[[2]]], ignore_index=True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "raw.csv"
            frame.to_csv(path, index=False)
            clean, audit = study.prepare(path, {f: f for f in study.FIELDS})
            self.assertEqual(audit["exact_duplicates"], 1)
            self.assertEqual(audit["conflicting_timestamp_rows"], 2)
            self.assertEqual(audit["missing_by_field"]["temperature"], 1)
            self.assertEqual(len(clean), 3)
            self.assertEqual(clean.timestamp.iloc[0], pd.Timestamp("2022-06-01 00:15"))


if __name__ == "__main__":
    unittest.main()
