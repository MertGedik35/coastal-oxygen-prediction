# Final report figures and tables

These publication-ready aggregate assets supplement the instructor-feedback analyses. No source measurements or per-row predictions are included. The SVG files are vector graphics; the generator can additionally export 300-dpi PNG and vector PDF. All plots use the original hourly complete-case sample; observed low DO is strictly below 5 mg/L.

## Figures and suggested captions

| Figure | Caption and interpretation |
|---|---|
| [01 — Alert threshold trade-off](01-threshold-tradeoff.svg) | HGB(8) precision, recall, false positives and false negatives for predicted DO below 5.0, 5.5 and 6.0 mg/L. Dashed line: 5.5 mg/L selected by 2024 F1 only. 2025 panels use saved predictions retrospectively; the original 5.0 mg/L test remains unchanged. These three points are threshold sensitivity, not a full PR curve. |
| [02 — Annual prevalence](02-annual-prevalence.svg) | Observed low-DO proportion and retained hourly denominator by year, 2003–2025. Dashed horizontal line: 7.42% pooled 2003–2023 training prevalence. Orange: 2025, 20.67% (1,664/8,050). |
| [03 — Monthly prevalence and coverage](03-monthly-prevalence-coverage.svg) | Month-specific observed prevalence and retained complete-case hours divided by full calendar hours. Training months pool the corresponding months of 21 calendar years. Coverage is availability, not instrument uptime. Partial 2003 includes pre-deployment hours in the calendar denominator. |
| [04 — Monthly covariates](04-monthly-covariates.svg) | Monthly mean temperature, pH, salinity and sampling depth on the retained hours. These differences are descriptive associations, not causal explanations; sampling depth is not instrument height above the bed. |
| [05 — Paired model comparison](05-paired-model-comparison.svg) | RMSE and recall at strict 5 mg/L cutoff across ten expanding-window development folds, 2015–2024. Identical complete-case rows, HGB settings and fold boundaries; HGB(9) has lower RMSE in eight years. Overlapping training windows and temporally dependent errors preclude independent-replication significance claims. No 2025 model scoring. |

## Tables

- [Threshold metrics](threshold-metrics.csv): full confusion counts, actual and predicted low counts, precision, recall and F1 for both periods. The development-selected flag denotes the 5.5 cutoff, not a selection on test.
- [Prevalence and coverage](prevalence-and-coverage.csv): period, yearly and period-by-month counts, prevalence, complete-hour coverage and DO availability. Fractions are stored as 0–1.
- [Month standardization](month-standardization.csv): original and standardized prevalence and additive decomposition; the observed +13.25 percentage-point increase comprises −0.12 pp month composition and +13.37 pp within-month differences. Not a causal decomposition.
- [Monthly covariates](monthly-covariates.csv): means, medians and quartiles; units as in figure 04, DO in mg/L.
- [Paired model metrics](paired-model-metrics.csv): each yearly model and pooled out-of-fold performance, including counts and confusion metrics. Pooled RMSE is not the arithmetic mean of annual RMSEs.
- [RMSE experiment configurations](rmse-configurations.md): five original provenance tables (stages A–E), including fit and scoring windows and software environments. The 0.75188 and 0.751244 values refer to distinct stages.

Observed rates are conditional on retained measurements. Missing hours are not assigned zero prevalence. No inferential uncertainty or physical cause is estimated in these figures.

## Reproduction

The four source PRs provide the aggregate inputs in the integrated repository (alternatively place their exact files in a separate source directory). Source commits and SHA-256 digests are pinned; the generator refuses changed inputs. Derived outputs do not duplicate the dependency files.

| Source | Verified commit |
|---|---|
| #11 threshold | `2c181323568c9c3420f32645faacdae76d726ec4` |
| #12 prevalence | `16fe55700a8341db03f9391f008649ec70252f93` |
| #13 paired folds | `3f71576fadf78bbe6f8a9c38b9d2191601c9e70a` |
| #14 provenance | `8d860a5c7fcb8393ced7e11a6db78f05a144c066` |

From the repository root (Python 3.12.16, Matplotlib 3.10.8, NumPy 2.3.5 for the checked-in render):

```sh
python src/report_assets.py --source docs --output docs/report-assets --formats svg
# Export report-ready raster and/or PDF copies to a separate directory:
python src/report_assets.py --source docs --output /path/to/output --formats png pdf
python -m unittest discover -s tests -v
```

The generator validates source hashes, confusion identities, denominator-derived prevalence and coverage, cross-analysis counts, pooled RMSE, 2024 reference scores, and month-standardization accounting. Tables preserve underlying aggregate precision; plotted annotations are rounded for readability. Vector SVG outputs are committed; local PNG renders were inspected, but PNG/PDF duplicates are not committed.

Data included in this document were provided by the Maryland Department of Natural Resources Tidewater Ecosystem Assessment Division. The software license does not grant rights to data or research figures; see the [data use policy](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/EyesOnTheBay_datause.pdf).
