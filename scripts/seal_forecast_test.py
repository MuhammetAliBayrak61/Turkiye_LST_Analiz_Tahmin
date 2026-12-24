"""Seal future forecast rows before observation, or score a sealed release once its targets arrive."""
import argparse
import json
from pathlib import Path
import pandas as pd
from provenance import atomic_json,new_directory,now
from registry import sha256

KEYS=["city","target_date","model","model_version","h","origin"]
def seal(prepared,out):
    csv=prepared/"latest-province.csv"
    source=pd.read_csv(csv)
    if source.duplicated(["city","date","model","h","origin"]).any():raise ValueError("Ambiguous forecast ID")
    stamp=pd.Timestamp.now(tz="UTC")
    when=pd.to_datetime(source.forecast_generated_at_utc,utc=True)
    target=pd.to_datetime(source.date,utc=True)
    selected=source[source.publishable & (target>stamp) & (when<=stamp) & (when<target)].copy()
    if selected.empty:raise ValueError("No unseen future forecast targets")
    selected=selected.rename(columns={"date":"target_date","version":"model_version"})
    with new_directory(out) as stage:
        file=stage/"predictions.csv"
        selected[KEYS+["prediction","forecast_generated_at_utc","data_version"]].to_csv(file,index=False)
        atomic_json(stage/"preregistration.json",dict(status="sealed_before_target",sealed_at=stamp.isoformat(),
            predictions_sha256=sha256(file),snapshot_sha256=sha256(prepared/"snapshot.json"),input_sha256=sha256(csv),rows=len(selected),
            cities=selected.city.nunique(),target_dates=sorted(selected.target_date.unique().tolist()),
            protocol="Frozen province predictions; evaluate only first published QA-passing observations. Pair by province and composite start. Positive bias is a warm error. No selection or retraining.",
            incomplete="Missing observations remain explicitly unscored."))

def score(sealed,observed,out):
    from temporal_ablation import scores
    m=json.loads((sealed/"preregistration.json").read_text('utf8'))
    if sha256(sealed/"predictions.csv")!=m["predictions_sha256"]:raise ValueError("Sealed predictions changed")
    pred=pd.read_csv(sealed/"predictions.csv")
    obs=pd.read_csv(observed,usecols=["city","date","lst"]).rename(columns={"date":"target_date","lst":"actual"})
    joined=pred.merge(obs,on=["city","target_date"],how="left",validate="many_to_one")
    available=joined.dropna(subset=["actual"])
    if available.empty:raise ValueError("No verified target observations are available yet")
    if not all(pd.to_datetime(available.target_date,utc=True)>pd.Timestamp(m["sealed_at"])):
        raise ValueError("Seal does not precede all scored targets")
    with new_directory(out) as stage:
        joined.to_csv(stage/"matched-coverage.csv",index=False)
        pd.DataFrame([dict(model=k[0],h=k[1],**scores(g)) for k,g in available.groupby(["model","h"])]).to_csv(stage/"scores.csv",index=False)
        atomic_json(stage/"manifest.json",dict(scored_at=now(),source_sha256=sha256(observed),sealed_sha256=m["predictions_sha256"],
            total=len(joined),matched=len(available),missing=len(joined)-len(available)))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="operation",required=True)
    a=sub.add_parser("seal");a.add_argument("prepared",type=Path);a.add_argument("out",type=Path)
    a=sub.add_parser("score");a.add_argument("sealed",type=Path);a.add_argument("observed",type=Path);a.add_argument("out",type=Path)
    a=p.parse_args()
    if a.operation=="seal":seal(a.prepared,a.out)
    else:score(a.sealed,a.observed,a.out)
