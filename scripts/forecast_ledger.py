"""Append-only candidate forecast and realized-observation audit ledger."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from provenance import atomic_json
from registry import sha256


def _canonical_id(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _read_csv(path: Path, columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=columns)
    return pd.read_csv(path)


def _write_atomic(frame: pd.DataFrame, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    frame.to_csv(temporary, index=False)
    temporary.replace(path)


def append_forecasts(forecast_csv: Path, ledger_dir: Path) -> dict:
    forecast_csv, ledger_dir = Path(forecast_csv), Path(ledger_dir)
    source = pd.read_csv(forecast_csv)
    required = {"city", "date", "origin", "h", "model", "version", "data_version", "prediction"}
    if not required.issubset(source.columns):
        raise ValueError(f"Candidate forecast missing ledger fields: {sorted(required - set(source.columns))}")
    if source.duplicated(["city", "date", "origin", "h", "model", "version"]).any():
        raise ValueError("Candidate contains duplicate forecast keys")
    source_path = ledger_dir / "forecasts.csv"
    columns = ["forecast_id", "city", "model", "model_version", "data_version", "origin", "target_date", "h",
               "prediction", "generated_at_utc", "verification_status", "publishable", "source_csv_sha256"]
    existing = _read_csv(source_path, columns)
    existing_by_id = {str(row.forecast_id): row._asdict() for row in existing.itertuples(index=False)}
    generated = pd.Timestamp.now(tz="UTC").isoformat()
    source_hash = sha256(forecast_csv)
    additions = []
    for row in source.to_dict(orient="records"):
        payload = {"city": str(row["city"]), "model": str(row["model"]), "model_version": str(row["version"]),
                   "data_version": str(row["data_version"]), "origin": str(row["origin"]), "target_date": str(row["date"]),
                   "h": int(row["h"])}
        identity = _canonical_id(payload)
        record = {"forecast_id": identity, **payload, "prediction": float(row["prediction"]),
                  "generated_at_utc": row.get("forecast_generated_at_utc") or generated, "verification_status": "unverified_forecast",
                  "publishable": bool(row.get("publishable", False)), "source_csv_sha256": source_hash}
        old = existing_by_id.get(identity)
        if old is not None:
            # Generated timestamp and source file hash can differ on an idempotent
            # retry. Model/data identity and numeric output must remain stable.
            if any(str(old.get(key)) != str(record.get(key)) for key in
                   ("city", "model", "model_version", "data_version", "origin", "target_date", "h")) or \
               abs(float(old.get("prediction")) - record["prediction"]) > 1e-10:
                raise RuntimeError("A frozen forecast identity was regenerated with different content")
            continue
        additions.append(record)
    if additions:
        added = pd.DataFrame(additions, columns=columns)
        updated = added.reset_index(drop=True) if existing.empty else pd.concat([existing, added], ignore_index=True)
        _write_atomic(updated, source_path)
    else:
        updated = existing
    return {"forecast_rows_seen": len(source), "forecast_rows_added": len(additions),
            "forecast_rows_total": len(updated), "forecasts_sha256": sha256(source_path) if source_path.exists() else None}


def append_realized_outcomes(baseline_csv: Path, candidate_csv: Path, ledger_dir: Path) -> dict:
    """Match only newly added observation keys; never revise old observations."""
    baseline_csv, candidate_csv, ledger_dir = Path(baseline_csv), Path(candidate_csv), Path(ledger_dir)
    old = pd.read_csv(baseline_csv, usecols=["city", "date", "lst"])
    new = pd.read_csv(candidate_csv, usecols=["city", "date", "lst"])
    old_valid = old[old.lst.notna()]
    old_keys = set(zip(old_valid.city.astype(str), pd.to_datetime(old_valid.date).dt.strftime("%Y-%m-%d")))
    new["date"] = pd.to_datetime(new.date).dt.strftime("%Y-%m-%d")
    observations = new[[ (str(city), date) not in old_keys for city, date in zip(new.city, new.date) ]].copy()
    observations = observations[observations.lst.notna()]
    forecasts_path = ledger_dir / "forecasts.csv"
    outcomes_path = ledger_dir / "outcomes.csv"
    if not forecasts_path.exists() or observations.empty:
        return {"new_observation_rows": int(len(observations)), "outcomes_added": 0,
                "outcomes_total": 0 if not outcomes_path.exists() else len(pd.read_csv(outcomes_path)),
                "outcomes_sha256": sha256(outcomes_path) if outcomes_path.exists() else None}
    forecasts = pd.read_csv(forecasts_path)
    forecasts["target_date"] = pd.to_datetime(forecasts.target_date).dt.strftime("%Y-%m-%d")
    obs_version = sha256(candidate_csv)
    forecasts_by_key = {}
    for row in forecasts.to_dict(orient="records"):
        issued = pd.to_datetime(row.get("generated_at_utc"), utc=True, errors="coerce")
        target_start = pd.Timestamp(row["target_date"], tz="UTC")
        if pd.isna(issued) or issued >= target_start:
            continue
        forecasts_by_key.setdefault((str(row["city"]), row["target_date"]), []).append(row)
    columns = ["outcome_id", "forecast_id", "city", "model", "model_version", "forecast_data_version", "observation_data_version",
               "origin", "target_date", "h", "prediction", "observed_lst", "error_prediction_minus_observation",
               "absolute_error", "squared_error", "verified_at_utc"]
    existing = _read_csv(outcomes_path, columns)
    existing_ids = set(existing.outcome_id.astype(str)) if not existing.empty else set()
    additions = []
    verified_at = pd.Timestamp.now(tz="UTC").isoformat()
    for row in observations.to_dict(orient="records"):
        for forecast in forecasts_by_key.get((str(row["city"]), row["date"]), []):
            actual = float(row["lst"])
            prediction = float(forecast["prediction"])
            outcome_payload = {"forecast_id": str(forecast["forecast_id"]), "observation_data_version": obs_version,
                               "observed_lst": actual}
            identity = _canonical_id(outcome_payload)
            if identity in existing_ids:
                continue
            error = prediction - actual
            additions.append({"outcome_id": identity, "forecast_id": forecast["forecast_id"], "city": row["city"],
                              "model": forecast["model"], "model_version": forecast["model_version"],
                              "forecast_data_version": forecast["data_version"], "observation_data_version": obs_version,
                              "origin": forecast["origin"], "target_date": row["date"], "h": int(forecast["h"]),
                              "prediction": prediction, "observed_lst": actual,
                              "error_prediction_minus_observation": error, "absolute_error": abs(error),
                              "squared_error": error * error, "verified_at_utc": verified_at})
            existing_ids.add(identity)
    if additions:
        added = pd.DataFrame(additions, columns=columns)
        updated = added.reset_index(drop=True) if existing.empty else pd.concat([existing, added], ignore_index=True)
        _write_atomic(updated, outcomes_path)
    else:
        updated = existing
    return {"new_observation_rows": int(len(observations)), "outcomes_added": len(additions),
            "outcomes_total": len(updated), "outcomes_sha256": sha256(outcomes_path) if outcomes_path.exists() else None}


def record_candidate(prepared_root: Path, baseline_csv: Path, candidate_csv: Path, ledger_dir: Path) -> dict:
    files = list(Path(prepared_root).rglob("latest-province.csv"))
    if len(files) != 1:
        raise RuntimeError("Prepared release must contain exactly one province forecast file")
    outcome_summary = append_realized_outcomes(baseline_csv, candidate_csv, ledger_dir)
    forecast_summary = append_forecasts(files[0], ledger_dir)
    result = {"status": "recorded", "forecast_file": str(files[0]), **forecast_summary, **outcome_summary,
              "verification_rule": "outcome appended only when an exact city/target-date observation is newly added"}
    result_path = Path(prepared_root) / "forecast-ledger-receipt.json"
    atomic_json(result_path, result)
    return result
