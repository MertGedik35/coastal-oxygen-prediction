"""Development preflight for the completed Jug Bay protocol; final reruns disabled."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from study import FIELDS, add_features
from sensitivity import scores

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "config/final_protocol.json"
APPROVAL = "APPROVE JUG-BAY-HGB8-V1"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def protocol():
    return json.loads(PROTOCOL_PATH.read_text())


def read_snapshot(path, spec):
    if digest(path) != spec["input_sha256"]:
        raise ValueError("Input does not match the frozen hourly snapshot.")
    df = pd.read_csv(path, parse_dates=["timestamp"])
    if set(df.columns) != set(FIELDS) or df.timestamp.isna().any():
        raise ValueError("Unexpected hourly schema or timestamp.")
    if not df.timestamp.is_monotonic_increasing or df.timestamp.dt.floor("h").duplicated().any():
        raise ValueError("Hourly timestamps must be ordered and unique.")
    years = df.timestamp.dt.year
    train = df.loc[years.between(2003, spec["train_through"])].copy()
    test = df.loc[years == spec["test_year"]].copy()
    if (len(train), len(test), len(df)) != (spec["train_rows"], spec["test_rows"], spec["train_rows"] + spec["test_rows"]):
        raise ValueError("Frozen period counts differ.")
    return train, test


def fit_candidate(frame, spec):
    frame = add_features(frame)
    features = spec["features"]
    if not np.isfinite(frame[features + ["do"]].to_numpy()).all():
        raise ValueError("Nonfinite development measurements.")
    model = HistGradientBoostingRegressor(**spec["parameters"])
    with threadpool_limits(limits=2):
        model.fit(frame[features], frame.do)
    return model


def check_versions(spec):
    current = {"pandas": pd.__version__, "numpy": np.__version__, "scikit_learn": sklearn.__version__}
    if current != spec["versions"]:
        raise ValueError(f"Environment mismatch: {current}; expected {spec['versions']}")
    return current


def preflight(source):
    spec = protocol()
    check_versions(spec)
    development, _ = read_snapshot(source, spec)
    train = development.loc[development.timestamp.dt.year <= 2023]
    val = add_features(development.loc[development.timestamp.dt.year == 2024])
    model = fit_candidate(train, spec)
    with threadpool_limits(limits=2):
        prediction = model.predict(val[spec["features"]])
    result = scores(val.do, prediction)
    for key, expected in spec["validation_reference"].items():
        if not np.isclose(result[key], expected, rtol=0, atol=5e-6):
            raise ValueError(f"Validation reproduction differs: {key}: {result[key]} versus {expected}")
    return result


def evaluate(source, output, approval):
    """Reject all attempts to repeat the completed 2025 evaluation."""
    if approval != APPROVAL:
        raise PermissionError("Explicit protocol approval required.")
    raise RuntimeError("The 2025 test has already been consumed. Inspect saved results instead.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--preflight", action="store_true", help="Reproduce 2024 validation only.")
    args = p.parse_args()
    if not args.preflight:
        p.error("Final evaluation is complete. Use notebooks/final_evaluation.ipynb to inspect saved results.")
    print(json.dumps(preflight(args.csv), indent=2))
