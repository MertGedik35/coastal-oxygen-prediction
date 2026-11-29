"""Read-only verification of the completed, original 2025 experiment."""
import hashlib
import json
from pathlib import Path

ORIGINAL_MANIFEST_SHA256 = "f59b9a81d34307a164ba717728b5af8d054a4be37df2feb43069e06490e21fd6"
ARTIFACT_FOLDERS = {
    "manifest.json": "metrics",
    "test_metrics.csv": "metrics",
    "test_monthly_errors.csv": "metrics",
    "test_predictions.csv": "metrics",
    "hist_gradient_boosting_final.joblib": "models",
    "seasonal_median.json": "models",
    "observed_predicted.png": "figures",
    "residuals.png": "figures",
    "monthly_rmse.png": "figures",
    "model_rmse.png": "figures",
}


def artifact_path(output, name):
    """Resolve only known artifact names in the reorganized Drive."""
    if name not in ARTIFACT_FOLDERS:
        raise ValueError(f"Unknown artifact: {name}")
    return Path(output) / ARTIFACT_FOLDERS[name] / "test_2025" / name


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_saved_results(output):
    """Validate the original manifest and every artifact without loading models."""
    manifest_path = artifact_path(output, "manifest.json")
    if digest(manifest_path) != ORIGINAL_MANIFEST_SHA256:
        raise ValueError("Original manifest checksum mismatch.")
    manifest = json.loads(manifest_path.read_text())
    if (
        manifest.get("status") != "completed"
        or manifest.get("test_used") is not True
        or manifest.get("protocol", {}).get("protocol_id") != "jug-bay-hgb8-v1"
        or (manifest.get("train_rows"), manifest.get("test_rows")) != (165226, 8050)
    ):
        raise ValueError("Manifest does not describe the completed frozen evaluation.")
    expected = set(ARTIFACT_FOLDERS) - {"manifest.json"}
    if set(manifest.get("artifacts", {})) != expected:
        raise ValueError("Unexpected manifest artifact inventory.")
    for name, checksum in manifest["artifacts"].items():
        if digest(artifact_path(output, name)) != checksum:
            raise ValueError(f"Checksum mismatch: {name}")
    return manifest
