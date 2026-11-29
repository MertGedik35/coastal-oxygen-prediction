# Data acquisition and verification

1. Open [Maryland DNR Continuous Monitoring](https://eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm).
2. Select Patuxent River – Jug Bay (JUG). Choose temperature (°C), salinity (ppt), pH, turbidity, sampling depth (m), and dissolved oxygen (mg/L).
3. Select 04/04/2003–12/31/2025 and download raw 15-minute data. Keep the original file unchanged in the shared Drive folder. If necessary, export nonoverlapping years and concatenate after checking identical headers and units.
4. Inspect the CSV headers and metadata. Confirm the station, time convention, units (including NTU versus FNU), provider quality flags and missing-value codes. Exclude provider-invalid measurements before running the study; document any transformations. If date and time are separate, combine them into one timestamp in a derived copy. Do not assume unknown numeric sentinels are valid measurements.
5. Use the Colab notebook to map the actual headers to the seven required fields. It writes the mapping to the chosen output folder. Alternatively create a JSON mapping with keys timestamp, temperature, salinity, ph, turbidity, depth and do, and the exact corresponding source headers as values.

Local use from the repository root:

```bash
python -m pip install -r requirements.txt
python src/study.py data/raw/jug_bay.csv --mapping data/raw/mapping.json --output outputs
```

The command uses a single-station export. For a multi-station file use --station-column with the header containing the JUG station code. Use a new output directory for the final run and add --test only after approving the validation analysis.

Outputs contain the cleaning audit, hourly observations, training-only exploratory plots and tables, validation metrics and model selection. Final evaluation additionally writes test metrics, predictions and monthly errors. These are generated from real input, not checked-in example results.

Source: Maryland Department of Natural Resources, Eyes on the Bay, continuous monitoring program. [Data information and citation guidance](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/DataInfo.cfm). Retain retrieval dates, original file hashes and source metadata with the shared dataset. Do not publish raw data or derived row-level data without checking the provider's terms.
