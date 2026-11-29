# Coastal water dissolved oxygen prediction

Can water temperature, salinity, pH, turbidity and sampling depth explain dissolved oxygen (DO) concentrations when a direct oxygen reading is unavailable?

This CENG399 project at Izmir Institute of Technology studies that question using continuous measurements from Jug Bay on the Patuxent River, Maryland. It is a regression study of concurrent observations, not a forecast of future oxygen levels or a replacement for calibrated sensors.

## Data availability

The source is the Maryland Department of Natural Resources [Eyes on the Bay continuous monitoring program](https://eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm), station JUG. Anyone can obtain their own 15-minute export directly from the provider. Follow the [step-by-step download and reproduction guide](data/README.md) for exact form settings, CSV headers, and Colab or local execution. No access to the team's private Drive is needed. Consult the [data use policy](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/EyesOnTheBay_datause.pdf); raw and derived measurement files are not redistributed here. Provisional 2026 records and DO saturation are excluded.

To keep the study manageable, the primary analysis retains the earliest complete, physically admissible observation in each occupied hour. This avoids averaging away short low-oxygen events, although subsampling can still miss them. The preprocessing audit reports the change in low-DO prevalence and sample counts.

## Run the study

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MertGedik35/coastal-oxygen-prediction/blob/main/notebooks/jug_bay_study.ipynb)

The notebook runs the same Python functions as the command-line workflow. Upload your own source CSV directly in Colab or mount your own Drive. The repository does not redistribute raw measurements.

For local execution, the [data guide](data/README.md) provides a clone-and-run command using the checked-in CSV mapping. A fresh provider export may differ from the original snapshot; the audit records the original checksum and expected counts.

## Experimental design

| Model | Purpose |
| --- | --- |
| Seasonal median | Training-derived reference |
| Ridge regression | Regularized linear baseline |
| Random forest | Nonlinear relationships and interactions |
| Histogram gradient boosting | Efficient nonlinear regression |

Training: 2003–2023; validation: 2024; held-out test: 2025. Feature scaling is fitted only on training data for Ridge. Seasonal and time-of-day features use cyclic encoding. Model selection is based on validation RMSE; test evaluation is a separate explicit step. Report MAE, RMSE, R², recall and precision for DO below 5 mg/L, and seasonal errors. The threshold is a project screening convention, not a universal regulatory standard.

## Current evidence

The supplied export contains 817,752 observations. Excluding provisional 2026 data and incomplete rows leaves 690,113 observations; hourly subsampling produces 173,276. See the [data audit](docs/data-audit.md) for missing counts, development-only prevalence and preliminary correlations. The actual CSV header mapping is included in the repository. Model performance and provider metadata still require verification. A single station does not establish geographic generalization.

## Collaboration

Work on separate branches and open pull requests for review. Keep source exports, student IDs, private course documents and credentials outside Git. Read [the study protocol](docs/methodology.md) before changing the data or evaluation procedure.

Data attribution: Maryland Department of Natural Resources, Resource Assessment Service, Eyes on the Bay continuous monitoring program. Consult [the source guidance](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/DataInfo.cfm) before redistributing data.

AI-assisted development is used in this project; team members must review, run and explain the work and disclose their actual AI use in course submissions.
