"""Aggregate development-only error analysis by observed DO range and season."""
import argparse
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from paired_year_analysis import SNAPSHOT, FEATURE_SETS, PARAMS, YEARS, annual_fold, load_development, metrics
from prevalence_analysis import RAW_SHA, MAPPING, FIELDS, digest

BASE_COMMIT = "cc1c79846e6d5bb3371c1b51f7007c26249cf1fe"
BINS = ("[0,2)", "[2,5)", "[5,8)", "[8,inf)")
SEASONS = ("DJF", "MAM", "JJA", "SON")
FEATURES = FEATURE_SETS["HGB8"]
SMALL = 5
SPARSE = 30


def do_bins(y):
    y = np.asarray(y)
    if not np.isfinite(y).all() or (y < 0).any():
        raise ValueError("Observed DO must be finite and nonnegative.")
    return np.asarray(BINS)[np.searchsorted([2,5,8],y,side="right")]


def seasons(month):
    m = np.asarray(month)
    if not np.isin(m,np.arange(1,13)).all():
        raise ValueError("Invalid calendar month.")
    return np.asarray(SEASONS)[(m % 12)//3]


def summarize(y,p,kind="mixed"):
    y,p = np.asarray(y,dtype=float),np.asarray(p,dtype=float)
    if kind not in ("mixed","low_bin","high_bin") or y.shape!=p.shape or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("Invalid summary inputs.")
    n=len(y)
    a,b=y<5,p<5
    if (kind=="low_bin" and not a.all()) or (kind=="high_bin" and a.any()):
        raise ValueError("Invalid outcome-conditioned group.")
    tp,fp,fn,tn=int((a&b).sum()),int((~a&b).sum()),int((a&~b).sum()),int((~a&~b).sum())
    result=dict(n=n,sparse=n<SPARSE,suppressed=n<SMALL,actual_low_do=tp+fn,predicted_low_do=tp+fp,
                true_positive=tp,false_positive=fp,false_negative=fn,true_negative=tn,
                mean_observed=None,mean_predicted=None,mae=None,rmse=None,bias=None,
                residual_p05=None,residual_median=None,residual_p95=None,overestimate_fraction=None,
                low_do_precision=None,low_do_recall=None,low_do_f1=None,false_positive_rate=None)
    if n<SMALL:
        return result
    e=p-y
    result.update(mean_observed=float(y.mean()),mean_predicted=float(p.mean()),
                  mae=float(np.abs(e).mean()),rmse=float(np.sqrt(np.mean(e**2))),
                  bias=float(e.mean()),residual_p05=float(np.quantile(e,.05)),
                  residual_median=float(np.median(e)),residual_p95=float(np.quantile(e,.95)),
                  overestimate_fraction=float((e>0).mean()))
    if kind!="high_bin" and tp+fn:
        result["low_do_recall"]=tp/(tp+fn)
    if kind!="low_bin" and fp+tn:
        result["false_positive_rate"]=fp/(fp+tn)
    if kind=="mixed":
        result["low_do_precision"]=tp/(tp+fp) if tp+fp else None
        result["low_do_f1"]=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
    return result


def groups(y,p,month,cross=False):
    bins,ss=do_bins(y),seasons(month)
    y,p=np.asarray(y),np.asarray(p)
    out={"overall":summarize(y,p),"do_bins":{},"seasons":{}}
    for i,g in enumerate(BINS):
        mask=bins==g
        out["do_bins"][g]=summarize(y[mask],p[mask],"low_bin" if i<2 else "high_bin")
    for s in SEASONS:
        mask=ss==s
        out["seasons"][s]=summarize(y[mask],p[mask])
    if cross:
        out["season_by_do"]={}
        for s in SEASONS:
            out["season_by_do"][s]={}
            for i,g in enumerate(BINS):
                mask=(ss==s)&(bins==g)
                out["season_by_do"][s][g]=summarize(y[mask],p[mask],"low_bin" if i<2 else "high_bin")
    return out


def adjacent_residual_pairs(timestamps,residual):
    t=pd.DatetimeIndex(timestamps).floor("h")
    e=np.asarray(residual)
    if not t.is_monotonic_increasing or t.has_duplicates or len(t)!=len(e):
        raise ValueError("Expected unique chronological hourly slots.")
    adjacent=(t[1:]-t[:-1]==pd.Timedelta(hours=1)) & (t[1:].year==t[:-1].year)
    return e[:-1][adjacent],e[1:][adjacent]


def dependence(left,right):
    n=len(left)
    return dict(n_pairs=n,correlation=float(np.corrcoef(left,right)[0,1])
                if n>=SMALL and np.ptp(left)>0 and np.ptp(right)>0 else None)


def run(df):
    folds,ys,ps,months,lefts,rights=[],[],[],[],[],[]
    with threadpool_limits(limits=2):
        for year in YEARS:
            train,val=annual_fold(df,year)
            model=HistGradientBoostingRegressor(**PARAMS)
            model.fit(train[FEATURES],train.do)
            y=val.do.to_numpy(); p=model.predict(val[FEATURES]); m=val.timestamp.dt.month.to_numpy()
            l,r=adjacent_residual_pairs(val.timestamp,p-y)
            lefts.append(l); rights.append(r); ys.append(y); ps.append(p); months.append(m)
            result=groups(y,p,m,cross=False)
            result.update(year=year,train_start=2003,train_end=year-1,train_n=len(train),
                          validation_n=len(val),regression_and_screening=metrics(y,p),
                          adjacent_hour_residuals=dependence(l,r))
            folds.append(result)
            print(year,result["overall"]["rmse"],flush=True)
    last=folds[-1]["regression_and_screening"]
    if not (abs(last["rmse"]-.741604)<1e-6 and last["true_positive"]==378 and last["actual_low_do"]==851 and last["n"]==7835):
        raise ValueError("Original 2024 reference not reproduced.")
    pooled=groups(np.concatenate(ys),np.concatenate(ps),np.concatenate(months),cross=True)
    pooled["adjacent_hour_residuals"]=dependence(np.concatenate(lefts),np.concatenate(rights))
    pooled["regression_and_screening"]=metrics(np.concatenate(ys),np.concatenate(ps))
    separate_2024=groups(ys[-1],ps[-1],months[-1],cross=True)
    separate_2024["adjacent_hour_residuals"]=folds[-1]["adjacent_hour_residuals"]
    return dict(analysis="development_only_stratified_errors",base_commit=BASE_COMMIT,
                input_sha256=SNAPSHOT,development_rows=len(df),test_used=False,
                frozen_protocol_changed=False,features=FEATURES,parameters=PARAMS,threads=2,
                validation_years=list(YEARS),observed_do_bins=list(BINS),calendar_seasons=list(SEASONS),
                bias_definition="predicted minus observed; positive means overestimation",
                threshold_rule="strict observed and predicted DO < 5 mg/L",
                sparse_n_below=SPARSE,suppress_metrics_n_below=SMALL,
                conditional_bin_metrics="recall for low bins; false-positive rate for high bins; precision and F1 null",
                adjacent_hours="consecutive occupied hourly slots within same validation year, no timezone conversion",
                versions=dict(python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,scikit_learn=sklearn.__version__),
                baseline_reference_reproduced=True,folds=folds,pooled=pooled,comparison_2024=separate_2024)


def severe_raw_counts(raw, eligible, hourly, start):
    """Supplementary coverage audit, triggered by the empty severe-DO bin."""
    a=raw.loc[raw.timestamp.dt.year>=start]
    b=eligible.loc[eligible.timestamp.dt.year>=start]
    c=hourly.loc[hourly.timestamp.dt.year>=start]
    severe=a.loc[a.do.between(0,2,inclusive="left")]
    eligible_severe=b.loc[b.do.between(0,2,inclusive="left")]
    return dict(start_year=start,end_year=2024,raw_rows=len(a),raw_severe_n=len(severe),
                raw_severe_hours=int(severe.timestamp.dt.floor("h").nunique()),
                severe_missing_by_field={f:int(severe[f].isna().sum()) for f in FIELDS},
                severe_with_any_missing_required=int(severe[FIELDS].isna().any(axis=1).sum()),
                complete_severe_n=len(eligible_severe),
                complete_severe_hours=int(eligible_severe.timestamp.dt.floor("h").nunique()),
                hourly_severe_n=int(c.do.between(0,2,inclusive="left").sum()))


def raw_coverage_audit(path, reference):
    if digest(path)!=RAW_SHA:
        raise ValueError("Unexpected raw source snapshot.")
    raw=pd.read_csv(path,usecols=list(MAPPING)+["Station","Layer"],low_memory=False)
    # The verified source uses this fixed format; exact hourly reconstruction
    # independently checks the interpretation against the archived snapshot.
    raw["DateTime"]=pd.to_datetime(raw.DateTime,format="%m/%d/%Y %H:%M",errors="raise")
    raw=raw.loc[raw.DateTime.dt.year.between(2003,2024)].copy()
    if not raw.Station.eq("Patuxent River - Jug Bay").all() or not raw.Layer.eq("BS").all():
        raise ValueError("Unexpected station or layer.")
    raw=raw.rename(columns=MAPPING)
    if raw.timestamp.duplicated().any():
        raise ValueError("Unexpected duplicate timestamp in audited source.")
    for f in FIELDS:
        raw[f]=pd.to_numeric(raw[f],errors="coerce").replace([np.inf,-np.inf],np.nan)
    valid=(np.isfinite(raw[FIELDS]).all(axis=1)&(raw.do>=0)&(raw.salinity>=0)&
           (raw.depth>=0)&(raw.turbidity>=0)&raw.ph.between(0,14))
    eligible=raw.loc[valid].sort_values("timestamp")
    hourly=eligible.loc[~eligible.timestamp.dt.floor("h").duplicated()]
    if not np.array_equal(hourly.timestamp.to_numpy(),reference.timestamp.to_numpy()):
        raise ValueError("Hourly reference timestamps not reproduced.")
    np.testing.assert_allclose(hourly[FIELDS],reference[FIELDS],atol=1e-12,rtol=1e-12)
    return dict(raw_sha256=RAW_SHA,post_hoc_descriptive_coverage_audit=True,
                reference_hourly_reproduced=True,periods=[severe_raw_counts(raw,eligible,hourly,start)
                                                          for start in (2003,2015)])

def render(result,path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams["svg.hashsalt"]="issue27-conditional"
    p=result["pooled"]; q=result["comparison_2024"]
    fig,axs=plt.subplots(2,2,figsize=(12,8.5))
    a,b,c,d=axs.ravel()
    x=np.arange(len(BINS))
    def values(group, key, labels):
        return [group[g][key] if group[g][key] is not None else np.nan for g in labels]
    a.bar(x-.18,values(p["do_bins"],"mean_observed",BINS),.36,label="Mean observed",color="#0072b2")
    a.bar(x+.18,values(p["do_bins"],"mean_predicted",BINS),.36,label="Mean predicted",color="#d55e00")
    a.set_xticks(x,BINS); a.set(ylabel="DO (mg/L)",title="2015–2024: concentration by observed DO")
    a.legend(fontsize=9)
    for i,g in enumerate(BINS):
        if p["do_bins"][g]["suppressed"]:
            a.text(i,.1,"n="+str(p["do_bins"][g]["n"]),ha="center",va="bottom",fontsize=9)
            b.text(i,.05,"NA",ha="center",va="bottom",fontsize=9)
    b.bar(x-.18,values(p["do_bins"],"rmse",BINS),.36,label="RMSE",color="#0072b2")
    b.bar(x+.18,values(p["do_bins"],"bias",BINS),.36,label="Signed bias",color="#d55e00")
    b.axhline(0,color="#444444",linewidth=.8)
    b.set_xticks(x,BINS); b.set(ylabel="Error (mg/L)",title="2015–2024: error by observed DO")
    b.legend(fontsize=9)
    a.set_xlim(-.5,3.5); b.set_xlim(-.5,3.5)
    x=np.arange(len(SEASONS))
    c.bar(x-.18,values(p["seasons"],"rmse",SEASONS),.36,color="#0072b2",label="2015–2024")
    c.bar(x+.18,values(q["seasons"],"rmse",SEASONS),.36,color="#d55e00",label="2024")
    c.set_xticks(x,SEASONS);c.set(ylabel="RMSE (mg/L)",title="Seasonal error");c.legend(fontsize=9)
    matrix=np.array([[p["season_by_do"][s][g]["bias"] if p["season_by_do"][s][g]["bias"] is not None else np.nan for g in BINS] for s in SEASONS])
    lim=np.nanmax(np.abs(matrix))
    im=d.imshow(matrix,cmap="RdBu_r",vmin=-lim,vmax=lim,aspect="auto")
    for i,s in enumerate(SEASONS):
        for j,g in enumerate(BINS):
            m=p["season_by_do"][s][g];v=matrix[i,j]
            label=f"{v:+.2f}\nn={m['n']:,}" if np.isfinite(v) else f"n={m['n']}\nNA"
            d.text(j,i,label,ha="center",va="center",fontsize=8,color="white" if np.isfinite(v) and abs(v)>lim*.65 else "#222222")
    d.set_xticks(np.arange(len(BINS)),BINS);d.set_yticks(np.arange(len(SEASONS)),SEASONS)
    d.set_title("2015–2024: signed bias (mg/L) and count")
    fig.colorbar(im,ax=d,shrink=.8)
    for ax in (a,b,c):ax.grid(axis="y",alpha=.22)
    fig.tight_layout()
    fig.savefig(path,metadata={"Date":None})
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--figure",type=Path,required=True)
    p.add_argument("--raw",type=Path,help="Optional authorized raw severe-DO coverage audit")
    args=p.parse_args()
    df=load_development(args.csv)
    result=run(df)
    if args.raw is not None:
        result["raw_severe_coverage"]=raw_coverage_audit(args.raw,df)
    with args.output.open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
    render(result,args.figure)


if __name__=="__main__":
    main()
