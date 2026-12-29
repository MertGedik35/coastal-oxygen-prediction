"""Unit tests for grouped residual analysis (synthetic data only)."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import stratified_errors as s
from paired_year_analysis import development_rows


class StratifiedErrorsTests(unittest.TestCase):
    def test_bin_boundaries(self):
        self.assertEqual(list(s.do_bins([0,1.999,2,4.999,5,7.999,8,20])),
                         [s.BINS[i] for i in [0,0,1,1,2,2,3,3]])
        for y in ([-.1],[np.nan],[np.inf]):
            with self.assertRaises(ValueError):
                s.do_bins(y)

    def test_calendar_seasons(self):
        self.assertEqual(list(s.seasons(range(1,13))),
                         ["DJF","DJF","MAM","MAM","MAM","JJA","JJA","JJA","SON","SON","SON","DJF"])
        with self.assertRaises(ValueError):
            s.seasons([0,13])

    def test_signed_bias_and_strict_screening(self):
        m=s.summarize([2,4,4,5,6],[3,5,3,4,6])
        self.assertAlmostEqual(m["bias"],0)
        self.assertAlmostEqual(m["mae"],.8)
        self.assertAlmostEqual(m["rmse"],np.sqrt(.8))
        self.assertEqual([m[k] for k in ("true_positive","false_positive","false_negative","true_negative")],[2,1,1,1])
        self.assertEqual(m["low_do_recall"],2/3)
        self.assertEqual(m["low_do_precision"],2/3)
        self.assertAlmostEqual(m["overestimate_fraction"],.4)

    def test_outcome_conditioned_and_sparse(self):
        a=s.summarize([4]*6,[4,5,4,6,4,4],"low_bin")
        b=s.summarize([5]*6,[4,5,4,6,4,4],"high_bin")
        self.assertEqual(a["low_do_recall"],4/6)
        self.assertIsNone(a["false_positive_rate"])
        self.assertIsNone(a["low_do_precision"])
        self.assertIsNone(a["low_do_f1"])
        self.assertIsNone(b["low_do_recall"])
        self.assertEqual(b["false_positive_rate"],4/6)
        self.assertIsNone(b["low_do_precision"])
        self.assertTrue(a["sparse"])
        with self.assertRaises(ValueError):
            s.summarize([5]*6,[4]*6,"low_bin")
        for y in ([],[4]*4):
            m=s.summarize(y,y)
            self.assertTrue(m["suppressed"])
            self.assertIsNone(m["rmse"])
            self.assertIsNone(m["mean_observed"])
            self.assertIsNone(m["low_do_recall"])
            self.assertEqual(m["n"],len(y))

    def test_groups_partition(self):
        y=np.tile([1,3,6,9],8); p=y+.5; month=np.repeat([1,4,7,10],8)
        g=s.groups(y,p,month,cross=True)
        for key in ("do_bins","seasons"):
            self.assertEqual(sum(m["n"] for m in g[key].values()),len(y))
        self.assertEqual(sum(m["n"] for v in g["season_by_do"].values() for m in v.values()),len(y))
        self.assertAlmostEqual(g["overall"]["bias"],.5)

    def test_adjacent_hours_no_gap_or_year_crossing(self):
        ts=pd.to_datetime(["2020-12-31 22:05","2020-12-31 23:33","2021-01-01 00:03",
                           "2021-01-01 02:01","2021-01-01 03:03"])
        l,r=s.adjacent_residual_pairs(ts,[1,2,3,4,5])
        np.testing.assert_array_equal(l,[1,4])
        np.testing.assert_array_equal(r,[2,5])
        self.assertIsNone(s.dependence(l,r)["correlation"])
        self.assertAlmostEqual(s.dependence(np.arange(5),np.arange(5))["correlation"],1)
        with self.assertRaises(ValueError):
            s.adjacent_residual_pairs([ts[0],ts[0]],[1,2])

    def test_raw_coverage_counts_missing(self):
        raw=pd.DataFrame([dict(timestamp=pd.Timestamp("2015-07-01 01:00"),temperature=20,
            salinity=1,ph=7,turbidity=2,depth=np.nan,do=1),
            dict(timestamp=pd.Timestamp("2015-07-01 01:15"),temperature=20,
            salinity=1,ph=7,turbidity=2,depth=1,do=3)])
        eligible=raw.dropna()
        m=s.severe_raw_counts(raw,eligible,eligible,2015)
        self.assertEqual(m["raw_severe_n"],1)
        self.assertEqual(m["severe_missing_by_field"]["depth"],1)
        self.assertEqual(m["complete_severe_n"],0)
        self.assertEqual(m["hourly_severe_n"],0)

    def test_render_empty_bin_is_not_zero_error(self):
        y=np.tile([3,6,9],24); p=y+.3; month=np.repeat([1,4,7,10],18)
        result=s.groups(y,p,month,cross=True)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"chart.svg"
            s.render({"pooled":result,"comparison_2024":result},path)
            self.assertTrue(path.is_file())
            self.assertIn("<svg",path.read_text())

    def test_heldout_removed_before_features(self):
        frame=pd.DataFrame([dict(timestamp=pd.Timestamp(f"{y}-07-01"),temperature=20,
            salinity=1,ph=7,turbidity=10,depth=1,do=4 if y<2025 else np.nan)
            for y in range(2003,2027)])
        self.assertEqual(development_rows(frame).timestamp.dt.year.max(),2024)


if __name__=="__main__":
    unittest.main()
