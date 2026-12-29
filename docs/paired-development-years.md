# Multi-year paired HGB feature sensitivity (Issue #13)

## Scope and design

This retrospective development sensitivity analysis investigates whether the 2024 advantage of HGB(8) over HGB(9) generalizes across earlier validation years. It is not an independent test or a new model-selection exercise. The prespecified protocol was recorded in [issue #13](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/13#issuecomment-8200515659) before running the new comparison.

- Ten expanding chronological windows: validate each calendar year 2015–2024, train on 2003 through the preceding year. The earliest fold has 12 calendar years of training history.
- Both configurations fit and score identical complete-case hourly observations from the original snapshot. HGB(9) uses temperature, salinity, pH, turbidity, depth, and four cyclic seasonal/hour features; HGB(8) omits only turbidity. In particular, HGB(8) is not allowed to gain additional rows by dropping the turbidity requirement.
- Identical HGB settings: learning rate 0.1, max_iter 150, max_leaf_nodes 63, early_stopping false, random_state 42. No tuning or threshold adjustment. Observed low DO and predicted alerts are independently defined as strictly below 5 mg/L.
- The original hourly input SHA-256 is `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`. The 165,226 development rows are filtered before feature construction. No 2025 features, targets, predictions or model artifacts are used in the comparison. The original frozen 2025 evaluation remains unchanged.
- Execution: Python 3.12.16, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0, threadpool limit 2. The numerical package versions match the final protocol; Python differs from the earlier 3.13 environment. The 2024 RMSE and true-positive counts reproduce the existing paired comparison within 0.000001 mg/L.

## Annual fold coverage and regression metrics

RMSE and MAE in mg/L. Each year's validation observations are scored once per configuration; training windows overlap.

| Year | Train n | Validation n | Actual low DO | RMSE 8 | RMSE 9 | MAE 8 | MAE 9 | R² 8 | R² 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2015 | 86,538 | 7,802 | 289 | 0.666645 | 0.638531 | 0.514715 | 0.488564 | 0.92707 | 0.93309 |
| 2016 | 94,340 | 6,278 | 608 | 0.697011 | 0.668197 | 0.560046 | 0.530840 | 0.89709 | 0.90542 |
| 2017 | 100,618 | 6,705 | 517 | 0.830475 | 0.811661 | 0.609766 | 0.596160 | 0.86808 | 0.87399 |
| 2018 | 107,323 | 8,595 | 571 | 0.727596 | 0.703794 | 0.586177 | 0.568946 | 0.92687 | 0.93157 |
| 2019 | 115,918 | 8,137 | 476 | 0.717034 | 0.683202 | 0.552749 | 0.529110 | 0.92427 | 0.93125 |
| 2020 | 124,055 | 8,248 | 947 | 0.685806 | 0.673371 | 0.536503 | 0.528942 | 0.91706 | 0.92004 |
| 2021 | 132,303 | 8,358 | 1,008 | 0.789797 | 0.769807 | 0.604076 | 0.587422 | 0.92032 | 0.92430 |
| 2022 | 140,661 | 8,305 | 846 | 0.591071 | 0.583321 | 0.462213 | 0.457572 | 0.94675 | 0.94814 |
| 2023 | 148,966 | 8,425 | 1,094 | 0.671653 | 0.678083 | 0.531521 | 0.533983 | 0.91930 | 0.91774 |
| 2024 | 157,391 | 7,835 | 851 | 0.741604 | 0.751244 | 0.581444 | 0.587814 | 0.90099 | 0.89840 |

## Annual low-DO detection

Precision and recall are percentages. Alerts and true positives (TP) are counts; the full confusion counts and F1 are in the aggregate JSON.

| Year | Precision 8 | Precision 9 | Recall 8 | Recall 9 | Alerts 8 | Alerts 9 | TP 8 | TP 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2015 | 59.46 | 54.55 | 30.45 | 22.84 | 148 | 121 | 88 | 66 |
| 2016 | 67.31 | 68.74 | 45.72 | 50.99 | 413 | 451 | 278 | 310 |
| 2017 | 68.03 | 66.36 | 32.11 | 41.20 | 244 | 321 | 166 | 213 |
| 2018 | 28.24 | 29.89 | 23.64 | 24.87 | 478 | 475 | 135 | 142 |
| 2019 | 70.00 | 63.57 | 16.18 | 18.70 | 110 | 140 | 77 | 89 |
| 2020 | 71.66 | 68.53 | 57.13 | 54.28 | 755 | 750 | 541 | 514 |
| 2021 | 88.71 | 88.68 | 38.19 | 37.30 | 434 | 424 | 385 | 376 |
| 2022 | 73.42 | 75.65 | 64.66 | 65.37 | 745 | 731 | 547 | 553 |
| 2023 | 78.76 | 80.05 | 56.95 | 59.05 | 791 | 807 | 623 | 646 |
| 2024 | 64.51 | 64.15 | 44.42 | 46.89 | 586 | 622 | 378 | 399 |

## Pooled out-of-fold performance

Computed across the combined 78,688 held-out development observations (7,207 actual low-DO hours), not by averaging yearly RMSE, R², precision or recall.

| Model | RMSE (mg/L) | MAE (mg/L) | R² | Precision | Recall | F1 | TP | FP | FN | TN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HGB8 | 0.712794 | 0.552848 | 0.918359 | 68.41% | 44.65% | 0.5403 | 3,218 | 1,486 | 3,989 | 69,995 |
| HGB9 | 0.697398 | 0.540285 | 0.921848 | 68.32% | 45.90% | 0.5491 | 3,308 | 1,534 | 3,899 | 69,947 |

### Paired differences (HGB8 minus HGB9)

Equal weight for each of the ten years; SD is sample standard deviation across annual differences. Precision and recall differences are percentage points (pp).

| Metric | Mean difference | SD | Minimum | Maximum |
|---|---:|---:|---:|---:|
| RMSE (mg/L) | +0.01575 | +0.01474 | -0.00964 | +0.03383 |
| MAE (mg/L) | +0.01299 | +0.01199 | -0.00637 | +0.02921 |
| R² | -0.00362 | +0.00360 | -0.00833 | +0.00259 |
| Precision (pp) | +0.99388 | +2.97515 | -2.22698 | +6.42857 |
| Recall (pp) | -1.20239 | +4.49239 | -9.09091 | +7.61246 |

## Interpretation

- HGB(9) has lower RMSE in eight of ten years (2015–2022); HGB(8) has lower RMSE only in 2023–2024. The 2024 difference is −0.009640 mg/L, but the equal-year mean difference is +0.015748 mg/L and the pooled difference is +0.015396 mg/L. Thus the 2024 regression advantage does not generalize across the examined development years.
- HGB(8) has lower recall in seven years and higher recall in three. Pooled recall decreases by 1.25 pp (44.65% versus 45.90%), missing 90 additional actual low-DO hours while generating 48 fewer false alerts. Pooled precision is almost identical (68.41% versus 68.32%). Removing turbidity therefore trades away some historical detection and regression performance, despite the favorable 2024 regression result.
- These are descriptive comparisons, not statistically independent replications: training windows overlap, hourly errors are temporally dependent, and the later years informed the original study design. No p-value, confidence interval or confirmatory superiority claim is justified by this analysis alone.
- The original HGB(8) choice remains frozen for the previously evaluated 2025 holdout, not because it is the empirically strongest configuration across years. Excluding turbidity avoids relying on unresolved NTU/FNU measurement comparability across historical exports. This concern is not resolved by the present performance comparison, nor does this experiment establish that the turbidity measurements are interchangeable. Future work should verify measurement provenance and evaluate any revised model on genuinely unseen data.
- The analysis is conditional on complete-case hours with contemporaneous covariates; it is not a demonstrated future-time forecasting comparison and may not represent missing-data periods.

## Reproduction

With the authorized original hourly CSV (not distributed in the public repository), run from the repository root:

```sh
python src/paired_year_analysis.py /path/to/hourly.csv --output paired-development-years.json
python -m unittest discover -s tests -v
```

The script verifies input identity, chronology and 2024 reference metrics before writing a new file. Only aggregate results are retained in [paired-development-years.json](results/paired-development-years.json); no source observations, per-row predictions, fitted models or 2025 evaluation results are exported.
