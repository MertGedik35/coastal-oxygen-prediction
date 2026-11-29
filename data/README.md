# Technical data notes

For dataset download instructions and Colab or local execution, start with the [main project README](../README.md). This directory contains the source-column mapping and technical notes only; measurement files are not redistributed.

## Source schema

The supplied export contains station label `Patuxent River - Jug Bay` and layer `BS`. The committed [mapping](jug_bay_mapping.json) covers the exact observed headers:

| CSV header | Role |
| --- | --- |
| DateTime | Timestamp (as supplied, month/day/year) |
| Station | Station identifier |
| Temp_C | Temperature |
| Salinity_ppt | Salinity |
| pH | pH |
| Turb_NTU | Turbidity |
| SampleDepth_m | Sampling depth |
| DO_mg/L | Target |

Verify station identity, time convention, units, missing-value codes and any quality flags using the [provider's data information](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/DataInfo.cfm). The supplied export has no explicit quality-flag columns; the current cleaning rules are preliminary physical checks, not a full provider-level QA audit. Preserve the original file and document any corrections in a derived copy. Do not use oxygen saturation or Fahrenheit temperature as extra predictors.

## Expected counts and generated evidence

For the team's original snapshot, the [data audit](../docs/data-audit.md) records 788,952 rows through 2025, 690,113 complete admissible observations and 173,276 retained hourly observations (157,391 training, 7,835 validation, 8,050 test). The original file's checksum is recorded there. Different provider revisions may produce different counts; investigate discrepancies rather than changing cleaning to force a match.

The script writes data_audit.json, hourly_data.csv, training_summary.csv, training_correlations.csv, monthly_do.csv, EDA plots, validation_metrics.csv and selection.json. The separate final evaluation workflow produced test metrics, predictions and monthly errors on 29 November 2026; see [held-out results](../docs/final-results-2025.md). The legacy test route remains disabled. No fabricated results are included. Exact model reproduction still depends on matching source data, code revision and dependency versions; the stored snapshot was reconstructed and model preflight reproduced in Colab by the operator. Independent retrieval and reproduction by a separate researcher have not been verified.

Source attribution: Maryland Department of Natural Resources, Eyes on the Bay, continuous monitoring program. For permission or metadata questions contact eyesonthebay.dnr@maryland.gov.
