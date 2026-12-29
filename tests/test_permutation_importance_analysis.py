"""Synthetic and committed aggregate checks; no private input required."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import permutation_importance_analysis as analysis


class PermutationTests(unittest.TestCase):
    def test_group_joint_shuffle_preserves_pairs_and_other_columns(self):
        frame = pd.DataFrame({"season_sin": [0., 1., 0.], "season_cos": [1., 0., -1.], "depth": [2., 3., 4.]})
        changed = analysis.permute_group(frame, ["season_sin", "season_cos"], np.array([2, 0, 1]))
        np.testing.assert_array_equal(changed[["season_sin", "season_cos"]], frame.iloc[[2, 0, 1]][["season_sin", "season_cos"]])
        np.testing.assert_array_equal(changed.depth, frame.depth)
        np.testing.assert_allclose(changed.season_sin ** 2 + changed.season_cos ** 2, 1)
        self.assertEqual(frame.depth.tolist(), [2., 3., 4.])

    def test_bad_permutation_rejected(self):
        with self.assertRaises(ValueError):
            analysis.permute_group(pd.DataFrame({"depth": [1, 2]}), ["depth"], np.array([0, 0]))

    def test_groups_partition_features(self):
        self.assertCountEqual([c for cols in analysis.GROUPS.values() for c in cols], analysis.FEATURES)
        self.assertEqual(len(analysis.GROUPS), 6)
        self.assertNotIn("turbidity", analysis.FEATURES)

    def test_pooled_weighting(self):
        folds = []
        for n, base, perm in [(1, 1., 4.), (3, 4., 9.)]:
            folds.append({"validation_n": n, "baseline_mse": base,
                          "groups": {g: {"permuted_mse": [perm] * analysis.REPEATS,
                                         "repeat_summary": {"mean": np.sqrt(perm) - np.sqrt(base)}}
                                     for g in analysis.GROUPS}})
        result = analysis.aggregate(folds)
        self.assertAlmostEqual(result["baseline_rmse"], np.sqrt(3.25))
        self.assertAlmostEqual(result["groups"]["temperature"]["repeat_summary"]["mean"],
                               np.sqrt(7.75) - np.sqrt(3.25))

    def test_committed_results_and_reference(self):
        data = json.loads((ROOT / "docs/results/permutation-importance.json").read_text())
        reference = json.loads((ROOT / "docs/results/paired-development-years.json").read_text())
        analysis.verify_reference(data["folds"], reference)
        self.assertFalse(data["test_used"])
        self.assertEqual(data["validation_years"], list(range(2015, 2025)))
        self.assertTrue(data["reference_baselines_verified"])
        self.assertEqual(data["pooled"]["n"], 78688)
        recomputed = analysis.aggregate(data["folds"])
        self.assertEqual(recomputed["ranking"], data["pooled"]["ranking"])
        self.assertAlmostEqual(recomputed["baseline_rmse"], data["pooled"]["baseline_rmse"])
        for name in analysis.GROUPS:
            np.testing.assert_allclose(recomputed["groups"][name]["pooled_delta_rmse"],
                                       data["pooled"]["groups"][name]["pooled_delta_rmse"], atol=1e-12)
        for fold in data["folds"]:
            for group in fold["groups"].values():
                self.assertEqual(len(group["permuted_mse"]), analysis.REPEATS)
                np.testing.assert_allclose(group["delta_rmse"], np.sqrt(group["permuted_mse"]) - fold["baseline_rmse"])


if __name__ == "__main__":
    unittest.main()
