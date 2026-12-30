"""Issue #29: retrospective fixed-factor development comparison, no held-out data."""
import argparse
import csv
import hashlib
import itertools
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

from paired_year_analysis import FEATURE_SETS, PARAMS, YEARS, annual_fold, metrics
from study import add_features
from turbidity_recovery import load_inputs, count_summary, RAW_SHA, HOURLY_SHA

BASE_REVISION = "cc1c79846e6d5bb3371c1b51f7007c26249cf1fe"
TUNED = dict(PARAMS, learning_rate=.05, max_iter=200, max_leaf_nodes=31,
             min_samples_leaf=20, l2_regularization=0, max_depth=None,
             max_bins=255, loss="squared_error")
THRESHOLDS = (5., 5.5, 6.)
CANDIDATES = {"HGB8-"+str(r)+str(t)+str(w): (r,t,w,"HGB8")
              for r,t,w in itertools.product((0,1), repeat=3)}
CANDIDATES["HGB9-reference"] = (0,0,0,"HGB9")

def alerts(actual, predicted, threshold):
    a, b = np.asarray(actual)<5, np.asarray(predicted)<threshold
    tp, fp, fn, tn = (int(x.sum()) for x in (a&b, ~a&b, a&~b, ~a&~b))
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None,
                f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)

def score(actual, pred):
    result = metrics(actual,pred)
    result["bias"] = float(np.mean(pred-actual))
    result["screening"] = {str(t):alerts(actual,pred,t) for t in THRESHOLDS}
    return result

def fit_candidate(spec, old_train, recovered_train, validation):
    r,t,w,feature_set = spec
    train = recovered_train if r else old_train
    features = FEATURE_SETS[feature_set]
    if train.timestamp.max() >= validation.timestamp.min():
        raise ValueError("Temporal overlap")
    if not train.timestamp.dt.year.between(2003,2024).all() or not validation.timestamp.dt.year.between(2003,2024).all():
        raise ValueError("Nondevelopment input")
    weight = np.where(train.do.to_numpy()<5,10.,1.) if w else None
    model = HistGradientBoostingRegressor(**(TUNED if t else PARAMS))
    model.fit(train[features],train.do,sample_weight=weight)
    return model.predict(validation[features])

def compare(old,new,reference):
    old,new = add_features(old),add_features(new)
    folds=[]; all_actual=[]; predictions={k:[] for k in CANDIDATES}
    with threadpool_limits(limits=2):
        for year,ref in zip(YEARS,reference["folds"],strict=True):
            train,val=annual_fold(old,year); expanded,_=annual_fold(new,year)
            actual=val.do.to_numpy(); all_actual.append(actual)
            # Hash common validation timestamps in canonical order (no row data published).
            row_hash=hashlib.sha256(val.timestamp.dt.strftime("%Y-%m-%dT%H:%M:%S").str.cat(sep="\n").encode()).hexdigest()
            fold=dict(year=year,original_train_n=len(train),recovered_train_n=len(expanded),
                      original_train_low=int(train.do.lt(5).sum()),recovered_train_low=int(expanded.do.lt(5).sum()),
                      validation_n=len(val),validation_low=int(val.do.lt(5).sum()),validation_timestamp_sha256=row_hash,models={})
            for key,spec in CANDIDATES.items():
                pred=fit_candidate(spec,train,expanded,val); predictions[key].append(pred)
                fold["models"][key]=score(actual,pred)
            if (ref["year"]!=year or ref["validation_n"]!=len(val) or ref["train_n"]!=len(train)):
                raise ValueError("Reference fold mismatch")
            for key,source in [("HGB8-000","HGB8"),("HGB9-reference","HGB9")]:
                for m in ("rmse","mae","r2","low_do_precision","low_do_recall","true_positive"):
                    np.testing.assert_allclose(fold["models"][key][m],ref["models"][source][m],atol=1e-12,rtol=0)
            folds.append(fold); print(year,{k:round(v["rmse"],6) for k,v in fold["models"].items()},flush=True)
    actual=np.concatenate(all_actual)
    pooled={k:score(actual,np.concatenate(p)) for k,p in predictions.items()}
    return folds,pooled

def pareto(models):
    # Descriptive non-dominance only; optimize RMSE downward, precision and recall upward.
    def vector(m): return np.array([-m["rmse"],m["low_do_precision"],m["low_do_recall"]])
    return [k for k,m in models.items() if not any(
        other!=k and np.all(vector(v)>=vector(m)) and np.any(vector(v)>vector(m))
        for other,v in models.items())]

def summaries(folds,pooled):
    keys=("rmse","mae","r2","bias","low_do_precision","low_do_recall","low_do_f1")
    return {k:dict(equal_year_mean={m:float(np.mean([f["models"][k][m] for f in folds])) for m in keys},
                   pooled_delta={m:pooled[k][m]-pooled["HGB8-000"][m] for m in keys},
                   rmse_better_years=sum(f["models"][k]["rmse"]<f["models"]["HGB8-000"]["rmse"] for f in folds))
            for k in CANDIDATES}

def render(out, path):
    plt.rcParams.update({"svg.fonttype":"none","svg.hashsalt":"issue29","font.size":10})
    fig=plt.figure(figsize=(12,10),layout="constrained")
    gs=fig.add_gridspec(2,2,height_ratios=[1.2,1])
    ax=fig.add_subplot(gs[0,0]); bx=fig.add_subplot(gs[0,1]); cx=fig.add_subplot(gs[1,:])
    names=list(CANDIDATES); places=np.arange(len(names))
    metrics=out["pooled"]
    ax.scatter([metrics[k]["rmse"] for k in names],places,color="#0072B2",s=45)
    ax.axvline(metrics["HGB8-000"]["rmse"],color="#777777",linestyle="--",label="Frozen baseline")
    ax.set(yticks=places,yticklabels=names,xlabel="RMSE (mg/L)",title="Pooled regression error")
    ax.invert_yaxis();ax.legend(frameon=False,fontsize=8)
    for m,c,marker,label in (("low_do_precision","#0072B2","o","Precision"),("low_do_recall","#D55E00","s","Recall")):
        bx.scatter([metrics[k][m]*100 for k in names],places,label=label,color=c,marker=marker,s=40)
    bx.set(yticks=places,yticklabels=names,xlabel="Percent",title="Pooled screening at 5 mg/L",xlim=(35,85))
    bx.invert_yaxis();bx.legend(frameon=False,fontsize=8)
    for k in names:
        cx.plot(YEARS,[f["models"][k]["rmse"] for f in out["folds"]],marker=".",label=k)
    cx.set(xlabel="Development validation year",ylabel="RMSE (mg/L)",title="Identical original validation hours",xticks=YEARS)
    cx.legend(ncol=3,fontsize=8,frameon=False)
    for panel in (ax,bx,cx): panel.grid(alpha=.2)
    fig.savefig(path,metadata={"Date":None});plt.close(fig)

def render_thresholds(out,path):
    plt.rcParams.update({"svg.fonttype":"none","svg.hashsalt":"issue29-threshold","font.size":10})
    fig,axes=plt.subplots(1,2,figsize=(12,5),layout="constrained")
    for ax,scope in zip(axes,(out["pooled"],out["folds"][-1]["models"])):
        for k in ("HGB8-000","HGB8-100","HGB8-101","HGB8-110","HGB8-111","HGB9-reference"):
            s=scope[k]["screening"]
            ax.plot([s[str(t)]["recall"]*100 for t in THRESHOLDS],
                    [s[str(t)]["precision"]*100 for t in THRESHOLDS],marker="o",label=k)
        ax.set(xlabel="Recall (%)",ylabel="Precision (%)",title="Pooled 2015–2024" if ax is axes[0] else "2024 development",xlim=(30,102),ylim=(20,80))
        ax.grid(alpha=.2);ax.legend(frameon=False,fontsize=8)
    fig.suptitle("Fixed alert scenarios: 5, 5.5, 6 mg/L (left to right)")
    fig.savefig(path,metadata={"Date":None});plt.close(fig)

def write_table(out,path):
    labels={"HGB8-000":"Frozen HGB8","HGB8-001":"Weight 10","HGB8-010":"C03 (sensitivity)",
            "HGB8-011":"C03 + weight 10","HGB8-100":"Recovery","HGB8-101":"Recovery + weight 10",
            "HGB8-110":"Recovery + C03","HGB8-111":"Recovery + C03 + weight 10","HGB9-reference":"HGB9 reference"}
    fields=["scope","candidate","description","alert_threshold","n","rmse","mae","r2","bias",
            "tp","fp","fn","tn","precision","recall","f1"]
    with open(path,"x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for scope,models in [("pooled",out["pooled"])]+[(str(f["year"]),f["models"]) for f in out["folds"]]:
            for k,m in models.items():
                for t,s in m["screening"].items():
                    w.writerow(dict(scope=scope,candidate=k,description=labels[k],alert_threshold=t,
                                    **{key:m[key] for key in ("n","rmse","mae","r2","bias")},**s))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path);p.add_argument("hourly",type=Path);p.add_argument("--reference",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);p.add_argument("--figure",type=Path,required=True)
    p.add_argument("--threshold-figure",type=Path,required=True)
    p.add_argument("--table",type=Path,required=True)
    a=p.parse_args()
    if a.output.exists() or a.figure.exists() or a.threshold_figure.exists() or a.table.exists(): raise FileExistsError("Use new paths")
    frames=load_inputs(a.raw,a.hourly); counts=count_summary(*frames)
    assert counts["original_hourly_n"]==165226 and counts["expanded_hourly_n"]==169081
    folds,pooled=compare(frames[-2],frames[-1],json.loads(a.reference.read_text()))
    out=dict(analysis="retrospective_development_factorial",base_revision=BASE_REVISION,raw_sha256=RAW_SHA,
             hourly_sha256=HOURLY_SHA,reference_sha256=hashlib.sha256(a.reference.read_bytes()).hexdigest(),
             test_used=False,provisional_2026_used=False,training_start=2003,validation_years=list(YEARS),
             selection="Fixed candidate factorial; no promotion. Pareto: minimize RMSE, maximize precision and recall at alert 5.",
             candidate_factor_order=["recovered_training","C03_tuned","low_DO_weight10","feature_set"],
             candidates=CANDIDATES,features=FEATURE_SETS,baseline_parameters=HistGradientBoostingRegressor(**PARAMS).get_params(),
             tuned_parameters=HistGradientBoostingRegressor(**TUNED).get_params(),thresholds=THRESHOLDS,
             actual_low_threshold=5,weight_rule="train actual DO <5: weight 10; else 1; unnormalized",
             versions=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,
                           sklearn=sklearn.__version__,matplotlib=matplotlib.__version__),
             thread_limit=2,recovery_counts=counts,folds=folds,pooled=pooled,
             summary=summaries(folds,pooled),pareto_pooled=pareto(pooled),pareto_2024=pareto(folds[-1]["models"]))
    a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    render(out,a.figure)
    render_thresholds(out,a.threshold_figure)
    write_table(out,a.table)

if __name__=="__main__":main()
