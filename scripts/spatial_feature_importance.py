"""Export descriptive, model-native feature contributions for a verified spatial package.

This report reads only frozen model parameters. It does not fit, select, or score a model,
and it does not read the independent test rows. Tree importances and linear coefficients
are descriptive model properties, not causal effects or comparable scales across estimators.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def verified_package(root: Path) -> tuple[dict, dict]:
    root = Path(root).resolve(strict=True)
    manifest_path = root / "package-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != "turkiye-lst-spatial-experiment-package/v1":
        raise ValueError("Spatial package schema is not supported")
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError("Spatial package file hashes are missing")
    for relative, expected in files.items():
        if not isinstance(relative, str) or Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise ValueError(f"Unsafe package path: {relative!r}")
        path = (root / relative).resolve(strict=True)
        if root not in path.parents or not path.is_file() or digest(path) != expected:
            raise ValueError(f"Spatial package integrity check failed: {relative}")
    experiment = json.loads((root / "experiment.json").read_text(encoding="utf-8"))
    if experiment.get("input_sha256") != digest(root / "cohort-ABCD.csv"):
        raise ValueError("Frozen cohort hash does not match the experiment manifest")
    return manifest, experiment


def importances(root: Path, experiment: dict) -> list[dict]:
    import joblib
    import numpy as np
    import xgboost as xgb

    records: list[dict] = []
    versions = experiment.get("model_versions", [])
    if len(versions) != 48:
        raise ValueError(f"Expected 48 fitted spatial models; got {len(versions)}")
    for record in versions:
        city, group, model_name = record["city"], record["group"], record["model"]
        artifact = root / "models" / record["artifact"]
        if digest(artifact) != record["version"]:
            raise ValueError(f"Model SHA-256 mismatch: {record['artifact']}")
        features = [str(name) for name in experiment["groups"][group]]
        if record["format"] == "joblib":
            model = joblib.load(artifact)
            declared = [str(name) for name in getattr(model, "feature_names_in_", [])]
            if declared and declared != features:
                raise ValueError(f"Feature order differs for {record['artifact']}")
            estimator = model
            method = ""
            values: list[float]
            if model_name == "RandomForest":
                values = np.asarray(model.feature_importances_, dtype=float).reshape(-1).tolist()
                method = "random_forest_impurity_importance"
            elif model_name in {"LinearRegression", "Ridge"}:
                if hasattr(model, "named_steps"):
                    estimator = list(model.named_steps.values())[-1]
                    method = "standardized_linear_coefficient"
                else:
                    method = "raw_unit_linear_coefficient"
                values = np.asarray(estimator.coef_, dtype=float).reshape(-1).tolist()
            else:
                raise ValueError(f"Unexpected joblib estimator: {model_name}")
        elif record["format"] == "xgboost-json" and model_name == "XGBoost":
            model = xgb.XGBRegressor()
            model.load_model(str(artifact))
            declared = [str(name) for name in (model.get_booster().feature_names or [])]
            if declared and declared != features:
                raise ValueError(f"Feature order differs for {record['artifact']}")
            raw = model.get_booster().get_score(importance_type="gain")
            values = [float(raw.get(name, 0.0)) for name in features]
            method = "xgboost_average_gain"
        else:
            raise ValueError(f"Unexpected estimator format: {record}")
        if len(values) != len(features) or not np.isfinite(values).all():
            raise ValueError(f"Invalid feature contribution values: {record['artifact']}")
        for feature, value in zip(features, values, strict=True):
            records.append({
                "city": city,
                "group": group,
                "model": model_name,
                "feature": feature,
                "method": method,
                "native_value": float(value),
                "absolute_value": abs(float(value)),
                "model_sha256": record["version"],
            })
    return records


def export(experiment_root: Path, output: Path) -> dict:
    package, experiment = verified_package(experiment_root)
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Output is preserved; choose a new versioned path: {output}")
    rows = importances(Path(experiment_root), experiment)
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
    try:
        csv_path = stage / "feature-importance.csv"
        fields = ["city", "group", "model", "feature", "method", "native_value", "absolute_value", "model_sha256"]
        with csv_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        manifest = {
            "schema": "turkiye-lst-spatial-feature-importance/v1",
            "experiment_id": package["experiment_id"],
            "experiment_package_manifest_sha256": digest(Path(experiment_root) / "package-manifest.json"),
            "cohort_sha256": experiment["input_sha256"],
            "model_count": len(experiment["model_versions"]),
            "contribution_rows": len(rows),
            "independent_test_rows_read": False,
            "model_selection_performed": False,
            "interpretation": (
                "Descriptive model-native parameters only. Impurity/gain and coefficient "
                "scales differ across estimators; contributions are not causal effects."
            ),
            "feature_importance_sha256": digest(csv_path),
        }
        manifest_path = stage / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(stage, output)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(export(args.experiment, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
