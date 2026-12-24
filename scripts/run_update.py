"""Prepare an immutable release. Never activate or replace existing data by default."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from uuid import uuid4
from provenance import atomic_json, now, inputs
from release import activate, validate_snapshot
from registry import sha256
from spatial_release import current_experiment_files

def platform_metadata(province_data):
    import pandas as pd
    from data_quality import report
    from registry import verify

    quality = report(province_data)
    frame = pd.read_csv(province_data, parse_dates=["date"])
    last = frame.date.max()
    latest = frame.loc[frame.date.eq(last)]
    model_versions = {
        name: verify("province", name)["version"] for name in ("LSTM", "XGBoost")
    }
    return dict(
        data_source="MOD11A2.061 Terra",
        scope="81 province-level MODIS series; separate from 300 m Landsat spatial experiments",
        data_sha256=quality["sha256"],
        first_observation_date=quality["first_date"],
        last_observation_date=quality["last_date"],
        source_rows=quality["rows"],
        valid_lst_rows=quality["valid_lst"],
        latest_period=dict(
            date=str(last.date()),
            total_cities=int(latest.city.nunique()),
            valid_cities=int(latest.lst.notna().sum()),
            masked_cities=int(latest.lst.isna().sum()),
            mean_valid_fraction=round(float(latest.valid_fraction.mean()), 6),
        ),
        model_versions=model_versions,
        candidate_only=True,
    )

def stage_release(root, province_data='data/province-modis.csv', build=True,evaluation=None):
    from update_forecasts import run
    from snapshot import build_snapshot
    release_id=now().replace(':','-')+'-'+uuid4().hex[:8]
    stage=Path(root)/release_id
    spatial_files=current_experiment_files(Path("results"))
    stage.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter()
    uni=os.environ.get("LST_POINT_UNI") or "data/modis.csv"
    multi=os.environ.get("LST_POINT_MULTI") or "data/modis-multi.csv"
    sources={'uni':uni,'multi':multi,'common':multi,'province':str(province_data)}
    try:
        for mode,source in sources.items():
            run(mode,source,stage/f'latest-{mode}.csv')
        release_metadata=dict(id=release_id,created_at=now(),status='candidate',platform=platform_metadata(province_data))
        previous=os.environ.get("LST_PREVIOUS_SPATIAL_MANIFEST") or None
        snapshot=build_snapshot(stage,province_data,release_metadata,evaluation,point_data=uni,previous_manifest=previous)
        count=validate_snapshot(snapshot)
        atomic_json(stage/'snapshot.json',snapshot)
        if build:
            npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
            if npm is None: raise RuntimeError('Atlas derlemesi için Node.js/npm gerekli')
            if not Path('web/node_modules').is_dir():
                subprocess.run([npm,'ci'],cwd='web',check=True)
            env={**os.environ,'LST_SNAPSHOT':str((stage/'snapshot.json').resolve()),'VITE_OFFLINE':'true'}
            subprocess.run([npm,'run','build','--','--outDir',str((stage/'web').resolve())],cwd='web',env=env,check=True)
            shutil.copy2(stage/'web/index.html',stage/'Atlas.html')
        atomic_json(stage/'manifest.json',dict(release_id=release_id,status='prepared',created_at=now(),
            inputs=inputs([*sources.values(),*spatial_files,*([previous] if previous else [])]),spatial_experiment_files=inputs(spatial_files),snapshot_sha256=sha256(stage/'snapshot.json'),
            offline_html_sha256=sha256(stage/'Atlas.html') if build else None,
            pipeline_files=inputs(sorted(Path('scripts').glob('*.py'))+sorted(Path('web/src').glob('*.tsx'))+
                ['web/src/style.css','web/vite.config.ts','web/package.json','web/package-lock.json']),
            forecasts=count,seconds=time.perf_counter()-started,offline_built=build,
            evaluation_files=inputs(sorted(Path(evaluation).glob('*.csv'))+[Path(evaluation)/'experiment.json']) if evaluation else {}))
    except Exception as exc:
        atomic_json(stage/'failure.json',dict(status='failed',error_type=type(exc).__name__,time=now()))
        raise
    return stage

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path('releases'))
    p.add_argument('--province-data',type=Path,default=Path('data/province-modis.csv'))
    p.add_argument('--no-build',action='store_true')
    p.add_argument('--evaluation',type=Path,help='Frozen-model evaluation of exactly the supplied province data')
    p.add_argument('--activate',type=Path,help='Önceden incelenmiş yayın klasörü; ayrı açık işlem')
    p.add_argument('--publish',action='store_true',help='Sadece --activate ile veritabanını etkinleştirir')
    a=p.parse_args()
    if a.publish and a.activate is None: p.error('--publish için --activate gerekli')
    if a.activate:
        from publish import publish_snapshot
        print(activate(a.activate,root=a.root,publish_db=publish_snapshot if a.publish else None))
    else:
        print(stage_release(a.root,a.province_data,not a.no_build,a.evaluation))
if __name__=='__main__':main()
