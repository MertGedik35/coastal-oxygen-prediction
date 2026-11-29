# Historical measurement metadata review

This is a historical review before the final protocol was selected. The later [turbidity sensitivity](turbidity-sensitivity.md) supported the eight-feature model; the [2025 evaluation](final-results-2025.md) is now complete. The unresolved metadata questions remain limitations.

Reviewed 2026-11-29. This is a source-based review, not a re-calibration of the observations. No 2025 performance was evaluated.

## Station and sampling

Jug Bay (JUG / PXT0455) is a single Patuxent River station. The [2005](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/md_dnr_cmon_proj05.htm), [2012](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2012CMonProj.html), [2016](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2016CMonProj.html) and [2024](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2024CMonProj.html) project descriptions identify near-bottom deployment approximately 0.3 m above the bed. The supplied CSV has layer BS (below surface). Depth in the export is not a fixed 0.3 m value; the water surface moves relative to the installed sensor. The 2016 schema explicitly names Sample_Time_EST. This supports a standard-time interpretation, but the exact transformation used by the downloadable DateTime field across all years has not been independently confirmed. Retain timestamps as supplied, without DST conversion, and avoid solar-time claims.

## Instruments and quality control

The 2016 metadata lists YSI 6600 V2 for Jug Bay (it is not among the five EXO2 sites); the 2024 metadata explicitly lists Jug Bay among EXO2 sites. Thus the instrument platform changed over the study period; the exact transition date and per-record sensor identifiers have not been verified. The 2024 metadata documents pre/post deployment calibration, side-by-side field comparisons, review of anomalous values and masking of unreliable readings. Comparison tolerances include 0.2 degrees C, 0.5 mg/L DO, 0.2 pH units, and turbidity 5% or 5 NTU/FNU, whichever is larger. These tolerances are not a noise-floor estimate or a confidence interval for predictions. The 2024 report attributes missing Jug Bay records on December 28–31 to power failure; the 2016 report notes several missed instrument exchanges. These provide documented examples of nonuniform coverage, not explanations for every gap.

## Turbidity

The 2005 and 2012 metadata describe NTU; the 2016 and 2024 program metadata use NTU/FNU. The [official download form](https://eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm) likewise groups the units. The supplied column is named Turb_NTU; this does not establish a uniform optical method across 23 years. The [USGS reporting guidance](https://pubs.usgs.gov/wdr/wdr-sc-04/wy04/Intro.html) distinguishes visible-light NTU from near-infrared FNU; they cannot be treated as generally interchangeable for natural water. Do not apply an unsupported conversion or infer a unit from sensor model alone. Label this feature 'reported turbidity (NTU/FNU; source column Turb_NTU)' in interpretations. Preserve existing experimental results as the documented primary analysis with a limitation; a development-only sensitivity comparison without turbidity can quantify dependence on this feature before final protocol lock. No improvement is assumed.

The modern DNR documentation allows small negative turbidity values when calibration supports them. None of the complete observations in the original snapshot violated the current physical filter, so this rule did not alter the reported hourly sample. The CSV lacks explicit QA flags and sensor identifiers. Do not assert every historic measurement has been independently verified.

## Remaining evidence

Exact DateTime export convention, deployment-level calibration history, station-specific sensor/unit transition dates and any inter-instrument comparability study remain unresolved. Some older metadata pages could be read only through indexed excerpts; this review does not cover every annual record. Consult [DNR calibration data](https://www.eyesonthebay.dnr.maryland.gov/contmon/calibrationdata.cfm) or contact the provider for clarification. No raw files, calibration records or private Drive links are redistributed. Preserve the original held-out protocol until sensitivity analysis and explicit owner review; record scientific limitations in the progress report.
