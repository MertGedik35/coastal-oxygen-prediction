"""Grouped marginal permutation importance on development holdouts only."""
import argparse
import json
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from paired_year_analysis import (
    FEATURE_SETS, PARAMS, SNAPSHOT, YEARS, annual_fold, load_development, describe,
)

FEATURES = FEATURE_SETS["HGB8"]
GROUPS = {
    "temperature": ["temperature"], "salinity": ["salinity"], "ph": ["ph"],
    "depth": ["depth"], "season": ["season_sin", "season_cos"],
    "hour": ["hour_sin", "hour_cos"],
}
REPEATS = 20
SEED = 42


def permute_group(frame, columns, order):
    """One shared row permutation preserves within-group feature relationships."""
    if len(order) != len(frame) or not np.array_equal(np.sort(order), np.arange(len(frame))):
        raise ValueError("Expected a permutation of validation row positions.")
    changed = frame.copy()
    changed.loc[:, columns] = frame[columns].to_numpy()[order]
    return changed


def mse(actual, predicted):
    return float(np.mean((np.asarray(actual) - np.asarray(predicted)) ** 2))


def evaluate(df):
    folds = []
    with threadpool_limits(limits=2):
        for year in YEARS:
            train, val = annual_fold(df, year)
            x, actual = val[FEATURES], val.do.to_numpy()
            model = HistGradientBoostingRegressor(**PARAMS).fit(train[FEATURES], train.do)
            intact = mse(actual, model.predict(x))
            baseline = float(np.sqrt(intact))
            results = {g: {"permuted_mse": [], "delta_rmse": []} for g in GROUPS}
            for repeat in range(REPEATS):
                order = np.random.default_rng(np.random.SeedSequence([SEED, year, repeat])).permutation(len(x))
                for group, columns in GROUPS.items():
                    changed = permute_group(x, columns, order)
                    error = mse(actual, model.predict(changed))
                    results[group]["permuted_mse"].append(error)
                    results[group]["delta_rmse"].append(float(np.sqrt(error) - baseline))
            for result in results.values():
                result["repeat_summary"] = describe(result["delta_rmse"])
            folds.append({"year": year, "train_end": year - 1, "train_n": len(train),
                          "validation_n": len(val), "baseline_mse": intact,
                          "baseline_rmse": baseline, "groups": results})
            print(year, round(baseline, 6), flush=True)
    return folds


def aggregate(folds):
    n = sum(f["validation_n"] for f in folds)
    baseline = float(np.sqrt(sum(f["validation_n"] * f["baseline_mse"] for f in folds) / n))
    pooled = {}
    for group in GROUPS:
        delta = [float(np.sqrt(sum(f["validation_n"] * f["groups"][group]["permuted_mse"][r]
                                   for f in folds) / n) - baseline) for r in range(REPEATS)]
        pooled[group] = {
            "pooled_delta_rmse": delta, "repeat_summary": describe(delta),
            "annual_mean_delta_summary": describe([f["groups"][group]["repeat_summary"]["mean"] for f in folds]),
        }
    return {"n": n, "baseline_rmse": baseline, "groups": pooled,
            "ranking": sorted(pooled, key=lambda g: pooled[g]["repeat_summary"]["mean"], reverse=True)}


def verify_reference(folds, reference):
    if len(reference["folds"]) != len(folds):
        raise ValueError("Reference fold count mismatch.")
    for fold, old in zip(folds, reference["folds"]):
        if (fold["year"] != old["year"] or fold["train_n"] != old["train_n"]
                or fold["validation_n"] != old["validation_n"]
                or abs(fold["baseline_rmse"] - old["models"]["HGB8"]["rmse"]) > 1e-6):
            raise ValueError(f"Reference HGB8 baseline mismatch: {fold['year']}")


def render(result, path):
    groups = result["pooled"]["groups"]
    ranking = result["pooled"]["ranking"][::-1]
    mean = [groups[g]["repeat_summary"]["mean"] for g in ranking]
    sd = [groups[g]["repeat_summary"]["sd"] for g in ranking]
    labels = {"temperature": "Temperature", "salinity": "Salinity", "ph": "pH",
              "depth": "Sampling depth", "season": "Season (sin/cos)", "hour": "Hour (sin/cos)"}
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "jug-bay-permutation-v1",
                         "font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(8.2, 4.4), layout="constrained")
    ax.barh([labels[g] for g in ranking], mean, xerr=sd, color="#0072B2", capsize=3)
    ax.axvline(0, color="#626D78", lw=1)
    ax.set(xlabel="Increase in pooled RMSE (mg/L); mean ± repeat SD",
           title="Grouped permutation importance | development years 2015–2024")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=.25)
    ax.set_axisbelow(True)
    fig.savefig(path, metadata={"Date": None}, bbox_inches="tight")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("hourly", type=Path)
    p.add_argument("--reference", type=Path, default=Path("docs/results/paired-development-years.json"))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--figure", type=Path, required=True)
    args = p.parse_args()
    if args.output.exists() or args.figure.exists():
        raise FileExistsError("Use new output paths.")
    folds = evaluate(load_development(args.hourly))
    verify_reference(folds, json.loads(args.reference.read_text()))
    result = {"analysis": "development_grouped_marginal_permutation", "input_sha256": SNAPSHOT,
              "base_revision": "cc1c79846e6d5bb3371c1b51f7007c26249cf1fe",
              "test_used": False, "features": FEATURES, "groups": GROUPS, "parameters": PARAMS,
              "repeats": REPEATS, "seed": SEED, "validation_years": list(YEARS),
              "reference_baselines_verified": True,
              "versions": {"python": platform.python_version(), "numpy": np.__version__,
                           "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
                           "matplotlib": matplotlib.__version__},
              "folds": folds, "pooled": aggregate(folds)}
    with args.output.open("x") as stream:
        json.dump(result, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
    render(result, args.figure)


if __name__ == "__main__":
    main()
