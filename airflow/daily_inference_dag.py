"""V11 staging only. Poll for a changed data hash and the Istanbul date."""
import os
import subprocess
import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator

def infer_today():
    subprocess.run([os.environ["LST_PYTHON"],"/project/scripts/daily_inference.py"],
                   check=True,timeout=300)

if os.environ.get("LST_DAILY_INFERENCE")=="1":
    with DAG("lst_daily_inference",start_date=pendulum.datetime(2026,1,1,tz="UTC"),
             schedule="*/5 * * * *",catchup=False,max_active_runs=1,
             is_paused_upon_creation=False) as dag:
        PythonOperator(task_id="frozen_models",python_callable=infer_today,retries=1,
                       retry_delay=pendulum.duration(minutes=3))

