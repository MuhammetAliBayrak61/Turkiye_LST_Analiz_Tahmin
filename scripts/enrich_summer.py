"""Ölçülmüş hücre ve tarihlerde GEE Dynamic World ve ERA5-Land değerlerini çek."""
from pathlib import Path
import argparse
import ee
import pandas as pd
import numpy as np
from rasterio.warp import transform
from earthengine_export import DW

FEATURE_COLUMNS=["id",*DW,"air","dew","height","slope"]

def normalize_gee_features(features):
    """Keep fully masked Earth Engine bands explicit as NaN, never as fabricated values."""
    properties=[item.get("properties",{}) for item in features]
    return pd.DataFrame(
        [{name: values.get(name,np.nan) for name in FEATURE_COLUMNS} for values in properties],
        columns=FEATURE_COLUMNS,
    )

def validate_features(frame):
    required={"id",*DW,"air","dew","height","slope"}
    if not required.issubset(frame):raise ValueError("C/D özellik sütunları eksik")
    if frame.id.isna().any() or frame.id.duplicated().any():raise ValueError("Hücre kimliği eksik/yinelenmiş")
    supplied=frame[[*DW,'air','dew','height','slope']]
    if np.isinf(supplied.to_numpy(dtype=float)).any():raise ValueError('Sonsuz çevresel özellik')
    if ((frame[DW]<0)|(frame[DW]>1)).any().any():raise ValueError('Dynamic World olasılık değeri 0..1 dışında')
    if not frame.air.dropna().between(-90,65).all() or not frame.dew.dropna().between(-110,65).all():raise ValueError('ERA5 sıcaklık değeri inceleme aralığı dışında')
    values=frame[DW].dropna()
    if not values.empty and (not values.ge(0).all().all() or not values.le(1).all().all() or not np.allclose(values.sum(axis=1),1,atol=1e-3)):
        raise ValueError("Dynamic World olasılıkları 0..1 aralığında ve toplamı 1 olmalı")
    weather=frame[["air","dew"]].dropna()
    if not weather.empty and (not weather.air.between(-90,65).all() or not weather.dew.between(-110,65).all() or (weather.dew>weather.air+.5).any()):
        raise ValueError("ERA5 birimi veya sıcaklık/çiy noktası tutarsız")
    if not frame.height.dropna().between(-500,9000).all():raise ValueError("SRTM yükseltisi metre aralığı dışında")
    if not frame.slope.dropna().between(0,90).all():raise ValueError("SRTM eğimi derece aralığı dışında")
    return dict(rows=len(frame),complete=int(frame[list(required)].notna().all(axis=1).sum()),
                missing_fraction=frame[[*DW,"air","dew","height","slope"]].isna().mean().to_dict())

def require_scene_coverage(report,allow_no_complete_observations=False):
    if report["complete"]==0 and not allow_no_complete_observations:
        raise ValueError("Tam C/D gözlemi bulunamadı")

def common_abcd_report(frame):
    """Summarize available targets and the exact complete-case cohort for fair A/B/C/D scoring."""
    predictor_columns=["ndvi","ndbi","height","slope",*DW,"air","dew"]
    required=["lst",*predictor_columns]
    absent=sorted(set(required)-set(frame.columns))
    if absent:
        raise ValueError("Ortak A/B/C/D raporu için sütunlar eksik: "+", ".join(absent))
    values=frame[required].replace([np.inf,-np.inf],np.nan)
    complete_predictors=values[predictor_columns].notna().all(axis=1)
    target_available=values["lst"].notna()
    common=complete_predictors & target_available
    by_city={}
    if "city" not in frame:
        raise ValueError("Ortak A/B/C/D raporu için city sütunu eksik")
    for city,indices in frame.groupby("city",sort=True).groups.items():
        local=values.loc[indices]
        local_predictors=local[predictor_columns].notna().all(axis=1)
        local_target=local["lst"].notna()
        by_city[str(city)]={
            "rows":int(len(local)),
            "target_landsat_rows":int(local_target.sum()),
            "all_abcd_predictors_rows":int(local_predictors.sum()),
            "common_abcd_observation_rows":int((local_predictors & local_target).sum()),
            "dynamic_world_incomplete_rows":int(local[DW].isna().any(axis=1).sum()),
            "ndvi_ndbi_incomplete_rows":int(local[["ndvi","ndbi"]].isna().any(axis=1).sum()),
            "srtm_incomplete_rows":int(local[["height","slope"]].isna().any(axis=1).sum()),
            "era5_incomplete_rows":int(local[["air","dew"]].isna().any(axis=1).sum()),
        }
    return {
        "target_landsat_rows":int(target_available.sum()),
        "all_abcd_predictors_rows":int(complete_predictors.sum()),
        "common_abcd_observation_rows":int(common.sum()),
        "common_abcd_cohort_policy":"same rows for A, B, C and D; requires Landsat lst, NDVI/NDBI, SRTM, all nine Dynamic World probabilities, ERA5 air/dew; finite complete cases only; no imputation",
        "common_abcd_cohort_by_city":by_city,
    }

def select_scene_rows(frame,city=None,date=None,site=None,sentinel_date=None):
    """Select one exact source scene without changing the underlying frame."""
    selected=frame
    for column,value in (("city",city),("date",date),("site",site),("sentinel_date",sentinel_date)):
        if value is not None:
            if column not in selected:
                raise ValueError(f"Kaynak sahnede {column} alanı yok")
            selected=selected[selected[column].astype(str)==str(value)]
    if selected.empty:
        raise ValueError("Seçilen şehir/tarih/saha/Sentinel tarihi için kaynak hücre yok")
    return selected.copy()

def utm_crs(lon, lat):
    zone=max(1,min(60,int((float(lon)+180)//6)+1))
    base=32600 if float(lat)>=0 else 32700
    return f"EPSG:{base+zone}"

def fetch_scene(rows):
    rows=rows.copy()
    date=ee.Date(rows.date.iloc[0]);optic=ee.Date(rows.sentinel_date.iloc[0])
    crs_values={utm_crs(row.lon,row.lat) for row in rows.itertuples()}
    if len(crs_values)!=1:raise ValueError("Sahne birden fazla UTM zonuna yayılıyor; tek CRS ile özetlenemez")
    crs=crs_values.pop()
    points=[]
    for row in rows.itertuples():
        x,y=transform("EPSG:4326",crs,[row.lon],[row.lat])
        geom=ee.Geometry.Rectangle([x[0]-150,y[0]-150,x[0]+150,y[0]+150],proj=crs,geodesic=False)
        points.append(ee.Feature(geom,{"id":row.id}))
    fc=ee.FeatureCollection(points)
    imgs=ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(fc.geometry()).filterDate(optic,optic.advance(1,"day")).select(DW)
    blank=ee.Image.constant([0]*len(DW)).rename(DW).selfMask()
    cover=imgs.merge(ee.ImageCollection([blank])).mean()
    eras=ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").filterDate(date,date.advance(1,"day"))
    if eras.size().getInfo()==0:raise ValueError("İstenen tarihte ERA5 gözlemi yok")
    era=eras.first()
    weather=ee.Image(era).select(["temperature_2m","dewpoint_temperature_2m"],["air","dew"]).subtract(273.15)
    dem=ee.Image("USGS/SRTMGL1_003").select("elevation").rename("height")
    topo=dem.addBands(ee.Terrain.slope(dem).rename("slope"))
    stats=cover.addBands(weather).addBands(topo).reduceRegions(collection=fc,reducer=ee.Reducer.mean(),scale=10,crs=crs,tileScale=4)
    result=stats.map(lambda f:ee.Feature(None,f.toDictionary()))
    return normalize_gee_features(result.getInfo()["features"])
def main():
    p=argparse.ArgumentParser();p.add_argument("--project",required=True)
    p.add_argument("--city");p.add_argument("--date");p.add_argument("--site");p.add_argument("--sentinel-date")
    p.add_argument("--limit-scenes",type=int)
    p.add_argument("--allow-no-complete-observations",action="store_true",
                   help="Retain a fully masked scene with explicit nulls for its evidence record")
    p.add_argument("--cache-dir",type=Path,default=Path("cache/gee-summer"),help="İndirilen sahne önbelleği; eski dosyalar değiştirilmez")
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    if a.limit_scenes is not None and a.limit_scenes<1:p.error('--limit-scenes pozitif olmalı')
    if a.output.exists() or Path(str(a.output)+".audit.json").exists():raise FileExistsError("Mevcut veri/denetim dosyası korunur; yeni --output seçin")
    ee.Initialize(project=a.project)
    df=select_scene_rows(pd.read_csv("data/summer.csv"),a.city,a.date,a.site,a.sentinel_date)
    df["id"]=df.city+"|"+df.site+"|"+df.date+"|"+df.row.astype(str)+"|"+df.col.astype(str)
    parts=[];selected=[]
    import hashlib
    for i,(key,g) in enumerate(df.groupby(["city","site","date","sentinel_date"])):
        if a.limit_scenes is not None and i>=a.limit_scenes:break
        identity=hashlib.sha256(("v2-srtm\\n"+g.to_csv(index=False)).encode()).hexdigest()[:16]
        path=a.cache_dir/("-".join(key)+"-"+identity+".csv");path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            values=fetch_scene(g)
            if set(values.id)!=set(g.id):raise ValueError("Hücre kimlikleri uyuşmuyor")
            validate_features(values)
            tmp=path.with_suffix(".tmp");values.to_csv(tmp,index=False);tmp.replace(path)
        values=pd.read_csv(path)
        if set(values.id)!=set(g.id):raise ValueError("Önbellek hücreleri uyuşmuyor")
        validate_features(values);parts.append(values);selected.append(g)
    base=pd.concat(selected).drop(columns=["height","slope"],errors="ignore")
    merged=base.merge(pd.concat(parts),on="id",validate="one_to_one")
    report=validate_features(merged)
    require_scene_coverage(report,a.allow_no_complete_observations)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    from provenance import atomic_json,now
    from registry import sha256
    tmp=a.output.with_suffix(".tmp");merged.to_csv(tmp,index=False);tmp.replace(a.output)
    cohort_report=common_abcd_report(merged)
    atomic_json(str(a.output)+".audit.json",dict(**report,**cohort_report,
        predictor_complete_definition="complete counts the 9 Dynamic World + ERA5 air/dew + SRTM height/slope fields; it does not require Landsat lst or source NDVI/NDBI",
        source_sha256=sha256("data/summer.csv"),output_sha256=sha256(a.output),
        script_sha256=sha256(__file__),downloaded_at=now(),
        feature_sources={"lst":"Landsat C2 L2 real 300m pilot observation","ndvi_ndbi":"Sentinel-2 SR Harmonized source table",
            "height_slope":"USGS/SRTMGL1_003 elevation and ee.Terrain.slope",
            "dynamic_world":"GOOGLE/DYNAMICWORLD/V1","weather":"ECMWF/ERA5_LAND/DAILY_AGGR"},
        collection_ids={"srtm":"USGS/SRTMGL1_003","dynamic_world":"GOOGLE/DYNAMICWORLD/V1","era5_land":"ECMWF/ERA5_LAND/DAILY_AGGR"},
        spatial_resolution="SRTM 30m elevation/slope and Dynamic World 10m averaged inside 300m cell; ERA5 native ~11km, not independent 300m weather",
        date_matching="DW Sentinel acquisition date; ERA5 Landsat acquisition date",temperature_unit="C",
        masked_value_policy="Fully masked source bands are retained as NaN; no spatial or temporal imputation"))
if __name__=="__main__":main()
