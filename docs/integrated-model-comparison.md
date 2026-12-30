# Integrated model comparison — issue #29

## Scope and prior evidence

This is retrospective **development validation**, not an independent test or operational selection. The frozen HGB8-V1 protocol and saved 2025 evidence remain unchanged. Both authorized archive files contain later dates, but only timestamps are used to exclude all observations outside 2003–2024 before measurement cleaning, feature construction, fits or scoring. No 2025/2026 measurements or predictions enter the experiments. Full archive hashes are recorded solely for provenance.

Prior unmerged PRs, reviewed at their exact revisions:

| Issue / PR | Revision | Application |
|---|---|---|
| #23 / #31 | `287e46d96ee8da0bbaf43ce61df68bf2cbbc44d8` | Group permutation importance: temperature and pH important; no causal claim or feature removal. |
| #24 / #32 | `b158edb2ebaae7bdbefa9931e83baabcc9407dea` | Relax turbidity requirement for training only; 3,855 added hours and 606 earlier selected timestamps. |
| #25 / #33 | `354183f2ef93f823e7956b137c87073926072c68` | C03 won 2021–23 tuning but failed 2024 gate; sensitivity only, not approved replacement. |
| #26 / #34 | `ea64e747b9e78a3be50b7355907e4ba748181d53` | Weight 10 selected by 2015–23 equal-year mean F1; threshold-only benchmark. |
| #27 / #35 | `d12cb669f433e4a3f8b981d3e7e64a84aff54ad6` | No eligible severe DO <2 hours in original validation; correlated residuals; no IID inference. |
| #28 / #36 | `8004f01f501117d4de3771c3f115c10332df48b2` | Unresolved measurement metadata; no historical conversion or timestamp correction. |

## Design

The prespecified protocol is recorded in [issue #29](https://github.com/MertGedik35/coastal-oxygen-prediction/issues/29#issuecomment-8216535912). Eight factorial HGB8 variants are encoded by three binary flags in order: recovery, C03, weight 10. HGB9 fixed-settings reference uses original data only. 90 model fits across ten expanding folds: training 2003 through year−1, validation calendar years 2015–2024. All nine candidates predict exactly the original hourly validation observations (78,688 total, 7,207 low DO; 2024 7,835 total, 851 low). Validation is never expanded. Original archive reconstruction verified, training eligibility expansion 165,226 → 169,081 hours over 2003–2024. Each fold records counts and common timestamp sequence SHA-256. HGB8 uses temperature, salinity, pH, depth, cyclic season and hour pairs; HGB9 adds turbidity. Fixed random seed 42, no early stopping. Weight 10 applies only to actual training DO <5, otherwise 1. C03 uses learning rate .05, 200 iterations, 31 leaves, min leaf 20, no L2/depth limit; inherited uses .1, 150 iterations, 63 leaves. Full sklearn parameters and environment are in JSON.

Primary screening definition: actual DO <5 and alert predicted DO <5 mg/L (strict). Sensitivity uses alert 5.5 and 6 with actual definition unchanged. No new tuning, no re-selection of thresholds. Metrics are RMSE, MAE (mg/L), R², mean signed error (prediction minus observation), precision, recall, F1 and four confusion counts. Pooled metrics use concatenated predictions; equal-year means are separate. Pareto is descriptive: lower RMSE, higher precision and higher recall at alert 5; ties not promoted. Retain original protocol regardless of rankings.

## Pooled development scores (2015–2024, alert 5)

| Candidate | RMSE | MAE | R² | Precision | Recall | F1 | TP | FP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| HGB8-000: Frozen HGB8 | 0.712794 | 0.552848 | 0.918359 | 68.41% | 44.65% | 0.540341 | 3218 | 1486 |
| HGB8-001: Weight 10 | 0.729755 | 0.562938 | 0.914428 | 55.83% | 68.32% | 0.614463 | 4924 | 3896 |
| HGB8-010: C03 (sensitivity) | 0.694220 | 0.538240 | 0.922559 | 71.87% | 42.40% | 0.533380 | 3056 | 1196 |
| HGB8-011: C03 + weight 10 | 0.711799 | 0.549315 | 0.918587 | 55.00% | 75.19% | 0.635287 | 5419 | 4434 |
| HGB8-100: Recovery | 0.708852 | 0.549295 | 0.919260 | 68.28% | 46.11% | 0.550439 | 3323 | 1544 |
| HGB8-101: Recovery + weight 10 | 0.723106 | 0.558387 | 0.915980 | 55.91% | 70.45% | 0.623404 | 5077 | 4004 |
| HGB8-110: Recovery + C03 | 0.690828 | 0.535508 | 0.923314 | 72.12% | 44.18% | 0.547926 | 3184 | 1231 |
| HGB8-111: Recovery + C03 + weight 10 | 0.711505 | 0.547317 | 0.918655 | 55.15% | 77.49% | 0.644398 | 5585 | 4542 |
| HGB9-reference: HGB9 reference | 0.697398 | 0.540285 | 0.921848 | 68.32% | 45.90% | 0.549091 | 3308 | 1534 |

## 2024 development scores (alert 5)

| Candidate | RMSE | MAE | R² | Precision | Recall | F1 | TP | FP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| HGB8-000: Frozen HGB8 | 0.741604 | 0.581444 | 0.900988 | 64.51% | 44.42% | 0.526096 | 378 | 208 |
| HGB8-001: Weight 10 | 0.765601 | 0.582670 | 0.894476 | 55.62% | 63.34% | 0.592308 | 539 | 430 |
| HGB8-010: C03 (sensitivity) | 0.757338 | 0.591874 | 0.896742 | 62.52% | 40.78% | 0.493599 | 347 | 208 |
| HGB8-011: C03 + weight 10 | 0.781931 | 0.608257 | 0.889927 | 55.25% | 69.21% | 0.614502 | 589 | 477 |
| HGB8-100: Recovery | 0.743786 | 0.577297 | 0.900404 | 63.38% | 45.36% | 0.528767 | 386 | 223 |
| HGB8-101: Recovery + weight 10 | 0.754738 | 0.577572 | 0.897450 | 56.98% | 66.16% | 0.612289 | 563 | 425 |
| HGB8-110: Recovery + C03 | 0.750987 | 0.587957 | 0.898466 | 63.62% | 40.07% | 0.491709 | 341 | 195 |
| HGB8-111: Recovery + C03 + weight 10 | 0.769091 | 0.595571 | 0.893512 | 56.54% | 72.15% | 0.633970 | 614 | 472 |
| HGB9-reference: HGB9 reference | 0.751244 | 0.587814 | 0.898397 | 64.15% | 46.89% | 0.541752 | 399 | 223 |

## Interpretation

- Recovery + C03 (110) gives the lowest pooled RMSE (0.690828 vs 0.712794 baseline), but 2024 RMSE 0.750987 is worse than 0.741604; recall is lower in both pooled and 2024 comparisons. C03 had already failed its gate, and the unweighted combination is not an approved replacement.
- All three changes (111) give the highest pooled recall (77.49%) and F1 (0.644398) at the fixed threshold, with precision 55.15% versus baseline 68.41%; pooled RMSE is slightly lower (0.711505), but 2024 RMSE worsens to 0.769091. The 2024 recall increases to 72.15%, with reduced precision 56.54%. More alerts include more false positives.
- Recovery + weight 10 (101) avoids the rejected C03 tuning and yields 70.45% pooled recall, 55.91% precision, RMSE 0.723106; 2024 recall 66.16%, RMSE 0.754738. It remains a research candidate, not a promoted model.
- Threshold-only baseline at 5.5 gives pooled recall 75.58%, precision 54.24%, F1 0.631536 and unchanged RMSE. In 2024 it gives recall 76.03%, precision 58.50%, F1 0.661216, exceeding all fixed-5 model candidates on F1. This is an important low-complexity comparator; not an operational recommendation. The complete 5/5.5/6 scenarios are in the CSV/JSON.
- HGB9 remains competitive across years (pooled RMSE 0.697398 vs HGB8 0.712794), even though HGB8 gives lower 2024 RMSE. No unique best model across all criteria. All rankings are retrospective; prior optimization and weight selection used overlapping validation years and 2024 was examined repeatedly. No independent estimate, no significance/causality claim. Temporal dependence and selection bias preclude naive IID uncertainty; no severe DO <2 validation claims.

Pooled Pareto candidates: HGB8-000, HGB8-100, HGB8-101, HGB8-110, HGB8-111, HGB9-reference. 2024 Pareto candidates: HGB8-000, HGB8-100, HGB8-101, HGB8-111, HGB9-reference. Non-dominance is not a recommendation.

![Integrated development metrics](figures/integrated-development-comparison.svg)

![Threshold sensitivity](figures/integrated-threshold-comparison.svg)

## Reproduction

Use the authorized original raw and hourly archives (not redistributed), hash-verified against the original snapshots. Use requirements-final.txt. From repository root, with new output paths:

```bash
python src/integrated_comparison.py RAW.csv HOURLY.csv \
  --reference docs/results/paired-development-years.json \
  --output /tmp/integrated.json --figure /tmp/integrated.svg \
  --threshold-figure /tmp/integrated-threshold.svg --table /tmp/integrated.csv
python src/verify_integrated_comparison.py RAW.csv HOURLY.csv /tmp/integrated.json
python -m unittest discover -s tests -v
```

- [Full aggregate JSON](results/integrated-development-comparison.json): inputs, reference hash, settings, annual metrics, pooled metrics, equal-year means, deltas, counts and Pareto sets.
- [Machine-readable consolidated table](results/integrated-development-metrics.csv): all 9 models × 11 scopes × 3 fixed alert scenarios.
- The recovery module is copied byte-for-byte from open PR #32 to make #29 independently runnable against main; it introduces no change to that prior implementation. Do not redistribute restricted source data, private URLs or row-level outputs.
- Baseline HGB8/HGB9 reference metrics verified for all ten folds at 1e-12; expanded original setting reproduced against #32 all ten folds and pooled, C03 2024 reproduced against #33, and weighted and threshold-only 2024 reproduced against #34. Independent refits verify the nine 2024 configurations and manual confusion/regression metrics; pooled counts and weighted RMSE/MAE/bias checks verify aggregation.

The original frozen model remains in force. New candidate evaluation on an untouched period/station would require a separately authorized future protocol.
