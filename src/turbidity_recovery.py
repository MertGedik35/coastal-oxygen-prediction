"""Development-only sensitivity to removing turbidity eligibility from cleaning."""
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

from prevalence_analysis import RAW_SHA, HOURLY_SHA, MAPPING, FIELDS, digest
from paired_year_analysis import FEATURE_SETS, PARAMS, YEARS, annual_fold, metrics, describe
from study import add_features

CORE = ["temperature", "salinity", "ph", "depth", "do"]
FEATURES = FEATURE_SETS["HGB8"]


def eligible_rows(raw):
    """Input already isolated to development timestamps; preserve original rules."""
    if (not raw.timestamp.dt.year.between(2003, 2024).all()
            or raw.timestamp.isna().any() or raw.timestamp.duplicated().any()):
        raise ValueError("Require unique development timestamps.")
    raw = raw.sort_values("timestamp").copy()
    source_turbidity = raw.turbidity.copy()
    for field in FIELDS:
        raw[field] = pd.to_numeric(raw[field], errors="coerce")
    numeric = raw.turbidity
    valid_core = (np.isfinite(raw[CORE]).all(axis=1) & (raw.do >= 0) &
                  (raw.salinity >= 0) & (raw.depth >= 0) & raw.ph.between(0, 14))
    reason = pd.Series("valid", index=raw.index)
    reason.loc[source_turbidity.isna()] = "missing"
    reason.loc[source_turbidity.notna() & numeric.isna()] = "unparseable"
    reason.loc[np.isinf(numeric)] = "nonfinite"
    reason.loc[np.isfinite(numeric) & (numeric < 0)] = "negative"
    original = raw.loc[valid_core & reason.eq("valid")].copy()
    expanded = raw.loc[valid_core].copy()
    recovered = valid_core & ~reason.eq("valid")
    excluded = raw.loc[recovered, ["timestamp", "do"]].assign(reason=reason.loc[recovered])
    return original, expanded, excluded


def first_hour(frame):
    return frame.sort_values("timestamp").drop_duplicates(
        subset="timestamp").loc[lambda x: ~x.timestamp.dt.floor("h").duplicated()].reset_index(drop=True)


def load_inputs(raw_path, hourly_path):
    if digest(raw_path) != RAW_SHA or digest(hourly_path) != HOURLY_SHA:
        raise ValueError("Expected original raw and hourly snapshots.")
    raw = pd.read_csv(raw_path, usecols=list(MAPPING)+["Station", "Layer"], low_memory=False)
    raw["DateTime"] = pd.to_datetime(raw.DateTime, format="mixed", errors="raise")
    raw = raw.loc[raw.DateTime.dt.year.between(2003, 2024)].copy()
    if not raw.Station.eq("Patuxent River - Jug Bay").all() or not raw.Layer.eq("BS").all():
        raise ValueError("Unexpected station or layer.")
    raw = raw.rename(columns=MAPPING).drop(columns=["Station", "Layer"])
    original, expanded, excluded = eligible_rows(raw)
    old, new = first_hour(original), first_hour(expanded)
    ref = pd.read_csv(hourly_path, parse_dates=["timestamp"])
    ref = ref.loc[ref.timestamp.dt.year.between(2003, 2024)].sort_values("timestamp").reset_index(drop=True)
    if len(ref) != 165226 or not np.array_equal(old.timestamp.to_numpy(), ref.timestamp.to_numpy()):
        raise ValueError("Original development timestamp reconstruction failed.")
    np.testing.assert_allclose(old[FIELDS], ref[FIELDS], rtol=1e-12, atol=1e-12)
    # Use archived values for unchanged timestamps; new/earlier timestamps use raw values.
    mask = new.timestamp.isin(ref.timestamp)
    new.loc[mask, CORE] = ref.set_index("timestamp").loc[new.loc[mask, "timestamp"], CORE].to_numpy()
    return raw, original, expanded, excluded, ref, new


def count_summary(raw, original, expanded, excluded, old, new):
    o = old.assign(hour=old.timestamp.dt.floor("h")).set_index("hour")
    n = new.assign(hour=new.timestamp.dt.floor("h")).set_index("hour")
    if not o.index.isin(n.index).all():
        raise ValueError("Expanded eligibility lost original occupied hours.")
    common = n.loc[o.index]
    changed = common.timestamp.ne(o.timestamp)
    if not (common.timestamp <= o.timestamp).all():
        raise ValueError("Expanded first eligible timestamp is later than original.")
    added = n.loc[~n.index.isin(o.index)]
    return {"raw_n": len(raw), "original_eligible_raw_n": len(original),
            "expanded_eligible_raw_n": len(expanded),
            "recovered_raw_by_reason": {r: int(excluded.reason.eq(r).sum()) for r in
                                         ("missing","unparseable","nonfinite","negative")},
            "recovered_raw_low": int(excluded.do.lt(5).sum()),
            "original_hourly_n": len(o), "expanded_hourly_n": len(n),
            "new_occupied_hours": len(added), "new_hours_low": int(added.do.lt(5).sum()),
            "changed_selected_timestamps": int(changed.sum()),
            "changed_old_low": int(o.loc[changed, "do"].lt(5).sum()),
            "changed_new_low": int(common.loc[changed, "do"].lt(5).sum()),
            "original_low": int(o.do.lt(5).sum()), "expanded_low": int(n.do.lt(5).sum())}


def counts_by_year(frames):
    return [{"year": year, **count_summary(*(f.loc[f.timestamp.dt.year.eq(year)] for f in frames))}
            for year in range(2003, 2025)]


def evaluate(old, new, reference):
    old, new = add_features(old), add_features(new)
    folds, actuals, preds = [], [], {"original": [], "expanded": []}
    with threadpool_limits(limits=2):
        for year, ref in zip(YEARS, reference["folds"]):
            train, val = annual_fold(old, year)
            extra_train, _ = annual_fold(new, year)
            actual = val.do.to_numpy()
            actuals.append(actual)
            fold = {"year": year, "original_train_n": len(train), "expanded_train_n": len(extra_train),
                    "validation_n": len(val), "models": {}}
            for name, fit in (("original", train), ("expanded", extra_train)):
                model = HistGradientBoostingRegressor(**PARAMS).fit(fit[FEATURES], fit.do)
                predicted = model.predict(val[FEATURES])
                preds[name].append(predicted)
                fold["models"][name] = metrics(actual, predicted)
            if (ref["year"] != year or ref["train_n"] != len(train) or ref["validation_n"] != len(val)
                    or abs(ref["models"]["HGB8"]["rmse"] - fold["models"]["original"]["rmse"]) > 1e-6):
                raise ValueError(f"Original reference mismatch: {year}")
            folds.append(fold)
            print(year, len(train), len(extra_train), {k: round(v["rmse"], 6) for k,v in fold["models"].items()}, flush=True)
    pooled = {name: metrics(np.concatenate(actuals), np.concatenate(pred)) for name,pred in preds.items()}
    keys = ("rmse", "mae", "r2", "low_do_precision","low_do_recall")
    differences = {k: describe([f["models"]["expanded"][k] - f["models"]["original"][k]
                                if f["models"]["expanded"][k] is not None and f["models"]["original"][k] is not None
                                else None for f in folds]) for k in keys}
    return {"folds": folds, "pooled": pooled, "annual_difference_expanded_minus_original": differences,
            "expanded_lower_rmse_years": sum(f["models"]["expanded"]["rmse"] < f["models"]["original"]["rmse"] for f in folds),
            "reference_baselines_verified": True}


def render(result, path):
    plt.rcParams.update({"svg.fonttype":"none","svg.hashsalt":"jug-bay-turbidity-v1","font.size":10})
    fig, axes = plt.subplots(2,1,figsize=(9,6),layout="constrained")
    annual = result["annual"]
    ax=axes[0]
    years=[r["year"] for r in annual]
    ax.bar(years,[r["new_occupied_hours"] for r in annual],label="New occupied hours",color="#0072B2")
    ax.bar(years,[r["changed_selected_timestamps"] for r in annual],bottom=[r["new_occupied_hours"] for r in annual],
           label="Earlier timestamp in existing hour",color="#D55E00")
    ax.set(title="Recovered or changed hourly observations",ylabel="Hours",xticks=years)
    ax.tick_params(axis="x",rotation=45); ax.legend(frameon=False)
    folds=result["comparison"]["folds"]
    ax=axes[1]
    for name,color,marker in (("original","#0072B2","o"),("expanded","#D55E00","s")):
        ax.plot([f["year"] for f in folds],[f["models"][name]["rmse"] for f in folds],
                label=name.capitalize()+" training",color=color,marker=marker)
    ax.set(title="Fixed HGB(8), identical original validation observations",ylabel="RMSE (mg/L)",
           xlabel="Validation year",xticks=[f["year"] for f in folds])
    ax.legend(frameon=False)
    for ax in axes:
        ax.spines[["top","right"]].set_visible(False);ax.grid(axis="y",alpha=.25);ax.set_axisbelow(True)
    fig.savefig(path,metadata={"Date":None},bbox_inches="tight")
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path);p.add_argument("hourly",type=Path)
    p.add_argument("--reference",type=Path,default=Path("docs/results/paired-development-years.json"))
    p.add_argument("--output",type=Path,required=True);p.add_argument("--figure",type=Path,required=True)
    a=p.parse_args()
    if a.output.exists() or a.figure.exists():
        raise FileExistsError("Use new output paths.")
    frames=load_inputs(a.raw,a.hourly)
    result={"analysis":"development_turbidity_eligibility_sensitivity","raw_sha256":RAW_SHA,"hourly_sha256":HOURLY_SHA,
            "base_revision":"cc1c79846e6d5bb3371c1b51f7007c26249cf1fe","test_used":False,
            "reference_reconstruction_verified":True,"parameters":PARAMS,"features":FEATURES,
            "versions":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,
                        "scikit_learn":sklearn.__version__,"matplotlib":matplotlib.__version__},
            "development":count_summary(*frames),"annual":counts_by_year(frames),
            "comparison":evaluate(frames[-2],frames[-1],json.loads(a.reference.read_text()))}
    with a.output.open("x") as stream:
        json.dump(result,stream,separators=(",",":"),allow_nan=False);stream.write("\n")
    render(result,a.figure)


if __name__=="__main__":
    main()
