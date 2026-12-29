"""Synthetic tests and aggregate checks; never load private source data in CI."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
import turbidity_recovery as recovery


def fixture():
    return pd.DataFrame({
        "timestamp":pd.to_datetime(["2024-01-01 00:00","2024-01-01 00:15","2024-01-01 01:00",
                                    "2024-01-01 02:00","2024-01-01 03:00","2024-01-01 04:00"]),
        "temperature":[20]*6,"salinity":[1]*6,"ph":[7,7,7,7,15,7],
        "depth":[1]*6,"do":[4,6,3,5,3,6],"turbidity":[np.nan,3,-1,"bad",np.nan,np.inf]
    })


class RecoveryTests(unittest.TestCase):
    def test_only_turbidity_eligibility_relaxed(self):
        raw=fixture()
        original,expanded,excluded=recovery.eligible_rows(raw)
        self.assertEqual(len(original),1)
        self.assertEqual(len(expanded),5)
        self.assertCountEqual(excluded.reason,["missing","negative","unparseable","nonfinite"])
        self.assertEqual(len(raw),6)
        old,new=map(recovery.first_hour,(original,expanded))
        c=recovery.count_summary(raw,original,expanded,excluded,old,new)
        self.assertEqual(c["new_occupied_hours"],3)
        self.assertEqual(c["changed_selected_timestamps"],1)
        self.assertEqual(c["changed_old_low"],0)
        self.assertEqual(c["changed_new_low"],1)
        self.assertEqual(c["new_hours_low"],1)
        self.assertEqual(c["expanded_low"],2)

    def test_outside_development_or_duplicate_rejected(self):
        raw=fixture()
        raw.loc[0,"timestamp"]=pd.Timestamp("2025-01-01")
        with self.assertRaises(ValueError):
            recovery.eligible_rows(raw)
        raw=fixture()
        with self.assertRaises(ValueError):
            recovery.eligible_rows(pd.concat([raw,raw.iloc[[0]]]))

    def test_no_invalid_core_recovered(self):
        raw=fixture()
        raw.loc[0,"do"]=-1
        raw.loc[2,"temperature"]=np.inf
        raw.loc[3,"salinity"]=-1
        raw.loc[5,"depth"]=-1
        original,expanded,excluded=recovery.eligible_rows(raw)
        self.assertEqual(len(original),1)
        self.assertEqual(len(expanded),1)
        self.assertTrue(excluded.empty)

    def test_aggregate_consistency(self):
        result=json.loads((ROOT/"docs/results/turbidity-recovery.json").read_text())
        self.assertFalse(result["test_used"])
        self.assertTrue(result["reference_reconstruction_verified"])
        self.assertTrue(result["comparison"]["reference_baselines_verified"])
        counts=result["development"]
        self.assertEqual(counts["original_hourly_n"],165226)
        self.assertEqual(counts["original_hourly_n"]+counts["new_occupied_hours"],counts["expanded_hourly_n"])
        self.assertEqual(counts["expanded_eligible_raw_n"]-counts["original_eligible_raw_n"],
                         sum(counts["recovered_raw_by_reason"].values()))
        self.assertEqual(counts["expanded_low"],counts["original_low"]+counts["new_hours_low"]
                         +counts["changed_new_low"]-counts["changed_old_low"])
        for field in ("raw_n","original_hourly_n","expanded_hourly_n","new_occupied_hours","changed_selected_timestamps"):
            self.assertEqual(counts[field],sum(f[field] for f in result["annual"]))
        ref=json.loads((ROOT/"docs/results/paired-development-years.json").read_text())
        for fold,old in zip(result["comparison"]["folds"],ref["folds"]):
            self.assertEqual(fold["year"],old["year"])
            self.assertEqual(fold["validation_n"],old["validation_n"])
            self.assertAlmostEqual(fold["models"]["original"]["rmse"],old["models"]["HGB8"]["rmse"],places=6)
            self.assertEqual(fold["models"]["expanded"]["n"],fold["models"]["original"]["n"])


if __name__=="__main__":
    unittest.main()
