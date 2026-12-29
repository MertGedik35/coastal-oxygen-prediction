# Turbidity sensitivity — 29 November 2026

Historical development-only comparison. The eight-feature protocol was subsequently approved and evaluated on 2025; see [final results](final-results-2025.md). The reported validation trade-offs remain unchanged.

The [historical metadata review](historical-metadata.md) found unresolved comparability of reported turbidity (NTU/FNU). A paired experiment compares the existing nine-feature HGB candidate against an eight-feature variant without turbidity. Both use identical complete-case hourly observations (157,391 through 2023, 7,835 in 2024), identical settings (learning_rate=0.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42) and the same calendar encoding. This isolates the feature change rather than altering which rows are retained. The eight-feature experiment does not establish performance on rows with missing turbidity.

Input SHA-256: a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154. Local environment: Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0. Both variants were refitted in that environment; the nine-feature results agree with the earlier Colab result at reported precision. The HGB(9) result of 0.751244 mg/L is distinct from the initial fixed-setting 0.75188 mg/L result. See the [RMSE experiment provenance](rmse-experiment-provenance.md#4-selected-configurations-and-feature-sensitivity-cd). The 2025 year was excluded before feature creation or fitting; no 2025 metrics were calculated.

| Configuration | MAE (mg/L) | RMSE (mg/L) | R² | Low-DO recall | Low-DO precision | True positives |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| With turbidity | 0.587814 | 0.751244 | 0.898397 | 46.886% | 64.148% | 399 |
| Without turbidity | 0.581444 | 0.741604 | 0.900988 | 44.418% | 64.505% | 378 |

Removing turbidity lowers validation RMSE by 1.28% but reduces recall by 2.47 percentage points. Of 851 actual low-DO observations, the eight-feature model misses 473 and raises 208 false alerts (586 predicted low). September RMSE decreases from 1.210 to 1.165 mg/L, but August RMSE increases from 1.006 to 1.072 mg/L; August recall falls from 69.39% to 65.71%. October recall drops from 14/114 to 4/114. The modest RMSE difference is not evidence of statistical significance or causation. This is a post-hoc development sensitivity on an already inspected validation year, not an independent test.

Recommendation for owner review: use the eight-feature variant as the provisional primary concentration-estimation candidate because it reduces dependence on the uncertain turbidity measurement method and has slightly lower observed RMSE. Keep the nine-feature variant as documented comparison. Neither variant is reliable as a warning system. The unchanged HGB settings were selected for the nine-feature variant; no separate eight-feature tuning is claimed. Update and explicitly approve the final protocol before evaluating 2025. Do not infer the turbidity unit transition date or change the historical cleaning rule.

Reproduce with a new output directory:

```bash
python src/sensitivity.py outputs/hourly_data.csv --output outputs/turbidity_sensitivity
```

The script writes aggregate comparison.csv, monthly.csv and metadata.json. The local run completed; team Colab replication and dedicated CI checks of this new script are not yet verified. No row-level data or model binaries are redistributed.
