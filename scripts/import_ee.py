"""Bir Earth Engine dışa aktarım klasörünü ayrı bir deney köküne alır."""
import argparse
from pathlib import Path
import pandas as pd
import numpy as np
from data_quality import validate
from enrich_summer import validate_features
from earthengine_export import DW
from provenance import new_directory,atomic_json,inputs,now

def validate_export(df,mode):
    if mode=='temporal':
        return validate(df.sort_values(['city','date']), 'province')
    required={'city','date','lat','lon','lst','ndvi','ndbi','height','slope',*DW,'air','dew','thermal_fraction','optical_fraction'}
    if not required.issubset(df):raise ValueError('spatial sütunları eksik')
    if df.duplicated(['city','date','lat','lon']).any():raise ValueError('Yinelenen mekânsal gözlem')
    df=df.copy()
    df['date']=pd.to_datetime(df.date,errors='raise')
    if df.city.isna().any() or df.date.isna().any():raise ValueError('İl/tarih eksik')
    for column,low,high in [('lat',-90,90),('lon',-180,180),('lst',-90,85),('ndvi',-1,1),('ndbi',-1,1),('slope',0,90),('thermal_fraction',.7,1),('optical_fraction',.7,1)]:
        if not df[column].between(low,high).all():raise ValueError(f'Geçersiz {column}')
    validate_features(df.assign(id=np.arange(len(df))))
    if not df[['lst','height','slope',*DW,'air','dew']].notna().all(axis=1).any():raise ValueError('Tam C/D örneği yok')
    return df

def main():
    p=argparse.ArgumentParser()
    p.add_argument("exports",type=Path)
    p.add_argument("experiment",type=Path)
    args=p.parse_args()
    if args.experiment.exists(): raise ValueError("Yeni bir deney dizini seçin.")
    tables={}
    for mode in ["temporal","spatial"]:
        files=sorted(args.exports.glob(mode+"-*.csv"))
        if not files: continue
        df=pd.concat([pd.read_csv(f) for f in files],ignore_index=True)
        required=["city","date","lst"]+(["lat","lon","ndvi","ndbi","height","slope","water","trees","grass","flooded_vegetation","crops","shrub_and_scrub","built","bare","snow_and_ice","air","dew","thermal_fraction","optical_fraction"] if mode=="spatial" else ["valid_fraction","valid_pixels","total_pixels","scope"])
        if set(required)-set(df.columns): raise ValueError(f"{mode} sütunları eksik.")
        key=["city","date"]+(["lat","lon"] if mode=="spatial" else [])
        if df.duplicated(key).any(): raise ValueError(f"{mode} içinde yinelenen kayıt")
        tables[mode]=validate_export(df,mode)
    if not tables: raise ValueError("spatial-*.csv veya temporal-*.csv bulunamadı.")
    with new_directory(args.experiment) as stage:
        for folder in ["models","results","data"]: (stage/folder).mkdir()
        for mode,df in tables.items():
            if mode=="temporal": df.to_csv(stage/"data/province-modis.csv",index=False)
            else:
                # One file avoids using user-supplied city names as filesystem paths.
                df.to_csv(stage/'data/spatial-gee.csv',index=False)
        atomic_json(stage/'import.json',dict(created_at=now(),source='Google Earth Engine export',
            input_sha256=inputs(sorted(args.exports.glob('*.csv'))),rows={m:len(f) for m,f in tables.items()},
            note='Validation of supplied export files only; no claim of execution or data download by this command'))
if __name__=="__main__": main()
