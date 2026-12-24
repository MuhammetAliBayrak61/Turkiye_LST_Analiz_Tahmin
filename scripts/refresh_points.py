"""Update pilot pixels from ORNL subsets and validated native-grid Terra COGs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
import numpy as np
import pandas as pd
from rasterio.io import MemoryFile

from data_quality import validate
from modis import TEMPORAL_POINTS, download
from province_archive import PC, read, qc_mask
from provenance import atomic_json, new_directory, now
from registry import sha256
from temporal_features import get_opt, get_weather


def cog_points(day, product, token, anchors):
    optical = product == "MOD09A1"
    bands = (["sur_refl_b01", "sur_refl_b02", "sur_refl_b06", "sur_refl_qc_500m", "sur_refl_state_500m"]
             if optical else ["LST_Day_1km", "QC_Day"])
    rows, provenance, downloaded = [], [], {}
    for city, (lat, lon) in TEMPORAL_POINTS.items():
        q = dict(collections="modis-09A1-061" if optical else "modis-11A2-061", limit=12,
                 intersects=json.dumps({"type":"Point","coordinates":[lon,lat]}),
                 datetime=f"{day}T00:00:00Z/{day}T23:59:59Z", query=json.dumps({"platform":{"eq":"terra"}}))
        items = [f for f in json.loads(read(PC+"/stac/v1/search?"+urlencode(q)))["features"]
                 if f["id"].startswith(product+".") and f["properties"]["start_datetime"][:10]==day]
        if not items:
            raise ValueError(f"Missing {product} {day} at {city}")
        record = {"city":city,"lat":lat,"lon":lon,"date":day}
        # Bounding footprints in geographic STAC may intersect next to a curved tile edge.
        found = False
        for item in sorted(items, key=lambda f:f["id"], reverse=True):
            values={}
            for band in bands:
                href=item["assets"][band]["href"].split("?")[0]
                if href not in downloaded:
                    content=read(href+"?"+token)
                    downloaded[href]=content
                    provenance.append(dict(scene=item["id"],asset=band,url=href,
                        sha256=hashlib.sha256(content).hexdigest()))
                with MemoryFile(downloaded[href]) as mem, mem.open() as raster:
                    # In two pilot cities the submitted latitude is on a grid edge.
                    # Preserve the original ORNL cell, identified by its native centre.
                    x_center,y_center,resolution=anchors[city]
                    if not np.isclose(raster.res[0],resolution,atol=.01):
                        raise ValueError("ORNL and COG native pixel sizes differ")
                    r,c=raster.index(x_center,y_center)
                    if not (0<=r<raster.height and 0<=c<raster.width):
                        break
                    values[band]=int(next(raster.sample([(x_center,y_center)]))[0])
                    x,y=raster.transform*(c,r+1)
                    if max(abs(x+resolution/2-x_center),abs(y+resolution/2-y_center))>.75:
                        raise ValueError("ORNL and COG native pixel centres disagree")
            if len(values)==len(bands):
                found=True
                break
        if not found:
            raise ValueError(f"No containing native pixel at {city}, {day}")
        if optical:
            red,nir,swir,qa,state=(values[k] for k in bands)
            valid=(state&7)==0 and (state&(1<<10|1<<12|1<<13|1<<15))==0 and (qa&3)==0
            def index(a,b):
                return (a-b)/(a+b) if valid and min(a,b)>=0 and max(a,b)<=16000 and a+b else np.nan
            record.update(ndvi=index(nir,red),ndbi=index(swir,nir))
        else:
            raw,qc=(values[k] for k in bands)
            record.update(raw=raw,qc=qc,lst=raw*.02-273.15 if qc_mask(raw,qc) else np.nan,
                          product=product,pixel_x=x,pixel_y=y)
        rows.append(record)
    return pd.DataFrame(rows), provenance


def refresh(year, through, output, uni_source="data/modis.csv", multi_source="data/modis-multi.csv"):
    end=date.fromisoformat(through)
    if end.year!=year or (end.timetuple().tm_yday-1)%8:
        raise ValueError("Expected a MODIS composite start")
    sources=[]
    latest=[]
    for product in ["MOD11A2","MOD09A1"]:
        for lat,lon in TEMPORAL_POINTS.values():
            u=f"https://modis.ornl.gov/rst/api/v1/{product}/dates?"+urlencode(dict(latitude=lat,longitude=lon))
            latest.append(json.loads(read(u))["dates"][-1]["calendar_date"])
    cutoff=min(min(latest),through)
    if not cutoff.startswith(str(year)):
        raise ValueError("ORNL dates cannot cover the requested year")
    last=pd.Timestamp(cutoff).dayofyear
    jobs=[(city,year,start,min(start+72,last)) for city in TEMPORAL_POINTS for start in range(1,last+1,80)]
    with ThreadPoolExecutor(3) as pool:
        lst=pd.DataFrame([r for batch in pool.map(lambda job:download(job,exact_window=True),jobs) for r in batch])
        opt=pd.DataFrame([r for batch in pool.map(lambda j:get_opt(j[:3],through_doy=last),jobs) for r in batch])
    token=json.loads(read(PC+"/sas/v1/token/modiseuwest/modis-061-cogs"))["token"]
    anchors={"MOD11A2":{},"MOD09A1":{}}
    for city,(lat,lon) in TEMPORAL_POINTS.items():
        for product,folder in [("MOD11A2",Path("cache/modis")/city),
                               ("MOD09A1",Path("cache/opt")/(f"{city}-{lat}-{lon}" if city=="İstanbul" else city))]:
            final_start=1+80*((last-1)//80)
            subset=json.loads((folder/f"{year}-{final_start}-{last}.json").read_text())
            resolution=float(subset["cellsize"])
            anchors[product][city]=(float(subset["xllcorner"])+resolution/2,
                                    float(subset["yllcorner"])+resolution/2,resolution)
    overlap, assets=cog_points(cutoff,"MOD11A2",token,anchors["MOD11A2"])
    sources.extend(assets)
    matched=overlap.merge(lst[lst.date.eq(cutoff)],on=["city","date"],validate="one_to_one")
    if len(matched)!=3 or not (matched.raw_x.eq(matched.raw_y)&matched.qc_x.eq(matched.qc_y)).all():
        raise ValueError("Cross-provider raw/QA pixel comparison failed")
    for day in pd.date_range(pd.Timestamp(cutoff)+pd.Timedelta(days=8),end,freq="8D").strftime("%Y-%m-%d"):
        add_lst,assets=cog_points(day,"MOD11A2",token,anchors["MOD11A2"])
        sources.extend(assets)
        add_opt,assets=cog_points(day,"MOD09A1",token,anchors["MOD09A1"])
        sources.extend(assets)
        lst=pd.concat([lst,add_lst],ignore_index=True)
        opt=pd.concat([opt,add_opt[["city","date","ndvi","ndbi"]]],ignore_index=True)
    met_end=min(end+timedelta(days=7),date(year,12,31)).isoformat()
    weather=pd.concat([get_weather((city,year),through=met_end) for city in TEMPORAL_POINTS])
    extra=lst.merge(opt,on=["city","date"],how="left",validate="one_to_one").merge(weather,on=["city","date"],how="left",validate="one_to_one")
    old_multi=pd.read_csv(multi_source)
    terrain=old_multi[["city","lat","lon","height","slope"]].drop_duplicates()
    extra=extra.merge(terrain,on=["city","lat","lon"],validate="many_to_one")
    with new_directory(output) as stage:
        versions={}
        for mode,old,new in [("uni",pd.read_csv(uni_source),lst),("multi",old_multi,extra)]:
            last_dates=old.groupby("city").date.max()
            if set(last_dates.index)!=set(TEMPORAL_POINTS) or last_dates.nunique()!=1:
                raise ValueError("Unaligned point archive cursors")
            old_end=date.fromisoformat(last_dates.iloc[0])
            if old_end.year<year-1 or (old_end.year==year-1 and old_end.timetuple().tm_yday!=361):
                raise ValueError("Missing intervening year in point archive")
            fresh=new[new.date>old_end.isoformat()]
            combined=pd.concat([old,fresh[old.columns]],ignore_index=True).sort_values(["city","date"])
            validate(combined,mode)
            path=stage/(mode+".csv")
            combined.to_csv(path,index=False)
            versions[mode]=sha256(path)
        matched[["city","date","raw_x","raw_y","qc_x","qc_y"]].to_csv(stage/"provider-comparison.csv",index=False)
        raw_sources={}
        for city,(lat,lon) in TEMPORAL_POINTS.items():
            optical_city=f"{city}-{lat}-{lon}" if city=="İstanbul" else city
            files=[p for _,_,start,final in [j for j in jobs if j[0]==city]
                   for p in (Path("cache/modis")/city/f"{year}-{start}-{final}.json",Path("cache/opt")/optical_city/f"{year}-{start}-{final}.json")]
            files.append(Path("cache/weather")/city/(met_end+".json"))
            raw_sources.update({str(p):sha256(p) for p in files})
        atomic_json(stage/"manifest.json",dict(checked=now(),observed=through,ornl_through=cutoff,
            met_source="Open-Meteo archive ERA5-Land; UTC 8-day means require all hourly values",points=TEMPORAL_POINTS,
            native_centres=anchors,source_files=raw_sources,cog_receipts=sources,sha256=versions,latest_rows=json.loads(extra[extra.date.eq(through)].to_json(orient="records"))))
    print("Pilot points",len(extra),"latest",through,"ORNL-to-COG identical",len(matched))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--uni",default="data/modis.csv")
    parser.add_argument("--multi",default="data/modis-multi.csv")
    a=parser.parse_args()
    refresh(date.fromisoformat(a.through).year,a.through,a.out,a.uni,a.multi)
