"""Manual isolated candidates only. No training, DB credentials or automatic publication."""
import json
import os
import subprocess
import hashlib
import sys
import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator, ShortCircuitOperator

schedule_expression = os.environ.get("LST_AIRFLOW_SCHEDULE", "").strip()
schedule = schedule_expression or None
source_kind = os.environ.get("LST_MODIS_SOURCE", "planetary_computer").strip().lower()
task_retries = 0 if source_kind == "earth_engine" else 1


def candidate_task(phase, **context):
    command=[os.environ['LST_PYTHON'],os.path.join(os.environ['LST_ROOT'],'scripts/isolated_pipeline.py'),
        '--source',os.environ['LST_ROOT'],'--work',os.environ['LST_WORK_ROOT'],
        '--run-id',hashlib.sha256(context['run_id'].encode()).hexdigest()[:24],'--phase',phase,
        '--baseline',os.environ.get('LST_BASELINE','data/province-modis.csv')]
    if os.environ.get('LST_CANDIDATE_INPUT'):command+=['--candidate',os.environ['LST_CANDIDATE_INPUT']]
    if os.environ.get('LST_NO_BUILD')=='1':command+=['--no-build']
    result=subprocess.run(command,check=False,capture_output=True,text=True)
    if result.returncode:
        scripts_dir=os.path.join(os.environ.get('LST_ROOT','/project'),'scripts')
        if scripts_dir not in sys.path:
            sys.path.insert(0,scripts_dir)
        from safe_diagnostics import safe_diagnostic
        detail=safe_diagnostic(result.stderr,result.stdout)
        suffix=f": {detail}" if detail else " (no safe diagnostic text was returned)"
        raise RuntimeError(f"Candidate phase {phase!r} failed with exit code {result.returncode}{suffix}")
    record=json.loads(result.stdout)
    return record['new_data'] if phase=='detect' else {k:record[k] for k in ['phase','status','run_id','outputs']}


with DAG('turkiye_lst_guncelleme',start_date=pendulum.datetime(2026,1,1,tz='UTC'),schedule=schedule,
         catchup=False,max_active_runs=1,max_active_tasks=1,
         default_args={'retries':task_retries,'retry_delay':pendulum.duration(minutes=1),
                       'execution_timeout':pendulum.duration(hours=3)}) as dag:
    changed=ShortCircuitOperator(task_id='yeni_veri_var_mi',python_callable=candidate_task,op_kwargs={'phase':'detect'},show_return_value_in_logs=False)
    download=PythonOperator(task_id='aday_veri',python_callable=candidate_task,op_kwargs={'phase':'download'},show_return_value_in_logs=False)
    quality=PythonOperator(task_id='kalite_kontrol',python_callable=candidate_task,op_kwargs={'phase':'quality'},show_return_value_in_logs=False)
    evaluate=PythonOperator(task_id='sabit_model_degerlendirme',python_callable=candidate_task,op_kwargs={'phase':'evaluate'},show_return_value_in_logs=False)
    prepare=PythonOperator(task_id='yayin_adayi',python_callable=candidate_task,op_kwargs={'phase':'prepare'},show_return_value_in_logs=False)
    changed >> download >> quality >> evaluate >> prepare
