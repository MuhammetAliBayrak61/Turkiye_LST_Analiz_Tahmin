"""Manual research run. Evaluation output never changes the active model registry."""
from pathlib import Path
import json
import math
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingRegressor
from xgboost import XGBRegressor
from temporal_ablation import samples, scores, KEYS, SEASONS
from registry import sha256

def main():
    source=Path("results/v10/province-source.csv")
    out=Path("results/v10/temporal")
    out.mkdir(exist_ok=False)
    df=pd.read_csv(source,parse_dates=["date"])
    data=samples(source)
    # Preserve missing periods on the native MODIS calendar before windowing.
    dates=pd.DatetimeIndex([pd.Timestamp(y,1,1)+pd.Timedelta(days=d) for y in sorted(df.date.dt.year.unique()) for d in range(0,361,8)])
    pieces=[]
    for city,g in df.groupby("city"):
        s=g.set_index("date").lst.reindex(dates)
        history=pd.DataFrame({"city":city,"origin":dates})
        for w in (8,16,24):
            history[f"mean{w}"]=s.rolling(w,min_periods=1).mean().to_numpy()
            history[f"count{w}"]=s.rolling(w,min_periods=1).count().to_numpy()
        pieces.append(history)
    data=data.merge(pd.concat(pieces),on=["city","origin"],validate="many_to_one")
    frozen=pd.read_csv("results/v8-20261212/province-evaluation/common_three.csv",parse_dates=["date","origin"])
    common=data[KEYS].drop_duplicates()
    for _,g in frozen.groupby("model"):
        common=common.merge(g[KEYS],on=KEYS,validate="one_to_one")
    paired=frozen.merge(common,on=KEYS,validate="many_to_one")
    records=[paired[KEYS+["actual","model","prediction"]]]
    intervals=[]
    for h,g in data.groupby("h"):
        train=g[g.date.dt.year<=2022]
        cal=g[(g.date.dt.year==2023)&(g.origin>train.date.max())]
        test=g.merge(common,on=KEYS,validate="one_to_one")
        test=test[test.date.dt.year==2026]
        for w in (8,16,24):
            f=["current","lag1","seasonal","sin","cos",f"mean{w}",f"count{w}"]
            estimators={"Ridge":make_pipeline(StandardScaler(),Ridge(alpha=10)),
                "HistGB":HistGradientBoostingRegressor(max_iter=70,max_leaf_nodes=15,random_state=10),
                **{f"XGB-depth{d}":XGBRegressor(n_estimators=70,max_depth=d,n_jobs=2,random_state=10) for d in (2,4)}}
            for label,model in estimators.items():
                model.fit(train[f],train.actual)
                name=f"{label}-{w}"
                est=test[KEYS+["actual"]].copy()
                est["prediction"]=model.predict(test[f])
                est["model"]=name
                residual=np.sort(np.abs(model.predict(cal[f])-cal.actual))
                width=residual[min(len(residual),math.ceil((len(residual)+1)*.90))-1]
                error=(est.prediction-est.actual).abs()
                intervals.append(dict(model=name,h=h,calibration_n=len(cal),n=len(test),half_width=width,coverage=(error<=width).mean()))
                records.append(est)
    d=pd.concat(records,ignore_index=True)
    d=d[d.date.dt.year.eq(2026)]
    if d.duplicated(["model",*KEYS]).any() or d.groupby(KEYS).model.nunique().min()!=d.model.nunique() or d.groupby(KEYS).actual.agg(lambda x:x.max()-x.min()).max()>1e-5:
        raise ValueError("Non-paired comparison")
    d["season"]=d.date.dt.month.map(SEASONS)
    rows=[]
    for dims in ([],["city"],["h"],["season"],["city","season","h"]):
        for key,x in d.groupby(["model",*dims]):
            rows.append(dict(dimension="+".join(dims) or "overall",**dict(zip(["model",*dims],key)),**scores(x),p10=(x.prediction-x.actual).quantile(.1),p90=(x.prediction-x.actual).quantile(.9)))
    pd.DataFrame(rows).to_csv(out/"scores.csv",index=False)
    pd.DataFrame(intervals).to_csv(out/"intervals.csv",index=False)
    d.to_csv(out/"predictions.csv.gz",index=False)
    (out/"manifest.json").write_text(json.dumps(dict(source_sha256=sha256(source),paired_keys=d[KEYS].drop_duplicates().shape[0],training="through 2022",calibration="2023",evaluation="retrospective 2026; no test selection",model_count=d.model.nunique())),encoding="utf8")
if __name__=="__main__":
    main()
