"""Manual, retryable candidate tasks. Never trains, activates or opens a database."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from contextlib import contextmanager
from provenance import atomic_json, now, new_directory
from registry import sha256

PHASES = ('detect', 'download', 'quality', 'evaluate', 'prepare')

@contextmanager
def run_lock(root):
    lock = root / '.task-lock'
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise RuntimeError('Another task owns this run; do not overlap candidate tasks') from exc
    try:
        yield
    finally:
        lock.rmdir()


def workspace(source, work, run_id):
    source, work = Path(source).resolve(), Path(work).resolve()
    if work == source or work.is_relative_to(source):
        raise ValueError('Pipeline workspace must be outside the project checkout')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', run_id):
        raise ValueError('Invalid run id')
    work.mkdir(parents=True, exist_ok=True)
    root = work / run_id
    if not root.exists():
        with new_directory(root) as stage:
            for name in ['scripts', 'data', 'models', 'results']:
                (stage / name).symlink_to(source / name, target_is_directory=True)
            shutil.copytree(source / 'web', stage / 'web', ignore=shutil.ignore_patterns('node_modules', 'dist', 'test-results', 'playwright-report'))
            (stage / 'cache').mkdir()
            atomic_json(stage / 'workspace.json', dict(source=str(source),created_at=now()))
    if json.loads((root / 'workspace.json').read_text())['source'] != str(source):
        raise ValueError('Run id belongs to another source')
    return root


def task(source, work, run_id, phase, baseline='data/province-modis.csv', candidate=None, build=True):
    if phase not in PHASES:
        raise ValueError('Only candidate tasks are allowed')
    source = Path(source).resolve()
    root = workspace(source, work, run_id)
    baseline = (source / baseline).resolve()
    if not baseline.is_relative_to(source):
        raise ValueError('Baseline must be inside the read-only checkout')
    inputs = dict(baseline_sha256=sha256(baseline), build=build,
                  code_sha256={p.name:sha256(p) for p in sorted((source/'scripts').glob('*.py'))},
                  model_sha256={p.name:sha256(p) for p in sorted((source/'models').glob('*')) if p.is_file()})
    web_files = list((source/'web').glob('*')) + list((source/'web/src').rglob('*'))
    dependencies = list(source.glob('requirements*.txt'))
    inputs['build_source_sha256'] = {str(p.relative_to(source)): sha256(p)
                                    for p in sorted(set(web_files + dependencies)) if p.is_file()}
    if candidate:
        candidate = Path(candidate).resolve()
        input_root = Path(os.environ.get('LST_INPUT_ROOT', str(source))).resolve()
        if not candidate.is_relative_to(input_root):
            raise ValueError('Candidate must be inside the designated input directory')
        inputs['candidate_sha256'] = sha256(candidate)
    with run_lock(root):
        configuration = root / 'inputs.json'
        if configuration.exists():
            if json.loads(configuration.read_text()) != inputs:
                raise ValueError('Run inputs changed; create a new run id')
        else:
            atomic_json(configuration, inputs)
        receipt = root / (phase + '.json')
        if receipt.exists():
            record = json.loads(receipt.read_text())
            if any(sha256(root / path) != digest for path, digest in record.get('outputs', {}).items()):
                raise ValueError('Completed task output was modified')
            return record
        index = PHASES.index(phase)
        if index and not (root / (PHASES[index-1]+'.json')).exists():
            raise ValueError('Previous task has not completed')
        if index and not json.loads((root/'detect.json').read_text())['new_data']:
            raise ValueError('No new observations; downstream tasks must be skipped')
        env = {k:v for k,v in os.environ.items() if not k.startswith('PG') and k not in {'DATABASE_URL','ConnectionStrings__Lst'}}
        env['LST_PROVINCE_CACHE'] = str(root/'cache/province')
        def execute(args):
            # No shell and no command text from users; only the fixed phase list above.
            with (root/(phase+'.log')).open('a', encoding='utf8') as log:
                subprocess.run([sys.executable,*args],cwd=root,env=env,stdout=log,stderr=log,check=True)
        outputs = []
        record = dict(phase=phase,status='completed',completed_at=now(),run_id=run_id)
        try:
            if phase == 'detect':
                from data_quality import report
                if candidate:
                    old, new = report(baseline), report(candidate)
                    record.update(new_data=new['last_date']>old['last_date'],last_local=old['last_date'],last_source=new['last_date'],source='supplied real candidate; no network check')
                else:
                    response=subprocess.run([sys.executable,'scripts/pipeline.py','--data',str(baseline)],cwd=root,env=env,check=True,capture_output=True,text=True)
                    record.update(json.loads(response.stdout))
            elif phase == 'download':
                destination=root/'incoming'
                with new_directory(destination) as stage:
                    if candidate:
                        shutil.copyfile(candidate,stage/'data.csv')
                    else:
                        last=json.loads((root/'detect.json').read_text())['last_local']
                        execute(['scripts/province_archive.py','--years',str(__import__('datetime').date.today().year),'--after',last,'--baseline',str(baseline),'--output',str(stage/'data.csv')])
                    from data_quality import report
                    atomic_json(stage/'quality.json',report(stage/'data.csv'))
                outputs=[destination/'data.csv',destination/'quality.json']
            elif phase == 'quality':
                from data_quality import report
                record.update(report(root/'incoming/data.csv'))
                outputs=[root/'incoming/data.csv']
            elif phase == 'evaluate':
                execute(['scripts/evaluate_temporal.py','--data',str(root/'incoming/data.csv'),'--out',str(root/'evaluation')])
                outputs=list((root/'evaluation').glob('*'))
            elif phase == 'prepare':
                # Own fresh staging directory makes retries safe even after a failed build.
                with new_directory(root/'prepared') as stage:
                    args=['scripts/run_update.py','--province-data',str(root/'incoming/data.csv'),'--root',str(stage),'--evaluation',str(root/'evaluation')]
                    if not build:args.append('--no-build')
                    execute(args)
                outputs=[p for p in (root/'prepared').rglob('*') if p.is_file()]
            record['outputs']={str(p.relative_to(root)):sha256(p) for p in outputs}
            atomic_json(receipt,record)
            return record
        except Exception as exc:
            atomic_json(root/(phase+'.failure.json'),dict(status='failed',error_type=type(exc).__name__,time=now()))
            raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--work',required=True);p.add_argument('--run-id',required=True);p.add_argument('--phase',choices=PHASES,required=True)
    p.add_argument('--baseline',default='data/province-modis.csv');p.add_argument('--candidate');p.add_argument('--no-build',action='store_true')
    a=p.parse_args();print(json.dumps(task(a.source,a.work,a.run_id,a.phase,a.baseline,a.candidate,not a.no_build)))
