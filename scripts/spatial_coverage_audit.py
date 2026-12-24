"""Report coverage by scene without requiring ERA5-Land for A, B or C."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from provenance import atomic_json,new_directory
from registry import sha256
from spatial_research import feature_groups

def audit(package,out):
    source=package/"dataset.csv"
    frame=pd.read_csv(source)
    meta=json.loads((package/"dataset-manifest.json").read_text(encoding="utf8"))
    if sha256(source)!=meta["dataset_sha256"]:raise ValueError("Spatial dataset checksum mismatch")
    groups=feature_groups(frame.columns,True)
    flags={"lst":frame.lst.notna(),"optical":frame[groups["A"]].notna().all(axis=1),
           "srtm":frame[["height","slope"]].notna().all(axis=1),
           "dw":frame[groups["C"][len(groups["B"]):]].notna().all(axis=1),
           "era5":frame[["air","dew"]].notna().all(axis=1)}
    for group,features in groups.items():
        flags[group]=frame[["lst",*features]].notna().all(axis=1)
    gaps=(pd.to_datetime(frame.date)-pd.to_datetime(frame.sentinel_date)).dt.days.abs()
    f=frame[["city","date"]].assign(**flags,day_difference=gaps)
    with new_directory(out) as stage:
        summary=f.groupby(["city","date"])[list(flags)].sum().reset_index()
        summary["cells"]=f.groupby(["city","date"]).size().to_numpy()
        summary["s2_landsat_day_gap"]=f.groupby(["city","date"]).day_difference.max().to_numpy()
        summary.to_csv(stage/"coverage-by-scene.csv",index=False)
        yearly=f.assign(year=pd.to_datetime(f.date).dt.year).groupby(["city","year"])[list(flags)].sum()
        yearly.to_csv(stage/"representation.csv")
        if int(f.D.sum())!=9690 or len(frame)!=19600 or len(summary)!=49:raise ValueError("Frozen counts changed")
        exclusions=f.drop(columns=["city","date","day_difference","A","B","C","D"]).apply(lambda r:"+".join(r.index[~r]),axis=1)
        exclusions.replace("","complete").value_counts().to_csv(stage/"missing-source-combinations.csv")
        atomic_json(stage/"manifest.json",dict(data_sha256=sha256(source),rows=len(f),scenes=len(summary),
            coverage={key:int(value.sum()) for key,value in flags.items()},
            date_match_max=int(gaps.max()),interpretation="Counts are observed availability. Missingness alone does not identify cloud, shadow or causal mechanism."))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--package",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();audit(a.package,a.out)
