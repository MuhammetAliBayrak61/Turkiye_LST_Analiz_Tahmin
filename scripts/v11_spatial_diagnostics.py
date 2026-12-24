"""Compare archived estimators on identical new-scene observations; audit hourly ERA separately."""
from pathlib import Path
import json
import joblib
import ee
import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from spatial_research import feature_groups
from registry import sha256
from temporal_ablation import scores

def main():
    out=Path("results/v11/spatial")
    rows=[]
    hourly=[]
    ee.Initialize(project="turkiye-lst-bitirme")
    for city in ("Antalya","Erzurum","İstanbul"):
        if not (out/f"{city}-matched.csv").exists():
            continue
        cells=pd.read_csv(out/f"{city}-matched.csv")
        fields=feature_groups(cells.columns,require_all=True)
        d=cells.dropna(subset=["lst",*fields["D"]])
        if len(d):
            for k,features in fields.items():
                for family in ["Ridge","RandomForest","LinearRegression","XGBoost"]:
                    prefix=Path("results/spatial-experiments/gee49-abcd-20261205-v1/models") / f"{city}-{k}-{family}"
                    if family=="XGBoost":
                        path=prefix.with_suffix(".json")
                        model=XGBRegressor();model.load_model(path)
                    else:
                        path=prefix.with_suffix(".joblib");model=joblib.load(path)
                    p=model.predict(d[features]);err=p-d.lst
                    rows.append(dict(city=city,model=family,group=k,sha256=sha256(path),**scores(pd.DataFrame(dict(prediction=p,actual=d.lst))),error_p10=err.quantile(.1),error_p90=err.quantile(.9)))
        sample=cells.iloc[0]
        try:
            img=ee.ImageCollection("LANDSAT/"+sample.landsat_scene.split("_")[0]+"/C02/"+("T2_L2" if sample.landsat_scene.endswith("T2") else "T1_L2")).filter(ee.Filter.eq("system:index","_".join(sample.landsat_scene.split("_")[i] for i in (0,2,3)))).first()
            instant=ee.Date(img.get("system:time_start"))
            nearest=ee.Date(instant.millis().divide(3600000).round().multiply(3600000))
            era=ee.ImageCollection("ECMWF/ERA5_LAND/HOURLY").filterDate(nearest,nearest.advance(1,"hour")).first().select(["temperature_2m","dewpoint_temperature_2m"])
            native=era.projection()
            pt=ee.Geometry.Point([sample.lon,sample.lat])
            result=ee.Dictionary(dict(utc=instant.format(),nearest_utc=nearest.format(),native_scale_m=native.nominalScale(),sample=era.subtract(273.15).reduceRegion(ee.Reducer.first(),pt,crs=native,scale=native.nominalScale()))).getInfo()
            hourly.append(dict(city=city,cell_id=sample.id,daily_air=sample.air,daily_dew=sample.dew,**result))
        except Exception as e:
            hourly.append(dict(city=city,error=type(e).__name__))
            print(str(e)[:250])
    pd.DataFrame(rows).to_csv(out/"all-frozen-scores.csv",index=False)
    (out/"overpass-hourly.json").write_text(json.dumps(hourly,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=="__main__":
    main()
