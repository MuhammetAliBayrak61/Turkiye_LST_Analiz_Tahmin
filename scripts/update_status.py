"""Small, secret-free status ledger shared by Airflow and the read-only API."""
import json
from pathlib import Path

from provenance import atomic_json, now


def _read(path):
    path = Path(path)
    if not path.exists():
        return {"schema_version": 1, "state": "not_started", "phases": {}}
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or value.get("schema_version") != 1:
        raise ValueError("Update status file has an unsupported schema")
    return value


def _write(path, value):
    atomic_json(path, value)
    return value


def start(path, run_id, phase):
    value = _read(path)
    if value.get("run_id") != run_id:
        value["phases"] = {}
    value.update(schema_version=1, state="running", run_id=run_id, phase=phase, updated_at=now())
    value["phases"][phase] = {"status": "running", "started_at": now()}
    value.pop("failure", None)
    return _write(path, value)


def complete(path, run_id, phase, summary=None, state="running", candidate=None):
    value = _read(path)
    if value.get("run_id") != run_id:
        value["phases"] = {}
    value.update(schema_version=1, state=state, run_id=run_id, phase=phase, updated_at=now())
    phases = value.setdefault("phases", {})
    phases[phase] = {"status": "completed", "completed_at": now(), "summary": summary or {}}
    value.pop("failure", None)
    if candidate is not None:
        value["last_successful_candidate"] = candidate
    return _write(path, value)


def fail(path, run_id, phase, error_type):
    value = _read(path)
    if value.get("run_id") != run_id:
        value["phases"] = {}
    value.update(schema_version=1, state="failed", run_id=run_id, phase=phase, updated_at=now())
    phases = value.setdefault("phases", {})
    phases[phase] = {"status": "failed", "failed_at": now()}
    value["failure"] = {"phase": phase, "error_type": error_type, "failed_at": now()}
    return _write(path, value)
