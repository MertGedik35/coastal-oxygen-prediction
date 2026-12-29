# Independent HGB(8) hyperparameter search — development only

Issue [#25](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/25). This follow-up does **not** modify the frozen HGB8-V1 protocol, original 2025 result, threshold or feature set. It isolates hyperparameter search on the original complete-case hourly snapshot, independently of the turbidity recovery experiment (#24). No private row-level data, predictions or Drive links are published.

## Prespecified protocol

- Pre-run plan: [issue comment](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/25#issuecomment-8201540778). The 16 explicit configurations were fixed before scoring; this is a bounded search, not an exhaustive grid or a claim of global optimum.
- Input: authorized archived hourly snapshot SHA-256 `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`. Retain only 2003–2024 before feature computation or scoring; 165,226 complete-case development hours. No 2025/2026 model training, scoring, tuning or selection.
- Eight predictors in frozen order: temperature, salinity, ph, depth, season_sin, season_cos, hour_sin, hour_cos. HGB(9) adds turbidity, on identical rows. No preprocessing, weighting or threshold changes. Squared error, early stopping disabled, seed 42, 255 bins, two threads for every fit.
- Expanding validation folds: 2021–2023. Rank by equal-year mean annual RMSE; ties resolve by configuration ID (C00 first). The inherited HGB(9) is a comparator, not a candidate in the HGB(8) search.
- Fit selected configuration and both inherited references on 2003–2023, compare on identical 2024 rows. Only the winner of the prespecified earlier-year search is evaluated in 2024; 2024 is historically inspected development evidence, not independent confirmation or a new test.
- Low DO defined as actual strictly below 5 mg/L, alert as predicted strictly below 5 mg/L. Unweighted metrics. Operational inherited candidate remains unchanged regardless of outcome; a development-only alternative requires lower tuning mean RMSE, lower 2024 RMSE and no reduction in 2024 recall versus inherited HGB(8).

## Sample counts

| Validation year | Training years | Train hours | Validation hours |
| --- | --- | ---: | ---: |
| 2021 | 2003–2020 | 132,303 | 8,358 |
| 2022 | 2003–2021 | 140,661 | 8,305 |
| 2023 | 2003–2022 | 148,966 | 8,425 |
| 2024 | 2003–2023 | 157,391 | 7,835 |

## All tuning configurations and annual RMSE

RMSE in mg/L. C00 is the inherited HGB(8) reference; all per-fold MAE, R², precision, recall, F1 and confusion counts appear in the [aggregate JSON](results/hgb8-optimization.json).

| ID | Rate | Iter | Leaf nodes | Min leaf | L2 | Depth | 2021 | 2022 | 2023 | Mean RMSE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C03 | 0.05 | 200 | 31 | 20 | 0 | None | 0.762051 | 0.577690 | 0.677687 | 0.672476 |
| C14 | 0.1 | 200 | 31 | 40 | 1 | 6 | 0.770263 | 0.585624 | 0.677527 | 0.677804 |
| C11 | 0.1 | 150 | 63 | 20 | 10 | None | 0.780190 | 0.590115 | 0.670128 | 0.680144 |
| C13 | 0.05 | 300 | 63 | 20 | 1 | 8 | 0.780988 | 0.586171 | 0.674623 | 0.680594 |
| C01 | 0.05 | 300 | 63 | 20 | 0 | None | 0.780540 | 0.589622 | 0.673171 | 0.681111 |
| C12 | 0.1 | 200 | 63 | 20 | 0 | 5 | 0.773107 | 0.596797 | 0.675326 | 0.681743 |
| C04 | 0.1 | 250 | 31 | 20 | 0 | None | 0.787267 | 0.589044 | 0.672907 | 0.683073 |
| C07 | 0.1 | 150 | 63 | 40 | 1 | None | 0.776448 | 0.596273 | 0.676832 | 0.683184 |
| C00 | 0.1 | 150 | 63 | 20 | 0 | None | 0.789797 | 0.591071 | 0.671653 | 0.684174 |
| C08 | 0.1 | 150 | 63 | 10 | 0 | None | 0.789140 | 0.596157 | 0.679090 | 0.688129 |
| C02 | 0.15 | 100 | 63 | 20 | 0 | None | 0.784530 | 0.601599 | 0.682156 | 0.689428 |
| C09 | 0.1 | 150 | 63 | 80 | 0 | None | 0.795607 | 0.598598 | 0.675887 | 0.690031 |
| C10 | 0.1 | 150 | 63 | 20 | 1 | None | 0.802566 | 0.589599 | 0.681929 | 0.691365 |
| C06 | 0.05 | 300 | 127 | 40 | 0.1 | None | 0.795712 | 0.606397 | 0.677425 | 0.693178 |
| C15 | 0.05 | 400 | 127 | 10 | 0.1 | 10 | 0.804448 | 0.603294 | 0.695076 | 0.700939 |
| C05 | 0.1 | 200 | 127 | 20 | 0 | None | 0.805080 | 0.617585 | 0.695999 | 0.706221 |

### Inherited HGB(9) reference during tuning (not ranked)

| Year | RMSE | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| 2021 | 0.769807 | 88.68% | 37.30% | 0.525140 |
| 2022 | 0.583321 | 75.65% | 65.37% | 0.701332 |
| 2023 | 0.678083 | 80.05% | 59.05% | 0.679642 |

C03 ranks first: mean RMSE 0.672476 versus 0.684174 for C00 (difference -0.011698 mg/L). No confidence interval or significance claim is made for the search.

## 2024 development comparison

| Model | RMSE (mg/L) | MAE (mg/L) | R² | Precision | Recall | F1 | TP | FP | FN | TN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| inherited HGB8 | 0.741604 | 0.581444 | 0.900988 | 64.51% | 44.42% | 0.526096 | 378 | 208 | 473 | 6776 |
| inherited HGB9 | 0.751244 | 0.587814 | 0.898397 | 64.15% | 46.89% | 0.541752 | 399 | 223 | 452 | 6761 |
| selected HGB8 | 0.757338 | 0.591874 | 0.896742 | 62.52% | 40.78% | 0.493599 | 347 | 208 | 504 | 6776 |

All three models evaluate 7,835 identical hours, including 851 low-DO hours. The original reference RMSEs and true-positive counts reproduce the archived values (0.741604/378, 0.751244/399).

Selected minus inherited HGB(8): RMSE +0.015735 mg/L; precision -1.98 percentage points; recall -3.64 percentage points. Selected minus inherited HGB(9): RMSE +0.006095 mg/L; precision -1.63 percentage points; recall -6.11 percentage points.

![Ranked tuning results and 2024 RMSE–recall comparison](figures/hgb8-optimization.svg)

## Decision and limitations

Prespecified gate: **retain inherited HGB8**. The candidate does not meet all prespecified improvement conditions. Keep the inherited baseline, even if the search finds a lower mean tuning RMSE.

The tuning ranking is optimistically biased by candidate selection; the comparison year is already known historically. No claim of statistical significance, superiority across stations, generalization to recovered hours, or improved 2025 performance is supported. #29 can compare candidates using a common development protocol. The previously frozen test is not reopened.

## Reproduction

Base Git revision: `cc1c79846e6d5bb3371c1b51f7007c26249cf1fe`. Environment: python 3.12.16, numpy 2.3.5, pandas 2.2.3, scikit_learn 1.8.0. The result file records every configuration, all tuning folds, selection rule, counts and metrics. 54 fits (48 HGB8 tuning, 3 fixed HGB9 tuning comparators, 3 comparison fits).

```sh
python src/hgb8_optimization.py /path/to/authorized/hourly.csv \
  --output docs/results/hgb8-optimization.json \
  --figure docs/figures/hgb8-optimization.svg
python -m unittest discover -s tests
```

Use new output paths if the checked-in result already exists. Only aggregate JSON and SVG are emitted; input hash mismatch fails closed. Six independent refits (winner in all three tuning years, plus all three 2024 comparisons) with independently calculated metrics verified the stored scores to absolute tolerance 1e-12. Ranking and confusion identities were also checked. All 50 local tests passed.
