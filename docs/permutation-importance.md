# Grouped permutation importance (Issue #23)

## Prespecified design

This retrospective development analysis estimates the fitted HGB(8) model's reliance on input groups, not environmental causal effects. The protocol was recorded before execution in [issue #23](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/23#issuecomment-8201204778).

- Original hourly complete-case snapshot SHA-256: `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`; 165,226 development observations through 2024. The authorized original snapshot is not distributed.
- Ten expanding-window folds, 2015–2024 validation years, training 2003 through the preceding year, identical to [paired development years](paired-development-years.md). The eight-feature settings are unchanged (learning_rate=0.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42). All ten intact baseline RMSEs and row counts matched the paired reference.
- For each validation fold, 20 seeded marginal row permutations (NumPy SeedSequence([42, year, repeat])); reuse the same row order across feature groups within each repeat. Temperature, salinity, pH and sampling depth are shuffled individually; seasonal sine/cosine and hourly sine/cosine are shuffled jointly, preserving the circular coordinate pairs. Other columns and validation targets stay unchanged; models are not refitted on shuffled inputs.
- Score increase in RMSE (mg/L) relative to the intact baseline. For each repeat, pool squared errors across all 78,688 non-overlapping validation hours before taking RMSE. Report mean and sample SD across the 20 repeats; separately report equal-year mean and sample SD of annual mean increases.
- Base code revision: `cc1c79846e6d5bb3371c1b51f7007c26249cf1fe`. Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, Matplotlib 3.10.8; two threads. Python differs from historical 3.13. No 2025 observations entered feature construction, training, permutation, predictions or scoring; the original frozen evaluation is unchanged.

## Pooled development results

Intact pooled RMSE: **0.712794 mg/L**. The following are positive degradation scores, not coefficients or fractions of explained variance.

| Group | Mean pooled ΔRMSE (mg/L) | Repeat SD | Equal-year mean ΔRMSE | Annual SD |
|---|---:|---:|---:|---:|
| temperature | 1.983099 | 0.005317 | 1.935698 | 0.389213 |
| ph | 0.709901 | 0.003455 | 0.709356 | 0.205445 |
| season | 0.323642 | 0.002199 | 0.324493 | 0.070154 |
| hour | 0.086098 | 0.000698 | 0.087271 | 0.017300 |
| salinity | 0.034712 | 0.000572 | 0.034238 | 0.017715 |
| depth | 0.004359 | 0.000431 | 0.004652 | 0.009783 |

![Grouped permutation importance with repeat SD](figures/permutation-importance.svg)

The error bars quantify variability due to random permutations of the same folds, not confidence intervals for independent population effects.

## Annual mean increases

| Validation year | n | Intact RMSE | Temperature | pH | Season | Hour | Salinity | Depth |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2015 | 7802 | 0.666645 | 1.793523 | 0.989356 | 0.380580 | 0.112797 | 0.026974 | 0.020991 |
| 2016 | 6278 | 0.697011 | 1.331943 | 1.031479 | 0.392543 | 0.103880 | 0.000113 | 0.005422 |
| 2017 | 6705 | 0.830475 | 1.364995 | 0.796730 | 0.396992 | 0.060918 | 0.040125 | -0.001733 |
| 2018 | 8595 | 0.727596 | 2.317461 | 0.658258 | 0.235271 | 0.066140 | 0.046955 | -0.011659 |
| 2019 | 8137 | 0.717034 | 2.457679 | 0.398329 | 0.286371 | 0.082428 | 0.030808 | -0.002951 |
| 2020 | 8248 | 0.685806 | 1.945860 | 0.424077 | 0.262302 | 0.081592 | 0.058693 | 0.001211 |
| 2021 | 8358 | 0.789797 | 2.115868 | 0.699618 | 0.410671 | 0.074294 | 0.011786 | 0.007913 |
| 2022 | 8305 | 0.591071 | 2.339439 | 0.672658 | 0.298928 | 0.100242 | 0.049056 | 0.008276 |
| 2023 | 8425 | 0.671653 | 1.738449 | 0.774329 | 0.352308 | 0.087904 | 0.034858 | 0.018072 |
| 2024 | 7835 | 0.741604 | 1.951762 | 0.648729 | 0.228960 | 0.102512 | 0.043012 | 0.000977 |

## Interpretation and limitations

Temperature has the largest pooled marginal degradation (1.9831 mg/L), followed by pH (0.7099) and seasonal features (0.3236). Hour, salinity and sampling depth have smaller marginal degradation. Depth's annual mean degradation can be negative in some folds; a small pooled score does not establish that depth is irrelevant or should be removed. These scores do not sum to the model's total predictive performance.

Temperature and season are correlated; pH and other contemporaneous measurements may also carry shared information. Global row shuffling breaks temporal dependence and can create physically implausible combinations, particularly for temperature and seasonal covariates. Thus marginal permutation importance measures reliance under a deliberately perturbed distribution, not a causal mechanism, conditional importance or a guarantee of generalization. The repeat SD and annual SD are descriptive; overlapping training windows and serial dependence preclude claims of independent statistical inference. No feature removal or model reselection was performed. Turbidity was not evaluated because it is absent from HGB(8).

## Reproduce

With the authorized original hourly snapshot and the checked-in paired reference:

```sh
python src/permutation_importance_analysis.py /path/to/hourly.csv --output /path/to/permutation-importance.json --figure /path/to/permutation-importance.svg
python -m unittest discover -s tests -v
```

The [aggregate JSON](results/permutation-importance.json) preserves each fold/repeat MSE and RMSE increase, pooled summaries, configuration and provenance. No individual predictions, source observations or model objects are published.
