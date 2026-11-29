"""Reproducible Jug Bay dissolved oxygen study."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["temperature", "salinity", "ph", "turbidity", "depth"]
TARGET = "do"
FIELDS = ["timestamp", *FEATURES, TARGET]
MODEL_FEATURES = FEATURES + ["season_sin", "season_cos", "hour_sin", "hour_cos"]
THRESHOLD = 5.0
SEED = 42


def prepare(path, mapping, station_column=None):
    """Map the provider's actual CSV headers to canonical names; never guess units."""
    if set(mapping) != set(FIELDS) or len(set(mapping.values())) != len(FIELDS):
        raise ValueError("Map each required field to a distinct CSV column.")
    raw = pd.read_csv(path, low_memory=False)
    counts = {"raw_rows": len(raw)}
    if station_column is not None:
        if station_column not in raw:
            raise ValueError("Station column not found.")
        raw = raw.loc[raw[station_column].astype(str).str.strip().str.upper().isin(["JUG", "PATUXENT RIVER - JUG BAY"])]
    counts["station_rows"] = len(raw)
    missing_headers = set(mapping.values()) - set(raw.columns)
    if missing_headers:
        raise ValueError(f"CSV columns not found: {sorted(missing_headers)}")
    df = raw[list(mapping.values())].rename(columns={v: k for k, v in mapping.items()})
    df["timestamp"] = pd.to_datetime(df["timestamp"], format="mixed", errors="coerce")
    counts["invalid_timestamp"] = int(df.timestamp.isna().sum())
    if not pd.api.types.is_datetime64_any_dtype(df.timestamp):
        raise ValueError("Use one consistent timestamp format/time zone in the export.")
    df = df.loc[df.timestamp.between("2003-01-01", "2025-12-31 23:59:59")].copy()
    counts["in_date_range"] = len(df)
    for name in FEATURES + [TARGET]:
        df[name] = pd.to_numeric(df[name], errors="coerce").replace([np.inf, -np.inf], np.nan)
    counts["missing_by_field"] = df[FEATURES + [TARGET]].isna().sum().to_dict()
    counts["exact_duplicates"] = int(df.duplicated().sum())
    df = df.drop_duplicates()
    # A repeated timestamp with different values cannot be resolved without metadata.
    conflicting = df.timestamp.duplicated(keep=False)
    counts["conflicting_timestamp_rows"] = int(conflicting.sum())
    df = df.loc[~conflicting].dropna(subset=FEATURES + [TARGET]).copy()
    # Conservative admissibility rules, not a substitute for provider quality flags.
    bad = (
        (df[TARGET] < 0) | (df.salinity < 0) | (df.depth < 0)
        | (df.turbidity < 0) | ~df.ph.between(0, 14)
    )
    counts["inadmissible_rows"] = int(bad.sum())
    df = df.loc[~bad].sort_values("timestamp").reset_index(drop=True)
    if df.empty:
        raise ValueError("No admissible complete observations. Check the source and mapping.")
    counts["complete_admissible_rows"] = len(df)
    counts["training_raw_low_do_fraction"] = float(
        (df.loc[df.timestamp.dt.year <= 2023, TARGET] < THRESHOLD).mean()
    ) if (df.timestamp.dt.year <= 2023).any() else None
    df["hour_bucket"] = df.timestamp.dt.floor("h")
    hourly = df.drop_duplicates("hour_bucket").drop(columns="hour_bucket").copy()
    counts["hourly_rows"] = len(hourly)
    training_hourly = hourly.loc[hourly.timestamp.dt.year <= 2023, TARGET]
    counts["training_hourly_low_do_fraction"] = float((training_hourly < THRESHOLD).mean()) if len(training_hourly) else None
    counts["rows_by_year"] = {str(k): int(v) for k, v in hourly.timestamp.dt.year.value_counts().sort_index().items()}
    return hourly.reset_index(drop=True), counts


def add_features(df):
    df = df.copy()
    t = df.timestamp.dt
    day = t.dayofyear - 1 + (t.hour + t.minute / 60) / 24
    hour = t.hour + t.minute / 60
    for name, value, period in [("season", day, 365.25), ("hour", hour, 24)]:
        df[f"{name}_sin"] = np.sin(2 * np.pi * value / period)
        df[f"{name}_cos"] = np.cos(2 * np.pi * value / period)
    return df


def split(df):
    year = df.timestamp.dt.year
    parts = (df.loc[year <= 2023], df.loc[year == 2024], df.loc[year == 2025])
    if any(part.empty for part in parts):
        raise ValueError("The export must contain training, 2024 validation and 2025 test observations.")
    return parts


def eda(train, out):
    cols = FEATURES + [TARGET]
    train[cols].describe().T.to_csv(out / "training_summary.csv")
    corr = train[cols].corr()
    corr.to_csv(out / "training_correlations.csv")
    train[cols].hist(bins=35, figsize=(10, 7))
    plt.tight_layout()
    plt.savefig(out / "distributions.png", dpi=160)
    plt.close()
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.heatmap(corr, annot=True, fmt=".2f", vmin=-1, vmax=1, cmap="coolwarm", ax=ax)
    fig.tight_layout()
    fig.savefig(out / "correlation.png", dpi=160)
    plt.close(fig)
    sample = train.sample(min(len(train), 8000), random_state=SEED)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.scatter(sample.temperature, sample[TARGET], s=5, alpha=.25)
    ax.set(xlabel="Water temperature (°C)", ylabel="DO (mg/L)")
    fig.tight_layout()
    fig.savefig(out / "temperature_do.png", dpi=160)
    plt.close(fig)
    monthly = train.groupby(train.timestamp.dt.month)[TARGET].agg(["median", "count"])
    monthly.to_csv(out / "monthly_do.csv")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(monthly.index, monthly["median"], marker="o")
    ax.axhline(THRESHOLD, linestyle="--", color="gray")
    ax.set(xlabel="Month", ylabel="Median DO (mg/L)", xticks=range(1, 13))
    fig.tight_layout()
    fig.savefig(out / "monthly_do.png", dpi=160)
    plt.close(fig)


def seasonal_prediction(train, other):
    med = train.groupby(train.timestamp.dt.month)[TARGET].median()
    return other.timestamp.dt.month.map(med).fillna(train[TARGET].median()).to_numpy()


def metrics(actual, predicted):
    actual, predicted = np.asarray(actual), np.asarray(predicted)
    low, alerted = actual < THRESHOLD, predicted < THRESHOLD
    tp = int((low & alerted).sum())
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)) if len(actual) > 1 and np.ptp(actual) > 0 else None,
        "low_do_recall": tp / int(low.sum()) if low.any() else None,
        "low_do_precision": tp / int(alerted.sum()) if alerted.any() else None,
        "actual_low_do": int(low.sum()),
        "predicted_low_do": int(alerted.sum()),
        "n": len(actual),
    }


def models():
    return {
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
        "random_forest": RandomForestRegressor(n_estimators=100, max_depth=16, min_samples_leaf=5, n_jobs=2, random_state=SEED),
        "hist_gradient_boosting": HistGradientBoostingRegressor(max_iter=150, max_leaf_nodes=31, early_stopping=False, random_state=SEED),
    }


def experiment(df, out, evaluate_test=False):
    train, validation, test = split(add_features(df))
    eda(train, out)
    predictions = {"seasonal_median": seasonal_prediction(train, validation)}
    candidates = models()
    for name, model in candidates.items():
        model.fit(train[MODEL_FEATURES], train[TARGET])
        predictions[name] = model.predict(validation[MODEL_FEATURES])
    validation_scores = {k: metrics(validation[TARGET], v) for k, v in predictions.items()}
    pd.DataFrame(validation_scores).T.to_csv(out / "validation_metrics.csv")
    chosen = min(candidates, key=lambda name: validation_scores[name]["rmse"])
    result = {"selected_model": chosen, "train_rows": len(train), "validation_rows": len(validation), "test_rows": len(test)}
    (out / "selection.json").write_text(json.dumps(result, indent=2))
    if evaluate_test:
        development = pd.concat([train, validation])
        # Refit the locked choice only after team approval of validation results.
        model = models()[chosen]
        model.fit(development[MODEL_FEATURES], development[TARGET])
        pred = model.predict(test[MODEL_FEATURES])
        ref = seasonal_prediction(development, test)
        pd.DataFrame({chosen: metrics(test[TARGET], pred), "seasonal_median": metrics(test[TARGET], ref)}).T.to_csv(out / "test_metrics.csv")
        details = test[["timestamp", TARGET]].copy()
        details["prediction"] = pred
        details["seasonal_reference"] = ref
        details.to_csv(out / "test_predictions.csv", index=False)
        seasonal = []
        for month, group in details.groupby(details.timestamp.dt.month):
            seasonal.append({"month": int(month), **metrics(group[TARGET], group.prediction)})
        pd.DataFrame(seasonal).to_csv(out / "test_monthly_errors.csv", index=False)
    return result


def run(path, mapping, output, station_column=None, evaluate_test=False):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    df, audit = prepare(path, mapping, station_column)
    (out / "data_audit.json").write_text(json.dumps(audit, indent=2))
    df.to_csv(out / "hourly_data.csv", index=False)
    return experiment(df, out, evaluate_test)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--mapping", type=Path, required=True, help="JSON mapping of canonical fields to source headers")
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    parser.add_argument("--station-column")
    parser.add_argument("--test", action="store_true", help="Evaluate held-out 2025 only after model selection is approved")
    args = parser.parse_args()
    print(run(args.csv, json.loads(args.mapping.read_text()), args.output, args.station_column, args.test))
