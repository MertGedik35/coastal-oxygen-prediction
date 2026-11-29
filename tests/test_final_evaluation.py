"""Software tests only; no real held-out data are used."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import final_evaluation as final
import study


class FinalEvaluationTests(unittest.TestCase):
    def test_frozen_configuration(self):
        spec = final.protocol()
        self.assertEqual(spec["features"], [f for f in study.MODEL_FEATURES if f != "turbidity"])
        self.assertEqual(spec["parameters"], dict(learning_rate=.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42))
        self.assertEqual((spec["train_through"], spec["test_year"]), (2024, 2025))

    def test_no_approval_no_read(self):
        with patch.object(final, "read_snapshot") as read:
            with self.assertRaises(PermissionError):
                final.evaluate(None, None, "")
            read.assert_not_called()

    def test_consumed_test_blocks_repeat_even_with_new_output(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(final, "read_snapshot") as read, patch.object(final, "fit_candidate") as fit:
            for output in (Path(tmp), Path(tmp) / "unused"):
                with self.assertRaisesRegex(RuntimeError, "already been consumed"):
                    final.evaluate(None, output, final.APPROVAL)
            read.assert_not_called()
            fit.assert_not_called()
            self.assertFalse((Path(tmp) / "unused").exists())

    def test_snapshot_hash_and_chronology(self):
        rows = [["2024-01-01 00:00",20,.2,7,15,1,8], ["2025-01-01 00:00",20,.2,7,15,1,6]]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.csv"
            pd.DataFrame(rows, columns=study.FIELDS).to_csv(path,index=False)
            spec = final.protocol()
            with self.assertRaisesRegex(ValueError, "frozen hourly snapshot"):
                final.read_snapshot(path,spec)
            spec.update(input_sha256=final.digest(path),train_rows=1,test_rows=1)
            train,test = final.read_snapshot(path,spec)
            self.assertEqual(set(train.timestamp.dt.year),{2024})
            self.assertEqual(set(test.timestamp.dt.year),{2025})

    def test_preflight_cannot_fit_2025(self):
        rows = [["2023-01-01 00:00",20,.2,7,15,1,8], ["2024-01-01 00:00",20,.2,7,15,1,6]]
        frame = pd.DataFrame(rows, columns=study.FIELDS)
        frame["timestamp"] = pd.to_datetime(frame.timestamp)
        spec = final.protocol()
        spec["validation_reference"] = {"rmse": 0}
        with patch.object(final,"protocol",return_value=spec), patch.object(final,"check_versions"), patch.object(final,"read_snapshot",return_value=(frame,None)), patch.object(final,"fit_candidate") as fit:
            fit.return_value.predict.return_value = [6.]
            final.preflight(None)
            self.assertEqual(set(fit.call_args.args[0].timestamp.dt.year),{2023})


if __name__ == "__main__":
    unittest.main()
