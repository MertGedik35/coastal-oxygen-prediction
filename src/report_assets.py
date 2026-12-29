"""Generate final-report graphics and tables from pinned public aggregates only."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SOURCES = {
    "results/threshold-development-2024.json": "1b6c52b1265e503e4bc4df4847645b40475904c8b39db5bda1e7cb880702fc0a",
    "results/threshold-saved-test-2025.json": "13328c9e712f171ff228650cb8f8270e34a440765964b2c13f52640c86bbeddc",
    "results/observed-prevalence-shift.json": "50f1cb2eb3fbd5ee148bf4b953e1e09e0f4857e92303a5a29333eb13210c9f6e",
    "results/paired-development-years.json": "196f4ca9563c14e3375b2837c26fbb432851a21a02ec01e3a5bb874949541b6d",
    "rmse-experiment-provenance.md": "358874453c399536f8a5b2130560b940196411a59bfcbc5b89a1e7c3298741aa",
}
BLUE, ORANGE, GRAY = "#0072B2", "#D55E00", "#626D78"
PERIODS = {"training_2003_2023": "2003–2023 training", "validation_2024": "2024 validation",
           "test_2025": "2025 test period"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def checked_sources(root):
    values = []
    for relative, digest in SOURCES.items():
        data = (Path(root) / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected source hash: {relative}")
        values.append(json.loads(data) if relative.endswith(".json") else data.decode("utf-8"))
    return values


def near(a, b):
    if not np.isclose(a, b, rtol=0, atol=1e-10):
        raise ValueError(f"Aggregate mismatch: {a} vs {b}")


def validate(dev, test, prevalence, paired):
    for group in (dev, test):
        near(group["actual_threshold_mg_L"], 5)
        near(group["selected_development_threshold_mg_L"], 5.5)
        if [x["alert_threshold_mg_L"] for x in group["rows"]] != [5, 5.5, 6]:
            raise ValueError("Unexpected threshold grid")
        for x in group["rows"]:
            near(x["tp"] + x["fp"] + x["fn"] + x["tn"], x["n"])
            near(x["tp"] + x["fn"], x["actual_low"])
            near(x["tp"] + x["fp"], x["predicted_low"])
            near(x["precision"], x["tp"] / x["predicted_low"])
            near(x["recall"], x["tp"] / x["actual_low"])
            near(x["f1"], 2*x["tp"] / (2*x["tp"] + x["fp"] + x["fn"]))
    if test["test_threshold_selection"] or test["new_test_predictions"] or paired["test_used"]:
        raise ValueError("Unexpected evaluation scope")
    for group in ("periods", "annual", "monthly"):
        for row in prevalence[group]:
            near(row["hourly_prevalence"], row["hourly_low"] / row["hourly_n"])
            near(row["hourly_coverage"], row["hourly_n"] / row["possible_calendar_hours"])
    periods = {r["period"]: r for r in prevalence["periods"]}
    for group, key in [(dev, "validation_2024"), (test, "test_2025")]:
        for x in group["rows"]:
            near(x["n"], periods[key]["hourly_n"])
            near(x["actual_low"], periods[key]["hourly_low"])
    if [f["year"] for f in paired["folds"]] != list(range(2015, 2025)):
        raise ValueError("Unexpected development folds")
    for name, pooled in paired["pooled"].items():
        for metric in ("n", "actual_low_do", "true_positive", "false_positive", "false_negative", "true_negative"):
            near(pooled[metric], sum(f["models"][name][metric] for f in paired["folds"]))
        near(pooled["rmse"], np.sqrt(sum(f["models"][name]["n"]*f["models"][name]["rmse"]**2
                                          for f in paired["folds"]) / pooled["n"]))
    for k in ("rmse", "mae", "r2"):
        near(dev["validation_reference"][k], paired["folds"][-1]["models"]["HGB8"][k])
    near(prevalence["month_standardization"]["observed_difference"],
         prevalence["month_standardization"]["month_composition_difference"] +
         prevalence["month_standardization"]["within_month_difference"])


def write_csv(path, rows):
    rows = list(rows)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def tables(out, dev, test, prevalence, paired, provenance):
    write_csv(out/"threshold-metrics.csv", ({"period": group["stage"], "actual_threshold_mg_L": 5,
              "development_selected": r["alert_threshold_mg_L"] == 5.5, **r}
              for group in (dev,test) for r in group["rows"]))
    write_csv(out/"prevalence-and-coverage.csv", (
        {"aggregation": kind, "period": r.get("period", str(r.get("year", ""))), "month": r.get("month", ""),
         **{k:r[k] for k in ("hourly_n","hourly_low","hourly_prevalence","possible_calendar_hours",
                             "hourly_coverage","raw_do_available_hours","raw_do_hour_coverage")}}
        for kind in ("periods","annual","monthly") for r in prevalence[kind]))
    write_csv(out/"month-standardization.csv", ({"component": key, "fraction": value, "percentage_points": 100*value}
        for key,value in prevalence["month_standardization"].items() if isinstance(value,(int,float))))
    write_csv(out/"monthly-covariates.csv", (
        {"period": r["period"], "month": r["month"], "n": r["hourly_n"], "variable": var, **v}
        for r in prevalence["monthly"] for var,v in r["hourly_covariates"].items()))
    write_csv(out/"paired-model-metrics.csv", (
        {"scope": scope, "year": year, "training_n": train_n, "model": model, **m}
        for scope,year,train_n,models in [
            *(("annual",f["year"],f["train_n"],f["models"]) for f in paired["folds"]),
            ("pooled", "", "", paired["pooled"])]
        for model,m in models.items()))
    # Copy the five recorded stage tables verbatim, avoiding transcription of numeric values.
    sections = provenance.split("\n## ")
    selected = []
    for section in sections[1:]:
        title, body = section.split("\n",1)
        rows = [line for line in body.splitlines() if line.startswith("|")]
        if rows:
            selected.append("## "+title+"\n\n"+"\n".join(rows))
    if len(selected) != 5:
        raise ValueError("Expected five provenance tables")
    (out/"rmse-configurations.md").write_text(
        "# RMSE experiment configurations\n\nAll RMSE values are mg/L. Tables copied from "
        "[verified experiment provenance](../rmse-experiment-provenance.md); see source for caveats. "
        "Not all stages are directly comparable. A–D are development; E is the consumed 2025 test.\n\n"
        +"\n\n".join(selected)+"\n", encoding="utf-8")


def style():
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,
                         "axes.spines.right":False,"axes.grid":True,"axes.axisbelow":True,
                         "grid.color":"#D9E1E6","grid.linewidth":.6,"svg.fonttype":"none",
                         "svg.hashsalt":"jug-bay-report-assets-v1","figure.facecolor":"white",
                         "savefig.facecolor":"white","axes.labelcolor":"#18242C",
                         "text.color":"#18242C","axes.titleweight":"bold"})


def figures(out, dev, test, prevalence, paired, formats):
    style()

    def save(fig, name):
        for fmt in formats:
            meta = {"Date": None} if fmt == "svg" else ({"CreationDate": None,"ModDate": None} if fmt=="pdf" else {})
            fig.savefig(out/f"{name}.{fmt}", dpi=300, metadata=meta, bbox_inches="tight", pad_inches=.14)
        plt.close(fig)

    fig, axes = plt.subplots(2,2,figsize=(10,7),layout="constrained")
    for i,(group,title) in enumerate(((dev,"2024 development (n=7,835)"),(test,"2025 saved test (n=8,050)"))):
        r=group["rows"]; t=[x["alert_threshold_mg_L"] for x in r]
        ax=axes[i,0]
        for k,c,marker in (("precision",BLUE,"o"),("recall",ORANGE,"s")):
            vals=[100*x[k] for x in r];ax.plot(t,vals,marker=marker,color=c,label=k.capitalize(),linewidth=2)
            for j,(x,y) in enumerate(zip(t,vals)):
                other=100*r[j]["recall" if k=="precision" else "precision"]
                ax.annotate(f"{y:.1f}",(x,y),xytext=(0,8 if y>=other else -13),textcoords="offset points",ha="center",color=c,fontsize=9)
        ax.axvline(5.5,ls="--",color=GRAY,lw=1,label="2024-selected cutoff");ax.set(title=title,ylabel="Metric (%)",ylim=(0,110),xticks=t,xlabel="Predicted DO alert cutoff (mg/L)")
        ax.legend(loc="lower right",frameon=False)
        ax=axes[i,1]
        x=np.arange(3)
        for offset,key,c in ((-.18,"fp",BLUE),(.18,"fn",ORANGE)):
            bars=ax.bar(x+offset,[a[key] for a in r],.36,color=c,label={"fp":"False positives","fn":"False negatives"}[key])
            ax.bar_label(bars,fontsize=9,padding=3)
        ax.set(title="False alerts and missed low-DO hours",ylabel="Hourly observations",xticks=x,xticklabels=t,xlabel="Predicted DO alert cutoff (mg/L)")
        ax.set_ylim(0,max(max(a["fp"],a["fn"]) for a in r)*1.32);ax.legend(frameon=False)
    fig.suptitle("Alert sensitivity | observed low DO is always < 5 mg/L",fontsize=15,fontweight="bold")
    save(fig,"01-threshold-tradeoff")

    annual=prevalence["annual"]; years=[r["year"] for r in annual]
    fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True,layout="constrained")
    ax=axes[0]; rates=[100*r["hourly_prevalence"] for r in annual]
    ax.bar(years,rates,color=[ORANGE if y==2025 else BLUE for y in years])
    ax.axhline(100*prevalence["periods"][0]["hourly_prevalence"],ls="--",color=GRAY,label="2003–2023 pooled rate")
    ax.annotate(f"{rates[-1]:.2f}%\n1,664 / 8,050",(2025,rates[-1]),xytext=(-5,7),textcoords="offset points",ha="right",fontsize=9)
    ax.set(ylabel="Observed low DO (%)",ylim=(0,max(rates)*1.3));ax.legend(frameon=False,loc="upper left")
    ax=axes[1]; ax.bar(years,[r["hourly_n"] for r in annual],color=[ORANGE if y==2025 else BLUE for y in years])
    ax.set(ylabel="Retained hourly observations",xlabel="Calendar year",xticks=years);ax.tick_params(axis="x",rotation=50)
    fig.suptitle("Annual observed low-DO prevalence and denominators",fontsize=15,fontweight="bold")
    save(fig,"02-annual-prevalence")

    fig,axes=plt.subplots(2,1,figsize=(9,6),sharex=True,layout="constrained")
    for period,c,marker in zip(PERIODS,(BLUE,GRAY,ORANGE),("o","^","s")):
        m=[r for r in prevalence["monthly"] if r["period"]==period]
        for ax,key in zip(axes,("hourly_prevalence","hourly_coverage")):
            ax.plot([r["month"] for r in m],[100*r[key] for r in m],color=c,marker=marker,label=PERIODS[period],lw=2)
    axes[0].set(ylabel="Observed low DO (%)",ylim=(0,100));axes[0].legend(frameon=False,ncol=3,loc="upper left")
    axes[1].set(ylabel="Retained calendar hours (%)",xlabel="Month",ylim=(0,105),xticks=range(1,13),xticklabels=MONTHS)
    fig.suptitle("Monthly prevalence and complete-hour availability",fontsize=15,fontweight="bold")
    save(fig,"03-monthly-prevalence-coverage")

    fig,axes=plt.subplots(2,2,figsize=(10,6),sharex=True,layout="constrained")
    for ax,var,unit in zip(axes.flat,("temperature","ph","salinity","depth"),("Temperature (°C)","pH","Salinity (ppt)","Sampling depth (m)")):
        for period,c,marker in zip(PERIODS,(BLUE,GRAY,ORANGE),("o","^","s")):
            m=[r for r in prevalence["monthly"] if r["period"]==period]
            ax.plot([r["month"] for r in m],[r["hourly_covariates"][var]["mean"] for r in m],color=c,marker=marker,label=PERIODS[period],lw=1.7)
        ax.set(ylabel=unit,xticks=range(1,13),xticklabels=MONTHS);ax.tick_params(axis="x",rotation=45)
    axes[0,0].legend(frameon=False,fontsize=8,loc="upper left")
    fig.suptitle("Monthly covariate means | descriptive, not causal",fontsize=15,fontweight="bold")
    save(fig,"04-monthly-covariates")

    folds=paired["folds"]; years=[f["year"] for f in folds]
    fig,axes=plt.subplots(2,1,figsize=(9,6),sharex=True,layout="constrained")
    for name,c,marker in (("HGB8",BLUE,"o"),("HGB9",ORANGE,"s")):
        axes[0].plot(years,[f["models"][name]["rmse"] for f in folds],label=f"HGB({name[-1]})",color=c,marker=marker,lw=2)
        axes[1].plot(years,[100*f["models"][name]["low_do_recall"] for f in folds],label=f"HGB({name[-1]})",color=c,marker=marker,lw=2)
    axes[0].set(ylabel="RMSE (mg/L)",ylim=(0.5,0.9));axes[0].legend(frameon=False)
    axes[1].set(ylabel="Low-DO recall (%)",ylim=(0,100),xlabel="Validation year",xticks=years)
    fig.suptitle("Paired development folds | HGB(8) vs HGB(9)",fontsize=15,fontweight="bold")
    save(fig,"05-paired-model-comparison")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=Path("docs"))
    p.add_argument("--output",type=Path,default=Path("docs/report-assets"))
    p.add_argument("--formats",nargs="+",choices=["svg","png","pdf"],default=["svg"])
    args=p.parse_args()
    dev,test,prevalence,paired,provenance=checked_sources(args.source)
    validate(dev,test,prevalence,paired)
    args.output.mkdir(parents=True,exist_ok=True)
    tables(args.output,dev,test,prevalence,paired,provenance)
    figures(args.output,dev,test,prevalence,paired,args.formats)


if __name__=="__main__":
    main()
