# Exploratory analysis and calendar features

Historical development-stage record. The final evaluation has since been completed; see [final results](final-results-2025.md). Statements about pending approval, CI and execution describe the original experiment stage, not the current repository.

Run date: 2026-11-29. Source: hourly Jug Bay dataset reconstructed from the team's original DNR export (see [data audit](data-audit.md)). The processed CSV SHA-256 for this run was a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154. All descriptive plots use 157,391 training observations through 2023. The feature experiment uses 7,835 validation observations from 2024. The 2025 test period is excluded.

## Descriptive results

| Variable | Mean | Median | Standard deviation |
| --- | ---: | ---: | ---: |
| Temperature | 16.305 | 16.84 | 8.257 |
| Salinity | 0.188 | 0.160 | 0.111 |
| pH | 7.158 | 7.140 | 0.280 |
| Turbidity | 25.293 | 19.40 | 24.969 |
| Depth | 1.308 | 1.298 | 0.440 |
| DO | 8.437 | 8.240 | 2.488 |

The six generated figures include histograms, boxplots, a Pearson correlation matrix, temperature vs DO scatter plot, monthly medians and hourly medians (with interquartile ranges). The scatter plot uses a seeded random sample of 8,000 training observations; all other summaries use the entire training period. Turbidity and salinity have long upper tails. Temperature has the strongest linear association with DO (r = -0.828). pH is positively associated (r = 0.589). These do not establish causation.

Monthly median DO reaches 12.03 mg/L in February and 5.71 mg/L in August. 27.62% of August training observations are below 5 mg/L, versus 21.33% in July and 17.64% in September. Hourly median DO ranges from 7.52 mg/L at 07:00 to 8.91 mg/L at 17:00 and 18:00 in the source timestamps. The source time convention is still unverified, so local solar-time interpretations are not asserted.

## Feature engineering

Compare the five measured variables against those variables plus sine/cosine pairs for fractional day-of-year (period 365.25 days) and fractional time of day (period 24 hours). Cyclic features avoid artificial discontinuities at midnight and year boundaries. Only timestamps and available predictors are used; oxygen saturation and target-derived features are excluded. Ridge fits scaling on training data only. Model settings remain identical across the two feature sets.

## Preliminary 2024 validation results

These are fixed-setting feature comparisons, not tuned-model scores. For example, HGB(9) at 0.75188 mg/L used the initial 31-leaf configuration; the later 0.751244 mg/L score used 63 leaves and a different software environment. See the [RMSE experiment provenance](rmse-experiment-provenance.md#2-fixed-settings-and-feature-comparison-a).

MAE and RMSE are in mg/L. Low-DO recall and precision use actual and predicted DO < 5 mg/L.

| Model | Features | MAE | RMSE | R² | Low-DO recall | Low-DO precision |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Ridge | Measured | 0.72585 | 0.98152 | 0.82656 | 0.27967 | 0.63298 |
| Ridge | Measured + calendar | 0.65280 | 0.88182 | 0.86001 | 0.28907 | 0.72353 |
| HistGradientBoosting | Measured | 0.62674 | 0.81114 | 0.88155 | 0.49706 | 0.68447 |
| HistGradientBoosting | Measured + calendar | 0.59038 | 0.75188 | 0.89823 | 0.42656 | 0.63796 |
| Random Forest | Measured | 0.66739 | 0.85141 | 0.86950 | 0.57579 | 0.69504 |
| Random Forest | Measured + calendar | 0.60790 | 0.77196 | 0.89272 | 0.45476 | 0.70364 |
| Seasonal median | Month only | 1.05904 | 1.31197 | 0.69012 | 0.00000 | Undefined (no alerts) |

The sixth experiment was completed on 2026-11-29 using the same 100-tree forest settings and seed with warm_start in batches of ten trees and four workers. The seasonal reference uses training monthly medians. Calendar features reduce Ridge, Random Forest and gradient boosting RMSE by about 10.2%, 9.3% and 7.3%, respectively. The nine-feature gradient boosting candidate has the lowest observed RMSE (42.69% lower than the seasonal reference), but its low-DO recall is only 42.66%. The five-feature forest has the highest observed low-DO recall (57.58%). There are 851 actual low-DO validation observations; the seasonal reference predicts none. Precision for the reference is undefined. These are validation comparisons at the fixed 5 mg/L threshold, not held-out performance. No hyperparameter sweep was performed; the primary candidate is provisional until team review and the methodology lock. No held-out test score is reported.

## Reproduce

After running the primary preparation workflow, run:

```bash
python src/eda_features.py outputs/hourly_data.csv --output outputs/feature_review
```

The script generates six PNGs and aggregate CSV tables. It writes completed feature-comparison rows incrementally so interrupted experiments leave usable results. Python dependencies are in requirements.txt. This local run used pandas 2.2.3 and scikit-learn 1.8.0. All six configurations and the seasonal reference have measured local results; the revised combined script has not been rerun end-to-end. Colab execution and CI status remain unverified. No raw or derived row-level measurements are published here.
