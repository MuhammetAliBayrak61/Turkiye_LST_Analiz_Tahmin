"""Staging-only real release drill. Return to the delivery snapshot after all paths."""
import json
from pathlib import Path
from unittest.mock import patch
import psycopg
import v10_staging_release as publisher
from publish import activate_existing, publish_snapshot
from staging_acceptance import _connection, _api_checks

def main():
    conn=_connection()
    api="http://api:8080"
    baseline=json.loads(Path("/project/results/v10/snapshot.json").read_text())
    final=baseline["release"]["id"]
    old=json.loads(Path("/project/releases/candidate-v7-spatial-ui-merge-20261211/snapshot.json").read_text())
    prior=old["release"]["id"]
    root=Path("/tmp/v11-replay")
    state=json.loads((root/"state/last-successful-candidate.json").read_text())
    path=root/state["run_id"]/"prepared"/state["release_id"]/"snapshot.json"
    candidate=publisher.checked_snapshot(path,Path(state["data_path"]))
    def active():
        with psycopg.connect(conn) as db:
            return db.execute("SELECT release_id FROM lst_active_release WHERE singleton").fetchone()[0]
    def count():
        with psycopg.connect(conn) as db:
            return db.execute("SELECT count(*) FROM lst_release").fetchone()[0]
    if active()!=final:raise ValueError("Unexpected initial release")
    try:
        with psycopg.connect(conn) as db:
            exists=db.execute("SELECT id FROM lst_release WHERE id=%s",(prior,)).fetchone()
        if exists:activate_existing(prior,final,connection=conn)
        else:publish_snapshot(old,connection=conn,allow_coverage_drop=True)
        with patch.object(publisher,"_api_checks",side_effect=ConnectionError("Injected unavailable API")):
            try:publisher.consume(root)
            except ConnectionError:pass
            else:raise AssertionError("Missed injected failure")
        assert active()==prior
        # The failed candidate is immutable and remains retired pending manual review.
        before=count()
        assert publisher.consume(root)=="already-processed" and active()==prior and count()==before
        activate_existing(candidate["release"]["id"],prior,connection=conn)
        checked=_api_checks(api,candidate["release"]["id"])
        assert publisher.consume(root)=="already-processed" and count()==before
    finally:
        current=active()
        if current!=final:activate_existing(final,current,connection=conn)
    print(json.dumps(dict(rolled_back_on_api_error=True,duplicate_rejected=True,checks=checked,restored=_api_checks(api,final),sha256=state["data_sha256"])))
if __name__=="__main__":
    main()
