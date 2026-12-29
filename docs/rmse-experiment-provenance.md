# RMSE experiment provenance and reporting reconciliation

This cross-reference addresses the apparent discrepancy between RMSE values in the feature-engineering and model-results sections of the progress report. It summarizes existing recorded aggregate results, not a new experiment. All RMSE values below are in mg/L. Trailing zeros used for formatting do not imply additional measured precision.

## 1. Experiment stages and sample counts

| ID | Stage | Fit period (rows) | Scoring period (rows) | Recorded numerical environment |
| --- | --- | --- | --- | --- |
| A | Fixed-setting feature comparison | 2003–2023 (157,391) | 2024 validation (7,835) | Local; pandas 2.2.3, scikit-learn 1.8.0; Python and NumPy versions not stated in the public experiment record |
| B | Hyperparameter comparison | 2003–2022 (148,966) | 2023 tuning (8,425) | Colab; Python 3.13.18, pandas 2.2.3, NumPy 2.4.6, scikit-learn 1.6.1 |
| C | Selected-configuration development refit | 2003–2023 (157,391) | 2024 validation (7,835) | Same Colab environment as B |
| D | Paired turbidity sensitivity | 2003–2023 (157,391) | 2024 validation (7,835) | Local; Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0 |
| E | Frozen final refit | 2003–2024 (165,226) | 2025 held-out test (8,050) | Colab; Python 3.13.18, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0 |

All stages use the documented original hourly input snapshot (SHA-256 `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`). Stage D uses identical complete-case rows for its two feature sets. Stages A–D are development analyses; 2025 was not scored during those stages. Stage E is the completed, consumed test.

Feature sets: 5 = temperature, salinity, pH, turbidity and depth; 9 = those five measurements plus four cyclic calendar features; 8 = the nine-feature set excluding turbidity. The seasonal baseline uses the median DO by calendar month from the fit period only.

## 2. Fixed settings and feature comparison (A)

Source: [EDA and feature review](eda-feature-review.md#preliminary-2024-validation-results); see the [feature comparison implementation](../src/eda_features.py). The revised combined script was not rerun end-to-end at the original reporting stage; the historical recorded results are retained.

| Model | Reported settings (same for both feature sets) | 5 features | 9 features |
| --- | --- | ---: | ---: |
| Ridge | alpha=1, training-fitted StandardScaler | 0.98152 | 0.88182 |
| Random forest | 100 trees, max_depth=16, min_samples_leaf=5, random_state=42; warm-start batches of 10 trees | 0.85141 | 0.77196 |
| HGB | learning_rate=0.1 (default), max_iter=150, max_leaf_nodes=31, early_stopping=False, random_state=42 | 0.81114 | 0.75188 |

The seasonal median RMSE was 1.31197 (same 2024 validation rows). These results address the effect of adding calendar features at fixed initial settings, not the later hyperparameter search.

## 3. Hyperparameter search (B)

Source: [Colab hyperparameter experiment](colab-training-2026-11-29.md#tuning-on-2023), recorded code revision [c59bbc9](https://github.com/MertGedik35/coastal-oxygen-prediction/tree/c59bbc997c1311f14932b571fb1b7e4f5da8a393). All candidates have nine features. Ridge uses training-fitted scaling; tree models use random_state=42 and HGB has early_stopping=False.

| Model | Candidate settings | 2023 tuning RMSE | Selected |
| --- | --- | ---: | --- |
| Ridge | alpha=1 | 0.835634 | Yes |
| Ridge | alpha=100 | 0.835698 | No |
| Ridge | alpha=1000 | 0.836224 | No |
| HGB | learning_rate=0.1, max_iter=150, max_leaf_nodes=31 | 0.679470 | No |
| HGB | learning_rate=0.05, max_iter=250, max_leaf_nodes=31 | 0.679633 | No |
| HGB | learning_rate=0.1, max_iter=150, max_leaf_nodes=63 | 0.678088 | Yes |
| Random forest | 100 trees, max_depth=16, min_samples_leaf=5 | 0.697946 | No |
| Random forest | 100 trees, max_depth=12, min_samples_leaf=10 | 0.693180 | Yes |

These 2023 tuning scores are not 2024 validation scores.

## 4. Selected configurations and feature sensitivity (C–D)

Sources: [Colab 2024 validation](colab-training-2026-11-29.md#validation-after-refitting-through-2023) and [turbidity sensitivity](turbidity-sensitivity.md).

| Stage | Model | Features | Settings | 2024 RMSE |
| --- | --- | --- | --- | ---: |
| C | Seasonal median | Month | Fit-period monthly median | 1.311966 |
| C | Ridge | 9 | alpha=1, training-fitted StandardScaler | 0.881820 |
| C | Random forest | 9 | 100 trees, max_depth=12, min_samples_leaf=10, random_state=42 | 0.773271 |
| C | HGB | 9 | learning_rate=0.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42 | 0.751244 |
| D | HGB | 9 | Same selected HGB parameters as C | 0.751244 |
| D | HGB | 8 | Same selected HGB parameters as C | 0.741604 |

The difference between A's HGB(9) RMSE (0.75188) and C's HGB(9) RMSE (0.751244) is approximately 0.000636 mg/L: the same fit/validation periods and features, but different leaf limits (31 versus 63) and software environments (scikit-learn 1.8.0 versus 1.6.1). It cannot be attributed solely to hyperparameter selection. The nine-feature result was subsequently refitted in D's environment and agreed with C at the documented precision.

The paired D comparison isolates the feature-set change within the same environment and sample: removing turbidity reduces RMSE by 0.009640 mg/L (approximately 1.28%) while recall at 5 mg/L decreases from 46.89% to 44.42% (approximately 2.47 percentage points), with 21 fewer true positives (399 to 378). Reduced dependence on uncertain historical turbidity units also motivated selection. This small single-year difference is not evidence of statistical significance or multi-year robustness. No independent eight-feature tuning was performed.

## 5. Frozen held-out evaluation (E)

Source: [final results](final-results-2025.md), evaluated revision [5c509b9](https://github.com/MertGedik35/coastal-oxygen-prediction/tree/5c509b9470fd0f6f9807d446321ee7a286dc90dd) and [frozen configuration](../config/final_protocol.json).

| Model | Features | Settings | 2025 RMSE |
| --- | --- | --- | ---: |
| HGB | 8 | Same selected HGB parameters as C–D, refitted through 2024 | 0.770848 |
| Seasonal median | Month | Median fitted through 2024 | 1.298628 |

The 2025 figures are test scores, not another 2024 comparison. The test is consumed; these results are unchanged and must not be used to tune or select a model. Monthly RMSE diagnostics in the original development and test records have narrower time windows and are not substitutes for the annual scores.

## 6. Reporting convention for the final course report

Use the explicit experimental stage, feature count, fit and evaluation window when quoting each score. Report the stage C selected nine-feature model comparison and stage D paired sensitivity separately, and identify stage E as the held-out test. The README rounds RMSE to four decimal places (e.g. 0.7512, 0.7416, 0.7708); the values in this document retain the precision of the original records. The progress report's values 0.75188 and 0.751244 refer to different stages, not contradictory measurements of one run.

This reconciliation checks public historical records and implementation but does not independently recalculate results from restricted measurements or re-execute the frozen experiment.
