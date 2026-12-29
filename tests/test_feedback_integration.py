"""Verify pinned public follow-up aggregates and preserved historical protocol."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import report_assets


class FeedbackIntegrationTests(unittest.TestCase):
    def test_frozen_protocol_identity(self):
        self.assertEqual(hashlib.sha256((ROOT/"config/final_protocol.json").read_bytes()).hexdigest(),
                         "704ec72ef65a71275c995e1f015de92eac99e7616c1914864920ab65ea06761c")

    def test_aggregate_inputs_and_tables(self):
        dev,test,prevalence,paired,provenance=report_assets.checked_sources(ROOT/"docs")
        report_assets.validate(dev,test,prevalence,paired)
        self.assertEqual(test["development_result_sha256"],
                         report_assets.SOURCES["results/threshold-development-2024.json"])
        self.assertEqual(test["manifest_sha256"],
                         "f59b9a81d34307a164ba717728b5af8d054a4be37df2feb43069e06490e21fd6")
        self.assertEqual(dev["input_sha256"],prevalence["hourly_sha256"])
        self.assertEqual(dev["input_sha256"],paired["input_sha256"])
        self.assertFalse(test["final_model_loaded_or_refit"])
        self.assertFalse(test["new_test_predictions"])
        self.assertFalse(test["test_threshold_selection"])
        self.assertFalse(paired["test_used"])
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            report_assets.tables(out,dev,test,prevalence,paired,provenance)
            self.assertEqual(len(list(out.iterdir())),6)
            for f in out.iterdir():
                self.assertEqual(f.read_bytes(),(ROOT/"docs/report-assets"/f.name).read_bytes(),f.name)


if __name__=="__main__":
    unittest.main()
