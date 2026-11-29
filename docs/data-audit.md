# Jug Bay export audit

The audit sections below preserve their original stages. Colab reconstruction and software CI subsequently passed, and the frozen 2025 evaluation is complete. See [final results](final-results-2025.md). Historical instrument and timestamp limitations remain unresolved.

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


## Detailed quality and sampling review (2026-11-29)

A second computation from the original CSV reproduced all 173,276 hourly rows and seven columns (numeric comparison tolerance 1e-12) against the existing processed file. The source SHA-256 was rechecked. The [quality audit script](../src/quality_audit.py) ran locally with pandas 2.2.3; it computes annual completeness, timestamp gaps, training-only IQR flags and hourly sensitivity:

```bash
python src/quality_audit.py data/raw/jug_bay.csv --output outputs/quality_audit.json
```

### Completeness and continuity

| Year | Complete observations (%) |
| --- | ---: |
| 2003 | 91.02 |
| 2004 | 94.37 |
| 2005 | 98.13 |
| 2006 | 81.02 |
| 2007 | 75.41 |
| 2008 | 87.79 |
| 2009 | 85.91 |
| 2010 | 90.51 |
| 2011 | 90.33 |
| 2012 | 71.43 |
| 2013 | 84.35 |
| 2014 | 70.90 |
| 2015 | 88.47 |
| 2016 | 71.17 |
| 2017 | 76.28 |
| 2018 | 97.96 |
| 2019 | 92.77 |
| 2020 | 94.41 |
| 2021 | 99.88 |
| 2022 | 94.59 |
| 2023 | 96.03 |

There are seven gaps exceeding 24 hours in the recorded timestamps through 2025; the longest is 26 days 1 hour 45 minutes. Missingness and recording gaps are different phenomena. Do not interpolate through such gaps or assume that missing observations are random. Of the training hours, 151,381 of 157,391 have their selected observation at minute zero; other minutes are possible because the rule retains the first complete observation actually available.

### Statistical extremes before hourly sampling

Training complete admissible observations only (n = 626,777). IQR flags use Q1 - 1.5 IQR and Q3 + 1.5 IQR; flags are diagnostic, not deletion rules.

| Variable | Min | Max | IQR flags |
| --- | ---: | ---: | ---: |
| Temperature | -0.24 | 33.51 | 0 |
| Salinity | 0.03 | 2.62 | 50772 |
| pH | 5.53 | 9.10 | 19207 |
| Turbidity | 1.30 | 1156.60 | 48301 |
| Depth | 0.00 | 2.716 | 125 |
| DO | 0.58 | 15.60 | 0 |

No training row with both Fahrenheit and Celsius measurements differs by more than 0.1 °C after conversion. This checks internal agreement, not sensor accuracy. Retain statistical extremes pending evidence of invalidity; do not clip the target.

### Sensitivity of hourly sampling to low oxygen

| Metric | Training hours |
| --- | ---: |
| At least one complete original measurement below 5 mg/L | 13,796 |
| First complete measurement below 5 mg/L | 11,684 |
| Any-low hours missed by first-measurement sampling | 2,112 |
| Hourly mean of complete measurements below 5 mg/L | 11,574 |

First-measurement sampling retains 84.69% of hours containing at least one low reading; 15.31% are missed. This is a sampling diagnostic, not model recall. The prevalence comparison above is insufficient to establish event preservation. Keep the primary instantaneous-estimation target rather than switching to hourly averages (which change the estimand). Describe the loss of brief low-DO observations as a limitation.

### Provider metadata and unresolved checks

The [2024 DNR metadata](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2024CMonProj.html) identifies Jug Bay as PXT0455, with the sonde deployed 0.3 m above the bottom, and documents calibration and masking of suspect data. It describes NTU/FNU instrumentation and allows some small negative turbidity readings when calibration supports them. The supplied complete rows have no negative turbidity; the current conservative filter therefore does not remove such rows from this snapshot. Metadata for the entire 2003–2025 period, the export time convention, unit transitions, and station-specific calibration records remain unverified. The public download page explicitly marks 2026 as provisional. Retain 2025 as held out; no model was fitted or test performance examined in this review.

The local audit and independent hourly-file comparison passed. Full Colab execution and GitHub Actions test status are not established by this check. The team should review the sampling limitation and metadata before locking the final methodology.

## Colab reconstruction — 29 November 2026

A team member ran the revised raw-preparation notebook at revision `a3a144143f34e9177964d63d73fb8256facc03f0`. The saved reproduction, audit and mapping JSON files were read back from restricted Drive. The raw SHA-256 matches the original snapshot; the reference hourly SHA-256 matches the earlier training input. The reconstructed CSV SHA-256 is `0007d3b03d97ac153684335b5af5af24e2f21164e1bad83255911d01f0b33374`. The CSV is not byte-identical to the reference, but the notebook reports matching timestamps and values within 1e-12 comparison tolerances after column alignment. All original counts are reproduced: 817,752 raw, 788,952 through 2025, 690,113 complete admissible, 173,276 hourly. Period counts are 148,966 through 2022, 8,425 in 2023, 7,835 in 2024 and 8,050 in 2025. No invalid or duplicate timestamps were reported. Four training-only EDA PNGs and three aggregate CSV summaries were found in Drive. Runtime metadata: Python 3.13.18, pandas 2.2.3, NumPy 2.4.6, scikit-learn 1.6.1. The run records test_model_evaluated=false. This verifies team reconstruction from the stored original snapshot, not independent retrieval of a new provider export or independent recomputation of uploaded file hashes. Historical sensor metadata and CI verification remain open.

## Historical metadata follow-up

The [historical measurement review](historical-metadata.md) documents a change in instrument platform between 2016 and 2024, EST in the 2016 source schema, published calibration procedures, and a specific December 2024 power failure. Exact export timestamp conventions and per-record optical measurement methods remain unverified. Keep original values and report the NTU/FNU limitation; evaluate a development-only turbidity exclusion sensitivity before final protocol selection.
