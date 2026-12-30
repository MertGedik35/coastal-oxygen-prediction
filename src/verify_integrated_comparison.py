"""Independent 2024 model refits and aggregate checks for issue #29."""
import argparse
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits
from turbidity_recovery import load_inputs

def features(frame):
    x=frame.copy()
    t=x.timestamp.dt
    h=t.hour+t.minute/60
    d=t.dayofyear-1+h/24
    for name,v,p in (("season",d,365.25),("hour",h,24)):
        x[name+"_sin"]=np.sin(2*np.pi*v/p)
        x[name+"_cos"]=np.cos(2*np.pi*v/p)
    return x

def check(a,b):
    np.testing.assert_allclose(a,b,rtol=0,atol=1e-12)

def run(raw,hourly,result):
    _,_,_,_,old,new=load_inputs(raw,hourly)
    old,new=features(old),features(new)
    val=old[old.timestamp.dt.year==2024]
    y=val.do.to_numpy()
    with threadpool_limits(limits=2):
        for key,spec in result["candidates"].items():
            recovery,tuning,weighted,fs=spec
            train=new if recovery else old
            train=train[train.timestamp.dt.year<2024]
            cols=result["features"][fs]
            kw=result["tuned_parameters"] if tuning else result["baseline_parameters"]
            if weighted:
                weights=np.ones(len(train));weights[train.do.to_numpy()<5]=10
                model=HistGradientBoostingRegressor(**kw).fit(train[cols],train.do,sample_weight=weights)
            else:
                model=HistGradientBoostingRegressor(**kw).fit(train[cols],train.do)
            p=model.predict(val[cols]); d=p-y
            m=result["folds"][-1]["models"][key]
            check([np.sqrt(np.sum(d*d)/len(y)),np.sum(abs(d))/len(y),1-np.sum(d*d)/np.sum((y-y.mean())**2),d.mean()],
                  [m["rmse"],m["mae"],m["r2"],m["bias"]])
            for t in result["thresholds"]:
                # Independent confusion coding: 2*actual + prediction, bins TN,FP,FN,TP.
                cnt=np.bincount(2*(y<5).astype(int)+(p<t).astype(int),minlength=4)
                tn,fp,fn,tp=cnt
                s=m["screening"][str(t)]
                check(cnt,[s[k] for k in ("tn","fp","fn","tp")])
                check([tp/(tp+fp),tp/(tp+fn),2*tp/(2*tp+fp+fn)],[s["precision"],s["recall"],s["f1"]])
            print("Independent 2024 refit:",key,flush=True)
    folds=result["folds"]
    assert [f["year"] for f in folds]==list(range(2015,2025))
    for key,m in result["pooled"].items():
        annual=[f["models"][key] for f in folds]
        assert sum(a["n"] for a in annual)==m["n"]==78688
        check(np.sqrt(sum(a["n"]*a["rmse"]**2 for a in annual)/m["n"]),m["rmse"])
        for metric in ("mae","bias"):
            check(sum(a["n"]*a[metric] for a in annual)/m["n"],m[metric])
        for t in result["thresholds"]:
            name=str(t); s=m["screening"][name]
            for k in ("tp","fp","fn","tn"):
                assert sum(a["screening"][name][k] for a in annual)==s[k]
            tp,fp,fn,tn=(s[k] for k in ("tp","fp","fn","tn"))
            check([tp/(tp+fp),tp/(tp+fn),2*tp/(2*tp+fp+fn)],[s["precision"],s["recall"],s["f1"]])
    print("All pooled count and weighted error checks passed.",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path);p.add_argument("hourly",type=Path);p.add_argument("result",type=Path)
    a=p.parse_args();run(a.raw,a.hourly,json.loads(a.result.read_text()))
