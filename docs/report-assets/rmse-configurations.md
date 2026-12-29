# RMSE experiment configurations

All RMSE values are mg/L. Tables copied from [verified experiment provenance](../rmse-experiment-provenance.md); see source for caveats. Not all stages are directly comparable. A–D are development; E is the consumed 2025 test.

## 1. Experiment stages and sample counts

| ID | Stage | Fit period (rows) | Scoring period (rows) | Recorded numerical environment |
| --- | --- | --- | --- | --- |
| A | Fixed-setting feature comparison | 2003–2023 (157,391) | 2024 validation (7,835) | Local; pandas 2.2.3, scikit-learn 1.8.0; Python and NumPy versions not stated in the public experiment record |
| B | Hyperparameter comparison | 2003–2022 (148,966) | 2023 tuning (8,425) | Colab; Python 3.13.18, pandas 2.2.3, NumPy 2.4.6, scikit-learn 1.6.1 |
| C | Selected-configuration development refit | 2003–2023 (157,391) | 2024 validation (7,835) | Same Colab environment as B |
| D | Paired turbidity sensitivity | 2003–2023 (157,391) | 2024 validation (7,835) | Local; Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0 |
| E | Frozen final refit | 2003–2024 (165,226) | 2025 held-out test (8,050) | Colab; Python 3.13.18, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0 |

## 2. Fixed settings and feature comparison (A)

| Model | Reported settings (same for both feature sets) | 5 features | 9 features |
| --- | --- | ---: | ---: |
| Ridge | alpha=1, training-fitted StandardScaler | 0.98152 | 0.88182 |
| Random forest | 100 trees, max_depth=16, min_samples_leaf=5, random_state=42; warm-start batches of 10 trees | 0.85141 | 0.77196 |
| HGB | learning_rate=0.1 (default), max_iter=150, max_leaf_nodes=31, early_stopping=False, random_state=42 | 0.81114 | 0.75188 |

## 3. Hyperparameter search (B)

| Model | Candidate settings | 2023 tuning RMSE | Selected |
| --- | --- | ---: | --- |
| Ridge | alpha=1 | 0.835634 | Yes |
| Ridge | alpha=100 | 0.835698 | No |
| Ridge | alpha=1000 | 0.836224 | No |
| HGB | learning_rate=0.1, max_iter=150, max_leaf_nodes=31 | 0.679470 | No |
| HGB | learning_rate=0.05, max_iter=250, max_leaf_nodes=31 | 0.679633 | No |
| HGB | learning_rate=0.1, max_iter=150, max_leaf_nodes=63 | 0.678088 | Yes |
| Random forest | 100 trees, max_depth=16, min_samples_leaf=5 | 0.697946 | No |
| Random forest | 100 trees, max_depth=12, min_samples_leaf=10 | 0.693180 | Yes |

## 4. Selected configurations and feature sensitivity (C–D)

| Stage | Model | Features | Settings | 2024 RMSE |
| --- | --- | --- | --- | ---: |
| C | Seasonal median | Month | Fit-period monthly median | 1.311966 |
| C | Ridge | 9 | alpha=1, training-fitted StandardScaler | 0.881820 |
| C | Random forest | 9 | 100 trees, max_depth=12, min_samples_leaf=10, random_state=42 | 0.773271 |
| C | HGB | 9 | learning_rate=0.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42 | 0.751244 |
| D | HGB | 9 | Same selected HGB parameters as C | 0.751244 |
| D | HGB | 8 | Same selected HGB parameters as C | 0.741604 |

## 5. Frozen held-out evaluation (E)

| Model | Features | Settings | 2025 RMSE |
| --- | --- | --- | ---: |
| HGB | 8 | Same selected HGB parameters as C–D, refitted through 2024 | 0.770848 |
| Seasonal median | Month | Median fitted through 2024 | 1.298628 |
