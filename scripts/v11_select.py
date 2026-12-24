"""Manual tuning on historical targets only. Records all losses before any test comparison."""
import os
os.environ.setdefault("KERAS_BACKEND","jax")
import keras
import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from pathlib import Path
from forecast import samples
from registry import sha256

def main():
    path=Path("results/v10/province-source.csv")
    src=pd.read_csv(path,parse_dates=["date"])
    # Selection cannot read any later observations.
    src=src[src.date.dt.year<=2022]
    x,y,keys=samples(src,["lst"],2021,16)
    tr=(keys.date.dt.year<=2021)&np.isfinite(y)
    val=(keys.origin>keys.loc[tr,"date"].max())&(keys.date.dt.year==2022)&np.isfinite(y)
    x=np.nan_to_num(x)
    x[:,:,0]/=40
    results=[]
    for family,n in [("XGBoost",2),("XGBoost",4),("LSTM",12),("LSTM",24)]:
        if family=="LSTM":
            keras.utils.set_random_seed(11)
            model=keras.Sequential([keras.Input(x.shape[1:]),keras.layers.LSTM(n),keras.layers.Dense(1)])
            model.compile(optimizer="adam",loss="mse")
            model.fit(x[tr],y[tr]/40,epochs=4,batch_size=512,verbose=0)
            est=model.predict(x[val],batch_size=512,verbose=0).ravel()*40
        else:
            model=XGBRegressor(max_depth=n,n_estimators=70,n_jobs=2,random_state=11)
            flat=x.reshape(len(x),-1)
            model.fit(flat[tr],y[tr]);est=model.predict(flat[val])
        results.append(dict(family=family,units_or_depth=n,validation_rmse=np.sqrt(np.mean((est-y[val])**2)),training_n=tr.sum(),validation_n=val.sum(),train_end=str(keys.loc[tr,"date"].max().date()),val_first_origin=str(keys.loc[val,"origin"].min().date()),last_label=str(keys.loc[val,"date"].max().date()),input_sha256=sha256(path)))
    d=pd.DataFrame(results)
    d["selected_for_research"]=d.validation_rmse==d.groupby("family").validation_rmse.transform("min")
    d.to_csv("results/v11/selection.csv",index=False)
if __name__=="__main__":
    main()
