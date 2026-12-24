"""Promote only checkpointed, quality-checked temporal successors in isolated staging."""
import argparse
import json
import os
import time
from pathlib import Path

import psycopg
from publish import publish_snapshot, activate_existing
from registry import sha256
from release import validate_snapshot
from staging_acceptance import _api_checks, _connection

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "results/v8-20261212/prepared/2026-12-12T13-50-24.596355+00-00-7bbd2d0b/snapshot.json"

def checked_snapshot(path, source):
    manifest = json.loads(path.with_name("manifest.json").read_text(encoding="utf8"))
    digest = sha256(path)
    if manifest.get("status") != "prepared" or digest != manifest.get("snapshot_sha256"):
        raise ValueError("Candidate integrity check failed")
    snapshot = json.loads(path.read_text(encoding="utf8"))
    validate_snapshot(snapshot)
    release = snapshot["release"]
    platform = release["platform"]
    latest = platform["latest_period"]
    if release["id"] != manifest["release_id"] or platform["data_sha256"] != sha256(source):
        raise ValueError("Candidate source identity mismatch")
    reference = json.loads(REFERENCE.read_text(encoding="utf8"))["release"]
    if platform["data_source"] != reference["platform"]["data_source"] or platform["model_versions"] != reference["platform"]["model_versions"]:
        raise ValueError("Source or frozen models changed")
    if release["spatial_cell_map"] != reference["spatial_cell_map"]:
        raise ValueError("Spatial experiment identity changed")
    import csv
    with source.open(encoding="utf-8-sig",newline="") as f:
        rows = list(csv.DictReader(f))
    newest = max(row["date"] for row in rows)
    period = [row for row in rows if row["date"] == newest]
    if len(period)!=81 or {r["city"] for r in period} != set(snapshot["regions"]) or newest!=latest["date"]:
        raise ValueError("Incomplete latest period")
    if len({(r["city"],r["date"]) for r in rows}) != len(rows):
        raise ValueError("Duplicate province/date")
    observed = sum(bool(r["lst"]) for r in period)
    if observed != latest["valid_cities"] or observed < 65:
        raise ValueError("Latest coverage below staging threshold (65/81) or inconsistent metadata")
    release["id"] = "v10-" + digest[:24]
    release["status"] = "staging"
    platform["candidate_only"] = False
    release["prepared_snapshot_sha256"] = digest
    return snapshot

def consume(root=Path("/opt/airflow/candidates")):
    root = root.resolve()
    checkpoint = root/"state/last-successful-candidate.json"
    if not checkpoint.exists():
        return "waiting"
    state = json.loads(checkpoint.read_text())
    folder = (root/state["run_id"]).resolve()
    source = Path(state["data_path"]).resolve()
    path = (folder/"prepared"/state["release_id"]/"snapshot.json").resolve()
    if folder.parent != root or not source.is_relative_to(folder) or not path.is_relative_to(folder):
        raise ValueError("Untrusted checkpoint path")
    manifest = json.loads(path.with_name("manifest.json").read_text())
    target = "v10-"+manifest["snapshot_sha256"][:24]
    conn = _connection()
    with psycopg.connect(conn) as db:
        current = db.execute("SELECT release_id FROM lst_active_release WHERE singleton").fetchone()[0]
        seen = db.execute("SELECT id FROM lst_release WHERE id=%s",(target,)).fetchone()
    if seen:
        return "already-processed"  # preserves explicit rollback
    candidate = checked_snapshot(path,source)
    if candidate["release"]["id"] != target or candidate["release"]["platform"]["data_sha256"] != state["data_sha256"]:
        raise ValueError("Checkpoint mismatch")
    publish_snapshot(candidate,connection=conn,temporal_successor_of=current)
    try:
        print(json.dumps(_api_checks(os.environ.get("LST_V7_STAGING_API","http://api:8080"),target)),flush=True)
    except Exception:
        activate_existing(current,target,connection=conn)
        raise
    return target

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--offline-snapshot",type=Path)
    p.add_argument("--watch",action="store_true")
    args = p.parse_args()
    if args.offline_snapshot:
        snapshot = checked_snapshot(REFERENCE,ROOT/"results/v10/province-source.csv")
        args.offline_snapshot.parent.mkdir(parents=True,exist_ok=True)
        with args.offline_snapshot.open("x",encoding="utf8") as f:
            json.dump(snapshot,f,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    else:
        while True:
            try:
                print(consume(),flush=True)
            except Exception as error:
                if not args.watch:
                    raise
                print("Staging publisher failed: "+type(error).__name__,flush=True)
            if not args.watch:
                break
            time.sleep(300)

