"""Inspect data completeness and training-only sampling sensitivity."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

COLUMNS = ['Temp_C', 'Salinity_ppt', 'pH', 'Turb_NTU', 'SampleDepth_m', 'DO_mg/L']


def audit(path):
    raw = pd.read_csv(path, low_memory=False)
    raw = raw.loc[raw['Station'].str.strip().str.upper().isin(['JUG', 'PATUXENT RIVER - JUG BAY'])].copy()
    if set(raw['Layer'].dropna()) != {'BS'}:
        raise ValueError('Expected a single BS layer.')
    raw['timestamp'] = pd.to_datetime(raw['DateTime'], format='mixed', errors='raise')
    raw = raw.loc[raw.timestamp.dt.year.between(2003, 2025)].sort_values('timestamp')
    if raw.timestamp.duplicated().any():
        raise ValueError('Resolve duplicate timestamps before auditing.')
    raw[COLUMNS] = raw[COLUMNS].apply(pd.to_numeric, errors='coerce')
    year = raw.timestamp.dt.year
    complete = raw[COLUMNS].notna().all(axis=1)
    annual = raw[COLUMNS].isna().groupby(year).sum()
    annual['rows'] = raw.groupby(year).size()
    annual['complete'] = complete.groupby(year).sum()
    annual['complete_pct'] = (100 * annual.complete / annual.rows).round(4)
    train = raw.loc[year <= 2023].dropna(subset=COLUMNS).copy()
    bad = ((train['DO_mg/L'] < 0) | (train.Salinity_ppt < 0) | (train.Turb_NTU < 0) | (train.SampleDepth_m < 0) | ~train.pH.between(0, 14))
    train = train.loc[~bad].copy()
    train['hour'] = train.timestamp.dt.floor('h')
    first = train.drop_duplicates('hour').set_index('hour')
    oxygen = train.groupby('hour')['DO_mg/L']
    low = oxygen.min() < 5
    selected_low = first['DO_mg/L'] < 5
    q1, q3 = train[COLUMNS].quantile(.25), train[COLUMNS].quantile(.75)
    iqr = q3 - q1
    flagged = ((train[COLUMNS] < q1 - 1.5 * iqr) | (train[COLUMNS] > q3 + 1.5 * iqr)).sum()
    gaps = raw.timestamp.diff().dropna()
    return {
        'sha256': hashlib.file_digest(path.open('rb'), 'sha256').hexdigest(),
        'annual_completeness': annual.to_dict(orient='index'),
        'largest_timestamp_gap': str(gaps.max()),
        'gaps_over_24h': int((gaps > pd.Timedelta(days=1)).sum()),
        'training_complete_admissible': len(train),
        'training_hourly': len(first),
        'training_iqr_flags': flagged.to_dict(),
        'training_hours_with_any_low_do': int(low.sum()),
        'training_hours_selected_low_do': int(selected_low.sum()),
        'training_low_hours_missed': int((low & ~selected_low).sum()),
        'training_hours_mean_low_do': int((oxygen.mean() < 5).sum()),
        'training_selected_minutes': first.timestamp.dt.minute.value_counts().sort_index().to_dict(),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(audit(args.csv), indent=2))
