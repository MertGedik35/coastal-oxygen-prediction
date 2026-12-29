import json
import sys
import tempfile
import unittest

import pandas as pd
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import threshold_analysis as ta


class ThresholdTests(unittest.TestCase):
    def test_actual_definition_stays_fixed_and_alerts_are_strict(self):
        rows = ta.threshold_rows([4.9, 5.0, 4.0, 6.0], [5.0, 5.4, 5.5, 6.0])
        self.assertEqual([(r["tp"], r["fp"], r["fn"], r["tn"]) for r in rows],
                         [(0, 0, 2, 2), (1, 1, 1, 1), (2, 1, 0, 1)])
        self.assertEqual([r["actual_low"] for r in rows], [2, 2, 2])
        self.assertIsNone(rows[0]["precision"])
        self.assertEqual(rows[1]["f1"], 0.5)
        self.assertAlmostEqual(rows[2]["f1"], 0.8)

    def test_undefined_and_invalid_inputs(self):
        rows = ta.threshold_rows([7.0], [7.0])
        self.assertTrue(all(r["recall"] is None and r["f1"] is None for r in rows))
        with self.assertRaises(ValueError):
            ta.select_development_threshold(rows)
        for a, p in [([], []), ([1.0], [1.0, 2.0]), ([float("nan")], [1.0])]:
            with self.assertRaises(ValueError):
                ta.threshold_rows(a, p)

    def test_selection_uses_f1_and_lower_threshold_breaks_ties(self):
        self.assertEqual(ta.select_development_threshold(
            ta.threshold_rows([4.0, 6.0], [4.0, 6.5])), 5.0)
        self.assertEqual(ta.select_development_threshold(
            ta.threshold_rows([4.0, 6.0], [5.6, 6.5])), 6.0)

    def test_saved_test_is_read_only_and_rejects_changed_prediction_hash(self):
        spec = ta.protocol()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dev, manifest, predictions = (root / name for name in ("dev.json", "manifest.json", "pred.csv"))
            rows = ta.threshold_rows([4.0, 6.0], [4.0, 6.5])
            dev.write_text(json.dumps({
                "stage": "retrospective_development_2024", "test_scored": False,
                "selection_rule": ta.RULE, "input_sha256": spec["input_sha256"],
                "protocol_id": spec["protocol_id"], "actual_threshold_mg_L": 5.0,
                "selected_development_threshold_mg_L": 5.0, "rows": rows,
            }))
            manifest.write_text(json.dumps({
                "status": "completed", "test_used": True,
                "protocol": {"protocol_id": spec["protocol_id"]},
                "artifacts": {"test_predictions.csv": "known-prediction-hash"},
            }))
            pd.DataFrame({
                "timestamp": pd.date_range("2025-01-01", periods=8050, freq="h"),
                "observed_do": [4.0] * 1664 + [7.0] * 6386,
                "hgb8_prediction": [4.0] * 800 + [7.0] * 864 + [4.0] * 34 + [7.0] * 6352,
                "seasonal_prediction": [7.0] * 8050,
            }).to_csv(predictions, index=False)
            hashes = {manifest: ta.ORIGINAL_MANIFEST_SHA256, predictions: "known-prediction-hash", dev: "development-hash"}
            with patch.object(ta, "digest", side_effect=lambda path: hashes[Path(path)]), patch.object(ta, "fit_candidate", side_effect=AssertionError("model fit")):
                result = ta.saved_test(manifest, predictions, dev)
                self.assertFalse(result["final_model_loaded_or_refit"])
                self.assertFalse(result["test_threshold_selection"])
                hashes[predictions] = "altered"
                with self.assertRaisesRegex(ValueError, "prediction checksum"):
                    ta.saved_test(manifest, predictions, dev)

    def test_saved_test_rejects_missing_development_evidence_before_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dev.json"
            p.write_text(json.dumps({"stage": "retrospective_saved_test_2025"}))
            with patch.object(ta, "digest", side_effect=AssertionError("manifest read")):
                with self.assertRaisesRegex(ValueError, "development-only"):
                    ta.saved_test("absent", "absent", p)


if __name__ == "__main__":
    unittest.main()
