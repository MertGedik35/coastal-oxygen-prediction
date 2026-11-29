# Model selection and validation error review

Historical development-stage record, 29 November 2026. The nine-feature proposal below was superseded by the eight-feature candidate before the final test. See the [completed protocol](final-protocol.md) and [held-out results](final-results-2025.md).

## Primary selection

The study estimates concurrent dissolved oxygen (DO), rather than operating a safety-critical warning system. The pre-established primary criterion is 2024 validation RMSE. The three model families were tuned on 2023, refitted through 2023, and compared on 2024. The [Colab experiment](colab-training-2026-11-29.md) documents the actual run and artifact provenance.

Select Histogram Gradient Boosting provisionally: learning_rate=0.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42. Use the five measured predictors and four cyclic calendar features in the recorded order. Its validation RMSE is 0.751244 mg/L, versus 0.773271 for the tuned forest, 0.881820 for Ridge and 1.311966 for the seasonal median. The difference between the two tree models is modest; no statistical significance claim is made.

## Low-DO errors

The following counts are derived from the verified aggregate validation table (7,835 observations, 851 actual DO below 5 mg/L). An alert means predicted DO below 5 mg/L.

| Model | True positive | False positive | False negative | True negative |
| --- | ---: | ---: | ---: | ---: |
| hist_gradient_boosting | 399 | 223 | 452 | 6761 |
| random_forest | 387 | 178 | 464 | 6806 |
| ridge | 246 | 94 | 605 | 6890 |
| seasonal_median | 0 | 0 | 851 | 6984 |

The selected candidate misses 452 of 851 low-DO observations (53.11%) and raises 223 false alerts. The measured-only forest from the earlier feature experiment had greater recall (57.58%), but its RMSE was higher. Do not interpret the selected model as a reliable alarm system. Precision is undefined when no alerts are raised.

## Monthly diagnostics

| Month | HGB RMSE (mg/L) | Actual low DO | Detected low DO |
| --- | ---: | ---: | ---: |
| May | 0.767 | 7 | 0 |
| June | 0.815 | 26 | 0 |
| July | 0.674 | 231 | 109 |
| August | 1.006 | 245 | 170 |
| September | 1.210 | 228 | 106 |
| October | 0.943 | 114 | 14 |

All 851 low-DO observations fall in these months. September has the highest monthly HGB RMSE, April the lowest (0.486 mg/L). The observed/predicted plot shows overestimation for some low observations. These diagnostics do not establish a causal seasonal mechanism. Monthly metrics are sensitive to sample counts and coverage. The input time convention remains unresolved.

## Historical nine-feature proposal (superseded)

- Input: the existing hourly snapshot, SHA-256 `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`. Preserve the cleaning and hourly rule; do not tune on test data.
- Primary candidate: the exact HGB configuration above. Refit using all observations through 2024 (165,226 rows); evaluate only on 2025 (8,050 rows).
- Reference: monthly median derived exclusively from the same combined development period. Report MAE, RMSE, R², low-DO recall and precision at the fixed threshold, counts and monthly diagnostics. No model selection on test scores.
- Record input hash, code commit, explicit selected parameters, feature order, package versions, and model hash. Match the validated Colab environment where feasible. The development joblib files are not the final refitted model.
- Before final evaluation, team members must review the candidate and remaining data quality limitations, verify the raw-to-hourly workflow, and approve a frozen protocol. Implement and test a dedicated final evaluation entry point that uses these exact settings. Until then the legacy fixed-model test route is disabled on current main.
- Keep row-level predictions and model binaries in restricted storage. Publish permitted aggregate results only. If a material protocol issue is discovered after test evaluation, report it transparently; do not silently retune and reuse the test year as an independent test.

This is a proposal, not a record of team approval or a completed test. The small tuning grid and single-station data limit conclusions. Further historical sensor metadata review and independent model-byte verification remain open.

## Subsequent development sensitivity

The [turbidity sensitivity experiment](turbidity-sensitivity.md) compares the original nine-feature candidate and an eight-feature variant on the same rows, with identical HGB parameters. The eight-feature variant achieves 0.741604 mg/L RMSE and 44.42% low-DO recall. It is the recommended provisional primary candidate for owner review; the original nine-feature protocol above is not yet approved and must not be executed as a final evaluation. Freeze the explicit feature set, parameters and source snapshot before any 2025 evaluation. At this development stage no final test had been performed. The operator subsequently approved the eight-feature frozen protocol and completed the held-out evaluation; no further tuning on 2025 is permitted.
