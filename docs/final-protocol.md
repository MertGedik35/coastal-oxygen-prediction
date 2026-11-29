# Frozen candidate for final evaluation

The eight-feature HGB configuration in [config/final_protocol.json](../config/final_protocol.json) supersedes the earlier nine-feature proposal for the planned final evaluation. It is prepared for explicit operator approval; no approval or 2025 result is claimed here. See [turbidity sensitivity](turbidity-sensitivity.md) for the selection evidence and trade-off: 2024 RMSE 0.741604 mg/L, low-DO recall 44.42%. Hyperparameters were inherited from the nine-feature search, not separately optimized for eight features.

Use the original hourly training snapshot with the exact recorded SHA-256, not a differently serialized reconstruction. The cleaning rule and complete-case sample are unchanged. Fit through 2024 (165,226 rows), evaluate once on 2025 (8,050 rows), and compare against the training monthly median. The notebook first reproduces the eight-feature 2024 result with pinned numerical package versions. Explicit approval is required before the final evaluation. Use the same permanent output directory for this protocol; an existing directory blocks a repeat. This is an accidental-rerun guard, not a security boundary. If an attempt fails after test exposure, preserve the evidence and do not silently repeat or tune.

The final workflow writes a model, baseline, provenance manifest, aggregate metrics, monthly errors, row-level predictions and diagnostic PNGs to restricted storage. Only authorized aggregate results may be published. Software CI uses artificial fixtures, not actual 2025 observations. The test year remains unevaluated until the operator runs the approved workflow.

Reproduction: use Python 3.11–3.13 with requirements-final.txt and run the preflight command first:

```bash
python -m pip install -r requirements-final.txt
python src/final_evaluation.py data/processed/jug_bay_hourly_2003_2025.csv --preflight
```

For the final evaluation, use the separate notebook or the same script with --output and the recorded approval phrase. Do not use the legacy study.py --test route. Historical measurement comparability, single-station generalization and the modest low-DO recall remain limitations.
