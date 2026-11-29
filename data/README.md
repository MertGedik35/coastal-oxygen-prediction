# Data availability and reproduction

The source data are available from the Maryland Department of Natural Resources (MD DNR), Eyes on the Bay continuous monitoring program. No team account, private Drive access or API key is needed to use the public download form. The research team does not redistribute raw or processed measurement files; obtain your own export from the provider and follow its [data use and citation policy](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/EyesOnTheBay_datause.pdf).

## 1. Download the observations

Open [Continuous Monitoring: Charts and Data Download](https://eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm). Use these settings:

| Form field | Selection |
| --- | --- |
| Station | Patuxent River - Jug Bay [JUG] |
| Start date (MM/DD/YYYY) | 04/04/2003 |
| End date (MM/DD/YYYY) | 12/31/2025 |
| Parameters | Temperature (°C), Salinity (ppt), pH, Turbidity (NTU or FNU), Sampling Depth (m), Dissolved Oxygen (mg/L) |
| Data output | Download Raw 'Continuous Measurement' 15min Data |

Click Submit and save the CSV from your Downloads folder. Do not select monthly calibration data or annual/monthly summaries. If the full range fails, export nonoverlapping date intervals and combine them with one header after checking the schema and units.

The team's original export extends to 10/28/2026 and contains additional columns. The analysis excludes all 2026 observations and unused columns, so a new export ending in 2025 is sufficient. Selecting additional parameters is optional. The provider may revise archived observations; a fresh export is not guaranteed to be byte-identical to the original snapshot. Record the download date and your file's SHA-256.

## 2. Verify the schema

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

## 3. Run in Google Colab

1. [Open the study notebook](https://colab.research.google.com/github/MertGedik35/coastal-oxygen-prediction/blob/main/notebooks/jug_bay_study.ipynb) in a fresh runtime. Run the setup cell to clone the repository and install dependencies.
2. In the source-file cell, answer n to the Drive prompt if you prefer a local upload. Leave the input path blank and upload your downloaded CSV. Alternatively mount your own Drive and provide the full CSV path.
3. Enter a new empty output directory, for example /content/jug_bay_run. To retain the outputs after the session ends, use a directory in your own mounted Drive or download the outputs before disconnecting.
4. The notebook uses the checked-in mapping for the verified schema. Confirm the metadata checks, then run data preparation and validation. The results appear in the notebook and output directory.
5. Review validation before running the separate 2025 evaluation cell. Do not use test scores for tuning.

## 4. Run locally instead

Python 3.11 is the configured CI runtime. Clone the project, install dependencies, and copy your downloaded CSV to data/raw/jug_bay.csv (create the data/raw directory if needed).

```bash
git clone https://github.com/MertGedik35/coastal-oxygen-prediction.git
cd coastal-oxygen-prediction
python -m pip install -r requirements.txt
python src/study.py data/raw/jug_bay.csv --mapping data/jug_bay_mapping.json --station-column Station --output outputs
```

For a verified single-station export without the Station header, omit --station-column Station. Use a custom mapping only if the headers differ. Use a fresh output folder for each run. The optional --test flag evaluates the held-out 2025 data after model selection.

## 5. Check the generated evidence

For the team's original snapshot, the [data audit](../docs/data-audit.md) records 788,952 rows through 2025, 690,113 complete admissible observations and 173,276 retained hourly observations (157,391 training, 7,835 validation, 8,050 test). The original file's checksum is recorded there. Different provider revisions may produce different counts; investigate discrepancies rather than changing cleaning to force a match.

The script writes data_audit.json, hourly_data.csv, training_summary.csv, training_correlations.csv, monthly_do.csv, EDA plots, validation_metrics.csv and selection.json. Final evaluation additionally produces test metrics, predictions and monthly errors. No fabricated results are included. Exact model reproduction still depends on matching source data, code revision and dependency versions; independent end-to-end reproduction has not yet been verified.

Source attribution: Maryland Department of Natural Resources, Eyes on the Bay, continuous monitoring program. For permission or metadata questions contact eyesonthebay.dnr@maryland.gov.
