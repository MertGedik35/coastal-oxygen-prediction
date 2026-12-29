"""Checks on the public figure/table deliverables (no private data)."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import report_assets

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/"docs/report-assets"


class ReportAssetTests(unittest.TestCase):
    def test_svg_figures_parse(self):
        figs=sorted(ASSETS.glob("*.svg"))
        self.assertEqual(len(figs),5)
        for f in figs:
            root=ElementTree.parse(f).getroot()
            self.assertTrue(root.tag.endswith("svg"))
            self.assertIn("viewBox",root.attrib)
            self.assertNotIn("<image", f.read_text())

    def test_threshold_table_confusion(self):
        with (ASSETS/"threshold-metrics.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),6)
        for r in rows:
            tp,fp,fn,tn=[int(r[k]) for k in ("tp","fp","fn","tn")]
            self.assertEqual(tp+fp+fn+tn,int(r["n"]))
            self.assertAlmostEqual(tp/(tp+fp),float(r["precision"]))
            self.assertAlmostEqual(tp/(tp+fn),float(r["recall"]))
        selected=[r for r in rows if r["development_selected"]=="True"]
        self.assertEqual(len(selected),2)
        self.assertTrue(all(float(r["alert_threshold_mg_L"])==5.5 for r in selected))

    def test_prevalence_and_paired_aggregate(self):
        with (ASSETS/"prevalence-and-coverage.csv").open() as f:
            rows=list(csv.DictReader(f))
        for r in rows:
            self.assertAlmostEqual(int(r["hourly_low"])/int(r["hourly_n"]),float(r["hourly_prevalence"]))
        with (ASSETS/"paired-model-metrics.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),22)
        for model in ("HGB8","HGB9"):
            annual=[r for r in rows if r["scope"]=="annual" and r["model"]==model]
            pooled=next(r for r in rows if r["scope"]=="pooled" and r["model"]==model)
            self.assertEqual([int(r["year"]) for r in annual],list(range(2015,2025)))
            n=sum(int(r["n"]) for r in annual)
            self.assertEqual(n,int(pooled["n"]))
            self.assertAlmostEqual((sum(int(r["n"])*float(r["rmse"])**2 for r in annual)/n)**.5,float(pooled["rmse"]))

    def test_reject_changed_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/next(iter(report_assets.SOURCES))
            f.parent.mkdir()
            f.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Unexpected source hash"):
                report_assets.checked_sources(tmp)

    def test_rmse_provenance_values(self):
        s=(ASSETS/"rmse-configurations.md").read_text()
        for value in ("0.75188","0.751244","0.741604","0.770848"):
            self.assertIn(value,s)
        self.assertEqual(s.count("\n## "),5)


if __name__=="__main__":
    unittest.main()
