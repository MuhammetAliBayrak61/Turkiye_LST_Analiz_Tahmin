"""Run with the separate Airflow Python; only creates a NEW isolated metadata directory."""
import argparse
from datetime import timedelta
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    p=argparse.ArgumentParser();p.add_argument('--home',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
    p.add_argument('--python',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--baseline',default='results/revision/incoming/province-modis-2026.csv');p.add_argument('--out',type=Path,required=True)
    p.add_argument('--scenario',choices=['success','no_change','failure'],default='success');a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    if a.home.exists() or a.home.resolve().is_relative_to(root):raise ValueError('Choose a NEW Airflow home outside the checkout')
    a.home.mkdir(parents=True)
    os.environ.update(AIRFLOW_HOME=str(a.home.resolve()),AIRFLOW__CORE__LOAD_EXAMPLES='False',AIRFLOW__CORE__DAGS_FOLDER=str(root/'airflow'),
        LST_ROOT=str(root),LST_WORK_ROOT=str(a.work.resolve()),LST_PYTHON=str(a.python.absolute()),LST_BASELINE=a.baseline,
        LST_CANDIDATE_INPUT=str(a.candidate.resolve()),LST_INPUT_ROOT=str(root),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2')
    if a.scenario=='no_change':os.environ['LST_CANDIDATE_INPUT']=str(root/a.baseline)
    if a.scenario=='failure':
        fixture=a.home/'invalid.csv';fixture.write_text('invalid fixture,not research data\n')
        os.environ['LST_CANDIDATE_INPUT']=str(fixture.resolve());os.environ['LST_INPUT_ROOT']=str(a.home.resolve())
    subprocess.run([sys.executable,'-m','airflow','db','migrate'],check=True)
    import pendulum
    spec=importlib.util.spec_from_file_location('lst_pipeline',root/'airflow/lst_pipeline.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    if a.scenario=='failure':
        for task in module.dag.tasks:task.retry_delay=timedelta(seconds=1)
    run=module.dag.test(logical_date=pendulum.now('UTC'))
    tasks=[dict(task_id=t.task_id,state=str(t.state),try_number=t.try_number) for t in run.get_task_instances()]
    states={t['task_id']:t['state'] for t in tasks}
    if a.scenario=='success':assert all(s=='success' for s in states.values())
    elif a.scenario=='no_change':assert states['yeni_veri_var_mi']=='success' and sum(s=='skipped' for s in states.values())==4
    else:assert str(run.state)=='failed' and states['yeni_veri_var_mi']=='failed' and not any(s=='success' for s in states.values())
    if a.out.exists():raise FileExistsError('Keep previous evidence; choose a new report')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(dict(scenario=a.scenario,state=str(run.state),tasks=tasks,airflow='3.4.0',
        test_retry_delay_seconds=1 if a.scenario=='failure' else 60,production_publication=False,training=False),indent=2))

if __name__=='__main__':main()
