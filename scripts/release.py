"""Immutable snapshots. DB activation is canonical for API; offline has its own pointer."""
from pathlib import Path
import json
import re
from datetime import date,timedelta
import math
from provenance import atomic_json
from registry import sha256

def validate_snapshot(snapshot, expected_cities=81):
    names=[f['properties']['name'] for f in snapshot['features']]
    if len(names)!=expected_cities or len(set(names))!=expected_cities or set(names)!=set(snapshot['regions']):
        raise ValueError('Beklenen il sayısı/kapsamı uyuşmuyor; yayın reddedildi')
    release=snapshot.get('release',{})
    if not release.get('id') or not release.get('created_at'):
        raise ValueError('Yayın kimliği veya zamanı eksik')
    count=0
    cell_map=release.get('spatial_cell_map')
    if cell_map is not None:
        if (not isinstance(cell_map,dict) or cell_map.get('scene_count')!=49 or cell_map.get('cell_count')!=19_600
                or cell_map.get('grid_size')!=20 or not re.fullmatch('[a-f0-9]{64}',str(cell_map.get('dataset_sha256','')))
                or not isinstance(cell_map.get('experiment_id'),str)):
            raise ValueError('49-sahne hücre haritası sürüm bilgisi geçersiz')
        expected_map_counts={'Antalya':16,'Erzurum':16,'İstanbul':17}
        if cell_map.get('city_scene_counts')!=expected_map_counts:
            raise ValueError('49-sahne hücre haritası şehir kapsamı geçersiz')
        total_cells=0
        for city,scene_count in expected_map_counts.items():
            cells=snapshot['regions'].get(city,{}).get('experimentCells')
            if not isinstance(cells,list) or len(cells)!=scene_count*400:
                raise ValueError(f'49-sahne hücre haritası eksik: {city}')
            seen_dates=set()
            by_date={}
            for cell in cells:
                if not isinstance(cell,dict) or not isinstance(cell.get('date'),str):
                    raise ValueError(f'49-sahne hücre haritası kaydı geçersiz: {city}')
                if not all(isinstance(cell.get(field),(int,float)) and math.isfinite(cell[field])
                           for field in ('lat','lon','row','col')):
                    raise ValueError(f'49-sahne hücre koordinatı/grid indeksi geçersiz: {city}')
                if int(cell['row'])!=cell['row'] or int(cell['col'])!=cell['col'] or not (0<=cell['row']<20 and 0<=cell['col']<20):
                    raise ValueError(f'49-sahne hücre grid indeksi geçersiz: {city}')
                value=cell.get('lst')
                if value is not None and (not isinstance(value,(int,float)) or not math.isfinite(value)):
                    raise ValueError(f'49-sahne hücre LST değeri geçersiz: {city}')
                by_date.setdefault(cell['date'],set()).add((int(cell['row']),int(cell['col'])))
            for date_value,indices in by_date.items():
                if len(indices)!=400:
                    raise ValueError(f'49-sahne hücre grid eksik/tekrarlı: {city} {date_value}')
                seen_dates.add(date_value)
            if len(seen_dates)!=scene_count:
                raise ValueError(f'49-sahne hücre tarih sayısı geçersiz: {city}')
            total_cells+=len(cells)
        if total_cells!=cell_map['cell_count']:
            raise ValueError('49-sahne hücre toplamı sürüm kaydıyla uyuşmuyor')
    for city,region in snapshot['regions'].items():
        keys=set()
        for run in region.get('runs',[]):
            key=tuple(run[k] for k in ('mode','model','origin','date','h'))
            if key in keys or run['city']!=city:
                raise ValueError('Tekrarlanan/yanlış il tahmini')
            keys.add(key)
            if not re.fullmatch('[a-f0-9]{64}',run.get('version','')) or not re.fullmatch('[a-f0-9]{64}',run.get('data_version','')):
                raise ValueError('Tahminde veri/model sürümü eksik')
            if run['date']<=run['origin'] or run['h'] not in (1,2,3,4):
                raise ValueError('Geçersiz tahmin hedefi')
            origin=date.fromisoformat(run['origin'])
            doy=(origin-date(origin.year,1,1)).days
            if doy%8 or doy>360:raise ValueError('Geçersiz MODIS başlangıcı')
            target=origin
            for _ in range(run['h']):
                target=date(target.year+1,1,1) if (target-date(target.year,1,1)).days==360 else target+timedelta(days=8)
            if target.isoformat()!=run['date']:raise ValueError('Tahmin ufku ve hedef tarih uyuşmuyor')
            if run.get('publishable') and not (-50<=run['prediction']<=85 and run['recent_n']>=4 and run['n']>=12):
                raise ValueError('Yayın kalite eşiği sağlanmıyor')
            count+=1
        experiments=region.get('spatialExperiments',[])
        if not isinstance(experiments,list):raise ValueError('Mekânsal deney listesi geçersiz')
        experiment_ids=set()
        for experiment in experiments:
            if not isinstance(experiment,dict):raise ValueError('Mekânsal deney kaydı geçersiz')
            experiment_id=experiment.get('experiment_id')
            if not isinstance(experiment_id,str) or not re.fullmatch('[a-z0-9][a-z0-9._-]{0,79}',experiment_id) or experiment_id in experiment_ids:
                raise ValueError('Mekânsal deney kimliği eksik veya yinelenmiş')
            experiment_ids.add(experiment_id)
            for field in ('dataset_sha256','cohort_sha256','common_sample_sha256','code_sha256','package_manifest_sha256'):
                if not re.fullmatch('[a-f0-9]{64}',str(experiment.get(field,''))):
                    raise ValueError(f'Mekânsal deney sürüm hash’i geçersiz: {field}')
            if experiment.get('common_rows',0)<=0 or experiment.get('dataset_rows',0)!=19_600:
                raise ValueError('Mekânsal deney örneklem kapsamı geçersiz')
            if experiment.get('train_years')!=[2018,2019,2020,2021,2022,2023] or experiment.get('test_years')!=[2024,2025]:
                raise ValueError('Mekânsal deney zaman bölmesi geçersiz')
            scores=experiment.get('scores',[])
            groups={row.get('group') for row in scores if isinstance(row,dict)}
            if len(scores)!=20 or groups!={'A','B','C','D'}:
                raise ValueError('Mekânsal deneyde 4 grubun 20 şehir/model skoru yok')
            keys=set()
            for row in scores:
                key=(row.get('group'),row.get('model'))
                if key in keys or row.get('city')!=city or row.get('common_sample_sha256')!=experiment['common_sample_sha256']:
                    raise ValueError('Mekânsal metrik il, model veya ortak örneklemle uyuşmuyor')
                keys.add(key)
                if row.get('n',0)<=0 or row.get('test_n',0)!=row.get('n') or row.get('test_years')!='2024,2025':
                    raise ValueError('Mekânsal test örnek sayısı/dönemi geçersiz')
                if not re.fullmatch('[a-f0-9]{64}',str(row.get('model_version',''))):
                    raise ValueError('Mekânsal model sürümü eksik')
                for field in ('mae','rmse','bias'):
                    if not isinstance(row.get(field),(int,float)) or not math.isfinite(row[field]):
                        raise ValueError(f'Mekânsal metrik geçersiz: {field}')
                if row.get('r2') is not None and (not isinstance(row['r2'],(int,float)) or not math.isfinite(row['r2'])):
                    raise ValueError('Mekânsal R² geçersiz')
            if len(keys)!=20:raise ValueError('Mekânsal grup/model skor matrisi yineleniyor veya eksik')
            bias=experiment.get('selection_bias',{})
            if bias.get('city')!=city or not isinstance(bias.get('top_decile_excluded_fraction'),(int,float)):
                raise ValueError('Mekânsal örneklem yanlılığı özeti eksik')
    if count==0:
        raise ValueError('Tahminsiz yayın reddedildi')
    return count

def activate(stage, *, root=Path('releases'), publish_db=None):
    stage=Path(stage)
    path=stage/'snapshot.json'
    snapshot=json.loads(path.read_text(encoding='utf8'))
    validate_snapshot(snapshot)
    manifest=json.loads((stage/'manifest.json').read_text(encoding='utf8'))
    if manifest['snapshot_sha256']!=sha256(path):
        raise ValueError('Hazırlanan snapshot değişmiş')
    if publish_db is not None:
        # No file pointer is changed in DB mode. API reads one transactional active ID.
        publish_db(snapshot)
    else:
        if not (stage/'Atlas.html').is_file():
            raise ValueError('Çevrimdışı yayın için derlenmiş Atlas.html gerekli')
        if manifest.get('offline_html_sha256')!=sha256(stage/'Atlas.html'):
            raise ValueError('Çevrimdışı HTML bütünlüğü doğrulanamadı; aday yayını yeniden hazırlayın')
        atomic_json(root/'current.json',dict(release_id=snapshot['release']['id'],path=str(stage.resolve()),snapshot_sha256=sha256(path)))
    return snapshot['release']['id']
