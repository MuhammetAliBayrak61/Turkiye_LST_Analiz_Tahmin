"""Fail-closed loading and versioning for the current spatial experiment in releases."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd


HEX64 = re.compile(r"^[a-f0-9]{64}$")
EXPERIMENT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,79}$")
EXPECTED_CITIES = {"Antalya", "Erzurum", "İstanbul"}
EXPECTED_GROUPS = {"A", "B", "C", "D"}
EXPECTED_MODELS = {"Mean", "LinearRegression", "Ridge", "RandomForest", "XGBoost"}


def sha256(path: Path) -> str:
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def current_experiment_dir(results_root: Path = Path("results")) -> Path | None:
    results_root = Path(results_root)
    pointer = results_root / "spatial-experiment-current.json"
    if not pointer.is_file():
        return None
    value = json.loads(pointer.read_text(encoding="utf-8"))
    experiment_id = value.get("experiment_id")
    if not isinstance(experiment_id, str) or not EXPERIMENT_ID.fullmatch(experiment_id):
        raise ValueError("Mekânsal deney işaretçisi geçersiz")
    expected = value.get("package_manifest_sha256")
    if not isinstance(expected, str) or not HEX64.fullmatch(expected):
        raise ValueError("Mekânsal deney işaretçisinin manifest hash'i geçersiz")
    root = (results_root / "spatial-experiments" / experiment_id).resolve(strict=True)
    base = (results_root / "spatial-experiments").resolve(strict=True)
    try:
        root.relative_to(base)
    except ValueError as exc:
        raise ValueError("Mekânsal deney paketi izin verilen dizinin dışında") from exc
    manifest_path = root / "package-manifest.json"
    if sha256(manifest_path) != expected:
        raise ValueError("Mekânsal deney paket manifesti işaretçiyle uyuşmuyor")
    return root


def _verified_package(root: Path) -> tuple[dict, dict, pd.DataFrame]:
    root = Path(root).resolve(strict=True)
    package_path = root / "package-manifest.json"
    package = json.loads(package_path.read_text(encoding="utf-8"))
    experiment_id = package.get("experiment_id")
    if package.get("schema") != "turkiye-lst-spatial-experiment-package/v1" or not EXPERIMENT_ID.fullmatch(str(experiment_id)):
        raise ValueError("Mekânsal deney paketi şeması geçersiz")
    file_hashes = package.get("files")
    if not isinstance(file_hashes, dict) or not file_hashes:
        raise ValueError("Mekânsal deney paket dosya listesi eksik")
    for relative, expected in file_hashes.items():
        if not isinstance(relative, str) or not isinstance(expected, str) or not HEX64.fullmatch(expected):
            raise ValueError("Paket manifestinde geçersiz dosya/hash")
        path = (root / relative).resolve(strict=True)
        try:
            path.relative_to(root)
        except ValueError as exc:
            raise ValueError("Paket manifesti dış dizine çıkıyor") from exc
        if not path.is_file() or sha256(path) != expected:
            raise ValueError(f"Deney paketi hash uyuşmazlığı: {relative}")

    dataset_manifest = json.loads((root / "dataset-manifest.json").read_text(encoding="utf-8"))
    experiment = json.loads((root / "experiment.json").read_text(encoding="utf-8"))
    if dataset_manifest.get("scene_count") != 49 or dataset_manifest.get("expected_rows") != 19_600:
        raise ValueError("Mekânsal veri kapsamı 49 sahne / 19.600 hücre değil")
    if sha256(root / "dataset.csv") != dataset_manifest.get("dataset_sha256"):
        raise ValueError("Mekânsal veri SHA-256 uyuşmazlığı")
    cohort_sha = sha256(root / "cohort-ABCD.csv")
    audit = json.loads((root / "cohort-ABCD.csv.audit.json").read_text(encoding="utf-8"))
    sample_sha = experiment.get("common_cohort", {}).get("key_sha256")
    if cohort_sha != experiment.get("input_sha256") or cohort_sha != audit.get("output_sha256"):
        raise ValueError("Ortak cohort SHA-256 uyuşmazlığı")
    if audit.get("source_dataset_sha256") != dataset_manifest.get("dataset_sha256"):
        raise ValueError("Ortak cohort farklı veri sürümüne bağlı")
    if experiment.get("rows_complete") != 9_690 or audit.get("rows") != 9_690:
        raise ValueError("Ortak tam-vaka örneklem sayısı uyuşmuyor")
    if not HEX64.fullmatch(str(sample_sha)) or experiment.get("common_cohort", {}).get("group_specific_row_filters") is not False:
        raise ValueError("ABCD ortak örneklem tanımı geçersiz")
    if not HEX64.fullmatch(str(experiment.get("code_sha256", ""))):
        raise ValueError("Deney kodu sürüm hash'i geçersiz")
    for filename, field in (("selection-bias-by-city.csv", "selection_bias_sha256"),
                             ("city-site-year-coverage.csv", "city_site_year_coverage_sha256"),
                             ("scene-coverage.csv", "scene_coverage_sha256")):
        if sha256(root / filename) != dataset_manifest.get(field):
            raise ValueError(f"Deney kapsam çıktısı veri manifestiyle uyuşmuyor: {filename}")

    scores = pd.read_csv(root / "scores.csv", encoding="utf-8")
    required = {"city", "group", "model", "test_n", "n", "mae", "rmse", "r2", "bias", "common_sample_sha256", "test_years"}
    if not required.issubset(scores.columns):
        raise ValueError("Mekânsal metrik tablosu zorunlu sütunları içermiyor")
    if len(scores) != 60 or set(scores.city) != EXPECTED_CITIES or set(scores.group) != EXPECTED_GROUPS or set(scores.model) != EXPECTED_MODELS:
        raise ValueError("Beklenen 3 şehir × 4 grup × 5 model skoru yok")
    if set(scores.common_sample_sha256.dropna()) != {sample_sha} or scores.duplicated(["city", "group", "model"]).any():
        raise ValueError("ABCD metrikleri farklı/tekrarlı örneklemlere bağlı")
    if not scores["test_years"].astype(str).eq("2024,2025").all():
        raise ValueError("Bağımsız test dönemi beklenen 2024–2025 değil")
    for column in ("mae", "rmse", "r2", "bias", "n", "test_n"):
        if not pd.to_numeric(scores[column], errors="coerce").map(pd.notna).all():
            raise ValueError(f"Metrik alanında eksik/sayısal olmayan değer: {column}")
    if (scores[["n", "test_n"]] <= 0).any().any():
        raise ValueError("Mekânsal test örnek sayısı sıfır veya negatif")

    versions = experiment.get("model_versions", [])
    if len(versions) != 48:
        raise ValueError("48 model sürüm kaydı bekleniyordu")
    model_version = {}
    for record in versions:
        key = (record.get("city"), record.get("group"), record.get("model"))
        version = record.get("version")
        artifact = record.get("artifact")
        if (key in model_version or not HEX64.fullmatch(str(version)) or not isinstance(artifact,str)
                or Path(artifact).name!=artifact or "/" in artifact or "\\" in artifact):
            raise ValueError("Tekrarlı veya geçersiz model sürümü")
        models_root=(root/"models").resolve(strict=True)
        artifact_path = (models_root / artifact).resolve(strict=True)
        try:artifact_path.relative_to(models_root)
        except ValueError as exc:raise ValueError("Model artefaktı model dizini dışına çıkıyor") from exc
        if sha256(artifact_path) != version:
            raise ValueError(f"Model artefaktı sürümü uyuşmuyor: {artifact}")
        model_version[key] = version
    if set(model_version) != {(city, group, model) for city in EXPECTED_CITIES for group in EXPECTED_GROUPS for model in EXPECTED_MODELS - {"Mean"}}:
        raise ValueError("Eğitilmiş model sürüm matrisi eksik")

    split = pd.read_csv(root / "split-manifest.csv.gz", encoding="utf-8")
    if not {"date", "split"}.issubset(split.columns):
        raise ValueError("Bağımsız veri bölme manifesti eksik")
    year = pd.to_datetime(split.date, errors="coerce").dt.year
    if year.isna().any() or set(year[split.split == "test"]) != {2024, 2025}:
        raise ValueError("Test yılı bölme manifestinde doğrulanamadı")
    train_years = sorted(set(year[split.split != "test"]))
    if train_years != [2018, 2019, 2020, 2021, 2022, 2023]:
        raise ValueError("Eğitim/doğrulama yılları bölme manifestinde doğrulanamadı")

    scores["model_version"] = [
        model_version.get((row.city, row.group, row.model), experiment["code_sha256"])
        for row in scores.itertuples(index=False)
    ]
    return package, {**experiment, "train_years": train_years, "test_years": [2024, 2025]}, scores


def load_current_spatial_experiment(results_root: Path = Path("results")) -> dict[str, dict] | None:
    root = current_experiment_dir(results_root)
    if root is None:
        return None
    package, experiment, scores = _verified_package(root)
    bias = pd.read_csv(root / "selection-bias-by-city.csv", encoding="utf-8")
    from dashboard_data import rows

    result = {}
    for city, city_scores in scores.groupby("city", sort=True):
        bias_rows = bias[bias.city == city]
        if len(bias_rows) != 1:
            raise ValueError(f"Örneklem yanlılığı özeti eksik: {city}")
        result[city] = {
            "experiment_id": package["experiment_id"],
            "created_at": experiment["created_at"],
            "dataset_sha256": experiment["source_metadata"]["source_dataset_sha256"],
            "dataset_rows": json.loads((root / "dataset-manifest.json").read_text(encoding="utf-8"))["expected_rows"],
            "cohort_sha256": experiment["input_sha256"],
            "common_sample_sha256": experiment["common_cohort"]["key_sha256"],
            "common_rows": experiment["rows_complete"],
            "train_years": experiment["train_years"],
            "test_years": experiment["test_years"],
            "split": experiment["split"],
            "selection": experiment["selection"],
            "interpretation": experiment["interpretation"],
            "feature_groups": experiment["groups"],
            "feature_sources": experiment["feature_sources"],
            "code_sha256": experiment["code_sha256"],
            "package_manifest_sha256": sha256(root / "package-manifest.json"),
            "scores": rows(city_scores),
            "selection_bias": rows(bias_rows)[0],
        }
    if set(result) != EXPECTED_CITIES:
        raise ValueError("Mekânsal deneyde beklenen üç pilot il yok")
    return result


def current_experiment_files(results_root: Path = Path("results")) -> list[Path]:
    root = current_experiment_dir(results_root)
    if root is None:
        return []
    package = json.loads((root / "package-manifest.json").read_text(encoding="utf-8"))
    pointer = Path(results_root) / "spatial-experiment-current.json"
    return [pointer, root / "package-manifest.json", *[root / rel for rel in package["files"]]]


def load_current_spatial_cell_maps(results_root: Path = Path("results")) -> tuple[dict[str, list[dict]], dict] :
    """Return all source-indexed 300 m cells from the verified 49-scene dataset."""
    root = current_experiment_dir(results_root)
    if root is None:
        return {}, {}
    package, _, _ = _verified_package(root)
    dataset_manifest = json.loads((root / "dataset-manifest.json").read_text(encoding="utf-8"))
    frame = pd.read_csv(root / "dataset.csv", encoding="utf-8")
    columns = ["city", "date", "sentinel_date", "lat", "lon", "row", "col", "lst", "ndvi", "ndbi",
               "thermal_fraction", "optical_fraction", "landsat_scene", "sentinel_scene", "height", "slope"]
    missing = set(columns) - set(frame.columns)
    if missing:
        raise ValueError(f"Deney haritası alanları eksik: {sorted(missing)}")
    if len(frame) != 19_600 or frame["city"].nunique() != 3:
        raise ValueError("Deney haritası 3 şehir / 19.600 hücre kapsamını karşılamıyor")
    result: dict[str, list[dict]] = {}
    scene_count = 0
    for (city, date), group in frame.groupby(["city", "date"], sort=True):
        if group[["row", "col"]].isna().any().any():
            raise ValueError(f"Kaynak grid indeksi eksik: {city} {date}")
        if group.duplicated(["row", "col"]).any() or len(group) != 400:
            raise ValueError(f"Kaynak 20×20 grid eksik veya yinelenmiş: {city} {date}")
        row_col = {(int(row), int(col)) for row, col in group[["row", "col"]].itertuples(index=False, name=None)}
        expected = {(row, col) for row in range(20) for col in range(20)}
        if row_col != expected:
            raise ValueError(f"Kaynak grid satır/sütunları 0–19 değil: {city} {date}")
        ordered = group[columns].sort_values(["row", "col"])
        result.setdefault(city, []).extend(json.loads(
            ordered.to_json(orient="records", double_precision=8, force_ascii=False)
        ))
        scene_count += 1
    expected_cities = {"Antalya", "Erzurum", "İstanbul"}
    expected_scene_counts = {"Antalya": 16, "Erzurum": 16, "İstanbul": 17}
    if set(result) != expected_cities or scene_count != 49:
        raise ValueError("Deney haritasında beklenen 49 sahne / 3 şehir yok")
    if {city: len(cells) // 400 for city, cells in result.items()} != expected_scene_counts:
        raise ValueError("Deney haritası sahne dağılımı manifestle uyuşmuyor")
    metadata = {
        "experiment_id": package["experiment_id"],
        "dataset_sha256": dataset_manifest["dataset_sha256"],
        "scene_count": scene_count,
        "cell_count": len(frame),
        "grid_size": 20,
        "city_scene_counts": expected_scene_counts,
        "source": "verified-spatial-experiment-dataset.csv",
    }
    return result, metadata
