# Frozen protocol — completed

The eight-feature HGB configuration in [config/final_protocol.json](../config/final_protocol.json) supersedes the earlier nine-feature proposal for the planned final evaluation. The operator explicitly approved and completed this protocol on 29 November 2026; see [final results](final-results-2025.md). The JSON preserves its original pre-test state and must not be edited retroactively. See [turbidity sensitivity](turbidity-sensitivity.md) for the selection evidence and trade-off: 2024 RMSE 0.741604 mg/L, low-DO recall 44.42%. Hyperparameters were inherited from the nine-feature search, not separately optimized for eight features.

Use the original hourly training snapshot with the exact recorded SHA-256, not a differently serialized reconstruction. The cleaning rule and complete-case sample are unchanged. Fit through 2024 (165,226 rows), evaluate once on 2025 (8,050 rows), and compare against the training monthly median. The notebook first reproduces the eight-feature 2024 result with pinned numerical package versions. Explicit approval is required before the final evaluation. The original run used an existing-directory guard. Now that the test is consumed, the current main branch disables final evaluation even with a different output directory or approval phrase. The original executable is preserved in the evaluated historical revision; do not rerun it.

The final workflow writes a model, baseline, provenance manifest, aggregate metrics, monthly errors, row-level predictions and diagnostic PNGs to restricted storage. Only authorized aggregate results may be published. Software CI uses artificial fixtures, not actual 2025 observations. The original test has been consumed; subsequent inspection must use saved results.

Optional development-only preflight: use Python 3.13 with requirements-final.txt to reproduce the 2024 validation reference. This does not score 2025:

```bash
python -m pip install -r requirements-final.txt
python src/final_evaluation.py data/processed/jug_bay_hourly_2003_2025.csv --preflight
```

For historical reproduction only, the exact evaluated revision is 5c509b9470fd0f6f9807d446321ee7a286dc90dd. The operator used a fresh Python subprocess for preflight and final evaluation because the notebook kernel retained older package imports. Do not rerun the original experiment to select a model. The current notebook defaults to read-only inspection of existing outputs. Do not use the legacy study.py --test route. Historical measurement comparability, single-station generalization and the modest low-DO recall remain limitations.

Saved results are organized under `outputs/{metrics,models,figures}/test_2025`. The read-only verifier checks the original manifest SHA-256 and all nine artifact hashes before displaying results. No model is loaded or refitted.
