"""Small chronological hyperparameter search, with 2025 excluded."""
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from study import FEATURES, MODEL_FEATURES, add_features, metrics

CANDIDATES = {
    "ridge": [{"alpha": a} for a in (1.0, 100.0, 1000.0)],
    "hist_gradient_boosting": [
        {"max_iter": 150, "max_leaf_nodes": 31, "learning_rate": 0.1},
        {"max_iter": 250, "max_leaf_nodes": 31, "learning_rate": 0.05},
        {"max_iter": 150, "max_leaf_nodes": 63, "learning_rate": 0.1},
    ],
    "random_forest": [
        {"n_estimators": 100, "max_depth": 16, "min_samples_leaf": 5},
        {"n_estimators": 100, "max_depth": 12, "min_samples_leaf": 10},
    ],
}


def development_splits(csv):
    df = pd.read_csv(csv, parse_dates=["timestamp"])
    # The held-out year is removed before feature creation or scoring.
    df = df.loc[df.timestamp.dt.year.between(2003, 2024)].copy()
    if df[FEATURES + ["do"]].isna().any().any() or df.timestamp.dt.floor("h").duplicated().any():
        raise ValueError("Expected complete hourly observations; run preparation first.")
    df = add_features(df)
    years = df.timestamp.dt.year
    parts = (df.loc[years <= 2022], df.loc[years == 2023],
             df.loc[years <= 2023], df.loc[years == 2024])
    if any(p.empty for p in parts):
        raise ValueError("Need pre-2023, 2023 and 2024 data.")
    return parts


def make_model(family, params):
    if family == "ridge":
        return make_pipeline(StandardScaler(), Ridge(**params))
    if family == "hist_gradient_boosting":
        return HistGradientBoostingRegressor(**params, early_stopping=False, random_state=42)
    if family == "random_forest":
        return RandomForestRegressor(**params, n_jobs=2, random_state=42)
    raise ValueError(f"Unknown model: {family}")


def tune_family(family, parts, output):
    fit, tuning, development, validation = parts
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    trials = []
    with threadpool_limits(limits=2):
        for params in CANDIDATES[family]:
            start = time.perf_counter()
            model = make_model(family, params)
            model.fit(fit[MODEL_FEATURES], fit.do)
            prediction = model.predict(tuning[MODEL_FEATURES])
            row = {"model": family, "params": json.dumps(params, sort_keys=True),
                   **metrics(tuning.do, prediction), "seconds": time.perf_counter()-start}
            trials.append(row)
            pd.DataFrame(trials).to_csv(out/f"{family}_tuning_2023.csv", index=False)
            print(row, flush=True)
        best = min(trials, key=lambda x: x["rmse"])
        model = make_model(family, json.loads(best["params"]))
        model.fit(development[MODEL_FEATURES], development.do)
        prediction = model.predict(validation[MODEL_FEATURES])
        row = {"model": family, "params": best["params"], **metrics(validation.do, prediction)}
        pd.DataFrame([row]).to_csv(out/f"{family}_validation_2024.csv", index=False)
    return row
