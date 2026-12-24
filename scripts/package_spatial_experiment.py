"""Copy and verify an existing GEE A/B/C/D run into an immutable project package."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def portable(value):
    """Keep source identifiers while removing machine-specific directory paths."""
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key == "source_table":
                result[key] = "data/summer.csv"
            elif key == "input_source":
                result[key] = "cohort-ABCD.csv"
            elif key == "path" and isinstance(item, str):
                result[key] = Path(item).name
            else:
                result[key] = portable(item)
        return result
    if isinstance(value, list):
        return [portable(item) for item in value]
    return value


def package(source: Path, destination: Path) -> dict:
    source = source.resolve(strict=True)
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(f"Var olan deney paketi korunuyor: {destination}")

    dataset_manifest_path = source / "manifest.json"
    experiment_path = source / "model-ABCD" / "experiment.json"
    dataset_manifest = json.loads(dataset_manifest_path.read_text(encoding="utf-8"))
    experiment = json.loads(experiment_path.read_text(encoding="utf-8"))
    dataset_csv = source / "gee49-spatial-dataset.csv"
    cohort_csv = source / "cohort-ABCD.csv"
    cohort_audit = source / "cohort-ABCD.csv.audit.json"
    scores_path = source / "model-ABCD" / "scores.csv"

    if dataset_manifest.get("scene_count") != 49 or dataset_manifest.get("expected_rows") != 19_600:
        raise ValueError("Kaynak manifest 49 sahne / 19.600 hücre kapsamını doğrulamıyor")
    if digest(dataset_csv) != dataset_manifest.get("dataset_sha256"):
        raise ValueError("Birleşik GEE veri SHA-256 değeri manifestle uyuşmuyor")
    if digest(cohort_csv) != experiment.get("input_sha256"):
        raise ValueError("ABCD cohort SHA-256 değeri deney manifestiyle uyuşmuyor")
    audit = json.loads(cohort_audit.read_text(encoding="utf-8"))
    if audit.get("output_sha256") != digest(cohort_csv) or audit.get("rows") != 9_690:
        raise ValueError("ABCD cohort audit kaydı uyuşmuyor")
    if audit.get("source_dataset_sha256") != dataset_manifest.get("dataset_sha256"):
        raise ValueError("Cohort ve 49-sahne veri sürümleri uyuşmuyor")
    if experiment.get("rows_complete") != 9_690:
        raise ValueError("Beklenen ortak tam-vaka örneklem sayısı doğrulanamadı")
    common = experiment.get("common_cohort", {})
    sample_sha = common.get("key_sha256")
    if common.get("group_specific_row_filters") is not False or not sample_sha:
        raise ValueError("Tek ortak örneklem beyanı eksik veya geçersiz")

    scores = pd.read_csv(scores_path, encoding="utf-8")
    expected_groups = {"A", "B", "C", "D"}
    expected_models = {"Mean", "LinearRegression", "Ridge", "RandomForest", "XGBoost"}
    if len(scores) != 60 or set(scores["group"]) != expected_groups or set(scores["model"]) != expected_models:
        raise ValueError("Skor tablosunda beklenen 3 şehir × 4 grup × 5 model yok")
    if set(scores["common_sample_sha256"].dropna()) != {sample_sha}:
        raise ValueError("A/B/C/D skorları aynı örneklem anahtarına bağlı değil")

    version_records = experiment.get("model_versions", [])
    if len(version_records) != 48:
        raise ValueError("48 eğitilmiş model artefaktı manifesti bekleniyordu")
    for record in version_records:
        artifact = source / "model-ABCD" / record["artifact"]
        if not artifact.is_file() or digest(artifact) != record.get("version"):
            raise ValueError(f"Model artefaktı hash doğrulaması başarısız: {record.get('artifact')}")

    checked_csvs = {
        "selection-bias-by-city.csv": dataset_manifest.get("selection_bias_sha256"),
        "city-site-year-coverage.csv": dataset_manifest.get("city_site_year_coverage_sha256"),
        "scene-coverage.csv": dataset_manifest.get("scene_coverage_sha256"),
    }
    for name, expected in checked_csvs.items():
        if not expected or digest(source / name) != expected:
            raise ValueError(f"Araştırma kapsamı/hash doğrulaması başarısız: {name}")

    destination.mkdir(parents=True, exist_ok=False)
    files = {
        "dataset.csv": dataset_csv,
        "cohort-ABCD.csv": cohort_csv,
        "cohort-ABCD.csv.audit.json": cohort_audit,
        "scores.csv": scores_path,
        "coverage.csv": source / "model-ABCD" / "coverage.csv",
        "ranges.csv": source / "model-ABCD" / "ranges.csv",
        "split-manifest.csv.gz": source / "model-ABCD" / "split-manifest.csv.gz",
        "test.csv.gz": source / "model-ABCD" / "test.csv.gz",
        "validation.csv": source / "model-ABCD" / "validation.csv",
        "spatial-confidence.csv": source / "model-ABCD" / "spatial-confidence.csv",
        "selection-bias-by-city.csv": source / "selection-bias-by-city.csv",
        "city-site-year-coverage.csv": source / "city-site-year-coverage.csv",
        "scene-coverage.csv": source / "scene-coverage.csv",
    }
    for name, source_path in files.items():
        shutil.copy2(source_path, destination / name)
    portable_manifest = portable(dataset_manifest)
    (destination / "dataset-manifest.json").write_text(
        json.dumps(portable_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    portable_experiment = portable(experiment)
    (destination / "experiment.json").write_text(
        json.dumps(portable_experiment, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    models_dir = destination / "models"
    models_dir.mkdir()
    for record in version_records:
        shutil.copy2(source / "model-ABCD" / record["artifact"], models_dir / record["artifact"])

    file_hashes = {
        path.relative_to(destination).as_posix(): digest(path)
        for path in sorted(destination.rglob("*"))
        if path.is_file()
    }
    package_manifest = {
        "schema": "turkiye-lst-spatial-experiment-package/v1",
        "experiment_id": "gee49-abcd-20261205-v1",
        "created_at": experiment["created_at"],
        "source_dataset_manifest_sha256": digest(dataset_manifest_path),
        "source_experiment_sha256": digest(experiment_path),
        "files": file_hashes,
    }
    (destination / "package-manifest.json").write_text(
        json.dumps(package_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return package_manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    result = package(args.source, args.destination)
    print(json.dumps({"experiment_id": result["experiment_id"], "files": len(result["files"]),
                      "source_dataset_manifest_sha256": result["source_dataset_manifest_sha256"]}, ensure_ascii=True))


if __name__ == "__main__":
    main()
