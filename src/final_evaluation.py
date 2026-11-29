"""Evaluate the frozen Jug Bay model once, after explicit operator approval."""
import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from study import FIELDS, add_features, seasonal_prediction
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
    if approval != APPROVAL:
        raise PermissionError("Explicit protocol approval required.")
    spec = protocol()
    versions = check_versions(spec)
    output = Path(output)
    if output.exists():
        raise FileExistsError("Final evaluation directory already exists; inspect the prior attempt.")
    # Reproduce development evidence before reserving the final output directory.
    validation_check = preflight(source)
    development, test = read_snapshot(source, spec)
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"], text=True).strip():
        raise ValueError("Tracked repository changes must be committed before final evaluation.")
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"status": "started", "protocol": spec, "protocol_sha256": digest(PROTOCOL_PATH),
                "source_sha256": digest(source), "git_commit": commit,
                "versions": {**versions, "python": platform.python_version(), "joblib": joblib.__version__, "matplotlib": matplotlib.__version__},
                "validation_preflight": validation_check, "operator_approval": approval,
                "test_used": False}
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    model = fit_candidate(development, spec)
    test = add_features(test)
    features = spec["features"]
    if not np.isfinite(test[features + ["do"]].to_numpy()).all():
        raise ValueError("Nonfinite held-out measurements.")
    path = output / "hist_gradient_boosting_final.joblib"
    joblib.dump(model, path, compress=3)
    manifest.update({"model_sha256": digest(path), "test_used": True, "status": "evaluating"})
    manifest_path.write_text(json.dumps(manifest, indent=2))
    with threadpool_limits(limits=2):
        prediction = model.predict(test[features])
        np.testing.assert_allclose(joblib.load(path).predict(test[features]), prediction, atol=1e-10, rtol=1e-10)
    reference = seasonal_prediction(development, test)
    monthly_medians = development.groupby(development.timestamp.dt.month).do.median()
    (output / "seasonal_median.json").write_text(json.dumps({"monthly_median": {str(k): float(v) for k,v in monthly_medians.items()}, "fallback": float(development.do.median())}, indent=2))
    actual = test.do.to_numpy()
    candidates = {"hgb8": prediction, "seasonal_median": reference}
    overall = pd.DataFrame([{"model": name, **scores(actual, pred)} for name,pred in candidates.items()])
    overall.to_csv(output / "test_metrics.csv", index=False)
    months = test.timestamp.dt.month.to_numpy()
    monthly = pd.DataFrame([{"model": name, "month": int(month), **scores(actual[months == month], pred[months == month])}
                            for name,pred in candidates.items() for month in sorted(set(months))])
    monthly.to_csv(output / "test_monthly_errors.csv", index=False)
    pd.DataFrame({"timestamp": test.timestamp, "observed_do": actual, "hgb8_prediction": prediction,
                  "seasonal_prediction": reference}).to_csv(output / "test_predictions.csv", index=False)

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(output / name, dpi=220, bbox_inches="tight")
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(6,5))
    ax.scatter(actual, prediction, s=6, alpha=.25)
    lo, hi = min(actual.min(),prediction.min()),max(actual.max(),prediction.max())
    ax.plot([lo,hi],[lo,hi],"--",color="gray")
    ax.set(xlabel="Observed DO (mg/L)", ylabel="Predicted DO (mg/L)", title="Held-out 2025 — HGB (8 features)")
    save(fig,"observed_predicted.png")
    fig, ax = plt.subplots(figsize=(7,4))
    ax.hist(actual-prediction,bins=40)
    ax.axvline(0,ls="--",color="gray")
    ax.set(xlabel="Observed minus predicted DO (mg/L)",ylabel="Count",title="Held-out 2025 residuals")
    save(fig,"residuals.png")
    fig, ax = plt.subplots(figsize=(8,4))
    for name, group in monthly.groupby("model"):
        ax.plot(group.month,group.rmse,marker="o",label=name)
    ax.set(xlabel="Month",ylabel="RMSE (mg/L)",xticks=range(1,13),title="Held-out 2025 monthly RMSE")
    ax.legend()
    save(fig,"monthly_rmse.png")
    fig, ax = plt.subplots(figsize=(6,4))
    ax.bar(overall.model,overall.rmse)
    ax.set(ylabel="RMSE (mg/L)",title="Held-out 2025 comparison")
    save(fig,"model_rmse.png")
    manifest.update({"status":"completed","train_rows":len(development),"test_rows":len(test),
                     "artifacts":{f.name:digest(f) for f in sorted(output.iterdir()) if f.is_file() and f != manifest_path}})
    manifest_path.write_text(json.dumps(manifest,indent=2))
    return overall


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--preflight", action="store_true")
    args = p.parse_args()
    if args.preflight:
        print(json.dumps(preflight(args.csv),indent=2))
    else:
        if args.output is None:
            p.error("--output is required for final evaluation")
        print(evaluate(args.csv,args.output,input(f"Type {APPROVAL}: ").strip()))
