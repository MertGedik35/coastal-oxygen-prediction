"""Development-only low-DO sample weighting with a fixed alert threshold."""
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
    SNAPSHOT, FEATURE_SETS, PARAMS, annual_fold, load_development, metrics, describe,
)

BASE_COMMIT = "cc1c79846e6d5bb3371c1b51f7007c26249cf1fe"
WEIGHTS = (1, 2, 3, 5, 10)
TUNING_YEARS = tuple(range(2015, 2024))
COMPARISON_YEAR = 2024
FEATURES = FEATURE_SETS["HGB8"]


def sample_weights(y, weight):
    if weight not in WEIGHTS:
        raise ValueError("Only prespecified weights permitted.")
    y = np.asarray(y)
    if not np.isfinite(y).all():
        raise ValueError("Training DO must be finite.")
    return None if weight == 1 else np.where(y < 5, float(weight), 1.0)


def fit_predict(train, val, weight):
    if (train.timestamp.max() >= val.timestamp.min()
            or not train.timestamp.dt.year.between(2003, 2023).all()
            or not val.timestamp.dt.year.between(2015, 2024).all()):
        raise ValueError("Only chronological development folds permitted.")
    model = HistGradientBoostingRegressor(**PARAMS)
    w = sample_weights(train.do, weight)
    if w is None:
        model.fit(train[FEATURES], train.do)
    else:
        model.fit(train[FEATURES], train.do, sample_weight=w)
    return model.predict(val[FEATURES])


def threshold_metrics(actual, pred, threshold):
    """Classification-only comparator on unchanged unweighted predictions."""
    low = np.asarray(actual) < 5
    alert = np.asarray(pred) < threshold
    tp, fp = int((low & alert).sum()), int((~low & alert).sum())
    fn, tn = int((low & ~alert).sum()), int((~low & ~alert).sum())
    return dict(alert_threshold=threshold, n=len(low), true_positive=tp,
                false_positive=fp, false_negative=fn, true_negative=tn,
                actual_low_do=tp+fn, predicted_low_do=tp+fp,
                low_do_precision=tp/(tp+fp) if tp+fp else None,
                low_do_recall=tp/(tp+fn) if tp+fn else None,
                low_do_f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)


def rank_trials(trials):
    if set(trials) != set(WEIGHTS):
        raise ValueError("Incomplete prespecified weight search.")
    for w, trial in trials.items():
        if tuple(f["year"] for f in trial["folds"]) != TUNING_YEARS:
            raise ValueError("Incomplete chronological tuning folds.")
        f1 = [f["metrics"]["low_do_f1"] for f in trial["folds"]]
        if any(x is None for x in f1):
            raise ValueError("Undefined F1 in a prespecified tuning fold.")
        trial["mean_annual_f1"] = float(np.mean(f1))
    return sorted(trials, key=lambda w: (-trials[w]["mean_annual_f1"], w))


def recommendation(original, selected):
    return ("development_candidate_for_issue_29" if
            selected["low_do_recall"] > original["low_do_recall"]
            and selected["low_do_f1"] > original["low_do_f1"]
            else "retain_unweighted_baseline")


def fold_metadata(train, val, year):
    return dict(year=year, train_start=2003, train_end=year-1, train_n=len(train),
                train_low_do=int((train.do < 5).sum()), validation_n=len(val),
                validation_low_do=int((val.do < 5).sum()))


def run(df):
    trials = {w: {"folds": []} for w in WEIGHTS}
    actuals, predictions = [], {w: [] for w in WEIGHTS}
    with threadpool_limits(limits=2):
        for year in TUNING_YEARS:
            train, val = annual_fold(df, year)
            y = val.do.to_numpy()
            actuals.append(y)
            f = fold_metadata(train, val, year)
            for w in WEIGHTS:
                pred = fit_predict(train, val, w)
                predictions[w].append(pred)
                m = metrics(y, pred)
                trials[w]["folds"].append(f | {"metrics": m})
                print(year, w, round(m["low_do_f1"], 6), round(m["rmse"], 6), flush=True)
        ranking = rank_trials(trials)
        winner = ranking[0]
        for w, t in trials.items():
            t["pooled"] = metrics(np.concatenate(actuals), np.concatenate(predictions[w]))
            t["annual_summary"] = {
                key: describe([f["metrics"][key] for f in t["folds"]])
                for key in ("rmse", "mae", "r2", "low_do_precision", "low_do_recall", "low_do_f1")
            }
            t["annual_difference_vs_unweighted"] = {
                key: describe([f["metrics"][key]-b["metrics"][key]
                               if f["metrics"][key] is not None and b["metrics"][key] is not None else None
                               for f,b in zip(t["folds"],trials[1]["folds"])])
                for key in ("rmse", "low_do_precision", "low_do_recall", "low_do_f1")
            }
        print("Selected weight", winner, flush=True)
        train, val = annual_fold(df, COMPARISON_YEAR)
        y = val.do.to_numpy()
        unweighted = fit_predict(train, val, 1)
        selected = fit_predict(train, val, winner)
    a, b = metrics(y, unweighted), metrics(y, selected)
    if not (abs(a["rmse"]-.741604)<1e-6 and a["true_positive"]==378
            and a["actual_low_do"]==851 and a["n"]==7835):
        raise ValueError("Inherited 2024 baseline reference not reproduced.")
    return dict(analysis="development_only_low_do_sample_weighting",
                base_commit=BASE_COMMIT, input_sha256=SNAPSHOT, development_rows=len(df),
                test_used=False, frozen_protocol_changed=False, features=FEATURES,
                parameters=PARAMS, threads=2, weights=list(WEIGHTS),
                weight_rule="training actual DO <5: w; otherwise 1; w=1 unweighted; no normalization",
                threshold_rule="strict actual and predicted DO <5 mg/L",
                tuning_years=list(TUNING_YEARS),
                selection_rule="highest equal-year mean F1; ties favor smaller weight",
                ranking=ranking, selected_weight=winner, trials=trials,
                comparison_2024=fold_metadata(train,val,COMPARISON_YEAR) | {
                    "unweighted":a, "selected":b,
                    "threshold_only_unweighted":[threshold_metrics(y,unweighted,t) for t in (5.,5.5,6.)]},
                baseline_reference_reproduced=True,
                recommendation=recommendation(a,b),
                versions=dict(python=platform.python_version(), numpy=np.__version__,
                              pandas=pd.__version__, scikit_learn=sklearn.__version__))


def render(result, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams["svg.hashsalt"]="issue26-weighted"
    trials=result["trials"]
    # JSON reload represents integer dictionary keys as strings.
    def get(w): return trials[w] if w in trials else trials[str(w)]
    w=result["weights"]
    fig,(a,b,c)=plt.subplots(1,3,figsize=(13.2,4.6))
    for k,label,color in [("low_do_recall","Recall","#0072b2"),("low_do_precision","Precision","#d55e00"),("low_do_f1","F1","#009e73")]:
        a.plot(w,[100*get(x)["pooled"][k] for x in w],"o-",label=label,color=color)
    a.set(xlabel="Weight for low DO",ylabel="Pooled score (%)",title="2015–2023 tuning")
    a.set_xticks(w); a.legend()
    b.plot(w,[get(x)["pooled"]["rmse"] for x in w],"o-",color="#0072b2")
    b.set(xlabel="Weight for low DO",ylabel="Pooled RMSE (mg/L)",title="2015–2023 regression cost")
    b.set_xticks(w)
    v=result["comparison_2024"]
    refs=v["threshold_only_unweighted"]
    c.plot([100*x["low_do_recall"] for x in refs],[100*x["low_do_precision"] for x in refs],"o--",color="#0072b2",label="Unweighted, threshold only")
    for ref in refs:
        c.annotate(f'{ref["alert_threshold"]:g}',(100*ref["low_do_recall"],100*ref["low_do_precision"]),xytext=(4,5),textcoords="offset points")
    t=v["selected"]
    c.scatter(100*t["low_do_recall"],100*t["low_do_precision"],marker="s",s=65,color="#d55e00",label=f'Weight {result["selected_weight"]}, threshold 5')
    c.set(xlabel="Recall (%)",ylabel="Precision (%)",title="2024 paired comparison")
    c.legend(fontsize=8)
    for ax in (a,b,c): ax.grid(alpha=.25)
    fig.tight_layout()
    fig.savefig(path,metadata={"Date":None})
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--figure",type=Path,required=True)
    args=p.parse_args()
    result=run(load_development(args.csv))
    with args.output.open("x") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    render(result,args.figure)


if __name__=="__main__":
    main()
