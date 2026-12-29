# Low-DO weighted HGB(8) training — development only

Issue [#26](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/26). This study tests whether giving greater training loss weight to observed DO below 5 mg/L improves the regression model's detection of low-DO observations. It does not modify the frozen HGB8-V1 model or original 2025 evaluation.

## Prespecified protocol

- [Pre-run issue comment](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/26#issuecomment-8201706664). Five weights were fixed before training: 1, 2, 3, 5, 10. Training observations with actual DO strictly below 5 mg/L receive the prescribed weight; all other observations receive 1. No normalization; weight 1 uses the original unweighted fit. Only training targets determine weights.
- Original authorized complete-case hourly snapshot SHA-256 `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`. Exclude all years outside 2003–2024 before feature creation/scoring. 165,226 development hours. No new 2025 or 2026 training, scoring or selection. The separate turbidity recovery and HGB8 tuning experiments are not combined in this analysis.
- Eight frozen features: temperature, salinity, ph, depth, season_sin, season_cos, hour_sin, hour_cos. Same HGB parameters as original (learning rate 0.1, 150 iterations, 63 leaves, no early stopping, seed 42); default squared-error loss. All validation metrics are unweighted.
- Nine expanding annual tuning folds: 2015–2023. Select by maximum equal-year mean F1, break exact ties by lower weight. This is not maximum pooled F1. All tuning trials use identical validation hours. The actual event and predicted alert are both strict DO < 5 mg/L.
- Refit only original and selected weight using 2003–2023, evaluate on identical 2024 development rows. Prespecified candidate gate: improve both recall and F1 relative to original HGB8; report RMSE/precision costs. An alternative is only a candidate for #29, never an operational approval or replacement of frozen model.
- Distinguish training reweighting (changes regression predictions and regression metrics) from the previous threshold analysis (unchanged regression predictions, only alert rule changes). For a descriptive common-row comparison, evaluate unweighted predictions at 5, 5.5 and 6 mg/L in 2024 only. These thresholds do not enter weight selection. 2024 is historically inspected development evidence, not a new independent test.

## Chronological folds and counts

| Year | Training years | Train hours | Train low DO | Validation hours | Validation low DO |
| --- | --- | ---: | ---: | ---: | ---: |
| 2015 | 2003–2014 | 86,538 | 5,328 | 7,802 | 289 |
| 2016 | 2003–2015 | 94,340 | 5,617 | 6,278 | 608 |
| 2017 | 2003–2016 | 100,618 | 6,225 | 6,705 | 517 |
| 2018 | 2003–2017 | 107,323 | 6,742 | 8,595 | 571 |
| 2019 | 2003–2018 | 115,918 | 7,313 | 8,137 | 476 |
| 2020 | 2003–2019 | 124,055 | 7,789 | 8,248 | 947 |
| 2021 | 2003–2020 | 132,303 | 8,736 | 8,358 | 1,008 |
| 2022 | 2003–2021 | 140,661 | 9,744 | 8,305 | 846 |
| 2023 | 2003–2022 | 148,966 | 10,590 | 8,425 | 1,094 |
| 2024 | 2003–2023 | 157,391 | 11,684 | 7,835 | 851 |

## All tuning weights (2015–2023 pooled scores)

All weights evaluated on the same 70,853 hours. Equal-year F1 is the selection measure; pooled metrics weight observations, not years.

| Weight | RMSE | MAE | R² | Precision | Recall | Pooled F1 | TP | FP | FN | TN |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.709537 | 0.549685 | 0.920045 | 68.97% | 44.68% | 0.542295 | 2840 | 1278 | 3516 | 63219 |
| 2 | 0.706767 | 0.548200 | 0.920668 | 65.19% | 54.58% | 0.594159 | 3469 | 1852 | 2887 | 62645 |
| 3 | 0.709326 | 0.548837 | 0.920093 | 62.64% | 59.09% | 0.608161 | 3756 | 2240 | 2600 | 62257 |
| 5 | 0.716770 | 0.553444 | 0.918407 | 59.82% | 62.81% | 0.612787 | 3992 | 2681 | 2364 | 61816 |
| 10 | 0.725682 | 0.560756 | 0.916365 | 55.85% | 68.99% | 0.617301 | 4385 | 3466 | 1971 | 61031 |

### Selection ranking and annual F1

| Weight | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | Mean F1 | SD F1 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 0.4541 | 0.6280 | 0.5378 | 0.3649 | 0.4814 | 0.6705 | 0.6508 | 0.7164 | 0.7480 | 0.583526 | 0.130318 |
| 5 | 0.4630 | 0.6177 | 0.4748 | 0.3767 | 0.4744 | 0.6573 | 0.6228 | 0.7242 | 0.7572 | 0.574226 | 0.131517 |
| 3 | 0.4754 | 0.5892 | 0.5169 | 0.3728 | 0.4343 | 0.6514 | 0.6221 | 0.7153 | 0.7467 | 0.569346 | 0.128009 |
| 2 | 0.4574 | 0.5790 | 0.4874 | 0.3197 | 0.3989 | 0.6642 | 0.5872 | 0.7207 | 0.7354 | 0.549981 | 0.144561 |
| 1 | 0.4027 | 0.5446 | 0.4363 | 0.2574 | 0.2628 | 0.6357 | 0.5340 | 0.6876 | 0.6610 | 0.491344 | 0.162271 |

Weight 10 wins the prespecified ranking with mean annual F1 0.583526 versus 0.491344 for the original. All per-fold metrics, counts, annual differences and dispersion are in the [aggregate JSON](results/weighted-training.json).

## 2024 paired development comparison

| Weight | RMSE | MAE | R² | Precision | Recall | F1 | TP | FP | FN | TN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 (original) | 0.741604 | 0.581444 | 0.900988 | 64.51% | 44.42% | 0.526096 | 378 | 208 | 473 | 6776 |
| 10 (selected) | 0.765601 | 0.582670 | 0.894476 | 55.62% | 63.34% | 0.592308 | 539 | 430 | 312 | 6554 |

The original 2024 reference RMSE and true-positive count are reproduced. Both models evaluate 7,835 identical hours, 851 low DO. Selected minus original: RMSE +0.023997 mg/L; precision -8.88 percentage points; recall +18.92 percentage points; F1 +0.066212; TP +161, FP +222.

### Comparison with threshold-only screening

Observed DO < 5 remains the event in each row. Regression errors stay constant across the first three threshold-only rows.

| Training | Alert threshold (mg/L) | Precision | Recall | F1 | TP | FP | FN | TN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Unweighted | 5.0 | 64.51% | 44.42% | 0.526096 | 378 | 208 | 473 | 6776 |
| Unweighted | 5.5 | 58.50% | 76.03% | 0.661216 | 647 | 459 | 204 | 6525 |
| Unweighted | 6.0 | 49.60% | 94.48% | 0.650485 | 804 | 817 | 47 | 6167 |
| Weight 10 | 5.0 | 55.62% | 63.34% | 0.592308 | 539 | 430 | 312 | 6554 |

![Tuning weight trade-offs and 2024 comparison](figures/weighted-training.svg)

## Interpretation and limitations

Prespecified gate: **development candidate for issue 29**. The weighted model improves 2024 recall and F1 and can be compared as a development-only candidate in #29. The original frozen model remains unchanged.

On these same 2024 observations, the unweighted 5.5 mg/L alert has both higher precision (58.50% vs 55.62%) and higher recall (76.03% vs 63.34%) than the selected weight-10 model at the fixed 5 mg/L threshold, while preserving the lower original regression RMSE (0.741604 vs 0.765601 mg/L). It does produce 29 more false alerts but 108 more true alerts. Thus weighting does not establish added value over the previously studied threshold-only strategy on this year. The weight-10 result is the best of the five prespecified choices, at the upper boundary of the search, not a global optimum; do not extend the search post hoc on 2024.

Selection on earlier development folds yields optimistic tuning scores; comparison in an historically inspected year does not establish future generalization. Weighting changes the optimized regression loss and may shift concentration predictions; classification gain is not necessarily regression gain. No statistical significance or operational alarm reliability is claimed, and the costs of false alerts or missed conditions have not been established. No inference about the 2025 test or other stations follows from these experiments.

## Reproduction and verification

Base Git revision: `cc1c79846e6d5bb3371c1b51f7007c26249cf1fe`. Environment: python 3.12.16, numpy 2.3.5, pandas 2.2.3, scikit_learn 1.8.0; two threads. 47 initial fits (45 tuning, 2 comparison). Eleven additional independent refits reproduced all selected-weight tuning results and both 2024 fits using independently calculated metrics (absolute tolerance 1e-12). Verified all ten annual unweighted references against the archived paired-year analysis, sample counts, pooled RMSE arithmetic, confusion identities, selection ranking, and 2024 threshold-only counts. All 52 local tests passed.

```sh
python src/weighted_training.py /path/to/authorized/hourly.csv \
  --output docs/results/weighted-training.json \
  --figure docs/figures/weighted-training.svg
python -m unittest discover -s tests
```

Use new output paths if the checked-in result exists. The script verifies the snapshot hash and publishes aggregate results only. No private links, raw observations, row-level predictions or model bytes are included.
