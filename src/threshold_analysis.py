"""Prespecified threshold sensitivity. The final model is never loaded or rerun."""
import argparse
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from final_evaluation import check_versions, fit_candidate, protocol, read_snapshot
from saved_results import ORIGINAL_MANIFEST_SHA256, digest
from sensitivity import scores
from study import add_features

THRESHOLDS = (5.0, 5.5, 6.0)
ACTUAL_THRESHOLD = 5.0
RULE = "maximize 2024 F1 among the three thresholds; lower threshold breaks exact ties"


def threshold_rows(actual, predicted):
    actual, predicted = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    if (actual.ndim != 1 or predicted.shape != actual.shape or not actual.size
            or not np.isfinite(actual).all() or not np.isfinite(predicted).all()):
        raise ValueError("Expected nonempty, equally sized finite vectors.")
    low = actual < ACTUAL_THRESHOLD
    rows = []
    for threshold in THRESHOLDS:
        alert = predicted < threshold
        tp = int((low & alert).sum())
        fp = int((~low & alert).sum())
        fn = int((low & ~alert).sum())
        tn = int((~low & ~alert).sum())
        rows.append({
            "alert_threshold_mg_L": threshold, "n": len(actual),
            "actual_low": tp + fn, "predicted_low": tp + fp,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        })
    return rows


def select_development_threshold(rows):
    if [row["alert_threshold_mg_L"] for row in rows] != list(THRESHOLDS):
        raise ValueError("Expected the three prespecified thresholds in order.")
    candidates = [row for row in rows if row["f1"] is not None]
    if not candidates:
        raise ValueError("No defined development F1 score.")
    return max(candidates, key=lambda row: (
        row["f1"], -row["alert_threshold_mg_L"]
    ))["alert_threshold_mg_L"]


def development(source):
    spec = protocol()
    versions = check_versions(spec)
    frame, _ = read_snapshot(source, spec)
    train = frame.loc[frame.timestamp.dt.year <= 2023]
    val = add_features(frame.loc[frame.timestamp.dt.year == 2024])
    if (len(train), len(val)) != (157391, 7835):
        raise ValueError("Unexpected development period sizes.")
    model = fit_candidate(train, spec)
    with threadpool_limits(limits=2):
        predicted = model.predict(val[spec["features"]])
    reference = scores(val.do, predicted)
    for key, expected in spec["validation_reference"].items():
        if not np.isclose(reference[key], expected, rtol=0, atol=5e-6):
            raise ValueError(f"Frozen 2024 preflight mismatch: {key}")
    rows = threshold_rows(val.do, predicted)
    return {
        "stage": "retrospective_development_2024",
        "input_sha256": spec["input_sha256"], "fit_rows": len(train),
        "actual_threshold_mg_L": ACTUAL_THRESHOLD, "selection_rule": RULE,
        "protocol_id": spec["protocol_id"], "features": spec["features"],
        "parameters": spec["parameters"], "versions": {**versions, "python": platform.python_version()},
        "validation_reference": reference, "rows": rows,
        "selected_development_threshold_mg_L": select_development_threshold(rows),
        "test_scored": False,
    }


def saved_test(manifest_path, predictions_path, development_path):
    # The frozen test is descriptive only; do not select anything on its rows.
    dev = json.loads(Path(development_path).read_text())
    spec = protocol()
    if (dev.get("stage") != "retrospective_development_2024"
            or dev.get("test_scored") is not False
            or dev.get("selection_rule") != RULE
            or dev.get("input_sha256") != spec["input_sha256"]
            or dev.get("protocol_id") != spec["protocol_id"]
            or dev.get("actual_threshold_mg_L") != ACTUAL_THRESHOLD
            or dev.get("selected_development_threshold_mg_L") != select_development_threshold(dev["rows"])):
        raise ValueError("Expected a completed development-only analysis using the prespecified rule.")
    if digest(manifest_path) != ORIGINAL_MANIFEST_SHA256:
        raise ValueError("Original manifest checksum mismatch.")
    manifest = json.loads(Path(manifest_path).read_text())
    if (manifest.get("status") != "completed" or manifest.get("test_used") is not True
            or manifest.get("protocol", {}).get("protocol_id") != spec["protocol_id"]):
        raise ValueError("Expected the original completed frozen experiment.")
    prediction_hash = digest(predictions_path)
    if prediction_hash != manifest["artifacts"]["test_predictions.csv"]:
        raise ValueError("Saved prediction checksum mismatch.")
    frame = pd.read_csv(predictions_path, parse_dates=["timestamp"])
    if (set(frame.columns) != {"timestamp", "observed_do", "hgb8_prediction", "seasonal_prediction"}
            or len(frame) != 8050 or frame.timestamp.isna().any()
            or not frame.timestamp.dt.year.eq(2025).all()
            or frame.timestamp.dt.floor("h").duplicated().any()):
        raise ValueError("Unexpected saved prediction schema or period.")
    rows = threshold_rows(frame.observed_do, frame.hgb8_prediction)
    primary = rows[0]
    if (primary["tp"], primary["fp"], primary["fn"], primary["tn"]) != (800, 34, 864, 6352):
        raise ValueError("Original 5 mg/L screening counts do not match.")
    return {
        "stage": "retrospective_saved_test_2025", "actual_threshold_mg_L": ACTUAL_THRESHOLD,
        "manifest_sha256": ORIGINAL_MANIFEST_SHA256, "predictions_sha256": prediction_hash,
        "development_result_sha256": digest(development_path),
        "selected_development_threshold_mg_L": dev["selected_development_threshold_mg_L"],
        "rows": rows, "original_primary_alert_threshold_mg_L": 5.0,
        "test_threshold_selection": False, "final_model_loaded_or_refit": False,
        "new_test_predictions": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    dev = sub.add_parser("development")
    dev.add_argument("hourly", type=Path)
    dev.add_argument("--output", type=Path, required=True)
    test = sub.add_parser("saved-test")
    test.add_argument("manifest", type=Path)
    test.add_argument("predictions", type=Path)
    test.add_argument("development_result", type=Path)
    test.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new aggregate output file.")
    result = (development(args.hourly) if args.stage == "development" else
              saved_test(args.manifest, args.predictions, args.development_result))
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
