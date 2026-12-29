"""Retrospective expanding-window HGB feature sensitivity, through 2024 only."""
import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from sensitivity import FEATURES, PARAMS, scores
from study import add_features

SNAPSHOT = "a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154"
YEARS = tuple(range(2015, 2025))
FEATURE_SETS = {"HGB8": [f for f in FEATURES if f != "turbidity"], "HGB9": FEATURES}
MEASURED = FEATURES[:5] + ["do"]


def development_rows(frame):
    """Exclude held-out years before checking or computing measured features."""
    df = frame.loc[frame.timestamp.dt.year.between(2003, 2024)].copy()
    if (df.empty or not np.isfinite(df[MEASURED].to_numpy()).all()
            or df.timestamp.dt.floor("h").duplicated().any()
            or not df.timestamp.is_monotonic_increasing):
        raise ValueError("Expected sorted, finite, unique complete-case development hours.")
    return add_features(df)


def load_development(path):
    with Path(path).open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != SNAPSHOT:
        raise ValueError("Input does not match the original hourly snapshot.")
    df = development_rows(pd.read_csv(path, parse_dates=["timestamp"]))
    if len(df) != 165226 or set(df.timestamp.dt.year) != set(range(2003, 2025)):
        raise ValueError("Unexpected development coverage.")
    return df


def annual_fold(df, year):
    if year not in YEARS or not df.timestamp.dt.year.between(2003, 2024).all():
        raise ValueError("Only prespecified development folds are permitted.")
    train = df.loc[df.timestamp.dt.year < year]
    val = df.loc[df.timestamp.dt.year == year]
    if train.empty or val.empty:
        raise ValueError("Training and validation must both be nonempty.")
    return train, val


def metrics(actual, predicted):
    result = scores(actual, predicted)
    tp = result["true_positive"]
    fp = result["predicted_low_do"] - tp
    fn = result["actual_low_do"] - tp
    result.update(false_positive=fp, false_negative=fn,
                  true_negative=result["n"] - tp - fp - fn,
                  low_do_f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None)
    return result


def paired_difference(a, b):
    """HGB8 minus HGB9; negative RMSE is favorable to HGB8."""
    return {key: a[key] - b[key] if a[key] is not None and b[key] is not None else None
            for key in ("rmse", "mae", "r2", "low_do_precision", "low_do_recall")}


def describe(values):
    v = np.asarray([x for x in values if x is not None], dtype=float)
    if len(v) == 0:
        return {"n": 0, "mean": None, "sd": None, "min": None, "max": None}
    return {"n": len(v), "mean": float(v.mean()),
            "sd": float(v.std(ddof=1)) if len(v) > 1 else None,
            "min": float(v.min()), "max": float(v.max())}


def evaluate(df):
    folds, actuals = [], []
    predictions = {name: [] for name in FEATURE_SETS}
    with threadpool_limits(limits=2):
        for year in YEARS:
            train, val = annual_fold(df, year)
            actual = val.do.to_numpy()
            actuals.append(actual)
            fold = {"year": year, "train_start": 2003, "train_end": year - 1,
                    "train_n": len(train), "validation_n": len(val), "models": {}}
            for name, features in FEATURE_SETS.items():
                model = HistGradientBoostingRegressor(**PARAMS)
                model.fit(train[features], train.do)
                pred = model.predict(val[features])
                predictions[name].append(pred)
                fold["models"][name] = metrics(actual, pred)
            fold["difference_HGB8_minus_HGB9"] = paired_difference(
                fold["models"]["HGB8"], fold["models"]["HGB9"])
            folds.append(fold)
            print(year, {k: round(v["rmse"], 6) for k, v in fold["models"].items()}, flush=True)
    pooled = {name: metrics(np.concatenate(actuals), np.concatenate(pred))
              for name, pred in predictions.items()}
    diff = [f["difference_HGB8_minus_HGB9"] for f in folds]
    summary = {key: describe([d[key] for d in diff]) for key in diff[0]}
    annual = {name: {key: describe([f["models"][name][key] for f in folds])
                     for key in diff[0]} for name in FEATURE_SETS}
    return {
        "analysis": "retrospective_development_sensitivity",
        "input_sha256": SNAPSHOT, "development_rows": len(df),
        "test_used": False, "validation_years": list(YEARS), "parameters": PARAMS,
        "feature_sets": FEATURE_SETS, "low_do_threshold_mg_L": 5,
        "threshold_rule": "actual < 5 and predicted < 5 (strict, separately)",
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "pandas": pd.__version__, "scikit_learn": sklearn.__version__},
        "folds": folds, "pooled": pooled, "pooled_difference_HGB8_minus_HGB9":
        paired_difference(pooled["HGB8"], pooled["HGB9"]),
        "annual_metric_summary": annual, "annual_paired_difference_summary": summary,
        "HGB8_lower_rmse_years": sum(d["rmse"] < 0 for d in diff),
        "HGB8_higher_rmse_years": sum(d["rmse"] > 0 for d in diff),
        "HGB8_higher_recall_years": sum(d["low_do_recall"] is not None and d["low_do_recall"] > 0 for d in diff),
        "HGB8_lower_recall_years": sum(d["low_do_recall"] is not None and d["low_do_recall"] < 0 for d in diff),
    }


def verify_2024(result):
    for name, rmse, tp in [("HGB8", .741604, 378), ("HGB9", .751244, 399)]:
        m = result["folds"][-1]["models"][name]
        if (abs(m["rmse"] - rmse) > 1e-6 or m["true_positive"] != tp
                or m["actual_low_do"] != 851 or m["n"] != 7835):
            raise ValueError(f"2024 reference comparison not reproduced for {name}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = evaluate(load_development(args.csv))
    verify_2024(result)
    result["reference_2024_reproduced"] = True
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
