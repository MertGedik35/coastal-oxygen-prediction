# Jug Bay export audit

Source file: EOTBData_Patuxent_04Apr03_TO_28Oct26.csv
SHA-256: 2b02f385b65ed11c1c23d72443915cc4020c7a6e95e483fe995bc48907f24d79

All 817,752 rows belong to Patuxent River - Jug Bay, layer BS. The 15-column file spans 2003-04-04 13:00 to 2026-10-28 09:30. No invalid timestamps were found. The 2026 provisional rows were excluded (28,800). Through 2025 there were 788,952 rows, with no duplicate timestamps or full duplicate rows.

| Required field | Missing through 2025 |
| --- | ---: |
| Temperature | 11,593 |
| Salinity | 13,821 |
| pH | 52,666 |
| Turbidity | 33,098 |
| Depth | 27,998 |
| DO | 33,479 |

Missing counts overlap. Complete observations: 690,113. No complete rows failed the specified physical admissibility rules. The earliest complete observation per occupied clock hour produced 173,276 rows (74.89% reduction relative to complete observations). Timestamps are used as supplied; the provider's time convention still needs confirmation.

| Period | Hourly rows |
| --- | ---: |
| Training through 2023 | 157,391 |
| Validation 2024 | 7,835 |
| Held-out 2025 | 8,050 |

Among training observations, the original complete data had 46,322 low-DO measurements out of 626,777 (7.3905%); hourly data retained 11,684 out of 157,391 (7.4236%). This indicates little change in prevalence, but individual short events may be missed. Training-only Pearson correlations with DO: temperature -0.828, pH 0.589, turbidity -0.221, salinity 0.171, depth -0.134. Monthly training median DO ranges from 5.71 mg/L in August to 12.03 mg/L in February. These are descriptive associations, not causal estimates.

Training turbidity reaches 1,139.1 in the column labelled NTU; investigate against provider metadata rather than discarding high readings arbitrarily. The supplied CSV contains no explicit quality-flag columns. It does not establish sensor calibration or unit consistency over all years. The audit is based on the supplied file and conservative checks, not independent provider-level QA. No validation or test model scores are asserted here. The raw and derived row-level data are not redistributed.

Source: [Maryland DNR continuous monitoring](https://eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm).
