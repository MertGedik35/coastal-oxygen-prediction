"""Paired development-only turbidity sensitivity for the selected HGB settings."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from threadpoolctl import threadpool_limits

FEATURES = ['temperature', 'salinity', 'ph', 'turbidity', 'depth', 'season_sin', 'season_cos', 'hour_sin', 'hour_cos']
PARAMS = dict(learning_rate=.1, max_iter=150, max_leaf_nodes=63, early_stopping=False, random_state=42)


def scores(actual, predicted):
    actual, predicted = np.asarray(actual), np.asarray(predicted)
    low, alert = actual < 5, predicted < 5
    tp = int((low & alert).sum())
    return dict(n=len(actual), mae=float(mean_absolute_error(actual,predicted)),
                rmse=float(np.sqrt(mean_squared_error(actual,predicted))),
                r2=float(r2_score(actual,predicted)) if len(actual)>1 and np.ptp(actual)>0 else None,
                actual_low_do=int(low.sum()), predicted_low_do=int(alert.sum()), true_positive=tp,
                low_do_recall=tp/int(low.sum()) if low.any() else None,
                low_do_precision=tp/int(alert.sum()) if alert.any() else None)


def analyze(csv, output):
    csv, output = Path(csv), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    df = pd.read_csv(csv, parse_dates=['timestamp'])
    df = df.loc[df.timestamp.dt.year.between(2003, 2024)].copy()
    measured = FEATURES[:5] + ['do']
    if not np.isfinite(df[measured].to_numpy()).all() or df.timestamp.dt.floor('h').duplicated().any():
        raise ValueError('Expected complete finite hourly observations.')
    t = df.timestamp.dt
    hour = t.hour + t.minute / 60
    day = t.dayofyear - 1 + hour / 24
    for name, value, period in [('season',day,365.25),('hour',hour,24)]:
        df[f'{name}_sin'] = np.sin(2*np.pi*value/period)
        df[f'{name}_cos'] = np.cos(2*np.pi*value/period)
    train = df.loc[t.year <= 2023]
    val = df.loc[t.year == 2024]
    if train.empty or val.empty:
        raise ValueError('Need training and 2024 validation rows.')
    results, monthly = [], []
    with threadpool_limits(limits=2):
        for name, features in [('with_turbidity', FEATURES), ('without_turbidity', [f for f in FEATURES if f != 'turbidity'])]:
            model = HistGradientBoostingRegressor(**PARAMS)
            model.fit(train[features], train.do)
            pred = model.predict(val[features])
            results.append(dict(configuration=name, features=len(features), **scores(val.do, pred)))
            for month in sorted(val.timestamp.dt.month.unique()):
                mask = val.timestamp.dt.month.to_numpy() == month
                monthly.append(dict(configuration=name, month=int(month), **scores(val.do.to_numpy()[mask], pred[mask])))
            print(results[-1], flush=True)
    pd.DataFrame(results).to_csv(output/'comparison.csv', index=False)
    pd.DataFrame(monthly).to_csv(output/'monthly.csv', index=False)
    with csv.open('rb') as stream:
        digest = hashlib.file_digest(stream,'sha256').hexdigest()
    (output/'metadata.json').write_text(json.dumps(dict(source_sha256=digest, train_rows=len(train), validation_rows=len(val), parameters=PARAMS, feature_sets={'with_turbidity':FEATURES,'without_turbidity':[f for f in FEATURES if f!='turbidity']}, python=sys.version, pandas=pd.__version__, numpy=np.__version__, sklearn=sklearn.__version__, test_used=False),indent=2)+'\n')
    return pd.DataFrame(results)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv'); p.add_argument('--output', required=True)
    a=p.parse_args(); analyze(a.csv,a.output)
