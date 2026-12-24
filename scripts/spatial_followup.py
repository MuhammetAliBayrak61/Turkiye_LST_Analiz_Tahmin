"""Prespecified cross-city ExtraTrees and native-grid residual diagnostics on frozen A-D keys."""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.inspection import permutation_importance
from provenance import atomic_json,new_directory
from registry import sha256
from spatial_research import feature_groups
from temporal_ablation import scores

KEY=["city","date","lat","lon"]


def neighbor_moran(g):
    values={(int(r.row),int(r.col)):r.err for r in g.itertuples()}
    mean=np.mean(list(values.values()))
    pairs=[(v,values[(r+dr,c+dc)]) for (r,c),v in values.items() for dr,dc in ((0,1),(1,0))
           if (r+dr,c+dc) in values]
    ss=sum((v-mean)**2 for v in values.values())
    return (len(values)*sum((x-mean)*(y-mean) for x,y in pairs)/(len(pairs)*ss)
            if pairs and ss else np.nan),len(pairs)


def run(root,out):
    package=json.loads((root/"package-manifest.json").read_text(encoding="utf8"))
    for rel,expected in package["files"].items():
        if sha256(root/rel)!=expected:raise ValueError("Spatial package checksum mismatch")
    frame=pd.read_csv(root/"cohort-ABCD.csv")
    partitions=pd.read_csv(root/"split-manifest.csv.gz")
    original=pd.read_csv(root/"test.csv.gz")
    groups=feature_groups(frame.columns,True)
    allpred=[];shifts=[];results=[];importance=[];maps=[]
    with new_directory(out) as stage:
        for city,sets in partitions.groupby("held_out_city"):
            train=sets[sets.split.eq("train")][KEY].merge(frame,on=KEY,validate="one_to_one")
            test=sets[sets.split.eq("test")][KEY].merge(frame,on=KEY,validate="one_to_one")
            if city in set(train.city) or set(test.city)!={city} or train.year.max()>=test.year.min():
                raise ValueError("Outer split leakage")
            for col in groups["D"]:
                ref=train[col];obs=test[col]
                shifts.append(dict(city=city,feature=col,train_mean=ref.mean(),test_mean=obs.mean(),
                    train_min=ref.min(),train_max=ref.max(),outside_fraction=(~obs.between(ref.min(),ref.max())).mean()))
            train[groups["D"]].corr().to_csv(stage/f"train-correlations-{city}.csv")
            for group,cols in groups.items():
                # One fixed configuration for all cities and groups. No test tuning.
                model=ExtraTreesRegressor(n_estimators=96,min_samples_leaf=5,max_features=1.,random_state=42,n_jobs=2)
                model.fit(train[cols],train.lst)
                keep=test[KEY+["lst","row","col","site"]].rename(columns={"lst":"actual"}).copy()
                keep["prediction"]=model.predict(test[cols])
                keep["model"]="ExtraTrees"
                keep["group"]=group
                allpred.append(keep)
                joblib.dump(model,stage/f"{city}-{group}.joblib",compress=2)
                if group=="D":
                    inner=sets[sets.fold.eq(0)]
                    ins=inner[inner.split.eq("inner_train")][KEY].merge(frame,on=KEY,validate="one_to_one")
                    val=inner[inner.split.eq("validation")][KEY].merge(frame,on=KEY,validate="one_to_one")
                    if len(val) and len(ins):
                        model.fit(ins[cols],ins.lst)
                        perm=permutation_importance(model,val[cols],val.lst,n_repeats=3,
                            scoring="neg_root_mean_squared_error",random_state=42,n_jobs=1)
                        importance.extend(dict(city=city,feature=f,validation_n=len(val),delta_rmse=v)
                                          for f,v in zip(cols,perm.importances_mean))
        new=pd.concat(allpred,ignore_index=True)
        old=original.rename(columns={"lst":"actual","pred":"prediction"}).merge(
            frame[KEY+["row","col"]],on=KEY,validate="many_to_one")
        for _,g in old.groupby(["group","model"]):
            if len(g)!=2848 or len(g[KEY].merge(new[new.group.eq("A")][KEY],on=KEY,validate="one_to_one"))!=len(g):
                raise ValueError("Unequal frozen test keys")
        data=pd.concat([new,old],ignore_index=True)
        for (city,group,model),g in data.groupby(["city","group","model"]):
            results.append(dict(city=city,group=group,model=model,**scores(g)))
            if model in ["XGBoost","ExtraTrees"]:
                for (site,day),scene in g.assign(err=g.prediction-g.actual).groupby(["site","date"]):
                    moran,n=neighbor_moran(scene)
                    maps.append(dict(city=city,site=site,date=day,group=group,model=model,n=len(scene),
                                     neighbor_pairs=n,moran_I=moran,mean_error=scene.err.mean()))
        pd.DataFrame(results).to_csv(stage/"scores.csv",index=False)
        pd.DataFrame(maps).to_csv(stage/"residual-autocorrelation.csv",index=False)
        pd.DataFrame(shifts).to_csv(stage/"feature-domain-shift.csv",index=False)
        pd.DataFrame(importance).to_csv(stage/"validation-permutation.csv",index=False)
        new.to_csv(stage/"extra-trees-predictions.csv.gz",index=False)
        atomic_json(stage/"manifest.json",dict(package_sha256=sha256(root/"package-manifest.json"),
            matched_test_keys=len(new[KEY].drop_duplicates()),all_complete=len(frame),
            metrics="prediction minus observation; one outer city and later years held out",
            moran="Descriptive within scene rook neighbours; no hypothesis test",
            tuning="Fixed a priori; permutation on first internal validation fold only",
            files={p.name:sha256(p) for p in stage.iterdir()}))
    print("Verified package",len(package["files"]),"files; paired heldout keys",len(new[KEY].drop_duplicates()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--package",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();run(a.package,a.out)
