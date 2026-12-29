# Predicting Dissolved Oxygen Levels in Coastal Waters Using Physicochemical Measurements

CENG399 · Izmir Institute of Technology · Group 8

**Group 8 members:** Mert Gedik, Alparslan Çakmak, and Arda Bilgehan.

[![Python CI versions](https://img.shields.io/badge/Python-3.11%20%7C%203.13-3776AB?logo=python&logoColor=white)](https://github.com/MertGedik35/coastal-oxygen-prediction/blob/main/.github/workflows/tests.yml)
[![Final experiment scikit-learn version](https://img.shields.io/badge/scikit--learn-1.8.0-F7931E?logo=scikitlearn&logoColor=white)](https://github.com/MertGedik35/coastal-oxygen-prediction/blob/main/requirements-final.txt)
[![Study tests](https://github.com/MertGedik35/coastal-oxygen-prediction/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/MertGedik35/coastal-oxygen-prediction/actions/workflows/tests.yml)
[![Frozen protocol checks](https://github.com/MertGedik35/coastal-oxygen-prediction/actions/workflows/final-protocol.yml/badge.svg?branch=main)](https://github.com/MertGedik35/coastal-oxygen-prediction/actions/workflows/final-protocol.yml)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MertGedik35/coastal-oxygen-prediction/blob/main/notebooks/jug_bay_study.ipynb)
[![Code license: BSD 3-Clause](https://img.shields.io/badge/Code%20license-BSD%203--Clause-blue)](LICENSE)

This project investigates whether concurrent water-quality measurements and calendar features can estimate dissolved oxygen (DO) concentrations at Jug Bay on the Patuxent River, Maryland. DO is important for aquatic ecosystems; estimating it from other measurements may help characterize water quality when direct readings are unavailable. The study is a regression experiment, not a forecast or a substitute for calibrated sensors.

## Contents

- [External recognition and bibliography](#external-recognition-and-bibliography) · [Results at a glance](#results-at-a-glance)
- [Dataset and methodology](#dataset-and-methodology) · [Exploratory data analysis](#exploratory-data-analysis) · [Model development](#model-development) · [Final evaluation](#final-evaluation-2025)
- [Retrospective feedback analyses](#retrospective-feedback-analyses) · [Limitations](#limitations) · [Reproduce the study](#reproduce-the-study) · [Repository structure](#repository-structure)
- [License and data rights](#license-and-data-rights) · [Citation](#citation) · [Team and software author](#team-and-software-author) · [References and acknowledgements](#references-and-acknowledgements)

## External recognition and bibliography

On 4 December 2026, the Maryland Department of Natural Resources (MD DNR) confirmed by email that this project had been included in its official [Eyes on the Bay online bibliography](https://www.eyesonthebay.dnr.maryland.gov/eyesonthebay/citations_search.cfm).

The public record lists the project as **Predicting Dissolved Oxygen Levels in Coastal Waters Using Physicochemical Measurements** (2026), under the author name **Gedik, Mert**, with Izmir Institute of Technology identified in the formatted citation. The item type is *Webpage*, and its title links directly to this [GitHub repository](https://github.com/MertGedik35/coastal-oxygen-prediction).

In an all-years, all-publication-types search on 7 December 2026, this was the only Webpage entry and the only entry linking directly to a GitHub repository among 353 returned records. These observations describe the bibliography at the time of the search and may change.

**Verify the listing:** Open the [official citation search](https://www.eyesonthebay.dnr.maryland.gov/eyesonthebay/citations_search.cfm), select All for publication type, publisher location and publication keywords, select 2026 for publication year, and click Search. Select the year next to the project to view the formatted citation.

The bibliography listing acknowledges use of MD DNR data; it does not constitute peer review, scientific validation, or endorsement by the agency.

## Results at a glance

| Hourly observations | Study period | 2025 test R² | 2025 test RMSE |
| :---: | :---: | :---: | :---: |
| 173,276 | 2003–2025 | 0.9288 | 0.7708 mg/L |

The selected eight-feature histogram gradient boosting model (HGB) reduces held-out RMSE by **40.6%** compared with a training-derived seasonal median. It nevertheless misses more than half of the observed low-oxygen measurements.

## Dataset and methodology

The source is the Maryland Department of Natural Resources (MD DNR), [Eyes on the Bay continuous monitoring program](https://eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm), station Patuxent River – Jug Bay (JUG / PXT0455). The original export contains 15-minute observations. We exclude provisional 2026 records and incomplete observations, retain the first complete admissible observation per occupied hour, and use chronological splits.

![Data preparation and chronological evaluation](docs/figures/methodology.svg)

The target is DO (mg/L). Measured predictors are temperature, salinity, pH, sampling depth and (during development) turbidity. Four cyclic features encode time of day and day of year. Oxygen saturation is excluded to prevent target leakage. Ridge scaling is fitted on training data only. See the [data audit](docs/data-audit.md) and [methodology](docs/methodology.md).

## Exploratory data analysis

<img src="docs/figures/distributions.png" alt="Histograms of six water-quality variables in the training dataset" width="100%">

*Figure 1. Training-only distributions (2003–2023; 157,391 hourly observations). Salinity and turbidity have long upper tails.*

<img src="docs/figures/correlation_matrix.png" alt="Pearson correlation matrix for the training dataset" width="720">

*Figure 2. Training-only Pearson correlation matrix. The original plots use the exported NTU column label; historical NTU/FNU comparability remains unresolved.*

Temperature has the strongest linear association with DO (r = −0.828), consistent with lower oxygen solubility in warmer water. The training median DO is 12.03 mg/L in February and 5.71 mg/L in August. These descriptive patterns motivate calendar features but do not establish causation. The [EDA notes](docs/eda-feature-review.md) describe the full exploratory analysis, including distributions, scatter plots and seasonal summaries.

## Model development

Hyperparameters were selected by 2023 RMSE after fitting through 2022; selected configurations were refitted through 2023 and compared on 2024. A seasonal median serves as the reference alongside three ML algorithms. The earlier fixed-setting feature comparison yielded 0.75188 mg/L for nine-feature HGB (31 leaves); the tuned 2024 validation result below is 0.751244 mg/L (63 leaves). These experiments also used different software environments, so the difference cannot be attributed solely to hyperparameter selection.

![2024 validation RMSE comparison](docs/figures/validation_rmse.png)

*Figure 3. Original Colab model comparison for the nine-feature candidates and seasonal reference. The later eight-feature sensitivity result appears in the table below.*

| Model | Experiment stage | MAE (mg/L) | RMSE (mg/L) | R² |
| --- | --- | ---: | ---: | ---: |
| Seasonal median | Colab validation | 1.0590 | 1.3120 | 0.6901 |
| Ridge (9 features) | Colab validation | 0.6528 | 0.8818 | 0.8600 |
| Random forest (9 features) | Colab validation | 0.6074 | 0.7733 | 0.8924 |
| HGB (9 features) | Colab validation / paired sensitivity reference | 0.5878 | 0.7512 | 0.8984 |
| **HGB (8 features)** | **Paired sensitivity** | **0.5814** | **0.7416** | **0.9010** |

Turbidity was removed from the final candidate because its historical measurement methods are not fully resolved and the paired validation RMSE was slightly lower without it. Low-DO recall decreased from 46.89% to 44.42%. The eight-feature model retained the same complete-case rows and inherited the nine-feature hyperparameters; no independent eight-feature search was performed.

See the [RMSE experiment provenance](docs/rmse-experiment-provenance.md) for the exact recorded scores, configuration, periods, row counts and environment of each stage. Further details: [hyperparameter comparison](docs/colab-training-2026-11-29.md), [turbidity sensitivity](docs/turbidity-sensitivity.md) and [model selection](docs/model-selection.md).

## Final evaluation: 2025

The frozen model was refitted on 165,226 observations through 2024 and evaluated on 8,050 held-out observations in 2025.

<img src="docs/figures/test_rmse.png" alt="Held-out 2025 RMSE comparison: eight-feature HGB and seasonal median" width="640">

*Figure 4. Original held-out model comparison. Lower RMSE is better.*

| Model | MAE (mg/L) | RMSE (mg/L) | R² | Low-DO recall | Low-DO precision |
| --- | ---: | ---: | ---: | ---: | ---: |
| **HGB (8)** | 0.5750 | 0.7708 | 0.9288 | 48.08% | 95.92% |
| Seasonal median | 1.0615 | 1.2986 | 0.7978 | 0% | Undefined |

### Error diagnostics

![Monthly RMSE in 2025](docs/figures/test_monthly_rmse.png)

*Figure 5. Monthly RMSE for the frozen HGB model and seasonal reference.*

![Histogram of held-out 2025 residuals](docs/figures/test_residuals.png)

*Figure 6. Distribution of observed minus predicted DO. Negative residuals indicate overestimation; the dashed line marks zero error.*

### Low-oxygen screening

![Low dissolved oxygen screening results](docs/figures/low_do_screening.svg)

At the project screening threshold of DO below 5 mg/L, the model detects 800 of 1,664 low-DO observations and misses 864. The threshold is not a universal regulatory standard. May has the highest monthly RMSE (1.3132 mg/L), December the lowest (0.2928 mg/L). HGB has lower RMSE than the seasonal baseline in every test month.

The [final results](docs/final-results-2025.md) document the monthly errors, provenance, and limitations. The [frozen protocol](docs/final-protocol.md) and original execution revision `5c509b9470fd0f6f9807d446321ee7a286dc90dd` are preserved. The 2025 test has been consumed and must not be used for tuning or model selection. The current code disables repeat final evaluation. The original manifest and all nine saved artifact checksums were independently verified after the Drive reorganization.

## Retrospective feedback analyses

The following follow-up analyses address instructor feedback. They are separate from the original frozen 2025 experiment: no final model was loaded, refitted or used to generate new 2025 predictions.

### Alert threshold trade-off

The actual low-DO definition remains strictly below 5 mg/L. We compared three predicted-DO alert cutoffs using the 2024 development data and independently applied them to the original saved 2025 predictions. Maximizing 2024 F1 over the prespecified grid selected 5.5 mg/L. The original primary evaluation remains the 5.0 mg/L cutoff.

| Alert cutoff (mg/L) | 2024 precision | 2024 recall | 2025 precision | 2025 recall | 2025 false negatives |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5.0 | 64.51% | 44.42% | 95.92% | 48.08% | 864 |
| 5.5 | 58.50% | 76.03% | 87.74% | 74.40% | 426 |
| 6.0 | 49.60% | 94.48% | 74.32% | 89.06% | 182 |

![Threshold sensitivity across development and saved test predictions](docs/report-assets/01-threshold-tradeoff.svg)

The higher cutoffs catch more low-DO observations at the cost of more false alerts. These are retrospective screening scenarios, not a validated operational alarm system. See [threshold sensitivity](docs/threshold-sensitivity.md).

### Observed low-DO prevalence shift

The observed complete-case hourly low-DO proportion increased from 7.42% (11,684/157,391) in 2003–2023 to 20.67% (1,664/8,050) in 2025. Reweighting historical monthly rates by the 2025 month mix gives 7.30%; the difference is primarily within months (+13.37 percentage points), not the month mix (−0.12 pp). June–August account for 83% of observed 2025 low-DO hours. Raw-data and coverage sensitivity support an observed prevalence shift, but missingness, sensor context and environmental covariates do not establish a physical cause.

![Monthly observed prevalence and coverage](docs/report-assets/03-monthly-prevalence-coverage.svg)

See [prevalence shift analysis](docs/low-do-prevalence-shift.md) for coverage, covariate comparisons and regional context.

### Multi-year paired HGB comparison

Ten expanding-window development folds (2015–2024 validation; training 2003 through each preceding year) use identical complete-case rows and the fixed 63-leaf HGB settings. Pooled out-of-fold metrics on 78,688 observations:

| Model | RMSE (mg/L) | MAE (mg/L) | R² | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| HGB (8) | 0.712794 | 0.552848 | 0.918359 | 68.41% | 44.65% |
| HGB (9) | 0.697398 | 0.540285 | 0.921848 | 68.32% | 45.90% |

![Paired HGB development comparison](docs/report-assets/05-paired-model-comparison.svg)

HGB(9) has lower RMSE in eight of ten years. HGB(8)'s 2024 improvement does not generalize across the examined folds; its omission of turbidity reflects unresolved NTU/FNU comparability and a performance trade-off, not general superiority. Overlapping training windows and temporal dependence limit inference. The original HGB(8) test result is retained without reselection. See [paired development years](docs/paired-development-years.md).

### Reporting and reproducibility

The [experiment provenance](docs/rmse-experiment-provenance.md) distinguishes the initial 31-leaf 0.75188 mg/L RMSE from the later 63-leaf 0.751244 mg/L RMSE and identifies differing software environments. [Report-ready figures, tables and captions](docs/report-assets/README.md) are derived from pinned public aggregates, and [reproduction instructions](docs/reproduction.md#retrospective-feedback-analyses) describe the follow-up scripts. See the [feedback response summary](docs/instructor-feedback-response.md) for the evidence map and remaining scientific limitations.

## Limitations

- The analysis covers a single monitoring station; external validation is needed.
- Missing observations, long recording gaps and unresolved historical sensor metadata may affect representativeness.
- First-complete hourly sampling misses 15.31% of training hours that contain at least one complete low-DO reading.
- High annual R² does not imply reliable low-oxygen detection or future forecasting.

## Reproduce the study

Download an authorized export from the [MD DNR portal](https://eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm). Select Jug Bay, 04/04/2003–12/31/2025, the measured predictors and DO, and the raw 15-minute output. A new export may differ from the archived snapshot.

| Notebook | Purpose |
| --- | --- |
| [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MertGedik35/coastal-oxygen-prediction/blob/main/notebooks/jug_bay_study.ipynb) | Data preparation and EDA |
| [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MertGedik35/coastal-oxygen-prediction/blob/main/notebooks/model_training.ipynb) | Model training and validation |
| [Final evaluation notebook](notebooks/final_evaluation.ipynb) | Read-only inspection of saved test artifacts for authorized users |

See [reproduction instructions](docs/reproduction.md) for exact download settings, Colab steps and local execution. The repository contains code, aggregate results and documented procedures. Raw/processed measurements, row-level predictions, model binaries and plots containing individual measurements remain in restricted storage. The six historical PNG figures are original Matplotlib outputs from the training-only EDA, 2024 model development and frozen 2025 evaluation. Only aggregate statistical figures are published; individual-observation scatter plots, raw/processed CSVs, row-level predictions and trained model files remain in restricted storage. The workflow diagram and screening illustration summarize documented counts.

## Repository structure

| Directory | Contents |
| --- | --- |
| [notebooks/](notebooks/) | Colab workflows |
| [src/](src/) | Data preparation, training, evaluation and diagnostics |
| [data/](data/) | Data schema and column mapping |
| [docs/](docs/) | Study documentation, aggregate results and figures |
| [docs/report-assets/](docs/report-assets/) | Final-report figures, tables, captions and reproduction instructions |
| [config/](config/) | Frozen evaluation protocol |
| [tests/](tests/) | Automated tests |

## License and data rights

Original research software (Python source, executable notebook code, tests and software configuration) is available under the [BSD 3-Clause License](LICENSE), to the extent that the contributors hold or are authorized to grant the relevant rights. The license does not imply endorsement by Izmir Institute of Technology or the data provider.

The software license does not grant rights to Maryland DNR measurements, derived datasets, trained model artifacts, research figures, reports, or other third-party materials. The [Maryland DNR data use policy](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/EyesOnTheBay_datause.pdf) remains applicable. Obtain source data from the provider and follow its attribution and redistribution requirements. When using the research software in scholarly work, please acknowledge this repository and cite the original data source.

## Citation

If you use this research software, please cite the repository using the machine-readable [CITATION.cff](CITATION.cff) file or GitHub's **Cite this repository** feature. A suggested human-readable reference is:

> Gedik, M. (2026). *Predicting dissolved oxygen levels in coastal waters using physicochemical measurements* [Research software]. GitHub. https://github.com/MertGedik35/coastal-oxygen-prediction

For results from the frozen 2025 evaluation, also identify the [original experiment revision](https://github.com/MertGedik35/coastal-oxygen-prediction/tree/5c509b9470fd0f6f9807d446321ee7a286dc90dd). Cite and acknowledge the original Maryland DNR dataset separately in accordance with its data use policy.

The suggested software reference is distinct from the external Eyes on the Bay bibliography entry. No DOI or journal publication is claimed.

## Team and software author

This research is part of our CENG399 Group 8 project. Our team members are Mert Gedik, Alparslan Çakmak and Arda Bilgehan. Mert Gedik developed the software in this repository and is listed as the author in the Maryland DNR bibliography.

## References and acknowledgements

Data included in this document were provided by the Maryland Department of Natural Resources Tidewater Ecosystem Assessment Division.

- Maryland Department of Natural Resources, [Eyes on the Bay](https://www.eyesonthebay.net). See the [data use policy](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/EyesOnTheBay_datause.pdf) before redistributing data.
- AI-assisted development is used in this project. Team members must review, run and explain their work and disclose actual AI use in course submissions.
