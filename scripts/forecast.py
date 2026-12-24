"""Hedef döneme göre bağımsız ayrım, geçmişten özellik üretimi ve eşleşmiş test."""
import os
os.environ.setdefault("KERAS_BACKEND","jax")
import argparse
from pathlib import Path
import json
import joblib
import keras
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor
from spatial_train import metrics

def calendar(year):
    return pd.DatetimeIndex([pd.Timestamp(y,1,1)+pd.Timedelta(days=k) for y in range(2003,year+2) for k in range(0,361,8)])
def samples(df,features,cutoff,window):
    seq,targets,meta=[],[],[]
    for city,part in df.groupby("city"):
        dates=calendar(part.date.dt.year.max())
        data=part.set_index("date").reindex(dates)
        # Eşit aralıklı MODIS dönemlerini koru; maskeler eksikliği modele bildirir.
        observed=data[features].notna().astype(float)
        values=data[features].ffill(limit=3)
        last=dates.get_loc(part.date.max())
        for i in range(window-1,last+1):
            if not observed.lst.iloc[max(0,i-3):i+1].any(): continue
            past=np.c_[values.iloc[i-window+1:i+1],observed.iloc[i-window+1:i+1]]
            for h in range(1,5):
                target=i+h
                if target<46: continue
                y=data.lst.iloc[target]
                if pd.isna(y) and i!=last: continue
                seq.append(np.column_stack([past,np.full(window,h/4)]))
                targets.append(y)
                meta.append((city,dates[i],dates[target],h,data.lst.iloc[target-46],i==last))
    return np.array(seq,dtype="float32"),np.array(targets),pd.DataFrame(meta,columns=["city","origin","date","h","baseline","latest"])

def observed_targets(meta, target, first_year, last_year, city_mask):
    """Select real targets independent of Seasonal Naive coverage."""
    return (meta.date.dt.year.between(first_year,last_year)
            & np.isfinite(target)
            & city_mask)
def run(path,mode,windows,epochs,*,start_year=None,train_end=None,val_end=2023,test_end=None,out=None,holdout_cities=()):
    from data_quality import validate
    from provenance import atomic_json, now
    df=pd.read_csv(path,parse_dates=["date"]).sort_values(["city","date"])
    if df.duplicated(["city","date"]).any(): raise ValueError("Bir il ve tarih için tek seri gerekli.")
    features=["lst"] if mode in ("uni","common","province") else ["lst","ndvi","ndbi","height","slope","air","dew"]
    df=validate(df,mode)
    endtrain=train_end if train_end is not None else (2021 if mode=="uni" else 2022)
    start_year=start_year if start_year is not None else (2003 if mode=="uni" else 2018)
    test_end=test_end if test_end is not None else int(df.date.dt.year.max())
    if not start_year<=endtrain<val_end<test_end:
        raise ValueError("Ayrım sırası: başlangıç <= eğitim sonu < doğrulama sonu < test sonu")
    df=df[df.date.dt.year.between(start_year,test_end)]
    winners={}
    validation=[]
    results=Path(out or ("results/training-"+now().replace(":","-")))
    results.mkdir(parents=True,exist_ok=False)
    models=results/"models";models.mkdir()
    for w in windows:
        X,y,m=samples(df,features,endtrain,w)
        year=m.date.dt.year
        seen=~m.city.isin(holdout_cities)
        test_cities=m.city.isin(holdout_cities) if holdout_cities else pd.Series(True,index=m.index)
        train=(year<=endtrain)&np.isfinite(y)&seen
        # Seasonal Naive is a comparator, not a prerequisite for model selection.
        val=observed_targets(m,y,endtrain+1,val_end,seen)
        if not train.any() or not val.any(): raise ValueError("Eğitim/doğrulama gözlemi eksik.")
        width=X.shape[-1]
        scaler=StandardScaler().fit(X[train].reshape(-1,width))
        X=np.nan_to_num(scaler.transform(X.reshape(-1,width)).reshape(X.shape)).astype("float32")
        center=float(y[train].mean()); scale=float(y[train].std()) or 1.
        for name in ["XGBoost","LSTM"]:
            print(f"{mode}: pencere={w}, model={name}, eğitim={int(train.sum())}, doğrulama={int(val.sum())}",flush=True)
            if name=="XGBoost":
                model=XGBRegressor(n_estimators=120,max_depth=3,learning_rate=.06,n_jobs=2,random_state=42)
                z=X.reshape(len(X),-1)
                model.fit(z[train],(y[train]-center)/scale)
            else:
                keras.utils.set_random_seed(42)
                model=keras.Sequential([keras.Input(shape=(w,width)),keras.layers.LSTM(16),keras.layers.Dense(1)])
                model.compile(optimizer="adam",loss="mse")
                z=X
                model.fit(z[train],(y[train]-center)/scale,validation_data=(z[val],(y[val]-center)/scale),
                          epochs=epochs,batch_size=256 if mode=="province" else 96,verbose=0,callbacks=[keras.callbacks.EarlyStopping(patience=3,restore_best_weights=True)])
            def predict(mask):
                p=model.predict(z[mask],verbose=0) if name=="LSTM" else model.predict(z[mask])
                return p.ravel()*scale+center
            score=metrics(y[val],predict(val))["rmse"]
            print(f"Doğrulama RMSE {score:.4f}",flush=True)
            validation.append(dict(model=name,window=w,validation_rmse=score))
            if score>=winners.get(name,(np.inf,))[0]: continue
            # Model seçimi yalnızca doğrulama puanını okur.
            pathbase=str(models/f"{mode}-{name}")
            if name=="LSTM": model.save(pathbase+".keras")
            else: model.save_model(pathbase+".json")
            joblib.dump(dict(scaler=scaler,center=center,scale=scale,window=w,features=features),pathbase+"-preprocess.joblib")
            from registry import register
            register(mode,name,"province" if mode=="province" else "point",endtrain,df.date.max(),features,w,path,models)
            # Retain all real independent targets even if the 46-period reference is absent.
            mask=observed_targets(m,y,val_end+1,test_end,test_cities)|(m.latest&test_cities)
            out=m[mask].copy()
            out["actual"]=y[mask]; out["prediction"]=predict(mask); out["model"]=name
            winners[name]=(score,out)
    pred=pd.concat([r[1] for r in winners.values()])
    pred[pred.latest].to_csv(results/f"future-{mode}.csv",index=False)
    test=pred[pred.date.dt.year.between(val_end+1,test_end)&pred.actual.notna()].copy()
    if set(test.model)!={"LSTM","XGBoost"}:
        raise ValueError("Bağımsız testte iki gerçek model de gerekli.")
    from evaluation_cohorts import write_reports
    populations=write_reports(test,results)
    # Preserve every paired model target and separately expose the subset with a
    # valid Seasonal Naive reference. The legacy filename remains the 3-model set.
    populations["common_three"].to_csv(results/f"backtest-{mode}.csv",index=False)
    populations["paired_models"].to_csv(results/f"backtest-{mode}-paired.csv",index=False)
    populations["without_naive"].to_csv(results/f"backtest-{mode}-without-naive.csv",index=False)
    report=[]
    for cohort,population in populations.items():
        for (city,h,model),g in population.groupby(["city","h","model"]):
            stats=metrics(g.actual,g.prediction)
            report.append(dict(cohort=cohort,city=city,h=int(h),model=model,
                               bias=float((g.prediction-g.actual).mean()),**stats,
                               first_target=str(g.date.min().date()),last_target=str(g.date.max().date())))
    (results/f"temporal-{mode}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    pd.DataFrame(validation).to_csv(results/f"validation-{mode}.csv",index=False)
    from registry import sha256
    atomic_json(results/"experiment.json",dict(mode=mode,data=str(path),data_sha256=sha256(path),
        features=features,start_year=start_year,train_end=endtrain,validation_end=val_end,test_end=test_end,
        windows=windows,epochs=epochs,seed=42,created_at=now(),model_selection="validation_only",
        test_rule="LSTM/XGBoost use every observed independent target; Seasonal Naive is scored only when its 46-period target exists",
        target_populations={name:int(len(frame)) for name,frame in populations.items()},
        holdout_cities=list(holdout_cities)))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",default="data/modis.csv")
    p.add_argument("--mode",choices=["uni","multi","common","province"],default="uni")
    p.add_argument("--windows",type=int,nargs="+",default=[8,16,24])
    p.add_argument("--epochs",type=int,default=15)
    p.add_argument("--start-year",type=int)
    p.add_argument("--train-end",type=int)
    p.add_argument("--val-end",type=int,default=2023)
    p.add_argument("--test-end",type=int)
    p.add_argument("--out",type=Path)
    p.add_argument("--holdout-cities",nargs="*",default=[])
    a=p.parse_args(); run(a.data,a.mode,a.windows,a.epochs,start_year=a.start_year,train_end=a.train_end,
                        val_end=a.val_end,test_end=a.test_end,out=a.out,holdout_cities=a.holdout_cities)
