# Low-DO alert-threshold sensitivity

Instructor feedback follow-up, 30 December 2026. This is a retrospective screening analysis, not a change to the original regression model or a new independent test. The actual low-DO definition remains **observed DO < 5.0 mg/L** in every comparison. Only the alert condition changes: predicted DO strictly below 5.0, 5.5 or 6.0 mg/L. Raising this threshold does not redefine the environmental condition.

## Prespecified development procedure

Before reading the saved 2025 predictions, [issue #11](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/11) recorded the three thresholds and the rule: maximize F1 on 2024 validation among those three candidates, breaking exact ties in favor of the lower threshold. The 2024 period was previously used for model selection, so this is exploratory development sensitivity. No threshold was chosen using 2025.

Using the original SHA-256-verified hourly snapshot, the frozen eight-feature HGB configuration was fitted only on 157,391 observations through 2023 and scored on 7,835 validation observations in 2024. The original 2024 validation preflight was reproduced (RMSE 0.7416038001 mg/L, MAE 0.5814442473 mg/L, R² 0.9009876915 and 378 true positives at the original threshold). The local runtime was Python 3.12.16, pandas 2.2.3, NumPy 2.3.5 and scikit-learn 1.8.0; the Python version differs from the historical 3.13 environment, but the numerical package versions and preflight reference agree.

## 2024 development-only results

| Predicted DO alert threshold (mg/L) | TP | FP | FN | TN | Precision | Recall | F1 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5.0 | 378 | 208 | 473 | 6776 | 64.51% | 44.42% | 0.5261 |
| **5.5** | **647** | **459** | **204** | **6525** | **58.50%** | **76.03%** | **0.6612** |
| 6.0 | 804 | 817 | 47 | 6167 | 49.60% | 94.48% | 0.6505 |

There are 851 actual low-DO observations (10.86%). The prespecified maximum-F1 rule selects **5.5 mg/L**; this improves recall but produces more false alerts. The development selection was recorded in the issue before reading 2025 predictions. It is a screening trade-off, not proof of a safe operational threshold.

## 2025 retrospective saved-prediction results

The original manifest and the original prediction file were individually verified against the recorded SHA-256 checksums. Only the saved HGB(8) predictions were inspected; the final model was not loaded, fitted or run again. The original 5.0 mg/L confusion counts were reproduced exactly. No original artifact was overwritten.

| Predicted DO alert threshold (mg/L) | TP | FP | FN | TN | Precision | Recall | F1 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5.0 (original primary) | 800 | 34 | 864 | 6352 | 95.92% | 48.08% | 0.6405 |
| 5.5 (development-selected) | 1238 | 173 | 426 | 6213 | 87.74% | 74.40% | 0.8052 |
| 6.0 (descriptive only) | 1482 | 512 | 182 | 5874 | 74.32% | 89.06% | 0.8103 |

There are 1,664 actual low-DO observations out of 8,050 (20.67%). At the development-selected threshold of 5.5 mg/L, compared with 5.0 mg/L, 438 additional actual low-DO observations are flagged and 139 additional false alarms occur. Recall increases by 26.32 percentage points and precision decreases by 8.18 percentage points. The more conservative 6.0 mg/L alert yields 682 additional detections and 478 additional false alarms relative to 5.0 mg/L. Although the retrospective F1 at 6.0 is marginally higher than at 5.5 in 2025, this is **not** a basis for revising the development-selected threshold. The 2025 test was already consumed in the original study and these are additional descriptive summaries, not an independent confirmation or model-selection experiment.

The regression predictions and concentration error metrics (MAE, RMSE, R²) do not change when only the alert threshold changes. Recall is TP/(TP+FN), precision is TP/(TP+FP), and F1 is 2TP/(2TP+FP+FN); a zero denominator is reported as undefined. The practical cost of missed events versus false alarms has not been established. The model remains unsuitable as a stand-alone warning system. The difference in low-DO prevalence between periods is documented separately in [issue #12](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/12).

## Reproduction and aggregate evidence

Use authorized copies of the original files and the matching numerical dependency versions from requirements-final.txt. Keep all row-level inputs and predictions in restricted storage. First compute and document the development result before inspecting any additional 2025 summaries:

```bash
python src/threshold_analysis.py development /authorized/hourly.csv --output /private/development.json
python src/threshold_analysis.py saved-test /authorized/manifest.json /authorized/test_predictions.csv /private/development.json --output /private/saved-test.json
```

The script writes only aggregate JSON, rejects overwrite, checks the original hourly snapshot and validation reference, and checks the original saved manifest and prediction hash before descriptive inspection. The source does not load or refit the final test model. See the exact aggregate outputs: [2024 development](results/threshold-development-2024.json) and [2025 saved predictions](results/threshold-saved-test-2025.json). No raw data, row-level predictions, private storage links or model files are published.
