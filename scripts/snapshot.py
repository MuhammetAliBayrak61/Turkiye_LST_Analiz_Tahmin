"""Pano için kaynağı izlenebilir, ölçüm ve tahminleri ayrı tutan veri paketi."""
import json
from pathlib import Path
import pandas as pd

def records(frame):
    return json.loads(frame.to_json(orient="records",double_precision=4,force_ascii=False))

def spatial_cell_records(frame):
    """Keep the full sampled grid, including cells whose Landsat LST is masked."""
    columns=["date","sentinel_date","lat","lon","row","col","lst","ndvi","ndbi",
             "thermal_fraction","optical_fraction","landsat_scene","sentinel_scene","height","slope"]
    missing=set(columns)-set(frame.columns)
    if missing:raise ValueError(f"Mekânsal hücre alanları eksik: {sorted(missing)}")
    selected=frame[columns].sort_values(["date","row","col"])
    return json.loads(selected.to_json(orient="records",double_precision=8,force_ascii=False))

def build_snapshot(latest_dir=Path("results"), province_data=Path("data/province-modis.csv"), release=None,evaluation=None,point_data="data/modis.csv",previous_manifest=None):
    features=json.loads(Path("data/provinces.geojson").read_text(encoding="utf8"))["features"]
    regions={}
    for file in Path("data").glob("spatial-*.csv"):
        df=pd.read_csv(file)
        for city,g in df.groupby("city"):
            r=regions.setdefault(city,{})
            r.setdefault("cells",[]).extend(spatial_cell_records(g))
            r["candidates"]=r.get("candidates",0)+len(g)
    for file in sorted(Path("results").glob("spatial-*.json")):
        if file.name=="spatial-experiment-current.json":continue
        archived=json.loads(file.read_text(encoding="utf8"))
        if not isinstance(archived,list):raise ValueError(f"Arşiv mekânsal sonuç şeması geçersiz: {file.name}")
        for row in archived: regions.setdefault(row["city"],{}).setdefault("spatial",[]).append(row)
    if previous_manifest:
        from registry import sha256
        manifest_path=Path(previous_manifest)
        snapshot_path=manifest_path.parent/"snapshot.json"
        manifest=json.loads(manifest_path.read_text(encoding="utf8"))
        if sha256(snapshot_path)!=manifest["snapshot_sha256"]:
            raise ValueError("Historical spatial snapshot SHA-256 mismatch")
        previous=json.loads(snapshot_path.read_text(encoding="utf8"))
        if previous["release"]["id"]!=manifest["release_id"]:
            raise ValueError("Historical spatial release id mismatch")
        for city,old in previous["regions"].items():
            if old.get("cells"):
                # These are the original published single-scene records. The
                # complete multi-year native grids have their own experimentCells.
                for key in ("cells","candidates","spatial","summerScores"):
                    if key in old:
                        regions.setdefault(city,{})[key]=old[key]
    df=pd.read_csv(point_data)
    for city,g in df.groupby("city"):
        r=regions.setdefault(city,{})
        r["history"]=records(g[["date","lst"]]);r["location"]=records(g[["lat","lon"]].iloc[:1])[0]
    from dashboard_data import add, temporal_scores_with_bias
    for mode in ["uni","multi","common"]:
        metrics_file=Path(f"results/temporal-{mode}.json")
        if not metrics_file.exists(): continue
        for row in temporal_scores_with_bias(mode,Path("results")):
            row["mode"]=mode
            regions[row["city"]].setdefault("scores",[]).append(row)
        for city,g in pd.read_csv(f"results/future-{mode}.csv").groupby("city"):
            values=g[["date","h","origin","model","prediction"]].copy()
            baseline=g[g.model=="XGBoost"][["date","h","origin","baseline"]].dropna().rename(columns={"baseline":"prediction"}).assign(model="SeasonalNaive")
            regions[city].setdefault("archiveFuture",[]).extend(records(pd.concat([values,baseline]).assign(mode=mode)))
    add(regions,latest_dir,province_data,evaluation)
    from spatial_release import load_current_spatial_cell_maps
    maps, map_metadata=load_current_spatial_cell_maps(Path("results"))
    release=dict(release or {})
    if maps:
        release["spatial_cell_map"]=map_metadata
        for city,cells in maps.items():
            regions[city]["experimentCells"]=cells
        from spatial_dashboard_diagnostics import attach
        attach(regions,map_metadata["experiment_id"])
    for r in regions.values():
        r["future"]=[run for run in r.get("runs",[]) if run["mode"]!="province" and run["publishable"]]
    return dict(features=features,regions=regions,release=release or {})

def main():
    import argparse
    from provenance import atomic_json, now
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
    p.add_argument("--latest-dir",type=Path,default=Path("results"))
    a=p.parse_args()
    if a.output.exists():raise FileExistsError("Mevcut snapshot üzerine yazılmaz")
    atomic_json(a.output,build_snapshot(a.latest_dir,release=dict(id="manual-"+now(),created_at=now())))
if __name__=="__main__": main()
