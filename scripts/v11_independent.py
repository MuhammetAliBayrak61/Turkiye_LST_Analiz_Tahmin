"""Manually evaluate fixed historical models in two prespecified 2026 seasons."""
from pathlib import Path
import json

import ee
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from spatial_data import extract
from enrich_summer import fetch_scene, validate_features
from spatial_research import feature_groups
from registry import sha256

def main():
    out = Path("results/v11/spatial")
    out.mkdir(parents=True, exist_ok=True)
    records, metrics = [], []
    # Inland sites, fixed 4x4 sample on the archived 300 m grid.
    for city, lat, lon, month in json.loads(Path("results/v11/protocol.json").read_text(encoding="utf8"))["spatial"]["sites"]:
        site=(lat,lon)
        path = out / f"{city}-{month}.csv"
        record = dict(city=city, month=month, lat=site[0], lon=site[1], year=2026)
        try:
            if not path.exists():
                extract(city, site, 2026, month, destination=path)
            df = pd.read_csv(path)
            df = df[df.row.isin([2,7,12,17]) & df.col.isin([2,7,12,17])].copy()
            df["id"] = city + "|" + df.date + "|" + df.row.astype(str) + "|" + df.col.astype(str)
            enriched = out / f"{city}-matched.csv"
            if not enriched.exists():
                ee.Initialize(project="turkiye-lst-bitirme")
                values = fetch_scene(df)
                validate_features(values)
                if set(values.id) != set(df.id):
                    raise ValueError("Incomplete cell IDs")
                df.merge(values,on="id",validate="one_to_one").to_csv(enriched,index=False)
            df = pd.read_csv(enriched)
            groups = feature_groups(df.columns,require_all=True)
            full = df.dropna(subset=["lst",*groups["D"]])
            record.update(scene=df.landsat_scene.iloc[0], date=df.date.iloc[0], sha256=sha256(enriched),
                          group_counts={k:len(df.dropna(subset=["lst",*v])) for k,v in groups.items()}, common=len(full))
            if len(full):
                per_cell = full[["id","lst"]].copy()
                for group, fields in groups.items():
                    model_path = Path("results/spatial-experiments/gee49-abcd-20261205-v1/models") / f"{city}-{group}-XGBoost.json"
                    model = XGBRegressor()
                    model.load_model(model_path)
                    pred = model.predict(full[fields])
                    per_cell[group] = pred
                    err = pred - full.lst
                    sst = ((full.lst-full.lst.mean())**2).sum()
                    metrics.append(dict(city=city,group=group,model="XGBoost",model_sha256=sha256(model_path),n=len(err),mae=abs(err).mean(),rmse=np.sqrt(np.mean(err**2)),bias=err.mean(),r2=1-(err**2).sum()/sst if sst else None))
                per_cell.to_csv(out/f"{city}-predictions.csv",index=False)
        except Exception as exc:
            record["failure_type"] = type(exc).__name__
            record["failure_location"] = str(exc.__traceback__.tb_lineno)
        records.append(record)
        (out/"evidence.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf8")
        pd.DataFrame(metrics).to_csv(out/"scores.csv",index=False)
        print(record,flush=True)

if __name__=="__main__":
    main()
