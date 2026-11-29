# Colab hyperparameter experiment — 29 November 2026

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

The selected HGB configuration gives the lowest observed 2024 RMSE and detects 399 of 851 low-DO observations; it misses 452. Its improvement over the earlier nine-feature HGB run is very small in RMSE (0.75188 to 0.75124); recall increases from 42.66% to 46.89%. The earlier run used a different scikit-learn version, so the difference cannot be attributed solely to hyperparameters. The shallower selected forest has slightly worse 2024 RMSE than the earlier deeper nine-feature forest despite better 2023 tuning RMSE. The measured-only forest in the earlier experiment still has higher low-DO recall (57.58%). These findings support a provisional RMSE-oriented HGB choice, not a claim of reliable low-oxygen warning performance.

The hands-on training notebook ran through its comparison cell with actual data. The original raw-to-hourly Colab pipeline and independent team reproduction are separate checks. The small candidate search is not exhaustive. Keep 2025 held out until the team locks the selected configuration, code revision and evaluation protocol. The current primary study script uses fixed initial settings rather than the selected 63-leaf HGB configuration; the final test workflow must explicitly use the locked settings before any test evaluation.
