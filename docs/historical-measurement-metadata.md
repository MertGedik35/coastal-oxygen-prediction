# Historical measurement metadata review — Jug Bay

Review date: 2026-12-30. Scope: development period 2003–2024; documentary review only. No measurement files, models, predictions or 2025 test data accessed for this review. No new experiment, data hash, sample count, seed or performance metric is applicable. Frozen HGB8-V1 remains unchanged.

## Station-specific evidence

| Evidence | Finding | Source |
|---|---|---|
| Station identity | Patuxent River, Jug Bay, JUG / PXT0455; monitoring began 2003-04-04; coordinates 38.7813, -76.7137; listed station depth 1.3 m; instrument 0.3 m above bed | S1 |
| 2018 | Twelve months of sonde records; fixed 0.3 m above bed; nutrient subset collected | S2, Completeness and Field Measurements |
| 2020 | Fixed 0.3 m above bed; logistical exceptions to normal two-to-four-week instrument exchange schedule explicitly include PXT0455 | S3, quality and field measurements |
| 2022 | Jug Bay explicitly listed among sites where normal two-to-four-week exchanges were not always possible; twelve months of records | S4, p. 8 |
| 2024 | Twelve months of sonde records reported | S5, Completeness Report |

Twelve months of records does not imply uninterrupted coverage. Station depth in the station table is not a constant sample-depth value; water level can vary above a fixed instrument. The station is a Patuxent tributary site, not a Maryland Coastal Bays station.

## Timestamp convention

The 2018 and 2020 annual metadata identify the continuous-measurement time field as Sample_Time_EST. The July 2023 QAPP Appendix 8 (printed p. 79, PDF p. 89) specifies a 24-hour EST clock. This supports a standard-time convention, not automatic daylight-saving adjustment. The exact mapping from the archived export's timestamp field to this convention throughout 2003–2024 has not been verified. Do not assume UTC, local DST or a year-specific switch. Preserve the existing archived-clock cyclic features and hourly grouping. A future time normalization study would require original export metadata and independent development-only validation.

## Deployment, calibration and quality control

DNR distinguishes continuous 15-minute sonde observations from field comparison samples collected during instrument servicing. The general servicing interval is about two weeks, with documented exceptions above. Annual metadata describe pre/post-deployment calibration. The station table links Jug Bay field calibration data through Chesapeake Bay Program DataHub; the direct station link is limited to the most recent ten years. The portal's Coastal Bays exclusion does not establish that Jug Bay calibration data are unavailable. Field comparison samples are not necessarily instrument serial-number logs or complete calibration certificates. No station-specific serial-number history, full service log, paired instrument overlap or exact replacement dates were verified in this review.

## Turbidity units and sensor history

The 2020 annual metadata describe YSI 6600 V2 and EXO2 instruments and distinct turbidity probes (6136 and 599101-01). These are program-level descriptions, not a dated assignment of either probe to Jug Bay. The 2023 QAPP explicitly permits NTU or FNU under the same TURB_NTU field name. The public query portal likewise combines both units. Therefore an NTU column label alone cannot establish historical measurement-method uniformity. Optical response depends on instrument design and sample properties; no universal conversion or station-specific transition date is established by these sources.

The 2020 and 2024 metadata describe retention of small negative turbidity readings down to -5 NTU/FNU when post-deployment calibration meets acceptance criteria. Negative readings are not automatically evidence of sensor failure; this does not authorize changing the frozen study's preprocessing. The 2020 metadata also describe a March 2015 replacement of remaining Series 4a instruments with optical-DO Series 5 instruments; the text does not establish a Jug Bay sonde transition on that date. Do not assign this program-level event to the station.

## Implications and unresolved gaps

- Preserve HGB8-V1 and its original complete-case selection. Removing turbidity as a predictor does not by itself eliminate selection bias from requiring its availability.
- Treat nine-feature development comparisons as empirical results on the archived representation, not proof of physical NTU/FNU equivalence.
- Do not attribute low-DO errors, missingness or distribution shifts to a particular instrument change without dated station evidence.
- Outstanding evidence: complete 2003–2024 station deployment and calibration logs; per-record unit/method identifiers; paired instrument measurements; exact export timezone/DST mapping. Public annual documents reviewed are selected years, not an exhaustive annual log. No calibration records were downloaded or analyzed. No provider contact was made.
- Future work may seek these records with separate authorization. Do not change the frozen protocol or use the consumed test for selection.

## Source register

All links below reviewed via publicly indexed official source text on 2026-12-30. Annual labels indicate coverage year, not necessarily publication date. Dynamic pages can change; only station metadata, not current-year measurements, are used.

- S1: MD DNR, [Continuous Monitoring Station Information](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/ConMonStationTable.cfm), Jug Bay row and DataHub link note.
- S2: MD DNR, [Continuous Water Quality Monitoring Project 2018](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2018CMonProj.html), completeness, lineage and entity attributes.
- S3: MD DNR, [Continuous Water Quality Monitoring Project 2020](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2020CMonProj.html), instrument descriptions, quality exceptions, field measurements and entity attributes.
- S4: MD DNR, [2022 Continuous Monitoring metadata](https://www.chesapeakebay.net/files/documents/2022-Maryland-Continuous-Monitoring-Water-Quality-Monitoring-Program-Metadata.pdf#page=8), hosted by Chesapeake Bay Program, p. 8.
- S5: MD DNR, [Continuous Water Quality Monitoring Project 2024](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/metadata/MdDNR2024CMonProj.html), quality and completeness.
- S6: MD DNR, [Shallow Water Monitoring QAPP, July 2023](https://eyesonthebay.dnr.maryland.gov/eyesonthebay/documents/SWM_QAPP_July2023.pdf#page=89), Appendix 8.
- S7: MD DNR, [Calibration Data](https://eyesonthebay.dnr.maryland.gov/contmon/calibrationdata.cfm), distinction between field calibration samples and continuous observations.
- S8: MD DNR, [Continuous Monitoring Data Query](https://www.eyesonthebay.dnr.maryland.gov/contmon/ContMon.cfm), parameter units and calibration availability footnote.

Data provider: Maryland Department of Natural Resources, Tidewater Ecosystem Assessment Division. No endorsement implied.
