"""Compare same-composite native MODIS pixels; separate from provincial mean products."""
from pathlib import Path
import json
from urllib.parse import urlencode
from urllib.request import urlopen
import ee
import pandas as pd
from catalogue_period import catalogue

OUT=Path("results/v11")
def main():
    ee.Initialize(project="turkiye-lst-bitirme")
    items=catalogue("2026-11-25","2026-12-17")
    report={"stac":{d:sorted(v) for d,v in items.items()}}
    region=ee.Geometry.Rectangle([26,36,45,42])
    for product in ["MOD11A2","MYD11A2"]:
        c=ee.ImageCollection("MODIS/061/"+product)
        report[product]=ee.Date(c.filterBounds(region).aggregate_max("system:time_start")).format("YYYY-MM-dd").getInfo()
        q=urlencode(dict(short_name=product,version="061",temporal="2026-11-25T00:00:00Z,2026-12-17T23:59:59Z",bounding_box="26,36,45,42",page_size=100,sort_key="-start_date"))
        with urlopen("https://cmr.earthdata.nasa.gov/search/granules.json?"+q,timeout=30) as f:
            rows=json.load(f)["feed"]["entry"]
        report[product+"_cmr"]=[{k:item.get(k) for k in ["producer_granule_id","time_start","time_end","updated"]} for item in rows]
    (OUT/"catalogues.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    sites=json.loads((OUT/"protocol.json").read_text(encoding="utf8"))["spatial"]["sites"]
    points=ee.FeatureCollection([ee.Feature(ee.Geometry.Point([lon,lat]),{"city":city}) for city,lat,lon,_ in sites])
    rows=[]
    for day in ["2025-01-01","2025-04-07","2025-07-04","2025-10-08"]:
        for sensor in ["MOD11A2","MYD11A2"]:
            img=ee.Image("MODIS/061/"+sensor+"/"+day.replace("-","_"))
            bands=img.select(["LST_Day_1km","QC_Day","Day_view_time"])
            features=bands.reduceRegions(collection=points,reducer=ee.Reducer.first(),crs=bands.projection(),scale=bands.projection().nominalScale()).getInfo()["features"]
            for feat in features:
                p=feat["properties"];qc=p.get("QC_Day");raw=p.get("LST_Day_1km")
                valid=raw is not None and raw>0 and qc is not None and (qc&3)==0 and ((qc>>6)&3)==0
                rows.append(dict(city=p["city"],date=day,sensor=sensor,qc=qc,lst=raw*.02-273.15 if valid else None,local_view_hour=p.get("Day_view_time",0)*.1 if p.get("Day_view_time") is not None else None))
    frame=pd.DataFrame(rows)
    frame.to_csv(OUT/"sensor-pixels.csv",index=False)
    pair=frame.pivot(index=["city","date"],columns="sensor",values="lst").reset_index()
    pair["aqua_minus_terra"]=pair.MYD11A2-pair.MOD11A2
    pair.to_csv(OUT/"sensor-pairs.csv",index=False)
if __name__=="__main__":
    main()
