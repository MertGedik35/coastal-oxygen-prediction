# Colab hyperparameter experiment — 29 November 2026

Historical tuning and export record. The raw-to-hourly reconstruction, eight-feature sensitivity, final protocol and 2025 evaluation were subsequently completed; see [data audit](data-audit.md), [turbidity sensitivity](turbidity-sensitivity.md) and [final results](final-results-2025.md). Development-stage pending items below are retained as historical evidence.

The training notebook was executed by a team member in Google Colab. The saved tuning tables, aggregate validation CSV and run metadata were read back from the restricted project Drive. No private Drive links or row-level observations are included here.

- Code revision: `c59bbc997c1311f14932b571fb1b7e4f5da8a393`
- Hourly input SHA-256: `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154` (matches the earlier EDA run).
- Python 3.13.18, pandas 2.2.3, NumPy 2.4.6, scikit-learn 1.6.1.
- Fit: 148,966 observations through 2022; tuning: 8,425 in 2023; refit: 157,391 through 2023; validation: 7,835 in 2024. Metadata records test_used=false.
- Nine features; fixed seed 42 for tree models; settings selected by 2023 RMSE.

## Tuning on 2023

| Model | Settings | RMSE (mg/L) | Selected |
| --- | --- | ---: | --- |
| Ridge | alpha=1 | 0.835634 | Yes |
| Ridge | alpha=100 | 0.835698 | No |
| Ridge | alpha=1000 | 0.836224 | No |
| HGB | learning_rate=0.1, max_iter=150, max_leaf_nodes=31 | 0.679470 | No |
| HGB | learning_rate=0.05, max_iter=250, max_leaf_nodes=31 | 0.679633 | No |
| HGB | learning_rate=0.1, max_iter=150, max_leaf_nodes=63 | 0.678088 | Yes |
| RF | n_estimators=100, max_depth=16, min_samples_leaf=5 | 0.697946 | No |
| RF | n_estimators=100, max_depth=12, min_samples_leaf=10 | 0.693180 | Yes |

## Validation after refitting through 2023

| Model | MAE | RMSE | R² | Low-DO recall | Low-DO precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| HGB | 0.587814 | 0.751244 | 0.898397 | 0.468860 | 0.641479 |
| RF | 0.607426 | 0.773271 | 0.892351 | 0.454759 | 0.684956 |
| Ridge | 0.652805 | 0.881820 | 0.860007 | 0.289072 | 0.723529 |
| Seasonal median | 1.059038 | 1.311966 | 0.690122 | 0 | Undefined |

The selected HGB configuration gives the lowest observed 2024 RMSE and detects 399 of 851 low-DO observations; it misses 452. Its observed RMSE differs only slightly from the earlier fixed-setting nine-feature HGB run (0.75188 to 0.751244); recall increases from 42.66% to 46.89%. The earlier run used 31 leaves and scikit-learn 1.8.0, whereas this selected configuration uses 63 leaves and scikit-learn 1.6.1. The difference cannot be attributed solely to hyperparameters. See the [RMSE experiment provenance](rmse-experiment-provenance.md). The shallower selected forest has slightly worse 2024 RMSE than the earlier deeper nine-feature forest despite better 2023 tuning RMSE. The measured-only forest in the earlier experiment still has higher low-DO recall (57.58%). These findings support a provisional RMSE-oriented HGB choice, not a claim of reliable low-oxygen warning performance.

The hands-on training notebook ran through its comparison cell with actual data. The original raw-to-hourly Colab pipeline and independent team reproduction are separate checks. The small candidate search is not exhaustive. Keep 2025 held out until the team locks the selected configuration, code revision and evaluation protocol. The current primary study script uses fixed initial settings rather than the selected 63-leaf HGB configuration; the final test workflow must explicitly use the locked settings before any test evaluation.


## Development model export and diagnostics

The team subsequently ran the export cell in the same Colab session. The saved validation CSV was read back and agrees with the original tuned metrics to floating-point precision. The export routine refits the selected settings through 2023, checks validation metrics, serializes each model and reloads it to compare predictions. The successful notebook output and Drive file inventory confirm this workflow completed. The binaries were not independently loaded by the reviewer.

Export revision: `68345469f5822e54413294217a138fa6cea2eeb2`. The saved manifest records joblib 1.6.0, the same input SHA-256, the nine features, the selected parameters and the following model checksums:

| Artifact | Bytes | SHA-256 recorded by export |
| --- | ---: | --- |
| ridge.joblib | 1129 | 297fbe188fd96adba90a012cfda58f0872fc9ec7cccf13dfdf897a82a372a43d |
| hist_gradient_boosting.joblib | 522160 | 9671398b193e4c70b3aca792bf036754070190be6b73021ba7ba9ff616b615ed |
| random_forest.joblib | 11609318 | a55d6986dfc9bc753ba45b59cc402e790f17c94991efb1e7d3e0b5603230d9b0 |
| seasonal_median.json | 233 | c080cfb3d76f363262d56399a7379d1bd8d92d93357502fcbf6fa38e421ae7a0 |

Nine model diagnostic PNGs and four additional training EDA PNGs were found in restricted Drive, along with the verified validation metrics and monthly error CSV. Binaries, private links and figures with individual observations are not redistributed in this repository.

### Preliminary monthly error interpretation (2024)

The HGB candidate has its largest monthly RMSE in September (1.210 mg/L), followed by August (1.006 mg/L) and October (0.943 mg/L). April has the smallest monthly RMSE (0.486 mg/L). Low-DO recall is 69.39% in August (170/245), 46.49% in September (106/228), and 12.28% in October (14/114). It detects none of the 7 May or 26 June low-DO observations. Months with no actual low-DO observations have undefined recall, not zero recall. The observed-versus-predicted plot indicates overprediction at some low observed values; this is consistent with missed low-oxygen observations and warrants care in interpreting the model as a warning system. These are validation diagnostics only; the 2025 test remains untouched. A formal model lock, team review, raw-to-hourly Colab reproduction and independent binary checksum verification remain outstanding.
