"""Descriptive low-DO prevalence shift audit; never fits or evaluates a model."""
import argparse
import calendar
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd

RAW_SHA = "2b02f385b65ed11c1c23d72443915cc4020c7a6e95e483fe995bc48907f24d79"
HOURLY_SHA = "a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154"
MAPPING = {"DateTime": "timestamp", "Temp_C": "temperature",
           "Salinity_ppt": "salinity", "pH": "ph", "Turb_NTU": "turbidity",
           "SampleDepth_m": "depth", "DO_mg/L": "do"}
FIELDS = [v for v in MAPPING.values() if v != "timestamp"]
COVARIATES = ["temperature", "ph", "salinity", "depth", "do"]
PERIODS = ("training_2003_2023", "validation_2024", "test_2025")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def period(year):
    return np.select([year <= 2023, year == 2024], PERIODS[:2], default=PERIODS[2])


def label(frame):
    return frame.assign(year=frame.timestamp.dt.year, month=frame.timestamp.dt.month,
                        period=period(frame.timestamp.dt.year))


def frac(n, d):
    return float(n / d) if d else None


def summarize(raw, complete, hourly, possible_hours):
    raw_do = raw.do.dropna()
    raw_do = raw_do[raw_do >= 0]
    low_h = int((hourly.do < 5).sum())
    any_low = int(complete.assign(hour=complete.timestamp.dt.floor("h"),
                      low=complete.do < 5).groupby("hour").low.any().sum())
    recorded_hours = int(raw.timestamp.dt.floor("h").nunique())
    do_available_hours = int(raw.loc[raw.do.notna() & (raw.do >= 0), "timestamp"].dt.floor("h").nunique())
    any_available = raw[FIELDS].notna().any(axis=1)
    return {
        "possible_calendar_hours": int(possible_hours), "raw_rows": len(raw),
        "raw_recorded_hours": recorded_hours,
        "raw_hour_coverage": frac(recorded_hours, possible_hours),
        "raw_hours_with_any_required_field": int(raw.loc[any_available, "timestamp"].dt.floor("h").nunique()),
        "raw_all_required_fields_missing_rows": int((~any_available).sum()),
        "raw_do_available_hours": do_available_hours,
        "raw_do_hour_coverage": frac(do_available_hours, possible_hours),
        "missing_by_field": {field: int(raw[field].isna().sum()) for field in FIELDS},
        "raw_nonnegative_do_n": len(raw_do), "raw_nonnegative_do_low": int((raw_do < 5).sum()),
        "raw_nonnegative_do_prevalence": frac(int((raw_do < 5).sum()), len(raw_do)),
        "complete_admissible_rows": len(complete),
        "complete_fraction_of_raw": frac(len(complete), len(raw)),
        "complete_low": int((complete.do < 5).sum()),
        "complete_prevalence": frac(int((complete.do < 5).sum()), len(complete)),
        "hourly_n": len(hourly), "hourly_low": low_h,
        "hourly_prevalence": frac(low_h, len(hourly)),
        "hourly_coverage": frac(len(hourly), possible_hours),
        "complete_any_low_hours": any_low,
        "any_low_hours_missed_by_first_complete": any_low - low_h,
        "any_low_hour_miss_fraction": frac(any_low - low_h, any_low),
    }


def covariates(frame):
    return {field: {"mean": float(frame[field].mean()),
                    "median": float(frame[field].median()),
                    "q25": float(frame[field].quantile(.25)),
                    "q75": float(frame[field].quantile(.75))}
            for field in COVARIATES} if len(frame) else None


def month_decomposition(train, test):
    # Direct standardization: counterfactual training rates with test month weights.
    if len(train) != 12 or len(test) != 12:
        raise ValueError("Need all 12 months.")
    if [r["month"] for r in train] != list(range(1, 13)) or [r["month"] for r in test] != list(range(1, 13)):
        raise ValueError("Months must be aligned and ordered.")
    n0, n1 = sum(r["hourly_n"] for r in train), sum(r["hourly_n"] for r in test)
    if any(r["hourly_n"] == 0 for r in train + test):
        raise ValueError("No common monthly coverage.")
    p0 = sum(r["hourly_low"] for r in train) / n0
    p1 = sum(r["hourly_low"] for r in test) / n1
    rows = []
    for a, b in zip(train, test):
        w0, w1 = a["hourly_n"] / n0, b["hourly_n"] / n1
        r0, r1 = a["hourly_low"] / a["hourly_n"], b["hourly_low"] / b["hourly_n"]
        rows.append({"month": a["month"], "training_weight": w0, "test_weight": w1,
                     "training_rate": r0, "test_rate": r1,
                     "composition_contribution": (w1-w0)*r0,
                     "within_month_contribution": w1*(r1-r0)})
    composition = sum(r["composition_contribution"] for r in rows)
    within = sum(r["within_month_contribution"] for r in rows)
    return {"training_prevalence": p0, "test_prevalence": p1,
            "training_rates_test_month_weights": p0 + composition,
            "observed_difference": p1-p0, "month_composition_difference": composition,
            "within_month_difference": within, "monthly_contributions": rows}


def analyze(raw_path, hourly_path):
    if digest(raw_path) != RAW_SHA or digest(hourly_path) != HOURLY_SHA:
        raise ValueError("Expected the original raw and hourly snapshots.")
    raw_all = pd.read_csv(raw_path, usecols=list(MAPPING)+["Station", "Layer"], low_memory=False)
    if len(raw_all) != 817752 or not raw_all.Station.eq("Patuxent River - Jug Bay").all() or not raw_all.Layer.eq("BS").all():
        raise ValueError("Unexpected original station, layer or row count.")
    raw = raw_all.rename(columns=MAPPING).drop(columns=["Station", "Layer"])
    raw["timestamp"] = pd.to_datetime(raw.timestamp, format="mixed", errors="raise")
    raw = raw.loc[raw.timestamp.dt.year.between(2003, 2025)].sort_values("timestamp").copy()
    if len(raw) != 788952 or raw.timestamp.isna().any() or raw.timestamp.duplicated().any():
        raise ValueError("Unexpected raw date range or duplicate timestamps.")
    for field in FIELDS:
        raw[field] = pd.to_numeric(raw[field], errors="coerce").replace([np.inf, -np.inf], np.nan)
    complete = raw.dropna(subset=FIELDS).copy()
    complete = complete.loc[(complete.do >= 0) & (complete.salinity >= 0) &
                            (complete.turbidity >= 0) & (complete.depth >= 0) &
                            complete.ph.between(0, 14)]
    hourly = pd.read_csv(hourly_path, parse_dates=["timestamp"]).sort_values("timestamp")
    reconstructed = complete.loc[~complete.timestamp.dt.floor("h").duplicated()]
    if len(complete) != 690113 or len(hourly) != 173276 or len(reconstructed) != len(hourly):
        raise ValueError("Unexpected complete or hourly counts.")
    if not np.array_equal(reconstructed.timestamp.to_numpy(), hourly.timestamp.to_numpy()):
        raise ValueError("Hourly timestamp reconstruction mismatch.")
    np.testing.assert_allclose(reconstructed[FIELDS], hourly[FIELDS], atol=1e-12, rtol=1e-12)
    raw, complete, hourly = map(label, (raw, complete, hourly))

    def summary(r, c, h, possible):
        return {**summarize(r, c, h, possible), "hourly_covariates": covariates(h)}

    annual, periods, monthly = [], [], []
    for y in range(2003, 2026):
        r, c, h = (f.loc[f.year == y] for f in (raw, complete, hourly))
        gaps = r.timestamp.diff().dt.total_seconds().div(3600).dropna()
        do_gaps = r.loc[r.do.notna() & (r.do >= 0), "timestamp"].diff().dt.total_seconds().div(3600).dropna()
        annual.append({"year": y, **summary(r, c, h, 24*(365+calendar.isleap(y))),
                       "inter_record_gaps_over_24h_within_year": int((gaps > 24).sum()),
                       "largest_inter_record_gap_hours_within_year": float(gaps.max()) if len(gaps) else None,
                       "valid_do_gaps_over_24h_within_year": int((do_gaps > 24).sum()),
                       "largest_valid_do_gap_hours_within_year": float(do_gaps.max()) if len(do_gaps) else None})
    for name in PERIODS:
        r, c, h = (f.loc[f.period == name] for f in (raw, complete, hourly))
        years = sorted(h.year.unique())
        possible = sum(24*(365+calendar.isleap(y)) for y in years)
        periods.append({"period": name, **summary(r, c, h, possible)})
        for month in range(1, 13):
            p = sum(calendar.monthrange(y, month)[1]*24 for y in years)
            month_frames = [f.loc[f.month == month] for f in (r, c, h)]
            monthly.append({"period": name, "month": month, **summary(*month_frames, p)})
    year_month = []
    for (y, m), group in hourly.groupby(["year", "month"]):
        low = int((group.do < 5).sum())
        year_month.append({"year": int(y), "month": int(m), "hourly_n": len(group),
                           "hourly_low": low, "hourly_prevalence": frac(low, len(group))})
    tr = [r for r in monthly if r["period"] == PERIODS[0]]
    te = [r for r in monthly if r["period"] == PERIODS[2]]
    decomp = month_decomposition(tr, te)
    adjusted_covariates = {}
    for field in COVARIATES:
        adjusted_train = sum(r["test_weight"] * a["hourly_covariates"][field]["mean"]
                             for r, a in zip(decomp["monthly_contributions"], tr))
        observed_test = periods[2]["hourly_covariates"][field]["mean"]
        adjusted_covariates[field] = {"training_mean_test_month_weights": adjusted_train,
                                     "test_mean": observed_test, "difference": observed_test-adjusted_train}
    return {
        "stage": "descriptive_observed_prevalence_shift", "raw_sha256": RAW_SHA,
        "hourly_sha256": HOURLY_SHA, "actual_low_do_threshold_mg_L": 5.0,
        "versions": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__},
        "calendar_denominator_note": "Full calendar periods, including before first deployment in partial 2003. Raw timestamp coverage includes placeholder rows with missing sensor values; observed-DO and complete-hour coverage measure availability, not uptime.",
        "reconstruction_verified": True, "model_fit_or_test_prediction": False,
        "periods": periods, "annual": annual, "monthly": monthly, "year_month": year_month,
        "month_standardization": decomp, "month_adjusted_means": adjusted_covariates,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("hourly", type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError("Use a new output file.")
    result = analyze(a.raw, a.hourly)
    payload = json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n"
    with a.output.open("x", encoding="utf-8") as stream:
        stream.write(payload)


if __name__ == "__main__":
    main()
