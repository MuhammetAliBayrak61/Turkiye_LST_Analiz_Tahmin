"""HTTP contract integration checks against an isolated seeded service."""
import argparse
import json
from urllib.request import urlopen
from urllib.error import HTTPError
from urllib.parse import quote

def call(base,path):
    try:
        with urlopen(base+path,timeout=15) as r:return r.status,r.headers,json.load(r)
    except HTTPError as e:
        return e.code,e.headers,json.load(e)

def check(base):
    status,_,live=call(base,'/health/live');assert status==200 and live['status']=='alive'
    status,_,health=call(base,'/health');assert status==200 and health['status']=='ready'
    status,_,atlas=call(base,'/api/atlas');assert status==200 and len(atlas['features'])==81
    release=atlas['release']['id'];query_release=quote(release,safe='')
    status,_,names=call(base,'/api/iller');assert status==200 and len(names)==len(set(names))==81
    status,headers,province=call(base,'/api/iller/Antalya?release='+query_release);assert status==200 and headers['X-LST-Release']==release
    assert province['provinceHistory'] and province['runs'] and province['provinceScores']
    spatial=province.get('spatialExperiments',[])
    if spatial:
        assert len(spatial)==1
        experiment=spatial[0]
        assert experiment['experiment_id']=='gee49-abcd-20261205-v1'
        assert experiment['common_rows']==9690 and len(experiment['scores'])==20
        assert {r['group'] for r in experiment['scores']}=={'A','B','C','D'}
        assert len({r['common_sample_sha256'] for r in experiment['scores']})==1
    map_metadata=atlas['release'].get('spatial_cell_map')
    mapped_cities=[]
    if map_metadata:
        assert map_metadata['scene_count']==49 and map_metadata['cell_count']==19600
        assert map_metadata['dataset_sha256']==province['spatialExperiments'][0]['dataset_sha256']
        for city,scene_count,cell_count in [('Antalya',16,6400),('Erzurum',16,6400),('İstanbul',17,6800)]:
            status,headers,region=call(base,'/api/iller/'+quote(city,safe='')+'?release='+query_release)
            assert status==200 and headers['X-LST-Release']==release
            cells=region.get('experimentCells',[])
            assert len(cells)==cell_count
            dates={row['date'] for row in cells}
            assert len(dates)==scene_count
            for date in dates:
                grid=[row for row in cells if row['date']==date]
                assert len(grid)==400
                assert {(row['row'],row['col']) for row in grid}=={(r,c) for r in range(20) for c in range(20)}
            mapped_cities.append(city)
        istanbul_status,_,istanbul=call(base,'/api/iller/'+quote('İstanbul',safe='')+'?release='+query_release)
        assert istanbul_status==200 and len(istanbul.get('cells',[]))==389
        assert 'row' not in istanbul['cells'][0] and 'col' not in istanbul['cells'][0]
    status,headers,layer=call(base,'/api/tahmin-katmani?release='+query_release);assert status==200 and headers['X-LST-Release']==release and layer
    for r in layer:assert r['publishable'] and r['scope']=='province' and len(r['version'])==64
    status,_,problem=call(base,'/api/iller/MISSING');assert status==404 and problem['status']==404
    status,_,problem=call(base,'/api/konum?lat=200&lon=30');assert status==400 and problem['status']==400
    status,_,city=call(base,'/api/konum?lat=39.9334&lon=32.8597');assert status==200 and city=='Ankara'
    status,_,problem=call(base,'/api/iller/Antalya?release=OLD');assert status==409
    status,_,problem=call(base,'/api/tahmin-katmani?release=OLD');assert status==409
    report=dict(status='passed',checks=11+bool(spatial)+bool(map_metadata),release_id=release,cities=len(names),forecasts=len(layer),spatial_experiment=bool(spatial),spatial_cell_map_cities=mapped_cities)
    print(json.dumps(report,ensure_ascii=False))
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',default='http://127.0.0.1:5274');a=p.parse_args();check(a.base)
