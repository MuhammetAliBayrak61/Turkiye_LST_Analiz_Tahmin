"""Explicit CAS rollback exercise limited to the expected V10 staging pair."""
import json
import os
from staging_acceptance import _api_checks, _connection
from publish import activate_existing

def run():
    connection=_connection()
    previous="v7-staging-spatial-ui-merge-20261211-01"
    active="v10-ada632e4f6585a709a890f27"
    api=os.environ["LST_V7_STAGING_API"]
    _api_checks(api,active)
    activate_existing(previous,active,connection=connection)
    try:
        rollback=_api_checks(api,previous)
    finally:
        activate_existing(active,previous,connection=connection)
    print(json.dumps(dict(previous=previous,rollback=rollback,restored=active,checked=_api_checks(api,active))))
if __name__=="__main__":
    run()
