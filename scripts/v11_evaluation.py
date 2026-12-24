"""Evaluate frozen forecasts, attach calibrated uncertainty only for matching versions."""
from pathlib import Path
import json
import math
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score
from temporal_ablation import scores, SEASONS, KEYS
from registry import sha256

ROOT=Path("results/v11")
def main():
    source=pd.read_csv("results/v10/province-source.csv")
    d=pd.read_csv(ROOT/"frozen/common_three.csv",parse_dates=["origin","date"])
    if d.duplicated([*KEYS,"model"]).any() or not d.groupby(KEYS).model.nunique().eq(3).all() or d.groupby(KEYS).actual.nunique().max()!=1:
        raise ValueError("Mismatched test observations")
    if not (d.origin<d.date).all():
        raise ValueError("Input date reaches target")
    cal=d[d.date.dt.year.isin([2024,2025])]
    test=d[(d.date.dt.year==2026)&(d.origin>cal.date.max())].copy()
    test["season"]=test.date.dt.month.map(SEASONS)
    table=[];ui=[]
    versions=json.loads(Path("results/v10/snapshot.json").read_text(encoding="utf8"))["release"]["platform"]["model_versions"]
    for city in sorted(source.city.unique()):
        for model in ["LSTM","XGBoost","SeasonalNaive"]:
            for h in range(1,5):
                def subset(f):
                    return f[f.city.eq(city)&f.model.eq(model)&f.h.eq(h)]
                c=subset(cal)
                t=subset(test)
                residual=np.sort(abs(c.prediction-c.actual))
                q=residual[min(len(c),math.ceil(.9*(len(c)+1)))-1] if len(c)>=20 else None
                err=t.prediction-t.actual
                coverage=float((abs(err)<=q).mean()) if q is not None and len(t) else None
                row=dict(city=city,model=model,h=h,calibration_n=len(c),test_n=len(t),half_width=q,coverage=coverage,version=versions.get(model))
                ui.append(row)
                for season,ss in [("Tümü",t),*((s,t[t.season.eq(s)]) for s in sorted(set(SEASONS.values())))]:
                    stats=scores(ss) if len(ss) else dict(n=0,mae=None,rmse=None,bias=None,r2=None)
                    if len(ss)>1 and ss.actual.var()>0:
                        assert np.isclose(stats["r2"],r2_score(ss.actual,ss.prediction))
                    e=ss.prediction-ss.actual
                    table.append(dict(**row,season=season,**stats,p10=e.quantile(.10),p90=e.quantile(.90),low_support=len(ss)<20,covered=((abs(e)<=q).sum() if q is not None else None)))
    pd.DataFrame(table).to_csv(ROOT/"by-city-season-horizon.csv",index=False)
    Path("web/src/v11-uncertainty.json").write_text(json.dumps(ui,ensure_ascii=False,allow_nan=False,separators=(",",":")),encoding="utf8")
    ledger=pd.read_csv(ROOT/"recorded-forecasts.csv")
    ledger["issued"]=pd.to_datetime(ledger.generated_at_utc,utc=True,format="mixed")
    ledger["pre_target"]=ledger.issued<pd.to_datetime(ledger.target_date,utc=True)
    joined=ledger.merge(source[["city","date","lst"]],left_on=["city","target_date"],right_on=["city","date"],how="left",validate="many_to_one")
    joined["actual"]=joined.lst
    live=joined[joined.pre_target & joined.lst.notna()]
    data=dict(calibration_start=str(cal.date.min()),calibration_end=str(cal.date.max()),first_test_origin=str(test.origin.min()),paired_test_keys=test[KEYS].drop_duplicates().shape[0],ledger_rows=len(ledger),pre_target=int(ledger.pre_target.sum()),matched_observed=len(live),late_with_observation=int((~joined.pre_target & joined.lst.notna()).sum()),prospective_scores={m:scores(g) for m,g in live.groupby("model")},interval_n=sum(r["half_width"] is not None for r in ui))
    (ROOT/"audit.json").write_text(json.dumps(data,indent=2),encoding="utf8")
    joined.to_csv(ROOT/"ledger-audit.csv",index=False)
if __name__=="__main__":
    main()
