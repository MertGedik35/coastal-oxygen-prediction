# Turbidity eligibility recovery (Issue #24)

## Prespecified scope

This is a retrospective development-only analysis of relaxing the complete-case turbidity requirement for HGB(8), which does not use turbidity as an input. The design was recorded before execution in [issue #24](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/24#issuecomment-8201359650).

- Original raw SHA-256 `2b02f385b65ed11c1c23d72443915cc4020c7a6e95e483fe995bc48907f24d79`; hourly SHA-256 `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`. Both verified. Filter to 2003–2024 before cleaning measurement fields; station and layer verified. Original timestamps are unique; preserve original finite-value and physical eligibility checks for all other fields. No 2025 measurement analysis, feature construction, training or scoring.
- Reconstruct original first complete admissible observation per hour and match all 165,226 archived development timestamps and measurements (numeric tolerance 1e-12). Expanded eligibility removes only turbidity validity. Retain the first admissible reading per hour, including earlier eligible readings in already occupied hours; retain archived values at unchanged timestamps to isolate eligibility changes. Do not impute missing values or change the source datasets.
- Ten expanding chronological folds, 2015–2024, train 2003 through previous year; both HGB(8) models score **the original validation observations**, including identical timestamps, predictors and targets. Expanded training includes only earlier years' newly eligible/changed hours. Fixed HGB parameters: learning_rate=0.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42. Strict actual and predicted DO <5 mg/L screening. All ten original baseline RMSEs and sample counts reproduced the paired reference.
- Base revision `cc1c79846e6d5bb3371c1b51f7007c26249cf1fe`. Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, Matplotlib 3.10.8, two threads. Original frozen HGB8-V1 protocol and consumed 2025 test remain untouched. No new model selected.

## Eligibility and coverage

| Development 2003–2024 | Original | Expanded |
|---|---:|---:|
| Eligible 15-minute rows | 657,959 | 675,851 |
| Retained hourly observations | 165,226 | 169,081 |
| Low-DO hourly observations | 12,535 | 12,956 |
| Observed hourly low-DO prevalence | 7.59% | 7.66% |

Of the 753,912 raw development rows, 17,892 additional observations meet every other original eligibility rule but have missing turbidity (1,898 have DO <5 mg/L). No additional otherwise-eligible rows had unparseable, infinite or negative turbidity under the original parser. Missing values include source values recognized as missing by pandas.

The expanded hourly sample gains **3,855 occupied hours (+2.33%)**, including 418 low-DO hours (10.84%). Separately, 606 original occupied hours have an earlier selected timestamp; 58 of their original observations were low DO versus 61 after replacement. Thus the net low-DO gain is 421 (418 newly occupied low-DO hours plus three net changes among existing hours). These 606 replaced observations are not additional hours. The redefined sample remains conditional on other valid fields; this is not gap imputation.

| Year | Original hours | Expanded hours | New hours | Earlier timestamp | Original low | Expanded low | Recovered raw |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2003 | 5786 | 5988 | 202 | 5 | 155 | 155 | 829 |
| 2004 | 7891 | 8003 | 112 | 21 | 593 | 593 | 559 |
| 2005 | 8535 | 8599 | 64 | 37 | 585 | 591 | 377 |
| 2006 | 7134 | 8162 | 1028 | 26 | 349 | 502 | 4230 |
| 2007 | 6183 | 6557 | 374 | 45 | 288 | 290 | 1673 |
| 2008 | 7752 | 7913 | 161 | 42 | 582 | 582 | 796 |
| 2009 | 7577 | 7906 | 329 | 44 | 445 | 505 | 1493 |
| 2010 | 7687 | 7695 | 8 | 57 | 607 | 606 | 251 |
| 2011 | 8028 | 8065 | 37 | 103 | 579 | 586 | 595 |
| 2012 | 6289 | 6843 | 554 | 9 | 486 | 491 | 2262 |
| 2013 | 7441 | 7468 | 27 | 57 | 465 | 465 | 301 |
| 2014 | 6235 | 6235 | 0 | 22 | 194 | 194 | 81 |
| 2015 | 7802 | 7802 | 0 | 37 | 289 | 289 | 177 |
| 2016 | 6278 | 6334 | 56 | 14 | 608 | 608 | 270 |
| 2017 | 6705 | 7222 | 517 | 13 | 517 | 537 | 2128 |
| 2018 | 8595 | 8657 | 62 | 14 | 571 | 571 | 301 |
| 2019 | 8137 | 8458 | 321 | 11 | 476 | 643 | 1318 |
| 2020 | 8248 | 8251 | 3 | 5 | 947 | 947 | 39 |
| 2021 | 8358 | 8358 | 0 | 11 | 1008 | 1009 | 39 |
| 2022 | 8305 | 8305 | 0 | 13 | 846 | 846 | 71 |
| 2023 | 8425 | 8425 | 0 | 5 | 1094 | 1095 | 38 |
| 2024 | 7835 | 7835 | 0 | 15 | 851 | 851 | 64 |

## Fixed-model comparison on common original validation rows

78,688 original held-out development observations, 7,207 observed low-DO hours. Pooled metrics are calculated from concatenated held-out predictions, not averages of fold metrics.

| Training sample | RMSE (mg/L) | MAE (mg/L) | R² | Precision | Recall | F1 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| original | 0.712794 | 0.552848 | 0.918359 | 68.41% | 44.65% | 0.5403 | 3,218 | 1,486 | 3,989 |
| expanded | 0.708852 | 0.549295 | 0.919260 | 68.28% | 46.11% | 0.5504 | 3,323 | 1,544 | 3,884 |

| Year | Original train n | Expanded train n | Validation n | Original RMSE | Expanded RMSE | Original recall | Expanded recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2015 | 86538 | 89434 | 7802 | 0.666645 | 0.667214 | 30.45% | 26.30% |
| 2016 | 94340 | 97236 | 6278 | 0.697011 | 0.678392 | 45.72% | 48.36% |
| 2017 | 100618 | 103570 | 6705 | 0.830475 | 0.818388 | 32.11% | 36.56% |
| 2018 | 107323 | 110792 | 8595 | 0.727596 | 0.734519 | 23.64% | 26.27% |
| 2019 | 115918 | 119449 | 8137 | 0.717034 | 0.705453 | 16.18% | 20.80% |
| 2020 | 124055 | 127907 | 8248 | 0.685806 | 0.686638 | 57.13% | 59.03% |
| 2021 | 132303 | 136158 | 8358 | 0.789797 | 0.790423 | 38.19% | 35.32% |
| 2022 | 140661 | 144516 | 8305 | 0.591071 | 0.587540 | 64.66% | 65.96% |
| 2023 | 148966 | 152821 | 8425 | 0.671653 | 0.661504 | 56.95% | 59.96% |
| 2024 | 157391 | 161246 | 7835 | 0.741604 | 0.743786 | 44.42% | 45.36% |

![Recovery counts and paired development RMSE](figures/turbidity-recovery.svg)

## Interpretation and limitations

Pooled RMSE decreases by 0.003942 mg/L (0.55%), recall increases by 1.46 percentage points, and precision decreases by 0.13 pp (105 additional true positives, 58 additional false positives). Expanded training has lower RMSE in five of ten years; equal-year mean RMSE difference is −0.004484 mg/L with sample SD 0.008134 mg/L and range −0.018619 to +0.006923 mg/L. The gain is small and variable; 2024 alone is slightly worse (0.743786 versus 0.741604 mg/L). No independent statistical superiority claim is made.

The eligibility change jointly changes coverage and first selected timestamp for some hours; this is not solely an effect of adding observations. Because validation is restricted to the original retained sample, the experiment does not demonstrate performance at previously uncovered hours. Most additional occupied hours are historical; missingness may not be random. Overlapping training windows and dependent hourly errors limit inference. Keep the original model and frozen test evidence; consider expanded eligibility as a development candidate for later integrated comparison (#29), not a replacement selected using 2025.

## Reproduce

With the authorized original snapshots and checked-in reference, from repository root:

```sh
python src/turbidity_recovery.py /path/to/raw.csv /path/to/hourly.csv --output /path/to/recovery.json --figure /path/to/recovery.svg
python -m unittest discover -s tests -v
```

All annual coverage, raw exclusion reason counts, fold metrics, confusion counts and descriptive paired differences are in the [aggregate JSON](results/turbidity-recovery.json). No individual environmental measurements, predictions or model binaries are published.
