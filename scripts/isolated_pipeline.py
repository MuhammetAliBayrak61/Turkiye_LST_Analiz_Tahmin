"""Retryable, append-only candidate tasks. Never activates a release or opens a database."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from contextlib import contextmanager

from data_quality import report
from provenance import atomic_json, now, new_directory
from registry import sha256
from update_status import complete as status_complete, fail as status_fail, start as status_start

PHASES = ("detect", "download", "quality", "evaluate", "prepare")


@contextmanager
def run_lock(path):
    """OS-owned lock: released after process death; the lock file is intentionally retained."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+b")
    try:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("Another update run owns the shared pipeline lock") from exc
            unlock = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise RuntimeError("Another update run owns the shared pipeline lock") from exc
            unlock = lambda: fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        try:
            yield
        finally:
            unlock()
    finally:
        handle.close()


def workspace(source, work, run_id):
    source, work = Path(source).resolve(), Path(work).resolve()
    if work == source or work.is_relative_to(source):
        raise ValueError("Pipeline workspace must be outside the project checkout")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", run_id):
        raise ValueError("Invalid run id")
    work.mkdir(parents=True, exist_ok=True)
    root = work / run_id
    if not root.exists():
        with new_directory(root) as stage:
            for name in ["scripts", "data", "models", "results"]:
                if os.name == "nt":
                    # Windows may deny directory symlinks to an unprivileged
                    # desktop process. A private copy keeps staging isolated
                    # without asking for elevation or writing to the source.
                    if name == "results":
                        _copy_windows_results(source / name, stage / name)
                    else:
                        shutil.copytree(
                            source / name,
                            stage / name,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                        )
                else:
                    (stage / name).symlink_to(source / name, target_is_directory=True)
            shutil.copytree(
                source / "web",
                stage / "web",
                ignore=shutil.ignore_patterns("node_modules", "dist", "test-results", "playwright-report"),
            )
            for dependency in source.glob("requirements*.txt"):
                shutil.copy2(dependency, stage / dependency.name)
            (stage / "cache").mkdir()
            atomic_json(stage / "workspace.json", dict(source=str(source), created_at=now()))
    if json.loads((root / "workspace.json").read_text(encoding="utf-8"))["source"] != str(source):
        raise ValueError("Run id belongs to another source")
    return root


def _status_path(work):
    configured = os.environ.get("LST_UPDATE_STATUS_PATH")
    return Path(configured).resolve() if configured else Path(work).resolve() / "status.json"


def _outputs(root, paths):
    return {str(path.relative_to(root)): sha256(path) for path in paths if path.is_file()}


def _copy_supplied_candidate(candidate, destination):
    """Copy a staged CSV and its verified source receipt without touching originals."""
    candidate, destination = Path(candidate), Path(destination)
    source_receipt = Path(str(candidate) + ".source.json")
    if source_receipt.is_file():
        receipt = json.loads(source_receipt.read_text(encoding="utf-8"))
        if receipt.get("candidate_sha256") != sha256(candidate):
            raise RuntimeError("Supplied candidate source receipt checksum does not match; input is preserved")
    shutil.copyfile(candidate, destination)
    if source_receipt.is_file():
        shutil.copyfile(source_receipt, Path(str(destination) + ".source.json"))


def _copy_windows_results(source, destination):
    """Copy release inputs, omitting unrelated audit scratch and long paths."""
    source, destination = Path(source), Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    for item in source.iterdir():
        if item.is_file():
            shutil.copy2(item, destination / item.name)

    pointer = source / "spatial-experiment-current.json"
    if pointer.is_file():
        record = json.loads(pointer.read_text(encoding="utf-8"))
        experiment_id = record.get("experiment_id")
        if not isinstance(experiment_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}", experiment_id):
            raise RuntimeError("Current spatial experiment pointer is invalid; source remains untouched")
        experiments = source / "spatial-experiments"
        selected = (experiments / experiment_id).resolve(strict=True)
        selected.relative_to(experiments.resolve(strict=True))
        shutil.copytree(selected, destination / "spatial-experiments" / experiment_id,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copy2(pointer, destination / pointer.name)
        for directory in ("spatial-interpretability/"+experiment_id,
                          "spatial-diagnostics/"+experiment_id+"-crosscity-20261206"):
            if (source/directory).is_dir():
                shutil.copytree(source/directory,destination/directory,ignore=shutil.ignore_patterns("*.png"))

    for relative in ("summer-trial/scores.csv", "revision/spatial-blocked/scores.csv", "gee-trial/scores.csv"):
        path = source / relative
        if path.is_file():
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


def _files(directory):
    return sorted(path for path in Path(directory).rglob("*") if path.is_file())


def _same_quality(stored, actual):
    return all(stored.get(key) == actual.get(key) for key in ("sha256", "rows", "cities", "first_date", "last_date", "valid_lst", "missing_lst"))


def _prepared_record(root, run_id):
    from release import validate_snapshot

    folder = root / "prepared"
    manifests = list(folder.rglob("manifest.json")) if folder.exists() else []
    if len(manifests) != 1:
        raise RuntimeError("Existing prepared output is incomplete or ambiguous; preserved for inspection")
    manifest_path = manifests[0]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    snapshot_path = manifest_path.parent / "snapshot.json"
    if not snapshot_path.is_file() or sha256(snapshot_path) != manifest.get("snapshot_sha256"):
        raise RuntimeError("Existing prepared snapshot checksum failed; preserved for inspection")
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    validate_snapshot(snapshot)
    if snapshot.get("release", {}).get("id") != manifest.get("release_id"):
        raise RuntimeError("Prepared candidate manifest and snapshot disagree; preserved for inspection")
    return dict(
        phase="prepare",
        status="completed",
        completed_at=manifest.get("created_at", now()),
        run_id=run_id,
        recovered_after_interruption=True,
        outputs=_outputs(root, _files(folder)),
    )


def _recover(root, run_id, phase):
    if phase == "download":
        folder = root / "incoming"
        data, quality_file = folder / "data.csv", folder / "quality.json"
        if not folder.exists():
            return None
        if not data.is_file() or not quality_file.is_file():
            raise RuntimeError("Existing incoming data is incomplete; preserved for inspection")
        stored = json.loads(quality_file.read_text(encoding="utf-8"))
        actual = report(data)
        if not _same_quality(stored, actual):
            raise RuntimeError("Incoming data and quality receipt disagree; preserved for inspection")
        outputs = [data, quality_file]
        source_receipt = Path(str(data) + ".source.json")
        if source_receipt.is_file():
            receipt = json.loads(source_receipt.read_text(encoding="utf-8"))
            if receipt.get("candidate_sha256") != sha256(data):
                raise RuntimeError("Incoming source provenance and CSV checksum disagree; preserved for inspection")
            outputs.append(source_receipt)
        return dict(phase=phase, status="completed", completed_at=now(), run_id=run_id,
                    recovered_after_interruption=True, outputs=_outputs(root, outputs))
    if phase == "evaluate":
        folder = root / "evaluation"
        experiment_file = folder / "experiment.json"
        if not folder.exists():
            return None
        if not experiment_file.is_file():
            raise RuntimeError("Existing evaluation output is incomplete; preserved for inspection")
        experiment = json.loads(experiment_file.read_text(encoding="utf-8"))
        if experiment.get("data_sha256") != sha256(root / "incoming" / "data.csv"):
            raise RuntimeError("Existing evaluation does not match incoming data; preserved for inspection")
        outputs = _files(folder)
        return dict(phase=phase, status="completed", completed_at=experiment.get("created_at", now()),
                    run_id=run_id, recovered_after_interruption=True, outputs=_outputs(root, outputs))
    if phase == "prepare" and (root / "prepared").exists():
        return _prepared_record(root, run_id)
    return None


def _status_summary(record):
    allowed = ("new_data", "last_local", "last_source", "new_period_count", "source_period_count", "new_dates",
               "rows", "cities", "first_date", "last_date", "valid_lst", "missing_lst", "recovered_after_interruption")
    return {key: record[key] for key in allowed if key in record}


def _candidate_summary(root):
    import pandas as pd

    prepared = _prepared_record(root, root.name)
    manifest_path = next((root / "prepared").rglob("manifest.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    quality = report(root / "incoming" / "data.csv")
    frame = pd.read_csv(root / "incoming" / "data.csv", parse_dates=["date"])
    last = frame.date.max()
    latest = frame.loc[frame.date.eq(last)]
    valid_cities = int(latest.lst.notna().sum())
    versions = {}
    for model in ("LSTM", "XGBoost"):
        path = root / "models" / f"province-{model}-version.json"
        versions[model] = json.loads(path.read_text(encoding="utf-8"))["version"]
    ledger_path = root / "prepared" / "forecast-ledger-receipt.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else {}
    return dict(
        release_id=manifest["release_id"],
        prepared_at=manifest.get("created_at", now()),
        last_observation_date=quality["last_date"],
        source_sha256=quality["sha256"],
        latest_quality=dict(
            date=str(last.date()), total_cities=int(latest.city.nunique()), valid_cities=valid_cities,
            masked_cities=int(latest.city.nunique() - valid_cities),
            mean_valid_fraction=round(float(latest.valid_fraction.mean()), 6),
        ),
        model_versions=versions,
        forecast_ledger={key: ledger[key] for key in (
            "forecast_rows_total", "forecast_rows_added", "outcomes_total", "outcomes_added",
            "forecasts_sha256", "outcomes_sha256"
        ) if key in ledger},
        prepared_output_sha256=sha256(manifest_path),
        recovered_after_interruption=bool(prepared.get("recovered_after_interruption")),
    )


def _checkpoint_path(work):
    return Path(work).resolve() / "state" / "last-successful-candidate.json"


def _resolve_baseline(source, work, configured, run_root, *, supplied_candidate=False):
    """Pin one baseline per run and prefer the last verified candidate on new runs."""
    source, work = Path(source).resolve(), Path(work).resolve()
    root = Path(run_root)
    inputs_file = root / "inputs.json"
    if inputs_file.is_file():
        pinned = json.loads(inputs_file.read_text(encoding="utf-8")).get("baseline_path")
        if pinned:
            path = Path(pinned).resolve()
            if not path.is_file() or not (path.is_relative_to(source) or path.is_relative_to(work)):
                raise ValueError("Pinned baseline is missing or outside the project/candidate workspace")
            return path

    archive = Path(configured).resolve() if Path(configured).is_absolute() else (Path(source)/configured).resolve()
    if not archive.is_relative_to(source):
        raise ValueError("Initial baseline must be inside the read-only project checkout")
    pointer = _checkpoint_path(work)
    if pointer.is_file():
        record = json.loads(pointer.read_text(encoding="utf-8"))
        path = Path(record.get("data_path", "")).resolve()
        if not path.is_file() or not path.is_relative_to(work):
            raise RuntimeError("Last-successful-candidate checkpoint points outside the candidate workspace")
        if sha256(path) != record.get("data_sha256"):
            raise RuntimeError("Last-successful-candidate checksum failed; pointer is preserved and update stopped")
        actual = report(path)
        if actual.get("sha256") != record.get("data_sha256") or actual.get("last_date") != record.get("last_observation_date"):
            raise RuntimeError("Last-successful-candidate quality receipt disagrees; update stopped")
        if archive.is_file() and archive != path:
            configured_report = report(archive)
            if configured_report["last_date"] > actual["last_date"]:
                return archive
            if configured_report["last_date"] == actual["last_date"] and configured_report["sha256"] != actual["sha256"]:
                raise RuntimeError("Different archive versions have the same last date; reconcile explicitly")
        return path

    configured_path = Path(configured)
    path = configured_path if configured_path.is_absolute() else Path(source) / configured_path
    path = path.resolve()
    if not path.is_file() or not path.is_relative_to(source):
        raise ValueError("Initial baseline must be a file inside the read-only project checkout")
    return path


def _commit_checkpoint(root, work, run_id):
    """Advance the persistent cursor only after an immutable candidate validates."""
    from provenance import atomic_json

    prepared = _prepared_record(root, run_id)
    manifest_path = next((Path(root) / "prepared").rglob("manifest.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    data = (Path(root) / "incoming" / "data.csv").resolve()
    if not data.is_file() or not data.is_relative_to(Path(work).resolve()):
        raise RuntimeError("Prepared candidate data is missing or outside the persistent workspace")
    quality = report(data)
    if quality["sha256"] != sha256(data):
        raise RuntimeError("Candidate checksum changed before checkpoint commit")
    pointer_path = _checkpoint_path(work)
    if pointer_path.is_file():
        previous = json.loads(pointer_path.read_text(encoding="utf-8"))
        previous_date = previous.get("last_observation_date")
        if previous_date and previous_date > quality["last_date"]:
            return
        if previous_date == quality["last_date"] and previous.get("data_sha256") != quality["sha256"]:
            raise RuntimeError("Same-date candidate differs from the committed checkpoint; pointer is preserved")
    atomic_json(pointer_path, dict(
        schema_version=1,
        run_id=run_id,
        data_path=str(data),
        data_sha256=quality["sha256"],
        last_observation_date=quality["last_date"],
        release_id=manifest["release_id"],
        committed_at=now(),
        recovered_after_interruption=bool(prepared.get("recovered_after_interruption")),
    ))


def _record_forecast_ledger(root, work, baseline):
    from forecast_ledger import record_candidate

    ledger_dir = Path(os.environ.get("LST_FORECAST_LEDGER_DIR", str(Path(work) / "state" / "forecast-ledger"))).resolve()
    if not ledger_dir.is_relative_to(Path(work).resolve()):
        raise ValueError("Forecast ledger must stay inside the isolated persistent candidate workspace")
    return record_candidate(Path(root) / "prepared", baseline, Path(root) / "incoming" / "data.csv", ledger_dir)


def task(source, work, run_id, phase, baseline="data/province-modis.csv", candidate=None, build=True):
    if phase not in PHASES:
        raise ValueError("Only candidate tasks are allowed")
    source, work = Path(source).resolve(), Path(work).resolve()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", run_id):
        raise ValueError("Invalid run id")
    work.mkdir(parents=True, exist_ok=True)
    with run_lock(work / ".candidate-pipeline.lock"):
        return _task_locked(source, work, run_id, phase, baseline, candidate, build)


def _task_locked(source, work, run_id, phase, baseline, candidate, build):
    root = workspace(source, work, run_id)
    baseline = _resolve_baseline(source, work, baseline, root, supplied_candidate=bool(candidate))
    inputs = dict(
        baseline_path=str(baseline),
        baseline_sha256=sha256(baseline),
        build=build,
        code_sha256={p.name: sha256(p) for p in sorted((source / "scripts").glob("*.py"))},
        model_sha256={p.name: sha256(p) for p in sorted((source / "models").glob("*")) if p.is_file()},
    )
    web_files = list((source / "web").glob("*")) + list((source / "web/src").rglob("*"))
    dependencies = list(source.glob("requirements*.txt"))
    inputs["build_source_sha256"] = {
        str(p.relative_to(source)): sha256(p)
        for p in sorted(set(web_files + dependencies)) if p.is_file()
    }
    if candidate:
        candidate = Path(candidate).resolve()
        input_root = Path(os.environ.get("LST_INPUT_ROOT", str(source))).resolve()
        if not candidate.is_relative_to(input_root):
            raise ValueError("Candidate must be inside the designated input directory")
        inputs["candidate_sha256"] = sha256(candidate)
    for variable in ("LST_POINT_UNI", "LST_POINT_MULTI", "LST_PREVIOUS_SPATIAL_MANIFEST"):
        if os.environ.get(variable):
            path = Path(os.environ[variable]).resolve()
            if not path.is_file() or not path.is_relative_to(source):
                raise ValueError("Pilot observations must be in the read-only project")
            inputs[variable] = {"path":str(path),"sha256":sha256(path)}

    status_file = _status_path(work)
    status_start(status_file, run_id, phase)
    configuration = root / "inputs.json"
    if configuration.exists():
        if json.loads(configuration.read_text(encoding="utf-8")) != inputs:
            status_fail(status_file, run_id, phase, "InputChanged")
            raise ValueError("Run inputs changed; create a new run id")
    else:
        atomic_json(configuration, inputs)
    receipt = root / (phase + ".json")
    if receipt.exists():
        record = json.loads(receipt.read_text(encoding="utf-8"))
        if any(sha256(root / path) != digest for path, digest in record.get("outputs", {}).items()):
            status_fail(status_file, run_id, phase, "OutputIntegrityError")
            raise ValueError("Completed task output was modified")
        state = "candidate_ready" if phase == "prepare" else ("no_new_data" if phase == "detect" and not record.get("new_data") else "running")
        if phase == "prepare":
            _commit_checkpoint(root, work, run_id)
            candidate_info = _candidate_summary(root)
            status_complete(status_file, run_id, phase, _status_summary(record), state=state, candidate=candidate_info)
        else:
            status_complete(status_file, run_id, phase, _status_summary(record), state=state)
        return record

    index = PHASES.index(phase)
    if index and not (root / (PHASES[index - 1] + ".json")).exists():
        status_fail(status_file, run_id, phase, "PreviousPhaseMissing")
        raise ValueError("Previous task has not completed")
    if index and not json.loads((root / "detect.json").read_text(encoding="utf-8"))["new_data"]:
        status_complete(status_file, run_id, phase, {"skipped": "no_new_data"}, state="no_new_data")
        raise ValueError("No new observations; downstream tasks must be skipped")

    env = {
        key: value for key, value in os.environ.items()
        if not key.startswith("PG") and key not in {
            "DATABASE_URL", "ConnectionStrings__Lst", "LST_DB_PASSWORD", "LST_DB_PASSWORD_FILE"
        }
    }
    shared_cache = Path(os.environ.get("LST_PROVINCE_CACHE", str(work / "cache" / "province-v2"))).resolve()
    env["LST_PROVINCE_CACHE"] = str(shared_cache)
    env["LST_UPDATE_STATUS_PATH"] = str(status_file)
    shared_cache.mkdir(parents=True, exist_ok=True)

    def execute(args):
        # No shell, and all phase commands are fixed above.
        with (root / (phase + ".log")).open("a", encoding="utf-8") as log:
            subprocess.run([sys.executable, *args], cwd=root, env=env, stdout=log, stderr=log, check=True)

    try:
        recovered = _recover(root, run_id, phase)
        if recovered is not None:
            candidate_info = None
            record = recovered
        else:
            outputs = []
            record = dict(phase=phase, status="completed", completed_at=now(), run_id=run_id)
            if phase == "detect":
                if candidate:
                    old, new = report(baseline), report(candidate)
                    record.update(
                        new_data=new["last_date"] > old["last_date"],
                        last_local=old["last_date"], last_source=new["last_date"],
                        source_period_count=None, new_period_count=None, new_dates=None,
                        source="supplied real candidate; no network check",
                    )
                else:
                    response = subprocess.run(
                        [sys.executable, "scripts/pipeline.py", "--data", str(baseline)],
                        cwd=root, env=env, check=True, capture_output=True, text=True,
                    )
                    record.update(json.loads(response.stdout))
            elif phase == "download":
                destination = root / "incoming"
                with new_directory(destination) as stage:
                    if candidate:
                        _copy_supplied_candidate(candidate, stage / "data.csv")
                    else:
                        detect_record = json.loads((root / "detect.json").read_text(encoding="utf-8"))
                        source_kind = os.environ.get("LST_MODIS_SOURCE", "planetary_computer").strip().lower()
                        if source_kind == "earth_engine":
                            dates = detect_record.get("new_dates") or []
                            if len(dates) != 1 or detect_record.get("new_period_count") != 1:
                                raise RuntimeError("Earth Engine candidate is limited to exactly one newly detected period")
                            execute([
                                "scripts/gee_modis_source.py", "download", "--after", dates[0],
                                "--baseline", str(baseline), "--output", str(stage / "data.csv"),
                            ])
                        elif source_kind == "public_stac":
                            dates=detect_record.get("new_dates") or []
                            if len(dates)!=1:
                                raise ValueError("Public update requires exactly one detected period")
                            execute(["scripts/catalogue_period.py","--baseline",str(baseline),
                                "--cache",str(shared_cache),"--output",str(stage/"period"),"--through",dates[0]])
                            provenance=json.loads((stage/"period"/"manifest.json").read_text(encoding="utf8"))
                            if provenance["observed"]!=dates[0] or provenance["sha256"]!=sha256(stage/"period"/"province.csv"):
                                raise ValueError("Downloaded period disagrees with detection or checksum")
                            shutil.copyfile(stage/"period"/"province.csv",stage/"data.csv")
                            atomic_json(stage/"data.csv.source.json",{**provenance,"candidate_sha256":provenance["sha256"]})
                        elif source_kind == "planetary_computer":
                            from datetime import datetime, timezone
                            last = detect_record["last_local"]
                            execute([
                                "scripts/province_archive.py", "--years", str(datetime.now(timezone.utc).year),
                                "--after", last, "--baseline", str(baseline), "--output", str(stage / "data.csv"),
                            ])
                        else:
                            raise ValueError("LST_MODIS_SOURCE must be planetary_computer or earth_engine")
                    atomic_json(stage / "quality.json", report(stage / "data.csv"))
                outputs = [destination / "data.csv", destination / "quality.json"]
                source_receipt = destination / "data.csv.source.json"
                if source_receipt.is_file():
                    outputs.append(source_receipt)
            elif phase == "quality":
                record.update(report(root / "incoming/data.csv"))
                outputs = [root / "incoming/data.csv"]
            elif phase == "evaluate":
                execute([
                    "scripts/evaluate_temporal.py", "--data", str(root / "incoming/data.csv"),
                    "--out", str(root / "evaluation"),
                ])
                outputs = _files(root / "evaluation")
            elif phase == "prepare":
                if env.get("LST_AUTO_POINTS")=="1":
                    import pandas as pd
                    target=report(root/"incoming/data.csv")["last_date"]
                    point_dir=root/"point-inputs"
                    uni=Path(env["LST_POINT_UNI"])
                    multi=Path(env["LST_POINT_MULTI"])
                    for path in (uni,multi):
                        if not path.is_file():raise ValueError("Versioned pilot point base is required")
                    last=pd.read_csv(uni,usecols=["date"]).date.max()
                    if last>target:raise ValueError("Point base is newer than the candidate")
                    if last<target:
                        if not point_dir.exists():
                            execute(["scripts/refresh_points.py","--through",target,"--out",str(point_dir),
                                     "--uni",str(uni),"--multi",str(multi)])
                        point_manifest=json.loads((point_dir/"manifest.json").read_text(encoding="utf8"))
                        for mode,var in [("uni","LST_POINT_UNI"),("multi","LST_POINT_MULTI")]:
                            path=point_dir/(mode+".csv")
                            if point_manifest["observed"]!=target or sha256(path)!=point_manifest["sha256"][mode]:
                                raise ValueError("Point source date or checksum disagrees")
                            env[var]=str(path)
                with new_directory(root / "prepared") as stage:
                    args = [
                        "scripts/run_update.py", "--province-data", str(root / "incoming/data.csv"),
                        "--root", str(stage), "--evaluation", str(root / "evaluation"),
                    ]
                    if not build:
                        args.append("--no-build")
                    execute(args)
                outputs = _files(root / "prepared")
            record["outputs"] = _outputs(root, outputs)
            candidate_info = _candidate_summary(root) if phase == "prepare" else None
            if recovered is not None:
                record["outputs"] = recovered["outputs"]

        if phase == "prepare":
            record["forecast_ledger"] = _record_forecast_ledger(root, work, baseline)
            record["outputs"] = _outputs(root, _files(root / "prepared"))
            candidate_info = _candidate_summary(root)

        atomic_json(receipt, record)
        if phase == "detect" and not record.get("new_data"):
            state = "no_new_data"
        elif phase == "prepare":
            state = "candidate_ready"
        else:
            state = "running"
        status_complete(status_file, run_id, phase, _status_summary(record), state=state, candidate=candidate_info)
        if phase == "prepare":
            _commit_checkpoint(root, work, run_id)
        return record
    except Exception as exc:
        failures = root / "failures"
        failures.mkdir(parents=True, exist_ok=True)
        failure_path = failures / f"{phase}-{now().replace(':', '-')}.json"
        atomic_json(failure_path, dict(status="failed", error_type=type(exc).__name__, phase=phase, time=now()))
        status_fail(status_file, run_id, phase, type(exc).__name__)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--phase", choices=PHASES, required=True)
    parser.add_argument("--baseline", default="data/province-modis.csv")
    parser.add_argument("--candidate")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()
    result = task(args.source, args.work, args.run_id, args.phase, args.baseline, args.candidate, not args.no_build)
    print(json.dumps(result))
