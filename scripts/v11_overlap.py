"""Exploratory extension after the four fixed dates yielded zero good pairs."""
import json
from pathlib import Path
import ee
import pandas as pd

def main():
    ee.Initialize(project="turkiye-lst-bitirme")
    root=Path("results/v11")
    sites=json.loads((root/"protocol.json").read_text(encoding="utf8"))["spatial"]["sites"]
    points=ee.FeatureCollection([ee.Feature(ee.Geometry.Point([lon,lat]),{"city":name}) for name,lat,lon,_ in sites])
    records=[]
    for product in ["MOD11A2","MYD11A2"]:
        coll=ee.ImageCollection("MODIS/061/"+product).filterDate("2025-01-01","2026-01-01").select(["LST_Day_1km","QC_Day"])
        projection=ee.Image(coll.first()).select(0).projection()
        for city,lat,lon,_ in sites:
            values=coll.getRegion(ee.Geometry.Point([lon,lat]),crs=projection).getInfo()
            for row in values[1:]:
                p=dict(zip(values[0],row))
                qc=p.get("QC_Day");raw=p.get("LST_Day_1km")
                temp=raw*.02-273.15 if raw and qc is not None and qc&3==0 and qc>>6==0 else None
                records.append(dict(city=city,date=p["id"].replace("_","-"),sensor=product,lst=temp,qc=qc))
    pairs=pd.DataFrame(records).pivot(index=["city","date"],columns="sensor",values="lst").reset_index()
    pairs["season"]=pd.to_datetime(pairs.date).dt.month.mod(12).floordiv(3).map({0:"winter",1:"spring",2:"summer",3:"autumn"})
    pairs["difference"]=pairs.MYD11A2-pairs.MOD11A2
    pairs.to_csv(root/"overlap-year.csv",index=False)
    pairs.groupby(["city","season"]).difference.agg(["count","mean","min","max"]).to_csv(root/"overlap-season.csv")
if __name__=="__main__":
    main()
