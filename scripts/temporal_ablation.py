"""Rolling-origin Ridge research candidates on identical, observed MODIS targets."""
import argparse
import json
import math
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from provenance import atomic_json, new_directory
from registry import sha256

KEYS=["city","origin","date","h"]
FEATURES={"lag":["current"], "cycle":["current","sin","cos"],
    "rolling":["current","sin","cos","lag1","past3","past6"],
    "annual":["current","sin","cos","lag1","past3","past6","seasonal"]}
SEASONS={12:"Kış",1:"Kış",2:"Kış",3:"İlkbahar",4:"İlkbahar",5:"İlkbahar",
        6:"Yaz",7:"Yaz",8:"Yaz",9:"Sonbahar",10:"Sonbahar",11:"Sonbahar"}


def samples(source):
    df=pd.read_csv(source,parse_dates=["date"])
    years=range(df.date.min().year,df.date.max().year+1)
    grid=pd.DatetimeIndex([pd.Timestamp(y,1,1)+pd.Timedelta(days=d) for y in years for d in range(0,361,8)])
    parts=[]
    for city,g in df.groupby("city"):
        s=g.set_index("date").lst.reindex(grid)
        hist=pd.DataFrame(dict(current=s,lag1=s.shift(1),past3=s.rolling(3,min_periods=2).mean(),
                               past6=s.rolling(6,min_periods=3).mean()),index=grid)
        for h in range(1,5):
            a=hist.copy()
            a["city"]=city
            a["origin"]=grid
            a["date"]=pd.Series(grid,index=grid).shift(-h)
            a["h"]=h
            a["actual"]=s.shift(-h)
            a["seasonal"]=s.shift(46-h)
            phase=(a.date.dt.dayofyear-1)*2*np.pi/365.2425
            a["sin"]=np.sin(phase)
            a["cos"]=np.cos(phase)
            parts.append(a.dropna())
    return pd.concat(parts,ignore_index=True)


def scores(g):
    err=(g.prediction-g.actual).to_numpy()
    total=((g.actual-g.actual.mean())**2).sum()
    return dict(n=len(g),mae=np.abs(err).mean(),rmse=np.sqrt(np.mean(err**2)),bias=err.mean(),
                r2=1-(err**2).sum()/total if total>0 else np.nan)


def run(source, frozen_file, output):
    data=samples(source)
    frozen=pd.read_csv(frozen_file,parse_dates=["date","origin"])
    climate=pd.read_csv("results/revision/climate/province-climate.csv").set_index("city").climate
    predictions,folds,intervals=[],[],[]
    with new_directory(output) as stage:
        for h,all_dates in data.groupby("h"):
            test=all_dates[all_dates.date.dt.year>=2026].copy()
            train=all_dates[all_dates.date.dt.year<=2022]
            cal=all_dates[all_dates.date.dt.year==2023]
            for name,features in FEATURES.items():
                candidates=[]
                for alpha in (1.,10.,100.):
                    losses=[]
                    for val_year in (2021,2022):
                        sub=train[train.date.dt.year<val_year]
                        val=train[train.date.dt.year==val_year]
                        # The first validation origins must already have seen all training labels.
                        val=val[val.origin>sub.date.max()]
                        model=make_pipeline(StandardScaler(),Ridge(alpha=alpha)).fit(sub[features],sub.actual)
                        loss=np.square(model.predict(val[features])-val.actual).mean()
                        losses.append(loss)
                        folds.append(dict(group=name,h=h,alpha=alpha,year=val_year,rmse=np.sqrt(loss),n=len(val)))
                    candidates.append((np.mean(losses),alpha))
                alpha=min(candidates)[1]
                model=make_pipeline(StandardScaler(),Ridge(alpha=alpha)).fit(train[features],train.actual)
                cal_valid=cal[cal.origin>train.date.max()]
                residual=np.sort(np.abs(model.predict(cal_valid[features])-cal_valid.actual))
                q=residual[min(len(residual),math.ceil((len(residual)+1)*.9))-1]
                est=model.predict(test[features])
                out=test[KEYS+["actual"]].copy()
                out["model"]="Ridge-"+name
                out["prediction"]=est
                predictions.append(out)
                intervals.append(dict(model="Ridge-"+name,h=h,alpha=alpha,calibration_n=len(residual),
                    n=len(test),half_width_c=q,width_c=2*q,empirical_coverage=np.mean(np.abs(est-test.actual)<=q)))
                joblib.dump(model,stage/f"ridge-{name}-{h}.joblib")
            naive=test[KEYS+["actual"]].copy()
            naive["model"]="SeasonalNaive"
            naive["prediction"]=test.seasonal
            predictions.append(naive)
        predicted=pd.concat(predictions,ignore_index=True)
        common=predicted[KEYS].drop_duplicates()
        for _,g in frozen.groupby("model"):
            if g.duplicated(KEYS).any():
                raise ValueError("Duplicate frozen predictions")
            common=common.merge(g[KEYS],on=KEYS,validate="one_to_one")
        frozen=frozen.merge(common,on=KEYS,validate="many_to_one")
        candidates=predicted.merge(common,on=KEYS,validate="many_to_one")
        aligned=frozen.merge(candidates[candidates.model.eq("SeasonalNaive")][KEYS+["actual"]],on=KEYS)
        if not np.allclose(aligned.actual_x,aligned.actual_y,atol=1e-5):
            raise ValueError("Observed targets disagree")
        d=pd.concat([candidates,frozen[KEYS+["actual","model","prediction"]]],ignore_index=True)
        d["season"]=d.date.dt.month.map(SEASONS)
        d["climate"]=d.city.map(climate)
        if d.climate.isna().any() or d.groupby("model").size().nunique()!=1:
            raise ValueError("Incomplete comparison")
        rows=[]
        for level in [[],["h"],["season"],["city"],["climate"],["season","h"]]:
            for key,g in d.groupby(["model",*level]):
                rows.append(dict(dimension="|".join(level) or "pooled",**dict(zip(["model",*level],key)),**scores(g)))
        summary=pd.DataFrame(rows)
        summary.to_csv(stage/"scores.csv",index=False)
        summary[summary.dimension.eq("city")].groupby("model")[["rmse","mae","bias","r2"]].mean().to_csv(stage/"city-macro.csv")
        d.to_csv(stage/"paired-predictions.csv.gz",index=False,compression={"method":"gzip","mtime":0})
        pd.DataFrame(folds).to_csv(stage/"rolling-validation.csv",index=False)
        pd.DataFrame(intervals).to_csv(stage/"intervals.csv",index=False)
        atomic_json(stage/"manifest.json",dict(source_sha256=sha256(source),frozen_sha256=sha256(frozen_file),
            test="2026 retrospective; no test-based model selection or activation",matched_keys=len(common),
            training="through 2022; expanding validation in 2021 and 2022",calibration="2023 pooled residuals per horizon; retrospective coverage measured before frozen-key intersection",
            dependence="Nominal 90% intervals do not guarantee conditional or independent time-series coverage",
            origin="Composite start. Actual publication timestamps unavailable for historic hindcasts.",
            features=FEATURES,files={p.name:sha256(p) for p in stage.iterdir() if p.is_file()}))
        print(summary[summary.dimension.eq("pooled")][["model","n","mae","rmse","bias","r2"]].to_string(index=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("source","frozen","out"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args()
    run(a.source,a.frozen,a.out)
