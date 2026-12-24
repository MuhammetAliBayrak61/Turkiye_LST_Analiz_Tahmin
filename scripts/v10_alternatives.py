"""Manual fixed-architecture trials. No deployment, registry mutation or scheduled training."""
import os
os.environ.setdefault("KERAS_BACKEND","jax")
from pathlib import Path
import json
import keras
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from temporal_ablation import KEYS, scores, SEASONS

def main():
    root=Path("results/v10")
    out=root/"alternatives"
    out.mkdir(exist_ok=False)
    source=pd.read_csv(root/"province-source.csv",parse_dates=["date"])
    base=pd.read_csv(root/"temporal/predictions.csv.gz",parse_dates=["origin","date"])
    reference=base[base.model=="LSTM"].set_index(KEYS)
    keys=[]; seq=[]; targets=[]
    grid=pd.DatetimeIndex([pd.Timestamp(y,1,1)+pd.Timedelta(days=d) for y in range(source.date.min().year,source.date.max().year+1) for d in range(0,361,8)])
    for city,g in source.groupby("city"):
        vals=g.set_index("date").lst.reindex(grid).to_numpy()
        # Missing LST gets a separate indicator. Zero is only a numeric placeholder after scaling.
        for i in range(15,len(grid)-1):
            block=vals[i-15:i+1]
            if not np.isfinite(block[-1]):continue
            for h in range(1,5):
                j=i+h
                if j>=len(grid) or not np.isfinite(vals[j]):continue
                key=(city,grid[i],grid[j],h)
                if grid[j].year>2023 and key not in reference.index:continue
                sin,cos=np.sin(2*np.pi*grid[j].dayofyear/365.2425),np.cos(2*np.pi*grid[j].dayofyear/365.2425)
                seq.append(np.column_stack((np.nan_to_num(block/40),np.isfinite(block),np.full(16,sin),np.full(16,cos),np.full(16,h/4))))
                keys.append(key);targets.append(vals[j])
    k=pd.DataFrame(keys,columns=KEYS)
    x=np.array(seq,dtype="float32");y=np.array(targets,dtype="float32")
    tr=k.date.dt.year<=2022
    cal=(k.date.dt.year==2023)&(k.origin>k.loc[tr,"date"].max())
    test=k.date.dt.year==2026
    frame=k.loc[test].copy();frame["actual"]=y[test]
    pred={}; calibration={}
    for name,model in [("LightGBM",LGBMRegressor(n_estimators=80,num_leaves=15,verbosity=-1,n_jobs=2,random_state=10)),
                       ("CatBoost",CatBoostRegressor(iterations=80,depth=4,thread_count=2,verbose=False,random_seed=10,allow_writing_files=False))]:
        flat=x.reshape(len(x),-1)
        model.fit(flat[tr],y[tr])
        pred[name]=model.predict(flat[test]);calibration[name]=model.predict(flat[cal])
    for widths in [(12,),(24,12)]:
        keras.utils.set_random_seed(10)
        layers=[keras.Input((16,5))]
        for i,n in enumerate(widths):
            layers.append(keras.layers.LSTM(n,return_sequences=i<len(widths)-1))
        model=keras.Sequential([*layers,keras.layers.Dense(1)])
        model.compile(optimizer="adam",loss="mse")
        model.fit(x[tr],y[tr]/40,epochs=4,batch_size=512,verbose=0)
        name="LSTM-"+"x".join(map(str,widths))
        pred[name]=model.predict(x[test],batch_size=512,verbose=0).ravel()*40
        calibration[name]=model.predict(x[cal],batch_size=512,verbose=0).ravel()*40
    # A fixed equal-weight average avoids fitting ensemble weights on the retrospective test.
    for d in (pred,calibration):
        d["CatBoost+LSTM"]=.5*(d["CatBoost"]+d["LSTM-24x12"])
    rows=[];all_predictions=[];intervals=[]
    for name,values in pred.items():
        f=frame.copy();f["prediction"]=values;f["model"]=name;all_predictions.append(f)
        for h,g in f.groupby("h"):
            e=np.abs(calibration[name][k.loc[cal,"h"].to_numpy()==h]-y[cal & k.h.eq(h)])
            width=np.sort(e)[min(len(e),int(np.ceil(.90*(len(e)+1))))-1]
            intervals.append(dict(model=name,h=h,half_width=width,n=len(g),coverage=(abs(g.actual-g.prediction)<=width).mean()))
    all_predictions=pd.concat([*all_predictions,base],ignore_index=True)
    if all_predictions.duplicated(["model",*KEYS]).any() or all_predictions.groupby(KEYS).model.nunique().min()!=all_predictions.model.nunique():
        raise ValueError("Incomplete comparison")
    all_predictions["season"]=all_predictions.date.dt.month.map(SEASONS)
    for dims in ([],["city"],["season"],["h"],["city","season","h"]):
        for key,g in all_predictions.groupby(["model",*dims]):
            rows.append(dict(dimension="+".join(dims) or "overall",**dict(zip(["model",*dims],key)),**scores(g)))
    pd.DataFrame(rows).to_csv(out/"scores.csv",index=False)
    pd.DataFrame(intervals).to_csv(out/"intervals.csv",index=False)
    all_predictions.to_csv(out/"paired.csv.gz",index=False)
if __name__=="__main__":
    main()
