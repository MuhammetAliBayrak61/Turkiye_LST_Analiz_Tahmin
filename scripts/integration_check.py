"""Isolated PostgreSQL/PostGIS + API + optional browser acceptance tests.

Creates a temporary cluster; never connects to a user's existing database.
"""
from pathlib import Path
import argparse
import copy
import getpass
import json
import os
import signal
import subprocess
import tempfile
import time
import socket
from registry import sha256
import psycopg
from publish import publish_snapshot,activate_existing
from test_api import call,check
from provenance import atomic_json,now

def wait_for(fn,timeout=40):
    until=time.monotonic()+timeout
    while True:
        try:
            if fn():return
        except Exception:pass
        if time.monotonic()>until:raise RuntimeError('Test servisi zamanında başlamadı')
        time.sleep(.25)

def run(pg_bin,dotnet,snapshot,browser=False,out=None):
    if out is None:raise ValueError('A new output directory is required')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    root=Path.cwd();pg_bin=Path(pg_bin).resolve();dotnet=str(Path(dotnet).resolve())
    value=json.loads(Path(snapshot).read_text(encoding='utf8'))
    with tempfile.TemporaryDirectory(prefix='lst-integration-') as directory:
        folder=Path(directory);cluster=folder/'pg';log=(folder/'services.log').open('w')
        env={k:v for k,v in os.environ.items() if not k.startswith('PG') and k not in {'DATABASE_URL','ConnectionStrings__Lst'}};role=getpass.getuser()
        with socket.socket() as socket_:
            socket_.bind(('127.0.0.1',0));port=socket_.getsockname()[1]
        env['LD_LIBRARY_PATH']=str(pg_bin.parents[3]/'lib/x86_64-linux-gnu')+':'+env.get('LD_LIBRARY_PATH','')
        subprocess.run([str(pg_bin/'initdb'),'-D',str(cluster),'-U',role,'--auth=trust','--encoding=UTF8','--no-locale'],check=True,env=env,stdout=log,stderr=log)
        dsn=f'host=127.0.0.1 port={port} dbname=postgres user={role}'
        def start():return subprocess.Popen([str(pg_bin/'postgres'),'-D',str(cluster),'-k','','-h','127.0.0.1','-p',str(port)],env=env,stdout=log,stderr=log)
        def ready():
            if pg.poll() is not None:raise RuntimeError('Isolated PostgreSQL process exited')
            with psycopg.connect(dsn,connect_timeout=1) as db:return db.execute('SELECT 1').fetchone()[0]==1
        pg=start();api=None
        try:
            wait_for(ready)
            publish_snapshot(value,connection=dsn,initialize=True)
            with psycopg.connect(dsn) as db:
                before=db.execute('SELECT release_id FROM lst_active_release').fetchone()[0]
            invalid=copy.deepcopy(value);invalid['release']['id']='test-rollback-only';invalid['features'][0]['geometry']={'type':'Invalid'}
            try:publish_snapshot(invalid,connection=dsn)
            except psycopg.Error:pass
            else:raise AssertionError('Expected transactional failure')
            with psycopg.connect(dsn) as db:
                assert db.execute('SELECT release_id FROM lst_active_release').fetchone()[0]==before
                assert db.execute('SELECT count(*) FROM lst_release WHERE id=%s',('test-rollback-only',)).fetchone()[0]==0
            env['ConnectionStrings__Lst']=f'Host=127.0.0.1;Port={port};Database=postgres;Username={role}'
            env['ASPNETCORE_URLS']='http://127.0.0.1:5274'
            api=subprocess.Popen([dotnet,'run','--project','api','--no-launch-profile','--no-build'],env=env,stdout=log,stderr=log)
            base='http://127.0.0.1:5274';wait_for(lambda:call(base,'/health')[0]==200)
            atomic_json(out/'api-integration.json',check(base))
            from urllib.parse import quote
            import math
            layer=call(base,'/api/tahmin-katmani?release='+quote(before,safe=''))[2]
            province=call(base,'/api/iller/Antalya?release='+quote(before,safe=''))[2]
            expected_spatial=value['regions']['Antalya'].get('spatialExperiments',[])
            assert province.get('spatialExperiments',[])==expected_spatial
            key=lambda r:(r['city'],r['mode'],r['model'],r['h'],r['date'],r['origin'])
            expected={key(r):r['prediction'] for region in value['regions'].values() for r in region.get('runs',[]) if r['mode']=='province' and r['publishable']}
            assert len(layer)==len(expected)
            assert all(math.isclose(r['prediction'],expected[key(r)],abs_tol=1e-12) for r in layer)
            reduced=copy.deepcopy(value);reduced['release']['id']='test-coverage-rejection'
            reduced['regions']['Antalya']['runs']=[]
            try:publish_snapshot(reduced,connection=dsn)
            except ValueError:pass
            else:raise AssertionError('Coverage decrease was accepted')
            disabled=copy.deepcopy(value);disabled['release']['id']='test-disabled-rejection'
            disabled['regions']['Antalya']['runs'][0]['publishable']=False
            try:publish_snapshot(disabled,connection=dsn)
            except ValueError:pass
            else:raise AssertionError('Publishable coverage decrease was accepted')
            # A dump is produced only from this temporary cluster and never leaves it.
            dump=folder/'isolated.dump'
            subprocess.run([str(pg_bin/'pg_dump'),'--dbname',dsn,'--format=custom','--file',str(dump)],env=env,check=True,stdout=log,stderr=log)
            dump_hash=sha256(dump)
            with psycopg.connect(dsn,autocommit=True) as db:db.execute('CREATE DATABASE lst_restore_test')
            restored=dsn.replace('dbname=postgres','dbname=lst_restore_test')
            subprocess.run([str(pg_bin/'pg_restore'),'--dbname',restored,'--exit-on-error',str(dump)],env=env,check=True,stdout=log,stderr=log)
            def records(connection):
                with psycopg.connect(connection) as db:
                    return db.execute('SELECT name,result,ST_AsEWKB(geom) FROM lst_release_province ORDER BY name').fetchall()
            assert records(dsn)==records(restored) and sha256(dump)==dump_hash
            second=copy.deepcopy(value);second['release']['id']='test-second-release'
            publish_snapshot(second,connection=dsn)
            try:activate_existing(before,'wrong-current',connection=dsn)
            except ValueError:pass
            else:raise AssertionError('Stale rollback was accepted')
            activate_existing(before,'test-second-release',connection=dsn)
            with psycopg.connect(dsn) as db:
                assert db.execute('SELECT count(*) FROM lst_release').fetchone()[0]==2
            assert call(base,'/api/iller/MISSING?release='+quote(before,safe=''))[0]==404
            # Pointer removal is solely an injected failure in our new test database.
            with psycopg.connect(dsn) as db:db.execute('DELETE FROM lst_active_release')
            for route in ['/health','/api/atlas','/api/iller','/api/iller/Antalya','/api/tahmin-katmani']:
                assert call(base,route)[0]==503
            with psycopg.connect(dsn) as db:db.execute('INSERT INTO lst_active_release(singleton,release_id) VALUES(true,%s)',(before,))
            if browser:
                env['LST_TEST_REPORT']=str((out/'web-tests.json').resolve())
                env['LST_RECENT_EVALUATION']='1' if value['regions']['Antalya'].get('recentEvaluation') else '0'
                env['LST_SPATIAL_ABCD']='1' if expected_spatial else '0'
                subprocess.run(['npm','exec','playwright','test'],cwd=root/'web',env=env,check=True)
            pg.send_signal(signal.SIGINT);pg.wait(timeout=10)
            assert call(base,'/health')[0]==503
            pg=start();wait_for(ready);wait_for(lambda:call(base,'/health')[0]==200)
            assert call(base,'/api/iller')[0]==200
            with psycopg.connect(dsn) as db:
                assert db.execute('SELECT count(*) FROM lst_release_province WHERE release_id=%s',(before,)).fetchone()[0]==81
            atomic_json(out/'system-integration.json',dict(status='passed',time=now(),
                database='isolated temporary PostgreSQL/PostGIS',http_contract_checks=10,rollback=True,
                database_outage_503=True,reconnect=True,restart_preserves_rows=True,coverage_drop_rejected=True,
                snapshot_api_forecasts_equal=True,spatial_experiment_route_equal=bool(expected_spatial),province_forecasts=len(layer),dump_restore_equal=True,dump_unchanged=True,rollback_to_previous_release=True,stale_rollback_rejected=True,no_active_release_503=True,publishable_coverage_drop_rejected=True,browser=browser,release_id=before))
        finally:
            if api is not None:api.terminate();api.wait(timeout=10)
            if pg.poll() is None:pg.send_signal(signal.SIGINT);pg.wait(timeout=10)
            log.close()
            (out/'system-services.txt').write_bytes((folder/'services.log').read_bytes())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--pg-bin',required=True);p.add_argument('--dotnet',required=True);p.add_argument('--snapshot',required=True);p.add_argument('--browser',action='store_true');p.add_argument('--out',required=True);a=p.parse_args();run(a.pg_bin,a.dotnet,a.snapshot,a.browser,a.out)
