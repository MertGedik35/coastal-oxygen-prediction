"""Check hourly reconstruction without evaluating held-out model performance."""
import hashlib
from pathlib import Path

import pandas as pd

from study import FIELDS

ORIGINAL_SHA = "2b02f385b65ed11c1c23d72443915cc4020c7a6e95e483fe995bc48907f24d79"
REFERENCE_SHA = "a040dcf295bbb36b9bd1bc021b457a577d2333c1e3153be49142827ff8247154"


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compare_hourly(hourly, reference):
    """Ignore CSV column order, but require the same timestamps and values."""
    if set(hourly.columns) != set(FIELDS) or set(reference.columns) != set(FIELDS):
        raise ValueError("Unexpected hourly schema.")
    left = hourly[FIELDS].reset_index(drop=True).copy()
    right = reference[FIELDS].reset_index(drop=True).copy()
    for frame in (left, right):
        frame["timestamp"] = pd.to_datetime(frame.timestamp, errors="raise")
        if frame.timestamp.isna().any() or frame.timestamp.dt.floor("h").duplicated().any():
            raise ValueError("Invalid or repeated hourly timestamp.")
    pd.testing.assert_frame_equal(left, right, check_dtype=False, rtol=1e-12, atol=1e-12)
    return True


def verify(hourly, audit, raw_path, output_path, reference_path=None):
    raw_hash = sha256(raw_path)
    years = hourly.timestamp.dt.year
    periods = {"fit_through_2022": int((years <= 2022).sum()),
               "tuning_2023": int((years == 2023).sum()),
               "validation_2024": int((years == 2024).sum()),
               "held_out_2025": int((years == 2025).sum())}
    result = {"raw_sha256": raw_hash, "hourly_sha256": sha256(output_path),
              "same_original_snapshot": raw_hash == ORIGINAL_SHA,
              "period_rows": periods, "reference_values_match": None,
              "test_model_evaluated": False}
    if result["same_original_snapshot"]:
        expected = {"raw_rows": 817752, "in_date_range": 788952,
                    "complete_admissible_rows": 690113, "hourly_rows": 173276}
        if any(audit.get(k) != v for k, v in expected.items()):
            raise ValueError("Original snapshot counts differ from the documented audit.")
        if list(periods.values()) != [148966, 8425, 7835, 8050]:
            raise ValueError("Original snapshot period counts differ.")
    if reference_path is not None:
        result["reference_sha256"] = sha256(reference_path)
        result["known_reference_snapshot"] = result["reference_sha256"] == REFERENCE_SHA
        result["reference_values_match"] = compare_hourly(hourly, pd.read_csv(reference_path))
        result["byte_identical"] = result["hourly_sha256"] == result["reference_sha256"]
    return result
