"""Prespecified HGB(8) hyperparameter search on chronological development folds."""
import argparse
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from paired_year_analysis import (
    SNAPSHOT, FEATURE_SETS, annual_fold, load_development, metrics, verify_2024,
)

BASE_COMMIT = "cc1c79846e6d5bb3371c1b51f7007c26249cf1fe"
TUNING_YEARS = (2021, 2022, 2023)
COMPARISON_YEAR = 2024
KEYS = ("learning_rate", "max_iter", "max_leaf_nodes", "min_samples_leaf",
        "l2_regularization", "max_depth")
GRID = (
    (.1, 150, 63, 20, 0, None),
    (.05, 300, 63, 20, 0, None),
    (.15, 100, 63, 20, 0, None),
    (.05, 200, 31, 20, 0, None),
    (.1, 250, 31, 20, 0, None),
    (.1, 200, 127, 20, 0, None),
    (.05, 300, 127, 40, .1, None),
    (.1, 150, 63, 40, 1, None),
    (.1, 150, 63, 10, 0, None),
    (.1, 150, 63, 80, 0, None),
    (.1, 150, 63, 20, 1, None),
    (.1, 150, 63, 20, 10, None),
    (.1, 200, 63, 20, 0, 5),
    (.05, 300, 63, 20, 1, 8),
    (.1, 200, 31, 40, 1, 6),
    (.05, 400, 127, 10, .1, 10),
)
FIXED = dict(loss="squared_error", early_stopping=False, random_state=42, max_bins=255)


def configurations():
    return [dict(id=i, params=dict(zip(KEYS, row)) | FIXED)
            for i, row in enumerate(GRID)]


def fit_score(train, val, features, params):
    if train.timestamp.max() >= val.timestamp.min() or val.timestamp.dt.year.max() > 2024:
        raise ValueError("Non-chronological or held-out evaluation.")
    model = HistGradientBoostingRegressor(**params)
    model.fit(train[features], train.do)
    return metrics(val.do, model.predict(val[features]))


def rank_trials(trials):
    for trial in trials:
        if tuple(f["year"] for f in trial["folds"]) != TUNING_YEARS:
            raise ValueError("Tuning requires exactly the prespecified years.")
        trial["mean_annual_rmse"] = float(np.mean([f["metrics"]["rmse"] for f in trial["folds"]]))
    return sorted(trials, key=lambda t: (t["mean_annual_rmse"], t["id"]))


def recommendation(winner, baseline, comparison):
    selected, original = comparison["selected_HGB8"], comparison["inherited_HGB8"]
    return ("development_candidate_only" if
            winner["mean_annual_rmse"] < baseline["mean_annual_rmse"]
            and selected["rmse"] < original["rmse"]
            and selected["low_do_recall"] is not None
            and original["low_do_recall"] is not None
            and selected["low_do_recall"] >= original["low_do_recall"]
            else "retain_inherited_HGB8")


def run(df):
    trials = configurations()
    folds = []
    with threadpool_limits(limits=2):
        for year in TUNING_YEARS:
            train, val = annual_fold(df, year)
            fold = dict(year=year, train_start=2003, train_end=year-1,
                        train_n=len(train), validation_n=len(val))
            folds.append(fold)
            for t in trials:
                m = fit_score(train, val, FEATURE_SETS["HGB8"], t["params"])
                t.setdefault("folds", []).append(fold | {"metrics": m})
                print(year, t["id"], round(m["rmse"], 6), flush=True)
            fold["inherited_HGB9"] = fit_score(train, val, FEATURE_SETS["HGB9"], trials[0]["params"])
        ranked = rank_trials(trials)
        winner, baseline = ranked[0], trials[0]
        print("Selected", winner["id"], winner["mean_annual_rmse"], flush=True)
        train, val = annual_fold(df, COMPARISON_YEAR)
        compare = {}
        for label, name, params in (
            ("inherited_HGB8", "HGB8", baseline["params"]),
            ("inherited_HGB9", "HGB9", baseline["params"]),
            ("selected_HGB8", "HGB8", winner["params"]),
        ):
            compare[label] = fit_score(train, val, FEATURE_SETS[name], params)
            print(label, compare[label], flush=True)
    verify_2024({"folds": [{"models": {"HGB8": compare["inherited_HGB8"],
                                       "HGB9": compare["inherited_HGB9"]}}]})
    return dict(analysis="development_only_hgb8_independent_tuning",
                base_commit=BASE_COMMIT, input_sha256=SNAPSHOT,
                development_rows=len(df), test_used=False, tuning_years=list(TUNING_YEARS),
                comparison_year=COMPARISON_YEAR, search_budget=len(trials),
                selection_rule="minimum equal-year mean annual RMSE, ties by configuration ID",
                threads=2, low_do_threshold=5, low_do_rule="strict actual and predicted < 5",
                versions=dict(python=platform.python_version(), numpy=np.__version__,
                              pandas=pd.__version__, scikit_learn=sklearn.__version__),
                feature_sets=FEATURE_SETS, tuning_folds=folds, ranked_trials=ranked,
                winner_id=winner["id"], comparison_2024=dict(train_start=2003, train_end=2023,
                    train_n=len(train), validation_n=len(val), models=compare),
                baseline_references_reproduced=True,
                recommendation=recommendation(winner, baseline, compare),
                frozen_protocol_changed=False)


def render(result, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams["svg.hashsalt"] = "issue25-hgb8"
    ranked = result["ranked_trials"]
    labels = [f"C{t['id']:02d}" for t in ranked]
    values = [t["mean_annual_rmse"] for t in ranked]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 6), gridspec_kw={"width_ratios": [1.4, 1]})
    a.scatter(values, labels, c=["#0072b2" if t["id"] == 0 else "#d55e00" if t["id"] == result["winner_id"] else "#777777" for t in ranked])
    a.invert_yaxis()
    a.set(xlabel="Mean annual RMSE (mg/L)", title="2021–2023 tuning: all 16 configurations")
    a.grid(axis="x", alpha=.25)
    models = result["comparison_2024"]["models"]
    names = ["Inherited HGB(8)", "Inherited HGB(9)", "Selected HGB(8)"]
    for name, (label, m), color, marker in zip(names, models.items(),
            ["#0072b2", "#009e73", "#d55e00"], ["o", "^", "s"]):
        b.scatter(m["low_do_recall"]*100, m["rmse"], label=name, color=color, marker=marker, s=75)
    b.set(xlabel="Low-DO recall (%)", ylabel="RMSE (mg/L)", title="2024 paired development comparison")
    b.grid(alpha=.25)
    b.legend(loc="best", fontsize=9)
    fig.tight_layout()
    fig.savefig(output, metadata={"Date": None})
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--figure", type=Path, required=True)
    args = p.parse_args()
    result = run(load_development(args.csv))
    with args.output.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    render(result, args.figure)


if __name__ == "__main__":
    main()
