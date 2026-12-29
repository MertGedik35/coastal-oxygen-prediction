# Instructor feedback: evidence and response

CENG399 Group 8 · Jug Bay dissolved oxygen study

This follow-up addresses the instructor's review of the progress report. It is intended for team review and preparation of the final report and presentation; it is not a replacement final course report or a claim of independent scientific validation.

| Issue | Response | Evidence |
| --- | --- | --- |
| #11 | Keep the true low-DO definition <5 mg/L; compare predicted alert cutoffs of 5.0, 5.5 and 6.0. Select 5.5 on 2024 F1 only; retrospectively describe the 2025 saved predictions. On 2025, recall rises from 48.08% to 74.40% while precision decreases from 95.92% to 87.74%. | [Threshold analysis](threshold-sensitivity.md), [figure and table](report-assets/README.md) |
| #12 | Explain the change from 7.42% to 20.67% observed prevalence using denominators, monthly rate standardization, coverage and covariates. Higher within-month rates account arithmetically for the increase; causal mechanisms are not established. | [Prevalence analysis](low-do-prevalence-shift.md) |
| #13 | Compare HGB(8) and HGB(9) over ten chronological development folds. HGB(9) has lower RMSE in eight years and higher pooled recall. Acknowledge the trade-off with uncertain turbidity comparability and retain the previously frozen HGB(8) result. | [Paired analysis](paired-development-years.md) |
| #14 | Distinguish RMSE 0.75188 (initial nine-feature, 31-leaf experiment) and 0.751244 (selected nine-feature, 63-leaf experiment), alongside the paired 2024 and frozen 2025 results. Different software environments also matter. | [Experiment provenance](rmse-experiment-provenance.md) |
| #15 | Produce five vector figures and six aggregate tables with captions, pinned inputs and regeneration code. | [Report assets](report-assets/README.md) |
| #16 | Integrate the findings, reproduction commands, documentation and cross-analysis tests. Preserve the original protocol, artifacts and consumption of the 2025 holdout. | [Reproduction](reproduction.md), [original test results](final-results-2025.md) |

## Scientific boundaries

- All results concern concurrent DO estimation at one monitoring station; they do not establish future forecasting performance or a validated warning system.
- Retrospective development folds are not independent replicates. Hourly temporal dependence and overlapping training sets limit claims of statistical superiority.
- Observed low-DO prevalence is conditional on retained measurements. Differences in water quality, sampling coverage, sensor metadata and covariates do not establish physical causality.
- No model selection on the 2025 test, no changes to its primary threshold, and no new final test predictions. Any future model changes need a genuinely unseen evaluation set.
- Source data and saved row-level predictions are restricted; the public release includes only aggregate numerical results, code, figures and documentation. Data included in this document were provided by the Maryland Department of Natural Resources Tidewater Ecosystem Assessment Division; [data use policy](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/EyesOnTheBay_datause.pdf).
- Team members remain responsible for independently reviewing the results and disclosing AI assistance in the course submission.

## Original frozen evaluation identity

- Protocol: JUG-BAY-HGB8-V1 (unchanged), SHA-256 `704ec72ef65a71275c995e1f015de92eac99e7616c1914864920ab65ea06761c`.
- Hourly input SHA-256: `a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154`.
- Original completed manifest SHA-256: `f59b9a81d34307a164ba717728b5af8d054a4be37df2feb43069e06490e21fd6`.
- Original execution revision: `5c509b9470fd0f6f9807d446321ee7a286dc90dd`.
- 2025 primary RMSE 0.770848 mg/L, precision 95.92%, recall 48.08% at 5 mg/L (800 TP, 34 FP, 864 FN, 6,352 TN).

See the [historical frozen test record](final-results-2025.md) for full provenance.
