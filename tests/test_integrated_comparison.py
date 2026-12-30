import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from integrated_comparison import CANDIDATES, THRESHOLDS, alerts, pareto, fit_candidate

class IntegratedTests(unittest.TestCase):
    def test_factorial(self):
        self.assertEqual(len(CANDIDATES),9)
        self.assertEqual(len({v[:3] for k,v in CANDIDATES.items() if k!="HGB9-reference"}),8)
        self.assertEqual(CANDIDATES["HGB8-000"],(0,0,0,"HGB8"))
        self.assertEqual(CANDIDATES["HGB9-reference"],(0,0,0,"HGB9"))
    def test_strict_thresholds(self):
        a=np.array([4.9,5.,3.,7.])
        p=np.array([5.,4.9,5.5,6.])
        self.assertEqual(alerts(a,p,5.)["tp"],0)
        self.assertEqual(alerts(a,p,5.5)["tp"],1)
        self.assertEqual(alerts(a,p,6.)["tp"],2)
        self.assertEqual(alerts(a,p,6.)["fp"],1)
        for t in THRESHOLDS:
            m=alerts(a,p,t)
            self.assertEqual(sum(m[k] for k in ("tp","fp","fn","tn")),4)
    def test_pareto(self):
        def m(r,p,q): return dict(rmse=r,low_do_precision=p,low_do_recall=q)
        self.assertEqual(pareto({"a":m(1,.6,.8),"b":m(2,.5,.7),"c":m(.9,.4,.9)}),["a","c"])
    def test_forbid_nondevelopment(self):
        def frame(y): return pd.DataFrame({"timestamp":pd.to_datetime([f"{y}-01-01"])})
        for year in (2025,2026):
            with self.assertRaises(ValueError):
                fit_candidate(CANDIDATES["HGB8-000"],frame(2024),frame(2024),frame(year))
    def test_forbid_overlap(self):
        f=pd.DataFrame({"timestamp":pd.to_datetime(["2024-01-01"])})
        with self.assertRaises(ValueError):
            fit_candidate(CANDIDATES["HGB8-000"],f,f,f)
