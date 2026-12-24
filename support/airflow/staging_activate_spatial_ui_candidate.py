"""Validate and activate only the immutable 49-scene UI candidate in local staging.

The candidate is additive: it retains the current temporal snapshot and adds the
previously verified spatial experiment. A rollback is exercised, then the same
immutable release is reactivated so the staging API/UI can display it.
"""
from __future__ import annotations

import json
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, "/project/scripts")

import psycopg
from publish import activate_existing, publish_snapshot
from registry import sha256
from release import validate_snapshot
from staging_acceptance import _api_checks, _connection, _get


ROOT = Path("/project")
CANDIDATE = ROOT / "releases/candidate-v7-spatial-ui-merge-20261211"
EXPECTED_BASE = "2026-11-22T23-09-56.674884+00-00-6092fc63"
EXPECTED_CANDIDATE = "v7-staging-spatial-ui-merge-20261211-01"
EXPECTED_EXPERIMENT = "gee49-abcd-20261205-v1"
EXPECTED_CELLS = {"Antalya": 6_400, "Erzurum": 6_400, "İstanbul": 6_800}


def _active(connection: str) -> str:
    with psycopg.connect(connection) as db:
        row = db.execute("SELECT release_id FROM lst_active_release WHERE singleton=true").fetchone()
    if not row:
        raise RuntimeError("Staging active release pointer is missing")
    return row[0]


def _spatial_api_checks(api: str, release_id: str) -> dict:
    result: dict[str, dict] = {}
    for city, expected_cells in EXPECTED_CELLS.items():
        path = "/api/iller/" + urllib.parse.quote(city, safe="") + "?release=" + urllib.parse.quote(release_id)
        status, region = _get(api, path)
        if status != 200 or not isinstance(region, dict):
            raise RuntimeError(f"Spatial API request failed for {city}")
        experiments = region.get("spatialExperiments")
        if not isinstance(experiments, list) or len(experiments) != 1:
            raise RuntimeError(f"Spatial experiment missing from API response for {city}")
        experiment = experiments[0]
        if experiment.get("experiment_id") != EXPECTED_EXPERIMENT:
            raise RuntimeError(f"Wrong spatial experiment returned for {city}")
        if experiment.get("dataset_rows") != 19_600 or experiment.get("common_rows") != 9_690:
            raise RuntimeError(f"Spatial cohort counts differ for {city}")
        if len(experiment.get("scores", [])) != 20:
            raise RuntimeError(f"A/B/C/D score matrix is incomplete for {city}")
        cells = region.get("experimentCells")
        if not isinstance(cells, list) or len(cells) != expected_cells:
            raise RuntimeError(f"Spatial cell map count is incorrect for {city}")
        result[city] = {
            "experiment_id": EXPECTED_EXPERIMENT,
            "grid_rows": experiment["dataset_rows"],
            "common_rows": experiment["common_rows"],
            "score_rows": len(experiment["scores"]),
            "cell_rows": len(cells),
        }
    return result


def run() -> dict:
    connection = _connection()
    manifest_path = CANDIDATE / "manifest.json"
    snapshot_path = CANDIDATE / "snapshot.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if manifest.get("release_id") != EXPECTED_CANDIDATE or snapshot.get("release", {}).get("id") != EXPECTED_CANDIDATE:
        raise RuntimeError("Spatial UI candidate release id is unexpected")
    if manifest.get("status") != "prepared-not-activated" or not manifest.get("staging_only"):
        raise RuntimeError("Candidate is not marked as a prepared staging-only release")
    if sha256(snapshot_path) != manifest.get("snapshot_sha256"):
        raise RuntimeError("Spatial UI candidate snapshot hash mismatch")
    if snapshot.get("release", {}).get("spatial_cell_map", {}).get("experiment_id") != EXPECTED_EXPERIMENT:
        raise RuntimeError("Spatial cell map manifest points to a different experiment")
    if manifest.get("base_release_id") != EXPECTED_BASE:
        raise RuntimeError("Spatial candidate was not prepared from the expected current baseline")
    validate_snapshot(snapshot)

    previous = _active(connection)
    if previous != EXPECTED_BASE:
        raise RuntimeError(f"Unexpected active staging release; refusing to publish: {previous}")
    api = "http://api:8080"
    before = _api_checks(api, previous)

    inserted = publish_snapshot(snapshot, connection=connection)
    if inserted != EXPECTED_CANDIDATE or _active(connection) != EXPECTED_CANDIDATE:
        raise RuntimeError("Staging candidate activation did not set the expected pointer")

    try:
        during = _api_checks(api, EXPECTED_CANDIDATE)
        spatial_during = _spatial_api_checks(api, EXPECTED_CANDIDATE)

        invalid = json.loads(json.dumps(snapshot))
        invalid["features"] = invalid["features"][:-1]
        try:
            publish_snapshot(invalid, connection=connection)
        except ValueError:
            invalid_rejected = True
        else:
            raise RuntimeError("Invalid snapshot was not rejected")
        if _active(connection) != EXPECTED_CANDIDATE:
            raise RuntimeError("Rejected invalid snapshot changed the staging pointer")

        try:
            publish_snapshot(snapshot, connection=connection)
        except ValueError:
            duplicate_rejected = True
        else:
            raise RuntimeError("Duplicate release id was not rejected")
        if _active(connection) != EXPECTED_CANDIDATE:
            raise RuntimeError("Duplicate candidate attempt changed the staging pointer")

        rollback = activate_existing(previous, EXPECTED_CANDIDATE, connection=connection)
        if rollback.get("active_release") != previous:
            raise RuntimeError("Staging rollback failed")
        rollback_api = _api_checks(api, previous)
        if _active(connection) != previous:
            raise RuntimeError("Previous staging release was not restored")

        # Leave the reviewed additive spatial release active in staging only.
        reactivated = activate_existing(EXPECTED_CANDIDATE, previous, connection=connection)
        if reactivated.get("active_release") != EXPECTED_CANDIDATE:
            raise RuntimeError("Staging spatial release reactivation failed")
        final_api = _api_checks(api, EXPECTED_CANDIDATE)
        spatial_final = _spatial_api_checks(api, EXPECTED_CANDIDATE)
        final = _active(connection)
        if final != EXPECTED_CANDIDATE:
            raise RuntimeError("Spatial UI candidate is not the final staging release")
    except Exception:
        current = _active(connection)
        if current == EXPECTED_CANDIDATE:
            activate_existing(previous, EXPECTED_CANDIDATE, connection=connection)
        raise

    return {
        "status": "passed",
        "scope": "isolated local v7 staging database only",
        "candidate_release": EXPECTED_CANDIDATE,
        "previous_release": previous,
        "final_staging_release": final,
        "candidate_snapshot_sha256": manifest["snapshot_sha256"],
        "experiment_id": EXPECTED_EXPERIMENT,
        "api_checks_before": before,
        "api_checks_during_candidate": during,
        "spatial_api_during_candidate": spatial_during,
        "invalid_snapshot_rejected": invalid_rejected,
        "duplicate_release_rejected": duplicate_rejected,
        "rollback_restored_previous_release": rollback["active_release"] == previous,
        "api_checks_after_rollback": rollback_api,
        "api_checks_final_candidate": final_api,
        "spatial_api_final_candidate": spatial_final,
        "production_or_public_access": False,
        "temporal_modis_candidate_activated": False,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, sort_keys=True))
