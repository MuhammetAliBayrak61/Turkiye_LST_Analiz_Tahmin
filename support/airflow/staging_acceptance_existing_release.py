"""Exercise staging DB/API activation and rollback with a test-only copy of the active release.

This does not validate or publish a newly ingested data candidate. It exists for the
case where the real candidate correctly fails the coverage/publishability gate.
"""
from __future__ import annotations

import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, "/project/scripts")

import psycopg
from publish import activate_existing, publish_snapshot
from staging_acceptance import _api_checks, _connection


def run() -> dict:
    connection = _connection()
    source = Path("/project/release/snapshot.json")
    snapshot = json.loads(source.read_text(encoding="utf-8"))

    with psycopg.connect(connection) as db:
        row = db.execute(
            "SELECT release_id FROM lst_active_release WHERE singleton=true"
        ).fetchone()
    if not row:
        raise RuntimeError("Staging database is not bootstrapped")
    previous = row[0]
    if snapshot.get("release", {}).get("id") != previous:
        raise RuntimeError("Active staging release does not match the checked-in baseline")

    now = datetime.now(timezone.utc).isoformat()
    snapshot = copy.deepcopy(snapshot)
    candidate_id = "v7-staging-acceptance-copy-" + uuid4().hex
    snapshot["release"]["id"] = candidate_id
    snapshot["release"]["created_at"] = now
    snapshot["release"]["status"] = "staging-acceptance-only"
    snapshot["release"]["staging_acceptance_only"] = True
    api = "http://api:8080"

    before = _api_checks(api, previous)
    inserted = publish_snapshot(snapshot, connection=connection)
    if inserted != candidate_id:
        raise RuntimeError("Staging test copy activation returned an unexpected id")

    try:
        during = _api_checks(api, candidate_id)
        invalid = copy.deepcopy(snapshot)
        invalid["features"] = invalid["features"][:-1]
        try:
            publish_snapshot(invalid, connection=connection)
        except ValueError:
            invalid_rejected = True
        else:
            raise RuntimeError("Invalid candidate was not rejected")

        with psycopg.connect(connection) as db:
            active = db.execute(
                "SELECT release_id FROM lst_active_release WHERE singleton=true"
            ).fetchone()[0]
        if active != candidate_id:
            raise RuntimeError("Rejected test candidate changed the active pointer")
    except Exception:
        with psycopg.connect(connection) as db:
            active = db.execute(
                "SELECT release_id FROM lst_active_release WHERE singleton=true"
            ).fetchone()[0]
        if active == candidate_id:
            activate_existing(previous, candidate_id, connection=connection)
        raise

    rollback = activate_existing(previous, candidate_id, connection=connection)
    if rollback["active_release"] != previous:
        raise RuntimeError("Staging rollback did not restore the original release")
    after = _api_checks(api, previous)

    try:
        publish_snapshot(snapshot, connection=connection)
    except ValueError:
        duplicate_rejected = True
    else:
        duplicate_rejected = False
    if not duplicate_rejected:
        raise RuntimeError("Previously inserted staging test id was not protected")

    with psycopg.connect(connection) as db:
        final = db.execute(
            "SELECT release_id FROM lst_active_release WHERE singleton=true"
        ).fetchone()[0]
    if final != previous:
        raise RuntimeError("Staging active release changed after test completion")

    return {
        "status": "passed",
        "scope": "isolated v7 staging database only",
        "source_snapshot": str(source),
        "test_only_copy": True,
        "previous_release": previous,
        "test_release": candidate_id,
        "restored_release": final,
        "api_checks_before": before,
        "api_checks_test_copy": during,
        "api_checks_after_rollback": after,
        "invalid_candidate_rejected": invalid_rejected,
        "duplicate_id_rejected": duplicate_rejected,
        "production_or_public_access": False,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
