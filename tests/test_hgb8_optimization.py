"""Unit tests for the prespecified, development-only tuning protocol."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import hgb8_optimization as opt
from paired_year_analysis import development_rows


def fixture():
    return pd.DataFrame([
        dict(timestamp=pd.Timestamp(f"{year}-07-01"), temperature=20,
             salinity=1, ph=7, turbidity=10, depth=1, do=4)
        for year in range(2003, 2026)
    ])


def trial(i, values):
    return {"id": i, "folds": [{"year": year, "metrics": {"rmse": v}}
                              for year, v in zip(opt.TUNING_YEARS, values)]}


class HGB8OptimizationTests(unittest.TestCase):
    def test_grid_and_baseline(self):
        configs = opt.configurations()
        self.assertEqual(len(configs), 16)
        self.assertEqual(len(set(opt.GRID)), 16)
        self.assertEqual(configs[0]["params"], dict(
            learning_rate=.1, max_iter=150, max_leaf_nodes=63,
            min_samples_leaf=20, l2_regularization=0, max_depth=None,
            loss="squared_error", early_stopping=False, random_state=42, max_bins=255))
        for i in range(len(opt.KEYS)):
            self.assertGreater(len({row[i] for row in opt.GRID}), 1)

    def test_rank_equal_year_and_tie(self):
        a, b, c = trial(0, [1, 2, 3]), trial(1, [2, 2, 2]), trial(2, [1, 1, 1])
        self.assertEqual([t["id"] for t in opt.rank_trials([b, a, c])], [2, 0, 1])
        with self.assertRaises(ValueError):
            opt.rank_trials([trial(0, [1, 2])])

    def test_selection_safeguard(self):
        baseline = {"mean_annual_rmse": .8}
        winner = {"mean_annual_rmse": .7}
        comparison = {"selected_HGB8": {"rmse": .7, "low_do_recall": .5},
                      "inherited_HGB8": {"rmse": .8, "low_do_recall": .5}}
        self.assertEqual(opt.recommendation(winner, baseline, comparison), "development_candidate_only")
        comparison["selected_HGB8"]["low_do_recall"] = .49
        self.assertEqual(opt.recommendation(winner, baseline, comparison), "retain_inherited_HGB8")
        comparison["selected_HGB8"]["low_do_recall"] = .6
        comparison["selected_HGB8"]["rmse"] = .81
        self.assertEqual(opt.recommendation(winner, baseline, comparison), "retain_inherited_HGB8")

    def test_heldout_and_chronology(self):
        frame = development_rows(fixture())
        self.assertEqual(frame.timestamp.dt.year.max(), 2024)
        with self.assertRaises(ValueError):
            opt.fit_score(frame, frame, opt.FEATURE_SETS["HGB8"], opt.configurations()[0]["params"])
        train, test = fixture().iloc[:-1], fixture().iloc[-1:]
        with self.assertRaises(ValueError):
            opt.fit_score(train, test, opt.FEATURE_SETS["HGB8"], opt.configurations()[0]["params"])

    def test_run_budget_and_selected_only_in_2024(self):
        df = development_rows(fixture())
        calls = []
        def fake(train, val, features, params):
            year = int(val.timestamp.dt.year.iloc[0])
            self.assertLess(train.timestamp.max(), val.timestamp.min())
            self.assertLessEqual(year, 2024)
            calls.append((year, len(features), params))
            return dict(rmse=.5 if params["max_iter"] == 300 else .8,
                        low_do_recall=.5)
        with patch.object(opt, "fit_score", side_effect=fake), patch.object(opt, "verify_2024"):
            result = opt.run(df)
        self.assertEqual(len(calls), 54)
        self.assertEqual(result["winner_id"], 1)
        self.assertEqual([len([c for c in calls if c[0] == y]) for y in opt.TUNING_YEARS], [17]*3)
        self.assertEqual([c[1] for c in calls if c[0] == 2024], [8, 9, 8])
        self.assertEqual(calls[-1][2], opt.configurations()[1]["params"])
        self.assertFalse(result["test_used"])
        self.assertFalse(result["frozen_protocol_changed"])


if __name__ == "__main__":
    unittest.main()
