# Study protocol

## Research question
Estimate concurrent dissolved oxygen (mg/L) at Jug Bay from physicochemical measurements and cyclic calendar features. Turbidity was evaluated during development but removed from the selected model. The intended use is estimation when DO is missing but the other sensors are available.

## Data preparation
The proposal used a large 15-minute dataset. The revised primary protocol retains the first complete admissible measurement per clock hour across 2003–2025. Preserve the original file and compare low-DO prevalence before and after sampling. Compare hourly mean aggregation as a sensitivity study on development data only if feasible; it changes the target to hourly mean DO and must not be treated as identical to instantaneous estimation.

Review provider quality flags and units before ingestion. The script counts missing values and duplicate timestamps, excludes unresolved conflicting observations and removes negative concentrations, salinity, depth or turbidity and pH outside 0–14. These are initial conservative rules; inspect rejected records and document any valid negative sensor readings or unusual environmental values rather than automatically treating statistical outliers as errors. Temperature extremes and other plausible extremes require domain review. Do not impute the target or use DO saturation as a predictor.

## Evaluation
Train on years through 2023, validate on 2024, keep 2025 held out. Exploratory modelling decisions use the training data. The audit summarizes data availability and cleaning across years; do not use test target summaries to tune the procedure. The seasonal median baseline is fitted on training observations. Ridge uses standardized inputs; tree models use unscaled inputs. Calendar features encode day-of-year and time of day cyclically.

Compare three fixed starting models on validation RMSE, MAE, R² and low-DO detection. Use validation-only comparisons to assess the value of time features and tune model settings if needed. A fixed low-DO screening threshold of 5 mg/L is used for recall and precision; report undefined metrics when their denominators are zero. After model and protocol selection, refit on the combined development period and evaluate once on 2025. The [model selection history](model-selection.md) and [turbidity sensitivity](turbidity-sensitivity.md) explain the final eight-feature selection. The [frozen protocol](final-protocol.md) was executed once by the operator on 29 November 2026 after reproducing the development result in Colab. The earlier fixed-setting test route remains disabled. See [held-out results](final-results-2025.md). The test is now consumed. Compare with the seasonal reference; inspect monthly and low-DO errors. A good score at one site does not establish performance at another station.

## Progress report
Include the actual cleaned dataset size, missing/outlier/noise findings, EDA figures and interpretations, preprocessing, feature engineering, model rationale, implementation details, preliminary metrics if available, and challenges. Keep it within 3–4 pages. Team members should independently check results and understand the methods. Disclose actual AI assistance in the submitted report as required by the course.
