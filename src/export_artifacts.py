"""Export reproducible development models and 2024 validation diagnostics."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits

from study import MODEL_FEATURES, metrics, seasonal_prediction, eda
from tune import make_model

LABELS = {
    "hist_gradient_boosting": "Histogram Gradient Boosting",
    "random_forest": "Random Forest",
    "ridge": "Ridge",
    "seasonal_median": "Seasonal median",
}


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def export_validation(parts, output, source, repo):
    """Refit selected settings through 2023 and verify their saved 2024 metrics."""
    _, _, development, validation = parts
    output, repo = Path(output), Path(repo)
    meta = json.loads((output / "metadata.json").read_text())
    if meta["test_used"] or development.timestamp.dt.year.max() > 2023 or set(validation.timestamp.dt.year) != {2024}:
        raise ValueError("Only development and 2024 validation data are permitted.")
    if meta["sha256"] != digest(source):
        raise ValueError("Input checksum differs from the training run.")
    versions = {"sklearn": sklearn.__version__, "pandas": pd.__version__, "numpy": np.__version__, "python": sys.version}
    if any(meta.get(k) != v for k, v in versions.items()):
        raise ValueError("Use the original training environment to reproduce the run.")
    for module in ("src/study.py", "src/tune.py"):
        old = subprocess.check_output(["git", "-C", str(repo), "show", f"{meta['git_commit']}:{module}"])
        if old != (repo / module).read_bytes():
            raise ValueError(f"Training implementation changed: {module}")
    scores = pd.read_csv(output / "tuned_validation_2024.csv")
    if set(scores.model) != set(LABELS) or scores.model.duplicated().any():
        raise ValueError("Expected three trained models and the seasonal reference.")
    scores = scores.set_index("model")
    if output.parent.name == "metrics":
        models_dir = output.parent.parent / "models" / output.name
        figures_dir = output.parent.parent / "figures" / output.name
    else:
        models_dir, figures_dir = output / "models", output / "figures"
    for folder in (models_dir, figures_dir):
        folder.mkdir(parents=True, exist_ok=True)
    actual = validation.do.to_numpy()
    preds = {"seasonal_median": seasonal_prediction(development, validation)}
    fitted = {}
    with threadpool_limits(limits=2):
        for family in ("ridge", "hist_gradient_boosting", "random_forest"):
            params = json.loads(scores.loc[family, "params"])
            print("Refitting", family, params, flush=True)
            model = make_model(family, params)
            model.fit(development[MODEL_FEATURES], development.do)
            preds[family] = model.predict(validation[MODEL_FEATURES])
            fitted[family] = model

    rows = []
    for family, predicted in preds.items():
        observed = metrics(actual, predicted)
        for key in ("mae", "rmse", "r2", "low_do_recall", "low_do_precision", "actual_low_do", "predicted_low_do", "n"):
            expected = scores.loc[family, key]
            value = observed[key]
            if pd.isna(expected) and value is None:
                continue
            if value is None or not np.isclose(value, expected, rtol=1e-7, atol=1e-9):
                raise ValueError(f"Reproduction mismatch: {family} {key}: {value} vs {expected}")
        rows.append({"model": family, **observed})
    verified = pd.DataFrame(rows).sort_values("rmse")
    verified.to_csv(output / "verified_validation_2024.csv", index=False)

    for family, model in fitted.items():
        path = models_dir / f"{family}.joblib"
        joblib.dump(model, path, compress=3)
        restored = joblib.load(path)  # Only load artifacts created by this run.
        np.testing.assert_allclose(restored.predict(validation[MODEL_FEATURES]), preds[family], rtol=1e-9, atol=1e-9)
    seasonal = development.groupby(development.timestamp.dt.month).do.median()
    (models_dir / "seasonal_median.json").write_text(json.dumps({"monthly_median": {str(k): float(v) for k, v in seasonal.items()}, "fallback": float(development.do.median())}, indent=2))

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(figures_dir / name, dpi=220, bbox_inches="tight")
        plt.close(fig)

    for key, title in [("rmse", "RMSE (mg/L)"), ("low_do_recall", "Low-DO recall (%)")]:
        order = verified.sort_values(key, ascending=(key == "low_do_recall"))
        fig, ax = plt.subplots(figsize=(8, 4))
        values = order[key] * (100 if key == "low_do_recall" else 1)
        bars = ax.barh(order.model.map(LABELS), values)
        ax.bar_label(bars, fmt="%.3f" if key == "rmse" else "%.1f")
        ax.set(xlabel=title, title="2024 validation")
        ax.margins(x=.15)
        save(fig, f"model_{key}.png")

    candidates = [name for name in verified.model if name in fitted]
    best = candidates[0]
    for family in candidates:
        prediction = preds[family]
        residual = actual - prediction
        lo, hi = min(actual.min(), prediction.min()), max(actual.max(), prediction.max())
        fig, ax = plt.subplots(figsize=(6, 5))
        ax.scatter(actual, prediction, s=7, alpha=.2)
        ax.plot([lo, hi], [lo, hi], "--", color="gray")
        ax.set(xlabel="Observed DO (mg/L)", ylabel="Predicted DO (mg/L)", title=LABELS[family] + " — 2024")
        save(fig, f"{family}_observed_predicted.png")
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.hist(residual, bins=40)
        ax.axvline(0, color="gray", linestyle="--")
        ax.set(xlabel="Observed minus predicted DO (mg/L)", ylabel="Count", title=LABELS[family] + " — residuals")
        save(fig, f"{family}_residuals.png")

    monthly = []
    for family, prediction in preds.items():
        frame = pd.DataFrame({"month": validation.timestamp.dt.month.to_numpy(), "actual": actual, "predicted": prediction})
        for month, group in frame.groupby("month"):
            monthly.append({"model": family, "month": int(month), **metrics(group.actual, group.predicted)})
    monthly = pd.DataFrame(monthly)
    monthly.to_csv(output / "validation_monthly_errors.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 4))
    for family, group in monthly.groupby("model"):
        ax.plot(group.month, group.rmse, marker="o", label=LABELS[family])
    ax.set(xlabel="Month", ylabel="RMSE (mg/L)", xticks=range(1, 13), title="Monthly errors — 2024 validation")
    ax.legend(fontsize=8)
    save(fig, "monthly_rmse.png")

    # Training-only descriptive plots. No held-out values are used.
    eda_dir = figures_dir / "eda"
    eda_dir.mkdir(exist_ok=True)
    eda(development, eda_dir)
    manifest = {
        "source_sha256": meta["sha256"],
        "training_git_commit": meta["git_commit"],
        "export_git_commit": subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip(),
        "versions": {**versions, "joblib": joblib.__version__},
        "features": MODEL_FEATURES,
        "fit_through": 2023,
        "validation_year": 2024,
        "test_used": False,
        "provisional_rmse_leader": best,
        "model_parameters": {family: json.loads(scores.loc[family, "params"]) for family in fitted},
        "model_sha256": {path.name: digest(path) for path in models_dir.iterdir() if path.suffix in {".joblib", ".json"} and path.name != "manifest.json"},
    }
    (models_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print("Models:", models_dir)
    print("Figures:", figures_dir)
    print("Metrics:", output)
    return verified, models_dir, figures_dir
