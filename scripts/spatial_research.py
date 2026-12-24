"""Aynı gözlemlerde il ve yıl dışarıda testi, referans ve dışdeğer tanısı."""
from pathlib import Path
import argparse
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression,Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor
from spatial_train import metrics
from sklearn.metrics import mean_squared_error
import hashlib

DW=["water","trees","grass","flooded_vegetation","crops","shrub_and_scrub","built","bare","snow_and_ice"]
GROUPS={"A":["ndvi","ndbi"],"B":["height","slope"],"C":DW,"D":["air","dew"]}

def feature_groups(columns,require_all=False):
    available=set(columns);fields=[];groups={}
    for name,columns in GROUPS.items():
        if not set(columns)<=available:break
        fields+=columns;groups[name]=fields.copy()
    if require_all and set(groups)!={"A","B","C","D"}:
        raise ValueError("A/B/C/D karşılaştırması için SRTM, Dynamic World ve ERA5 sütunları gerekli.")
    if "A" not in groups:raise ValueError("A grubu için NDVI ve NDBI sütunları gerekli.")
    return groups

def common_complete_cases(data,groups):
    """Build one no-imputation cohort from the target and union of all compared features."""
    fields=list(dict.fromkeys(column for feature_list in groups.values() for column in feature_list))
    required=["lst","date","lat","lon","city"]+fields
    missing=sorted(set(required)-set(data.columns))
    if missing:
        raise ValueError("Ortak A/B/C/D örneklemi için sütunlar eksik: "+", ".join(missing))
    cohort=data.replace([np.inf,-np.inf],np.nan).dropna(subset=required).copy()
    return cohort,fields,required

def save_model_artifact(model,name,path):
    """Store XGBoost as its portable JSON model format; keep other estimators in joblib."""
    path=Path(path)
    if name=="XGBoost":
        artifact=path.with_suffix(".json")
        model.save_model(str(artifact))
        restored=XGBRegressor()
        restored.load_model(str(artifact))
        return artifact,restored,"xgboost-json"
    artifact=path.with_suffix(".joblib")
    joblib.dump(model,artifact,compress=3)
    return artifact,joblib.load(artifact),"joblib"

def paired_block_bootstrap(predictions,n_resamples=1000,seed=42):
    """Paired RMSE deltas resample whole test sites, never individual cells."""
    if n_resamples<1:raise ValueError("Bootstrap tekrar sayısı pozitif olmalı")
    rng=np.random.default_rng(seed);rows=[]
    keys=["city","date","lat","lon"]
    pairs=[("A","B"),("B","C"),("C","D")]
    for (city,model),part in predictions.groupby(["city","model"]):
        actual=part.drop_duplicates(keys).set_index(keys)["lst"]
        wide=part.pivot(index=keys,columns="group",values="pred")
        blocks=part.drop_duplicates(keys).set_index(keys)["block"]
        joined=pd.concat([actual.rename("actual"),wide,blocks.rename("block")],axis=1).dropna()
        for reference,candidate in pairs:
            if reference not in joined or candidate not in joined:
                continue
            labels=joined.block.unique()
            if len(labels)<2:
                rows.append(dict(city=city,model=model,reference=reference,candidate=candidate,
                                 blocks=len(labels),n=len(joined),resamples=0,rmse_delta=np.nan,
                                 low=np.nan,high=np.nan,limited_clusters=True,
                                 method="paired spatial-site cluster bootstrap; insufficient clusters"))
                continue
            deltas=[]
            for _ in range(n_resamples):
                selected=rng.choice(labels,size=len(labels),replace=True)
                sample=pd.concat([joined[joined.block==label] for label in selected],ignore_index=True)
                actual_values=sample.actual.to_numpy()
                ref_rmse=np.sqrt(mean_squared_error(actual_values,sample[reference].to_numpy()))
                new_rmse=np.sqrt(mean_squared_error(actual_values,sample[candidate].to_numpy()))
                deltas.append(float(new_rmse-ref_rmse))
            rows.append(dict(city=city,model=model,reference=reference,candidate=candidate,
                             blocks=len(labels),n=len(joined),resamples=n_resamples,
                             rmse_delta=float(np.mean(deltas)),low=float(np.quantile(deltas,.025)),
                             high=float(np.quantile(deltas,.975)),limited_clusters=len(labels)<10,
                             method="paired spatial-site cluster bootstrap; same held-out cells; 1000 resamples; seed 42; exploratory, unadjusted"))
    return pd.DataFrame(rows)

def fit(data,out,original=False,require_all=False,data_sha256=None,data_source=None,source_metadata=None):
    from provenance import new_directory
    with new_directory(out) as staging:
        _fit_into(data,staging,original,require_all,data_sha256,data_source,source_metadata)

def _fit_into(data,out,original=False,require_all=False,data_sha256=None,data_source=None,source_metadata=None):
    df=data.copy()
    df["year"]=pd.to_datetime(df.date).dt.year
    groups=feature_groups(df.columns,require_all)
    df,fields,required=common_complete_cases(df,groups)
    if df.duplicated(["city","date","lat","lon"]).any():raise ValueError("Yinelenen hücre/tarih")
    if set(df.city)!={"Antalya","Erzurum","İstanbul"}:raise ValueError("Üç pilot için geçerli veri gerekli")
    cohort_keys=["city","date","lat","lon"]
    key_frame=df[cohort_keys].sort_values(cohort_keys).reset_index(drop=True)
    common_sample_sha256=hashlib.sha256(key_frame.to_csv(index=False,lineterminator="\n").encode("utf-8")).hexdigest()
    from spatial_validation import blocks,splits,select
    from provenance import atomic_json,now
    scores=[];ranges=[];tests=[];validation=[];partition=[];model_versions=[]
    df.groupby(["city","date"],as_index=False).size().to_csv(out/"coverage.csv",index=False)
    for city in sorted(df.city.unique()):
        train=df[df.city!=city];test=df[df.city==city]
        if not original:
            train=train[train.year<=2023];test=test[test.year.between(2024,2025)]
        if train.empty or test.empty:raise ValueError(f"{city}: eğitime veya bağımsız teste veri yok.")
        for split,frame in [("train",train),("test",test)]:
            partition.append(frame[["city","date","lat","lon"]].assign(held_out_city=city,split=split,block=blocks(frame)))
        if not original:
            for fold,(a,b) in enumerate(splits(train)):
                for split,idx in [("inner_train",a),("validation",b)]:
                    frame=train.iloc[idx]
                    partition.append(frame[["city","date","lat","lon"]].assign(held_out_city=city,split=split,fold=fold,block=blocks(frame)))
        for col in fields+["lst"]:
            lo,hi=train[col].min(),train[col].max()
            ranges.append(dict(city=city,feature=col,train_min=lo,train_max=hi,test_min=test[col].min(),
                               test_max=test[col].max(),outside_fraction=(~test[col].between(lo,hi)).mean()))
        for group,features in groups.items():
            models={"Mean":DummyRegressor(),"LinearRegression":LinearRegression(),
                    "Ridge":make_pipeline(StandardScaler(),Ridge(alpha=10)),
                    "RandomForest":RandomForestRegressor(n_estimators=80,min_samples_leaf=5,n_jobs=2,random_state=42),
                    "XGBoost":XGBRegressor(n_estimators=120,max_depth=3,n_jobs=2,learning_rate=.07,random_state=42)}
            for name,model in models.items():
                if not original:
                    model,records=select(model,name,train,features,city,group);validation.extend(records)
                model.fit(train[features],train.lst)
                fitted=model
                if not original and name!="Mean":
                    artifact,fitted,artifact_format=save_model_artifact(
                        model,name,out/f"{city}-{group}-{name}.joblib")
                    probe=train[features].head(min(32,len(train)))
                    np.testing.assert_allclose(model.predict(probe),fitted.predict(probe),rtol=1e-6,atol=1e-6,
                                               err_msg=f"{name} model serialization changed predictions")
                    from registry import sha256
                    model_versions.append(dict(city=city,group=group,model=name,version=sha256(artifact),
                                               artifact=artifact.name,format=artifact_format))
                pred=fitted.predict(test[features])
                suspicious=(pred<-50)|(pred>85)
                height_count=int((train.height>=1500).sum()) if "height" in train else None
                scores.append(dict(city=city,group=group,model=name,train_n=len(train),train_high_1500=height_count,
                    test_years=",".join(map(str,sorted(test.year.unique()))),test_n=len(test),common_sample_sha256=common_sample_sha256,
                    pred_min=pred.min(),pred_max=pred.max(),outside_review_range=int(suspicious.sum()),
                    bias=float(np.mean(pred-test.lst)),**metrics(test.lst,pred)))
                test_fields=["city","date","lat","lon","lst"]+( ["site"] if "site" in test else [])
                tests.append(test[test_fields].assign(group=group,model=name,pred=pred,review=suspicious,block=blocks(test)))
    pd.DataFrame(scores).to_csv(out/"scores.csv",index=False)
    pd.DataFrame(ranges).to_csv(out/"ranges.csv",index=False)
    test_predictions=pd.concat(tests,ignore_index=True)
    test_predictions.to_csv(out/"test.csv.gz",index=False)
    if not original:
        paired_block_bootstrap(test_predictions).to_csv(out/"spatial-confidence.csv",index=False)
    pd.DataFrame(validation).to_csv(out/"validation.csv",index=False)
    pd.concat(partition,ignore_index=True).to_csv(out/"split-manifest.csv.gz",index=False)
    from registry import sha256
    atomic_json(out/"experiment.json",dict(created_at=now(),seed=42,groups=groups,rows_before=len(data),rows_complete=len(df),
        common_cohort=dict(method="single complete-case cohort on LST target and the union of A/B/C/D predictors; infinity treated as missing; no imputation",
            key=cohort_keys,required_columns=required,key_sha256=common_sample_sha256,group_specific_row_filters=False),
        split="held-out city AND held-out 2024-2025; inner validation groups connected components of sampling sites and native ERA5 pixels",
        selection="training_only; hyperparameter search is skipped with locked estimator defaults when fewer than three independent blocks remain",
        interpretation="Existing test period; exploratory reanalysis, not a new confirmation set",
        input_source=data_source,input_sha256=data_sha256,source_metadata=source_metadata or {},
        feature_sources={"lst":"Landsat C2 L2 pilot observations","ndvi_ndbi":"Sentinel-2 SR Harmonized input table",
            "height_slope":"USGS/SRTMGL1_003 in enriched EE table; legacy A/B archives use AWS Terrain Tiles / Skadi HGT",
            "dynamic_world":"GOOGLE/DYNAMICWORLD/V1","air_dew":"ECMWF/ERA5_LAND/DAILY_AGGR"},
        code_sha256=sha256(__file__),model_versions=model_versions,
        bootstrap={"file":"spatial-confidence.csv","unit":"complete spatial site block","resamples":1000,"seed":42,
            "limited_clusters_below":10,"interpretation":"exploratory paired uncertainty; only three pilot sites per city"}))
def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--original",action="store_true")
    p.add_argument("--require-all",action="store_true")
    args=p.parse_args()
    from registry import sha256
    if args.data and args.data.is_file():
        source_files=[args.data]
    else:
        source_files=sorted((args.data or Path("data")).glob("spatial-*.csv"))
    if not source_files:raise FileNotFoundError("Spatial giriş CSV dosyası bulunamadı")
    df=pd.concat([pd.read_csv(f) for f in source_files],ignore_index=True)
    file_hashes={str(path):sha256(path) for path in source_files}
    data_hash=sha256(source_files[0]) if len(source_files)==1 else hashlib.sha256(json.dumps(file_hashes,sort_keys=True).encode()).hexdigest()
    source_metadata={}
    if len(source_files)==1:
        audit=Path(str(source_files[0])+".audit.json")
        if audit.is_file():source_metadata=json.loads(audit.read_text(encoding="utf8"))
    fit(df,args.out,args.original,args.require_all,data_hash,str(source_files[0]) if len(source_files)==1 else [str(p) for p in source_files],source_metadata)
if __name__=="__main__":main()
