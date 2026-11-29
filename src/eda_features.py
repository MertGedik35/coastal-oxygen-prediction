"""Training-only EDA and calendar-feature comparison on 2024 validation data."""
import argparse
import json
import time
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
FEATURES=['temperature','salinity','ph','turbidity','depth']
CALENDAR=['season_sin','season_cos','hour_sin','hour_cos']

def analyze(csv,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    df=pd.read_csv(csv,parse_dates=['timestamp']); df=df.loc[df.timestamp.dt.year<=2024].copy()
    t=df.timestamp.dt; hour=t.hour+t.minute/60; day=t.dayofyear-1+hour/24
    for name,value,period in [('season',day,365.25),('hour',hour,24)]:
        df[f'{name}_sin']=np.sin(2*np.pi*value/period); df[f'{name}_cos']=np.cos(2*np.pi*value/period)
    train=df.loc[df.timestamp.dt.year<=2023]; val=df.loc[df.timestamp.dt.year==2024]
    if train.empty or val.empty: raise ValueError('Training and validation data required')
    cols=FEATURES+['do']; labels=['Temperature (°C)','Salinity (ppt)','pH','Turbidity (NTU)','Depth (m)','DO (mg/L)']
    train[cols].describe().T.to_csv(out/'summary.csv'); corr=train[cols].corr(); corr.to_csv(out/'correlation.csv')
    for name in ['distributions','boxplots']:
        fig,axes=plt.subplots(2,3,figsize=(11,6.5))
        for ax,col,label in zip(axes.flat,cols,labels):
            if name=='distributions': ax.hist(train[col],bins=40); ax.set_ylabel('Count')
            else: ax.boxplot(train[col],vert=False,flierprops={'markersize':1}); ax.set_yticks([])
            ax.set_xlabel(label)
        fig.tight_layout(); fig.savefig(out/f'{name}.png',dpi=180); plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,6)); im=ax.imshow(corr,vmin=-1,vmax=1,cmap='coolwarm'); fig.colorbar(im,ax=ax); ax.set_xticks(range(6),labels,rotation=45,ha='right'); ax.set_yticks(range(6),labels)
    for i in range(6):
        for j in range(6): ax.text(j,i,f'{corr.iloc[i,j]:.2f}',ha='center',va='center')
    fig.tight_layout(); fig.savefig(out/'correlation.png',dpi=180); plt.close(fig)
    sample=train.sample(min(8000,len(train)),random_state=42); fig,ax=plt.subplots(figsize=(7,5)); ax.scatter(sample.temperature,sample.do,s=5,alpha=.2); ax.axhline(5,ls='--'); ax.set(xlabel=labels[0],ylabel=labels[-1]); fig.tight_layout(); fig.savefig(out/'temperature_do.png',dpi=180); plt.close(fig)
    for name,grouping in [('month',train.timestamp.dt.month),('hour',train.timestamp.dt.hour)]:
        stats=train.groupby(grouping).do.agg(median='median',q25=lambda x:x.quantile(.25),q75=lambda x:x.quantile(.75),count='size',low_fraction=lambda x:(x<5).mean()); stats.to_csv(out/f'{name}_do.csv')
        fig,ax=plt.subplots(figsize=(8,4)); ax.plot(stats.index,stats['median'],marker='o'); ax.fill_between(stats.index,stats.q25,stats.q75,alpha=.2,label='Interquartile range'); ax.axhline(5,ls='--',label='5 mg/L'); ax.set(xlabel=name.title(),ylabel='DO (mg/L)',xticks=stats.index); ax.legend(); fig.tight_layout(); fig.savefig(out/f'{name}_do.png',dpi=180); plt.close(fig)
    reference = val.timestamp.dt.month.map(train.groupby(train.timestamp.dt.month).do.median()).fillna(train.do.median()).to_numpy()
    actual=val.do.to_numpy(); low=actual<5; alert=reference<5; tp=int((low&alert).sum())
    rows=[dict(model='seasonal_median',features='month',mae=mean_absolute_error(actual,reference),rmse=np.sqrt(mean_squared_error(actual,reference)),r2=r2_score(actual,reference),low_do_recall=tp/int(low.sum()) if low.any() else None,low_do_precision=tp/int(alert.sum()) if alert.any() else None,fit_predict_seconds=None)]
    pd.DataFrame(rows).to_csv(out/'feature_ablation.csv',index=False)
    for feature_set,features in [('measured',FEATURES),('measured_calendar',FEATURES+CALENDAR)]:
        models={'ridge':make_pipeline(StandardScaler(),Ridge(alpha=1.0)), 'hist_gradient_boosting':HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=31,early_stopping=False,random_state=42),'random_forest':RandomForestRegressor(n_estimators=100,max_depth=16,min_samples_leaf=5,n_jobs=4,random_state=42,warm_start=True)}
        for name,model in models.items():
            start=time.perf_counter()
            if name=='random_forest':
                for trees in range(10,101,10):
                    model.set_params(n_estimators=trees)
                    model.fit(train[features],train.do)
            else:
                model.fit(train[features],train.do)
            pred=model.predict(val[features]); elapsed=time.perf_counter()-start
            actual=val.do.to_numpy(); low=actual<5; alert=pred<5; tp=int((low&alert).sum())
            rows.append(dict(model=name,features=feature_set,mae=mean_absolute_error(actual,pred),rmse=np.sqrt(mean_squared_error(actual,pred)),r2=r2_score(actual,pred),low_do_recall=tp/int(low.sum()) if low.any() else None,low_do_precision=tp/int(alert.sum()) if alert.any() else None,fit_predict_seconds=elapsed)); print(rows[-1],flush=True); pd.DataFrame(rows).to_csv(out/'feature_ablation.csv',index=False)
    (out/'run_metadata.json').write_text(json.dumps(dict(train_rows=len(train),validation_rows=len(val),pandas=pd.__version__,numpy=np.__version__,scikit_learn=sklearn.__version__),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('csv'); p.add_argument('--output',required=True); a=p.parse_args(); analyze(a.csv,a.output)
