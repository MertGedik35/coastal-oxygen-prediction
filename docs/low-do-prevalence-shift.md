# Observed low-DO prevalence shift in 2025

Instructor feedback follow-up, 30 December 2026. This retrospective descriptive audit asks why the **observed** fraction of hourly DO readings below 5 mg/L is higher in 2025. It is not a new model experiment, a causal attribution, or a change to the consumed test protocol.

## 1. Source and reproducibility

The original 15-minute MD DNR export and original hourly snapshot were verified against the SHA-256 values in the [data audit](data-audit.md) and [frozen protocol](../config/final_protocol.json). The raw file contains 817,752 rows; 788,952 through 2025, 690,113 complete admissible rows and 173,276 retained hourly rows. Reconstructing the first complete admissible reading per hour matched every original hourly timestamp and measurement (numeric tolerance 1e-12). Both snapshots are restricted; the public artifact is an aggregate-only report. The original preprocessing and regression protocol are unchanged.

## 2. Observed prevalence and seasonal distribution

| Period | Hourly observations | DO < 5 mg/L | Prevalence |
| --- | ---: | ---: | ---: |
| 2003–2023 (training) | 157,391 | 11,684 | 7.42% |
| 2024 (validation) | 7,835 | 851 | 10.86% |
| 2025 (test, descriptive) | 8,050 | 1,664 | 20.67% |

The 2025 proportion is 13.25 percentage points higher than the training proportion, about 2.78 times as large. The annual series shows interannual variability: 2020–2023 each exceeded 10%, with 2023 reaching 12.99%; 2025 has the highest observed annual fraction in this snapshot. 2003 is a partial year. No claim is made about a formal long-term trend.

| Month | Training low / n | Training % | 2024 low / n | 2024 % | 2025 low / n | 2025 % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Jan | 0 / 11,761 | 0.00 | 0 / 744 | 0.00 | 0 / 419 | 0.00 |
| Feb | 0 / 10,095 | 0.00 | 0 / 490 | 0.00 | 0 / 672 | 0.00 |
| Mar | 0 / 12,600 | 0.00 | 0 / 424 | 0.00 | 0 / 662 | 0.00 |
| Apr | 0 / 14,002 | 0.00 | 0 / 720 | 0.00 | 0 / 492 | 0.00 |
| May | 222 / 14,088 | 1.58 | 7 / 744 | 0.94 | 77 / 744 | 10.35 |
| Jun | 1,273 / 13,204 | 9.64 | 26 / 720 | 3.61 | 320 / 645 | 49.61 |
| Jul | 3,074 / 14,414 | 21.33 | 231 / 737 | 31.34 | 590 / 744 | 79.30 |
| Aug | 4,131 / 14,958 | 27.62 | 245 / 489 | 50.10 | 471 / 744 | 63.31 |
| Sep | 2,539 / 14,395 | 17.64 | 228 / 639 | 35.68 | 191 / 720 | 26.53 |
| Oct | 440 / 14,454 | 3.04 | 114 / 744 | 15.32 | 15 / 744 | 2.02 |
| Nov | 5 / 11,766 | 0.04 | 0 / 720 | 0.00 | 0 / 720 | 0.00 |
| Dec | 0 / 11,654 | 0.00 | 0 / 664 | 0.00 | 0 / 744 | 0.00 |

June–August contain 1,381 of the 1,664 low-DO hours in 2025 (83.0%). July alone has 590 low hours out of 744. This represents high observed within-month prevalence rather than merely increased sampling during summer.

## 3. Separating month composition from within-month changes

For each calendar month m, let w be the fraction of observations in that month and p the fraction of low-DO observations within that month. Annual prevalence equals the sum of w times p across the months. Reweight the pooled 2003–2023 monthly rates to the actual distribution of 2025 observed hourly rows. This is direct standardization, not imputation or a causal decomposition.

| Quantity | Percentage or percentage-point difference |
| --- | ---: |
| Observed training prevalence | 7.42% |
| Training month-specific rates weighted by 2025 observed month shares | 7.30% |
| Month-composition contribution | −0.12 pp |
| Within-month prevalence contribution (2025 weights) | +13.37 pp |
| Total observed difference | +13.25 pp |

The monthly weights alone would slightly reduce, not increase, the training prevalence. The increase is attributable **arithmetically** to higher observed within-month low-DO rates, particularly June (+3.20 pp), July (+5.36 pp) and August (+3.30 pp). This accounting is reference-dependent and does not identify physical causes, adjust for within-month missingness, or estimate what unobserved hours would have been.

## 4. Coverage, missingness and hourly sampling

| Quantity | 2003–2023 | 2024 | 2025 |
| --- | ---: | ---: | ---: |
| Raw timestamped rows | 718,776 | 35,136 | 35,040 |
| Nonnegative raw DO observations | 687,271 | 34,764 | 33,438 |
| Raw available DO low fraction | 7.14% | 10.80% | 19.86% |
| Complete admissible 15-minute rows | 626,777 | 31,182 | 32,154 |
| Complete fraction of raw rows | 87.20% | 88.75% | 91.76% |
| Complete-row low fraction | 7.39% | 10.81% | 20.63% |
| Retained hourly low fraction | 7.42% | 10.86% | 20.67% |
| Hourly coverage of full calendar period | 85.50% | 89.20% | 91.89% |
| Hours with any complete low observation | 13,796 | 950 | 1,803 |
| Any-low hours missed by first-complete sampling | 2,112 (15.31%) | 99 (10.42%) | 139 (7.71%) |

The prevalence increase appears even among raw observations with available DO regardless of the other required fields, before complete-case filtering or hourly subsampling. The raw-to-hourly differences are relatively small versus the between-period difference. The first-complete subsampling nevertheless misses some brief low observations. DO values at missing times are unknown; nonrandom missingness cannot be ruled out.

The raw export contains timestamp placeholders: 2025 has rows for every calendar hour but only 8,360 hours with available nonnegative DO (95.43%), and 8,050 with complete admissible measurements. January contains 1,301 raw rows with all six required measured fields missing; only 419 of 744 calendar hours have available DO, none of those observed hours below 5 mg/L. This is consistent with the DNR's documented January equipment outage. Raw timestamp coverage must not be interpreted as instrument uptime. Within-year inter-record gap metrics exclude missing time before the first or after the last available value; the aggregate output also reports coverage and per-field missingness. Full calendar denominators include time before deployment in partial 2003.

## 5. Covariate shifts and environmental interpretation

Mean values among the same complete hourly observations:

| Variable | Training | 2024 | 2025 | Training mean with 2025 month weights | 2025 minus reweighted train |
| --- | ---: | ---: | ---: | ---: | ---: |
| Temperature (°C) | 16.305 | 16.874 | 16.226 | 16.063 | +0.163 |
| pH | 7.158 | 7.098 | 7.106 | 7.160 | −0.054 |
| Salinity (ppt) | 0.188 | 0.225 | 0.289 | 0.189 | +0.101 |
| Sampling depth (m) | 1.308 | 1.849 | 1.788 | 1.309 | +0.478 |
| DO (mg/L) | 8.437 | 8.241 | 7.996 | 8.484 | −0.489 |

Medians, quartiles and pooled-month means are in the aggregate output. The 2025 water temperature annual mean is not higher than the overall training mean; after matching month weights, the difference is only +0.16°C. June (24.53°C vs training June 23.93°C) and July (27.80°C vs 26.67°C) were warmer than their historical pooled monthly means, but August was cooler (25.65°C vs 26.04°C) while low-DO prevalence was still elevated. Higher salinity and sampling depth, and lower pH, are additional measured distribution differences; these associations cannot establish their causal roles. Sampling depth is not the sensor's fixed height above the bed.

### Independent environmental and monitoring context

- Maryland DNR's [2025 Continuous Water Quality Monitoring Project metadata](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2025CMonProj.html) documents 12-month monitoring at Jug Bay (PXT0455), an EXO2 sonde fixed approximately 0.3 m above the bottom, and data loss from 1–14 January due to a power fault. The provider also describes calibration, quality-control exclusion and occasional exposure of sondes at extreme low tide. These are relevant to coverage and reliability, not evidence of a particular cause of the summer low-DO readings.
- Maryland DNR's [3 December 2025 Chesapeake Bay hypoxia summary](https://news.maryland.gov/dnr/2025/12/03/chesapeake-bay-monitoring-shows-hypoxia-conditions-near-average-for-2025/) reports relatively high mainstem hypoxic volumes in late June through early August, and discusses unusually wet May and hot June/July as possible regional drivers through nutrient runoff and biological oxygen consumption.
- William & Mary/VIMS and Anchor QEA's [2025 Chesapeake Bay Dead Zone Report Card](https://www.vims.edu/newsandevents/topstories/2025/_docs/2025_vims_dead_zone_report.pdf) describes persistently elevated July hypoxia but overall near-normal annual hypoxia. Its modeled volume metric uses DO below 2 mg/L, not this study's hourly DO below 5 mg/L at shallow Jug Bay.
- DNR's [water-quality monitoring explanation](https://dnr.maryland.gov/waters/bay/Pages/What-and-Why-We-Monitor.aspx) discusses the seasonal low-oxygen pattern and factors affecting water temperature.

Regional summer heat, runoff, biological oxygen demand and hydrodynamic variability are scientifically plausible context, but neither regional hypoxic volume nor regional weather is a direct causation test for PXT0455. Station-specific nutrient, flow, meteorological and deployment-level evidence was not analyzed here. Interannual differences in calibration, missingness, hydrodynamic and biological conditions remain unresolved. A single station is not representative of the whole Bay.

## 6. Conclusion for the final report

The large difference in observed 2025 low-DO prevalence reflects a distribution shift concentrated in summer, particularly June–August. Direct month standardization indicates the sampled month mix does not explain the increase, and a similar increase exists before complete-case filtering and hourly subsampling. Warmer early-summer conditions and regional hypoxia reports provide plausible context, but the exact cause cannot be proven from these observational variables. The original frozen test is preserved; this evidence must not be used to modify preprocessing, tune model parameters or choose an alert threshold.

## Reproduce

```bash
python src/prevalence_analysis.py /authorized/original-raw.csv /authorized/original-hourly.csv --output /private/observed-prevalence-shift.json
```

The script validates both source hashes, verifies hourly reconstruction and outputs aggregate annual, period-by-month and year-month summaries, coverage, missingness, covariate statistics and exact decomposition terms. The year-month series contains only months with retained observations; absent months are not zero-prevalence months. Individual observations and private links are not published. See the [aggregate results](results/observed-prevalence-shift.json). The analysis uses Python 3.12.16, pandas 2.2.3 and NumPy 2.3.5. All results are descriptive; no model was fitted or used to make predictions.
