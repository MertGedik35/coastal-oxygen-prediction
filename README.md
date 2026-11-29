# Coastal water dissolved oxygen prediction

Can water temperature, salinity, pH, turbidity and sampling depth explain dissolved oxygen (DO) concentrations when a direct oxygen reading is unavailable?

This CENG399 project at Izmir Institute of Technology studies that question using continuous measurements from Jug Bay on the Patuxent River, Maryland. It is a regression study of concurrent observations, not a forecast of future oxygen levels or a replacement for calibrated sensors.

## Data availability

The source is the Maryland Department of Natural Resources (MD DNR), Eyes on the Bay continuous monitoring program, station JUG. Obtain your own export directly from the provider; access to the team's private Drive is not required. Raw and processed measurements are not redistributed under the [data use policy](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/EyesOnTheBay_datause.pdf).

### Download the dataset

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

For the CSV schema, units, quality checks and original snapshot checksum, see the [technical data notes](data/README.md) and [data audit](docs/data-audit.md).

## Getting started

### Google Colab

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MertGedik35/coastal-oxygen-prediction/blob/main/notebooks/jug_bay_study.ipynb)

1. [Open the study notebook](https://colab.research.google.com/github/MertGedik35/coastal-oxygen-prediction/blob/main/notebooks/jug_bay_study.ipynb) in a fresh runtime. Run the setup cell to clone the repository and install dependencies.
2. In the source-file cell, answer n to the Drive prompt if you prefer a local upload. Leave the input path blank and upload your downloaded CSV. Alternatively mount your own Drive and provide the full CSV path.
3. Enter a new empty output directory, for example /content/jug_bay_run. To retain the outputs after the session ends, use a directory in your own mounted Drive or download the outputs before disconnecting.
4. The notebook uses the checked-in mapping for the verified schema. Confirm the metadata checks, then run data preparation and validation. The results appear in the notebook and output directory.
5. Review validation before running the separate 2025 evaluation cell. Do not use test scores for tuning.

### Local execution

Python 3.11 is the configured CI runtime. Clone the project, install dependencies, and copy your downloaded CSV to data/raw/jug_bay.csv (create the data/raw directory if needed).

```bash
git clone https://github.com/MertGedik35/coastal-oxygen-prediction.git
cd coastal-oxygen-prediction
python -m pip install -r requirements.txt
python src/study.py data/raw/jug_bay.csv --mapping data/jug_bay_mapping.json --station-column Station --output outputs
```

For a verified single-station export without the Station header, omit --station-column Station. Use a custom mapping only if the headers differ. Use a fresh output folder for each run. The optional --test flag evaluates the held-out 2025 data after model selection.

## Data preprocessing

The analysis excludes provisional 2026 records, incomplete observations and records failing the initial physical checks. The earliest complete admissible observation in each occupied clock hour is retained to reduce computation without averaging the target. Short low-oxygen events may nevertheless be missed. DO saturation is excluded to avoid leakage. See the [study protocol](docs/methodology.md) for details.

## Experimental design

| Model | Purpose |
| --- | --- |
| Seasonal median | Training-derived reference |
| Ridge regression | Regularized linear baseline |
| Random forest | Nonlinear relationships and interactions |
| Histogram gradient boosting | Efficient nonlinear regression |

Training: 2003–2023; validation: 2024; held-out test: 2025. Feature scaling is fitted only on training data for Ridge. Seasonal and time-of-day features use cyclic encoding. Model selection is based on validation RMSE; test evaluation is a separate explicit step. Report MAE, RMSE, R², recall and precision for DO below 5 mg/L, and seasonal errors. The threshold is a project screening convention, not a universal regulatory standard.

## Current evidence

The supplied export contains 817,752 observations. Excluding provisional 2026 data and incomplete rows leaves 690,113 observations; hourly subsampling produces 173,276. See the [data audit](docs/data-audit.md) for missing counts, development-only prevalence and preliminary correlations. The actual CSV header mapping is included in the repository. Preliminary 2024 validation comparisons are documented in the [EDA and feature review](docs/eda-feature-review.md). The nine-feature histogram gradient boosting candidate has the lowest observed validation RMSE (0.752 mg/L), compared with 1.312 mg/L for the seasonal median. The measured-only random forest has the highest low-DO recall (57.58%). These are not held-out test results; metadata and independent execution still require verification. A single station does not establish geographic generalization.

## Repository structure

| Path | Purpose |
| --- | --- |
| [notebooks/jug_bay_study.ipynb](notebooks/jug_bay_study.ipynb) | Colab workflow |
| [src/study.py](src/study.py) | Data preparation, EDA, training and evaluation |
| [data/](data/) | Technical data notes and CSV mapping; no measurement files |
| [docs/](docs/) | Methodology and audit evidence |
| [tests/](tests/) | Unit tests |
| [requirements.txt](requirements.txt) | Python dependencies |

## Collaboration

Work on separate branches and open pull requests for review. Keep source exports, student IDs, private course documents and credentials outside Git. Read [the study protocol](docs/methodology.md) before changing the data or evaluation procedure.

Data attribution: Maryland Department of Natural Resources, Resource Assessment Service, Eyes on the Bay continuous monitoring program. Consult [the source guidance](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/DataInfo.cfm) before redistributing data.

AI-assisted development is used in this project; team members must review, run and explain the work and disclose their actual AI use in course submissions.
