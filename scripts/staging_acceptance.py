"""Destructive-capable staging acceptance, guarded to the dedicated v7 DB only."""
from __future__ import annotations

import copy
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg.conninfo import make_conninfo, conninfo_to_dict

from publish import activate_existing, publish_snapshot


def _connection():
    password_file = Path(os.environ["LST_V7_STAGING_PASSWORD_FILE"])
    password = password_file.read_text(encoding="utf-8").rstrip("\r\n")
    conn = make_conninfo(host=os.environ.get("LST_V7_STAGING_HOST", "db"),
                         dbname=os.environ.get("LST_V7_STAGING_DB", "lst_v7_staging"),
                         user=os.environ.get("LST_V7_STAGING_USER", "lst_staging"),
                         password=password)
    info = conninfo_to_dict(conn)
    if info.get("host") not in {"db", "localhost", "127.0.0.1"} or info.get("dbname") != "lst_v7_staging":
        raise RuntimeError("Staging acceptance is restricted to local/db:5432 database lst_v7_staging")
    return conn


def _candidate_snapshot():
    root = Path(os.environ.get("LST_V7_CANDIDATE_ROOT", "/opt/airflow/candidates")).resolve()
    if not root.exists():
        raise FileNotFoundError("No persistent Airflow candidate workspace is mounted")
    records = []
    for manifest_path in root.rglob("manifest.json"):
        if manifest_path.parent.parent.name != "prepared":
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        snapshot = manifest_path.parent / "snapshot.json"
        if snapshot.is_file() and manifest.get("snapshot_sha256"):
            from registry import sha256
            if sha256(snapshot) == manifest["snapshot_sha256"]:
                records.append((manifest.get("created_at", ""), snapshot))
    if not records:
        raise RuntimeError("No checksum-validated prepared candidate exists; baseline fixtures are not auto-published")
    return max(records, key=lambda item: item[0])[1]


def _get(api, path):
    url = api.rstrip("/") + path
    with urllib.request.urlopen(url, timeout=5) as response:
        body = response.read()
        return response.status, json.loads(body) if "json" in response.headers.get("Content-Type", "") else body


def _api_checks(api, expected_release):
    deadline = time.monotonic() + 60
    last_error = None
    while time.monotonic() < deadline:
        try:
            status, body = _get(api, "/health")
            if status == 200 and body.get("release_id") == expected_release:
                break
        except Exception as exc:  # record only type, not response text
            last_error = type(exc).__name__
            time.sleep(2)
    else:
        raise RuntimeError(f"API not ready for release-aware checks ({last_error or 'timeout'})")
    required = [
        ("/api/atlas", lambda b: len(b.get("features", [])) == 81),
        ("/api/iller", lambda b: len(b) == 81 and "Antalya" in b),
        ("/api/iller/Antalya?release=" + urllib.parse.quote(expected_release), lambda b: isinstance(b, dict) and "runs" in b),
        ("/api/konum?lon=30.7133&lat=36.8969", lambda b: b == "Antalya"),
        ("/api/tahmin-katmani?release=" + urllib.parse.quote(expected_release), lambda b: isinstance(b, list)),
    ]
    results = {}
    for path, check in required:
        status, body = _get(api, path)
        if status != 200 or not check(body):
            raise RuntimeError(f"API data contract failed: {path}")
        results[path.split("?")[0]] = "passed"
    return results


def run():
    connection = _connection()
    snapshot_path = _candidate_snapshot()
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    with psycopg.connect(connection) as db:
        db.execute("SELECT 1 FROM lst_active_release WHERE singleton=true")
        previous_row = db.execute("SELECT release_id FROM lst_active_release WHERE singleton=true").fetchone()
    if not previous_row:
        raise RuntimeError("Staging database is not bootstrapped")
    previous = previous_row[0]
    now = datetime.now(timezone.utc).isoformat()
    snapshot = copy.deepcopy(snapshot)
    candidate_id = "v7-staging-" + uuid4().hex
    snapshot["release"]["id"] = candidate_id
    snapshot["release"]["created_at"] = now
    snapshot["release"]["status"] = "staging-acceptance-candidate"
    api = os.environ.get("LST_V7_STAGING_API", "http://api:8080")
    before = _api_checks(api, previous)
    inserted = publish_snapshot(snapshot, connection=connection, temporal_successor_of=previous) if os.environ.get("LST_TEMPORAL_SUCCESSOR")=="1" else publish_snapshot(snapshot, connection=connection)
    if inserted != candidate_id:
        raise RuntimeError("Staging candidate activation returned an unexpected id")
    try:
        during = _api_checks(api, candidate_id)

        invalid = copy.deepcopy(snapshot)
        invalid["features"] = invalid["features"][:-1]
        rejected = False
        try:
            publish_snapshot(invalid, connection=connection)
        except ValueError:
            rejected = True
        if not rejected:
            raise RuntimeError("Invalid candidate was not rejected")
        with psycopg.connect(connection) as db:
            still_candidate = db.execute("SELECT release_id FROM lst_active_release WHERE singleton=true").fetchone()[0]
        if still_candidate != candidate_id:
            raise RuntimeError("Rejected candidate changed the staging active pointer")
    except Exception:
        with psycopg.connect(connection) as db:
            current = db.execute("SELECT release_id FROM lst_active_release WHERE singleton=true").fetchone()[0]
        if current == candidate_id:
            activate_existing(previous, candidate_id, connection=connection)
        raise
    rollback = activate_existing(previous, candidate_id, connection=connection)
    if rollback["active_release"] != previous:
        raise RuntimeError("Staging rollback did not restore the prior release")
    after = _api_checks(api, previous)
    try:
        publish_snapshot(snapshot, connection=connection)
    except ValueError:
        duplicate_rejected = True
    else:
        duplicate_rejected = False
    if not duplicate_rejected:
        raise RuntimeError("Previously inserted staging candidate id was not protected")
    with psycopg.connect(connection) as db:
        final = db.execute("SELECT release_id FROM lst_active_release WHERE singleton=true").fetchone()[0]
    if final != previous:
        raise RuntimeError("Staging active release changed after the duplicate check")
    return {"status": "passed", "scope": "isolated v7 staging database only", "candidate_snapshot": str(snapshot_path),
            "previous_release": previous, "candidate_release": candidate_id, "restored_release": final,
            "api_checks_before": before, "api_checks_candidate": during, "api_checks_after_rollback": after,
            "invalid_candidate_rejected": rejected, "duplicate_id_rejected": duplicate_rejected,
            "production_or_public_access": False}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
