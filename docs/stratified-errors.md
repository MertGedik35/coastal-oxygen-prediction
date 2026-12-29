# Stratified HGB(8) error analysis — development only

Issue [#27](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/27). Objective: identify concentration regimes and calendar seasons with high errors and systematic overestimation using the frozen HGB8-V1 settings only. No feature, model, threshold or final protocol change.

## Prespecified protocol

- [Pre-run comment](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/27#issuecomment-8201819493). Original hourly snapshot SHA-256 `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`; only 2003–2024, exclude other years before feature creation. 165,226 development observations.
- Ten expanding annual holdouts: each model trains on 2003 through the preceding year and predicts the next year, 2015–2024. Pool the distinct out-of-training validation hours, and report 2024 separately. These are retrospective development validations, not independent tests. No 2025/2026 model training, evaluation or selection.
- Eight fixed HGB features: temperature, salinity, ph, depth, season_sin, season_cos, hour_sin, hour_cos. Parameters: learning rate .1, 150 iterations, 63 leaves, early stopping disabled, seed 42; unweighted squared loss. Actual low DO and prediction alert both strictly below 5 mg/L.
- Observed DO bins [0,2), [2,5), [5,8), [8,∞). Seasons DJF (Dec–Feb), MAM (Mar–May), JJA (Jun–Aug), SON (Sep–Nov) using archived timestamps; no timezone shift. Groups are disjoint. Signed residual and bias = predicted minus observed; positive means overestimation. All concentration/error values in mg/L.
- Report group sample sizes, MAE, RMSE, mean predicted and observed, bias, residual 5th/50th/95th percentiles, overestimate fraction, and screening confusion counts. Precision and F1 are not meaningful when conditioned on actual class; low bins report recall, non-low bins false-positive rate (FPR). Seasonal groups use ordinary denominator-defined metrics. NA means undefined or suppressed at n<5; n<30 flagged sparse. A small number of positive cases can still make seasonal recall unstable even if total group n is large; the denominator is shown.
- Adjacent-hour residual correlation is descriptive, calculated on consecutive occupied hourly slots only within the same validation year, never across gaps or year boundaries. No independence/significance claim.

## Pooled 2015–2024 validation

78,688 distinct validation hours, 7,207 actual low DO. Overall RMSE 0.712794, MAE 0.552848, bias +0.022632, recall 44.65%.

### Observed DO ranges

| Observed DO (mg/L) | n | Mean observed | Mean predicted | MAE | RMSE | Bias | Overestimated | Recall | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [0,2) | 0 | NA | NA | NA | NA | NA | NA | NA | NA |
| [2,5) | 7,207 | 4.4324 | 5.1531 | 0.7726 | 0.9551 | 0.7207 | 89.04% | 44.65% | NA |
| [5,8) | 30,308 | 6.4783 | 6.5356 | 0.5834 | 0.7436 | 0.0573 | 52.35% | NA | 4.90% |
| [8,inf) | 41,173 | 10.3457 | 10.2206 | 0.4919 | 0.6359 | -0.1251 | 43.80% | NA | 0.00% |

### Calendar seasons

| Season | n | MAE | RMSE | Bias | Low DO | TP | FP | FN | TN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DJF | 18,143 | 0.4260 | 0.5413 | 0.0316 | 0 | 0 | 0 | 0 | 18,143 | NA | NA | NA |
| MAM | 20,469 | 0.5554 | 0.7085 | 0.0068 | 164 | 0 | 0 | 164 | 20,305 | NA | 0.00% | 0.0000 |
| JJA | 20,336 | 0.6073 | 0.7647 | 0.0847 | 5,036 | 2,436 | 1,129 | 2,600 | 14,171 | 68.33% | 48.37% | 0.5664 |
| SON | 19,740 | 0.6107 | 0.7956 | -0.0331 | 2,007 | 782 | 357 | 1,225 | 17,376 | 68.66% | 38.96% | 0.4971 |

### Severity × season

Each cell: signed bias (mg/L); n. NA indicates no estimable value.

| Season | [0,2) | [2,5) | [5,8) | [8,∞) |
| --- | --- | --- | --- | --- |
| DJF | NA; n=0 | NA; n=0 | -0.9559; n=85 | 0.0362; n=18,058 |
| MAM | NA; n=0 | 1.3339; n=164 | 0.2510; n=6,653 | -0.1281; n=13,652 |
| JJA | NA; n=0 | 0.6331; n=5,036 | -0.0335; n=13,493 | -0.5612; n=1,807 |
| SON | NA; n=0 | 0.8903; n=2,007 | 0.0597; n=10,077 | -0.3974; n=7,656 |

![Observed versus predicted concentration, error by DO range, season and cross-group bias](figures/stratified-errors.svg)

## 2024 development validation (separate)

7,835 hours, 851 actual low DO. Reference RMSE 0.741604 and 378 true positives reproduced.

| Observed DO (mg/L) | n | Mean observed | Mean predicted | MAE | RMSE | Bias | Overestimated | Recall | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [0,2) | 0 | NA | NA | NA | NA | NA | NA | NA | NA |
| [2,5) | 851 | 4.2480 | 5.0670 | 0.8816 | 1.0569 | 0.8190 | 86.96% | 44.42% | NA |
| [5,8) | 2,508 | 6.4905 | 6.3867 | 0.6142 | 0.7805 | -0.1038 | 46.13% | NA | 8.29% |
| [8,inf) | 4,476 | 9.9802 | 9.9064 | 0.5060 | 0.6395 | -0.0738 | 49.15% | NA | 0.00% |

| Season | n | MAE | RMSE | Bias | Low DO | TP | FP | FN | TN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DJF | 1,898 | 0.4222 | 0.5049 | 0.2480 | 0 | 0 | 0 | 0 | 1,898 | NA | NA | NA |
| MAM | 1,888 | 0.4842 | 0.5922 | 0.1168 | 7 | 0 | 0 | 7 | 1,881 | NA | 0.00% | 0.0000 |
| JJA | 1,946 | 0.6681 | 0.8417 | 0.0014 | 502 | 260 | 96 | 242 | 1,348 | 73.03% | 51.79% | 0.6061 |
| SON | 2,103 | 0.7322 | 0.9212 | -0.2794 | 342 | 118 | 112 | 224 | 1,649 | 51.30% | 34.50% | 0.4126 |


## Annual variation and temporal dependence

| Year | Training hours | Validation hours | RMSE | Low-bin bias | Low-bin recall | Adjacent pairs | Residual correlation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2015 | 86,538 | 7,802 | 0.6666 | 0.7810 | 30.45% | 7,796 | 0.9394 |
| 2016 | 94,340 | 6,278 | 0.6970 | 0.6559 | 45.72% | 6,265 | 0.9190 |
| 2017 | 100,618 | 6,705 | 0.8305 | 0.9489 | 32.11% | 6,691 | 0.9534 |
| 2018 | 107,323 | 8,595 | 0.7276 | 0.7601 | 23.64% | 8,592 | 0.9519 |
| 2019 | 115,918 | 8,137 | 0.7170 | 1.0393 | 16.18% | 8,132 | 0.9400 |
| 2020 | 124,055 | 8,248 | 0.6858 | 0.4964 | 57.13% | 8,244 | 0.9376 |
| 2021 | 132,303 | 8,358 | 0.7898 | 0.8967 | 38.19% | 8,356 | 0.9499 |
| 2022 | 140,661 | 8,305 | 0.5911 | 0.4157 | 64.66% | 8,303 | 0.9265 |
| 2023 | 148,966 | 8,425 | 0.6717 | 0.6649 | 56.95% | 8,423 | 0.9269 |
| 2024 | 157,391 | 7,835 | 0.7416 | 0.8190 | 44.42% | 7,829 | 0.9485 |

Across the ten years, 78,631 adjacent pairs have residual correlation 0.9427; 2024 correlation 0.9485. Strong temporal dependence means these hours are not independent replicates; significance tests or IID confidence intervals would be misleading. The pooled scores are descriptive observation-weighted estimates, not evidence of future-year performance.

## Supplementary raw coverage audit (post hoc, not model selection)

The [0,2) hourly bin was empty across all validation years; to distinguish source coverage from eligibility/sampling loss, the authorized raw snapshot was checked separately after this finding, SHA-256 `2b02f385b65ed11c1c23d72443915cc4020c7a6e95e483fe995bc48907f24d79`. No 2025 measurement values were used. Reconstruct the original complete admissibility and first-complete hourly selection through 2024; timestamps and numeric measurements match the archived hours (absolute/relative tolerance 1e-12).

| Period | Raw severe readings | Distinct raw severe hours | Severe rows missing any required field | Complete severe readings | Hourly severe observations |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2003–2024 | 47 | 14 | 42 | 5 | 2 |
| 2015–2024 | 42 | 12 | 42 | 0 | 0 |

In 2015–2024, 41 of 42 raw severe readings lack depth, 8 lack salinity, 1 lacks turbidity (overlapping categories). All 42 lack at least one required field and none pass complete-case eligibility. Thus absence in the validation set does not mean the raw measurements lack severe conditions. These raw readings alone do not establish that the severe values were valid sensor measurements, and no performance is inferred on them. The earlier hourly training period has two severe observations retained. No imputation or data inclusion change was made.

## Scientific interpretation

- The pooled overall near-zero mean bias (+0.0226) masks substantial concentration-conditioned error: observed DO 2–5 has +0.7207 mg/L mean bias, 89.04% of predictions above observed and recall 44.65%. High DO (≥8) has negative mean bias. This pattern is consistent with regression toward central concentrations, not proof of the underlying cause.
- The highest seasonal RMSE occurs in SON (0.7956 pooled; 0.9212 in 2024). Summer holds the largest count of low observations (5,036), while autumn recall is lower (38.96% pooled; 34.50% in 2024). All 164 spring low observations are missed across ten years, but the corresponding denominator is much smaller than in summer. Winter has no observed low DO, so recall is undefined, not 100% or 0%.
- A severe-concentration prediction claim is unsupported: zero validation observations below 2 mg/L. Small/empty cells are clearly marked in the output. The observed-group approach diagnoses errors using measured outcomes; groups cannot be used at inference without actual DO.
- The large seasonal and concentration differences describe associations in this source and protocol only; they do not establish a causal environmental mechanism or generalization to external stations. The model is not a stand-alone alarm system.

## Reproduction and verification

Base Git revision: `cc1c79846e6d5bb3371c1b51f7007c26249cf1fe`. Environment: python 3.12.16, numpy 2.3.5, pandas 2.2.3, scikit_learn 1.8.0; two threads. Ten initial fits, ten independently refitted predictions with manually computed group metrics/partitions and adjacent-hour correlations, and a final full ten-fit rerun after handling the empty group in the visualization. The aggregate model outputs are identical across both full runs. All ten annual and pooled archived HGB8 references reproduced; source reconstructions verified. 54 local tests passed.

```sh
python src/stratified_errors.py /path/to/authorized/hourly.csv \
  --raw /path/to/authorized/raw.csv \
  --output docs/results/stratified-errors.json \
  --figure docs/figures/stratified-errors.svg
python -m unittest discover -s tests
```

Use new output paths if existing. The optional raw audit is required to reproduce the supplementary coverage section. [Aggregate JSON](results/stratified-errors.json) includes every annual bin/season, pooled and 2024 cross-tab, residual quantiles, counts, and screening metrics. No row-level inputs/predictions or private links are published.
