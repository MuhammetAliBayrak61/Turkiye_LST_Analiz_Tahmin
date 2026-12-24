"""V9 reproducible C/D feature and domain-shift study on the frozen 49-scene cohort.

Uses no new remote data. Existing 2024-2025 outer-city test rows are historical
retrospective evaluation only, never a new blind test or a tuning target.
Candidate models are written to a new research-only directory and are not published.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, ParameterGrid
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor


DW = ["water", "trees", "grass", "flooded_vegetation", "crops",
      "shrub_and_scrub", "built", "bare", "snow_and_ice"]
BASE_C = ["ndvi", "ndbi", "height", "slope", *DW]
BASE_D = [*BASE_C, "air", "dew"]
CITY_NAMES = {"\ufffdstanbul": "\u0130stanbul"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def saturation_vapour_pressure_kpa(temp_c: pd.Series | np.ndarray) -> np.ndarray:
    """Magnus approximation over liquid water; inputs are degrees Celsius."""
    values = np.asarray(temp_c, dtype=float)
    return 0.61094 * np.exp(17.625 * values / (values + 243.04))


def derive_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Derive label-free C/D feature alternatives without imputing any input."""
    data = frame.copy()
    if not set(DW + ["date", "air", "dew"]).issubset(data.columns):
        raise ValueError("Dynamic World, date, and ERA5-Land air/dew inputs are required")
    probs = data[DW].to_numpy(dtype=float)
    if not np.isfinite(probs).all() or (probs < 0).any() or (probs > 1).any():
        raise ValueError("Dynamic World probability inputs must be finite and in [0,1]")
    totals = probs.sum(axis=1)
    if not np.allclose(totals, 1.0, atol=1e-3):
        raise ValueError("Dynamic World probabilities do not sum to approximately one")
    max_idx = np.argmax(probs, axis=1)
    for i, klass in enumerate(DW):
        data[f"dw_dominant_{klass}"] = (max_idx == i).astype(np.uint8)
    data["dw_max_probability"] = probs.max(axis=1)
    safe = np.clip(probs, 1e-12, 1.0)
    data["dw_entropy_nats"] = -(safe * np.log(safe)).sum(axis=1)

    dt = pd.to_datetime(data.date, errors="raise")
    year_length = np.where(dt.dt.is_leap_year, 366.0, 365.0)
    phase = 2.0 * np.pi * (dt.dt.dayofyear.to_numpy(dtype=float) - 1.0) / year_length
    data["doy_sin"] = np.sin(phase)
    data["doy_cos"] = np.cos(phase)

    air = pd.to_numeric(data.air, errors="raise").to_numpy(dtype=float)
    dew = pd.to_numeric(data.dew, errors="raise").to_numpy(dtype=float)
    if not np.isfinite(air).all() or not np.isfinite(dew).all() or (dew > air + 0.5).any():
        raise ValueError("ERA5-Land air/dew values are missing or physically inconsistent")
    es_air = saturation_vapour_pressure_kpa(air)
    es_dew = saturation_vapour_pressure_kpa(dew)
    data["dewpoint_depression_c"] = air - dew
    # These are transformations of daily aggregate inputs, not observed daily-mean RH.
    data["rh_estimated_from_daily_means_pct"] = 100.0 * es_dew / es_air
    data["vpd_estimated_from_daily_means_kpa"] = es_air - es_dew
    return data


def feature_sets() -> dict[str, tuple[str, list[str], str]]:
    """Name, input columns, and frozen A/B/C/D reference group for each candidate."""
    dominant = ["ndvi", "ndbi", "height", "slope",
                *[f"dw_dominant_{klass}" for klass in DW],
                "dw_max_probability", "dw_entropy_nats"]
    return {
        "C-probability-control": ("C", BASE_C, "C"),
        "C-dominant-plus-entropy": ("C", dominant, "C"),
        "C-probability-plus-season": ("C", [*BASE_C, "doy_sin", "doy_cos"], "C"),
        "D-direct-weather-control": ("D", BASE_D, "D"),
        "D-relative-humidity-encoding": (
            "D", [*BASE_C, "air", "rh_estimated_from_daily_means_pct"], "D"),
        "D-vapour-deficit-encoding": (
            "D", [*BASE_C, "air", "vpd_estimated_from_daily_means_kpa"], "D"),
        "D-direct-weather-plus-season": (
            "D", [*BASE_D, "doy_sin", "doy_cos"], "D"),
    }


def parameter_grid(model_name: str) -> list[dict]:
    if model_name == "Ridge":
        return list(ParameterGrid({"ridge__alpha": [1.0, 10.0, 100.0]}))
    if model_name == "XGBoost":
        return list(ParameterGrid({
            "max_depth": [2, 3],
            "min_child_weight": [1.0, 5.0],
            "reg_lambda": [1.0, 10.0],
        }))
    raise ValueError(f"Unsupported V9 candidate estimator: {model_name}")


def estimator(model_name: str):
    if model_name == "Ridge":
        return make_pipeline(StandardScaler(), Ridge())
    if model_name == "XGBoost":
        return XGBRegressor(n_estimators=120, learning_rate=0.07, max_depth=2,
                            min_child_weight=1.0, reg_lambda=1.0, n_jobs=2,
                            random_state=42, objective="reg:squarederror", verbosity=0)
    raise ValueError(model_name)


def metric_row(actual: np.ndarray, predicted: np.ndarray) -> dict:
    return {
        "n": int(len(actual)),
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)) if len(actual) > 1 and np.std(actual) > 0 else None,
        "bias": float(np.mean(predicted - actual)),
    }


def tune_spatial(model_name: str, train: pd.DataFrame, features: list[str],
                 city: str, candidate: str) -> tuple[object, dict, list[dict]]:
    groups = train.validation_block.astype(str).to_numpy()
    n_groups = len(np.unique(groups))
    if n_groups < 3:
        raise ValueError(f"{city}/{candidate}: fewer than 3 independent site/native-ERA5 blocks")
    splitter = GroupKFold(n_splits=min(3, n_groups))
    folds = list(splitter.split(train[features], train.lst, groups))
    candidates = []
    details = []
    for params in parameter_grid(model_name):
        fold_rmse = []
        for fold_no, (fit_idx, valid_idx) in enumerate(folds):
            fitted = clone(estimator(model_name)).set_params(**params)
            fit = train.iloc[fit_idx]
            valid = train.iloc[valid_idx]
            fitted.fit(fit[features], fit.lst)
            prediction = fitted.predict(valid[features])
            value = metric_row(valid.lst.to_numpy(dtype=float), prediction)["rmse"]
            fold_rmse.append(value)
            details.append({"city": city, "candidate": candidate, "model": model_name,
                            "fold": fold_no, "params": json.dumps(params, sort_keys=True),
                            "train_n": len(fit), "validation_n": len(valid),
                            "validation_rmse": value, "independent_blocks": n_groups,
                            "validation_unit": "connected site/native ERA5 pixel component"})
        candidates.append((float(np.mean(fold_rmse)), tuple(sorted(params.items())), params))
    _, _, best_params = min(candidates, key=lambda x: (x[0], x[1]))
    final = clone(estimator(model_name)).set_params(**best_params)
    final.fit(train[features], train.lst)
    return final, best_params, details


def domain_shift_table(cohort: pd.DataFrame, features: list[str]) -> pd.DataFrame:
    rows = []
    for city in sorted(cohort.city.unique()):
        train = cohort[(cohort.city != city) & (cohort.year <= 2023)]
        test = cohort[(cohort.city == city) & cohort.year.between(2024, 2025)]
        for feature in features:
            low, high = float(train[feature].min()), float(train[feature].max())
            sd = float(train[feature].std(ddof=0))
            rows.append({"heldout_city": city, "feature": feature,
                         "training_n": len(train), "test_n": len(test),
                         "training_min": low, "training_max": high,
                         "test_min": float(test[feature].min()), "test_max": float(test[feature].max()),
                         "test_outside_training_range_fraction": float((~test[feature].between(low, high)).mean()),
                         "standardized_mean_shift": float((test[feature].mean() - train[feature].mean()) / sd) if sd else None})
    return pd.DataFrame(rows)


def audit_tables(dataset: pd.DataFrame, cohort: pd.DataFrame, out: Path) -> dict:
    scene = dataset.copy()
    scene["date"] = pd.to_datetime(scene.date)
    scene["year"] = scene.date.dt.year
    scene["month"] = scene.date.dt.month
    coverage = scene.groupby(["city", "date", "site"], as_index=False).agg(
        cells=("row", "size"), lst_valid=("lst", "count"), dw_valid=("water", "count"),
        era5_valid=("air", "count"), mean_lst_c=("lst", "mean"),
        sentinel_date=("sentinel_date", "first"))
    coverage["date"] = coverage.date.dt.strftime("%Y-%m-%d")
    coverage["sentinel_date"] = pd.to_datetime(coverage.sentinel_date).dt.strftime("%Y-%m-%d")
    coverage["landsat_sentinel_gap_days"] = (
        pd.to_datetime(coverage.date) - pd.to_datetime(coverage.sentinel_date)).dt.days.abs()
    coverage.to_csv(out / "scene-coverage.csv", index=False)

    classes = scene[DW].dropna()
    sums = classes.sum(axis=1)
    dominant = classes.idxmax(axis=1).value_counts()
    landcover = {
        "valid_rows": int(len(classes)),
        "missing_rows": int(len(scene) - len(classes)),
        "probability_sum_min": float(sums.min()),
        "probability_sum_median": float(sums.median()),
        "probability_sum_max": float(sums.max()),
        "dominant_probability_class_counts": {str(k): int(v) for k, v in dominant.items()},
        "interpretation": "Mean Dynamic World class probabilities over the 300 m cell, not hard class labels or surveyed area fractions. Dominant class here is argmax of these mean probabilities.",
    }
    by_city_class = []
    valid_scene = scene.dropna(subset=DW)
    for city, part in valid_scene.groupby("city"):
        for klass in DW:
            by_city_class.append({"city": city, "class": klass,
                                  "mean_probability": float(part[klass].mean()),
                                  "dominant_probability_argmax_n": int(part[DW].idxmax(axis=1).eq(klass).sum()),
                                  "n_valid_cells": len(part)})
    pd.DataFrame(by_city_class).to_csv(out / "dynamic-world-by-city.csv", index=False)

    months = scene.groupby(["city", "month"], as_index=False).size()
    months.to_csv(out / "city-month-coverage.csv", index=False)
    gap = (pd.to_datetime(scene.date) - pd.to_datetime(scene.sentinel_date)).dt.days.abs()
    city_rows = []
    for city, part in scene.groupby("city"):
        city_rows.append({"city": city, "rows": len(part), "unique_scenes": part.date.nunique(),
                          "unique_sites": part.site.nunique(),
                          "month_counts": json.dumps({int(k): int(v) for k, v in part.date.map(lambda d: pd.Timestamp(d).month).value_counts().sort_index().items()}),
                          "landsat_sentinel_gap_max_days": int(gap.loc[part.index].max()),
                          "lst_valid_n": int(part.lst.notna().sum()),
                          "ndvi_ndbi_valid_n": int(part[["ndvi", "ndbi"]].notna().all(axis=1).sum()),
                          "dynamic_world_valid_n": int(part[DW].notna().all(axis=1).sum()),
                          "srtm_valid_n": int(part[["height", "slope"]].notna().all(axis=1).sum()),
                          "era5_valid_n": int(part[["air", "dew"]].notna().all(axis=1).sum()),
                          "common_abcd_n": int(len(cohort[cohort.city == city]))})
    pd.DataFrame(city_rows).to_csv(out / "city-coverage.csv", index=False)

    target_rows = []
    for city in sorted(cohort.city.unique()):
        train = cohort[(cohort.city != city) & (cohort.year <= 2023)]
        test = cohort[(cohort.city == city) & cohort.year.between(2024, 2025)]
        test_dates = sorted(test.date.unique())
        target_rows.append({"heldout_city": city, "train_n": len(train), "test_n": len(test),
                            "train_years": sorted(map(int, train.year.unique())),
                            "test_scene_dates": test_dates,
                            "train_blocks": int(train.validation_block.nunique()),
                            "test_sites": int(test.site.nunique()),
                            "train_lst_mean_c": float(train.lst.mean()), "train_lst_sd_c": float(train.lst.std()),
                            "test_lst_mean_c": float(test.lst.mean()), "test_lst_sd_c": float(test.lst.std()),
                            "target_test_is_blind": False})
    (out / "outer-splits.json").write_text(json.dumps(target_rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {"rows": len(dataset), "scenes": int(scene.date.nunique()), "sites": int(scene.site.nunique()),
            "cities": city_rows, "dynamic_world": landcover,
            "landsat_sentinel_gap_max_days": int(gap.max()),
            "era5_native_cells": int(scene.era5_cell_id.nunique()),
            "spatial_sites": int(scene.site.nunique()),
            "common_cohort_rows": len(cohort), "common_cohort_city_counts": {str(k): int(v) for k, v in cohort.city.value_counts().items()},
            "season_coverage": "June-August acquisitions only; no spring/autumn/winter spatial scenes in this 49-scene data set."}


def run(cohort_path: Path, dataset_path: Path, reference_scores_path: Path, output: Path) -> dict:
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Versioned V9 output already exists: {output}")
    output.mkdir(parents=True)
    candidate_dir = output / "research-candidates"
    candidate_dir.mkdir()

    cohort_sha = sha256(cohort_path)
    package_root = Path("results/spatial-experiments/gee49-abcd-20261205-v1")
    package_manifest = json.loads((package_root / "package-manifest.json").read_text(encoding="utf-8"))
    if package_manifest["files"].get("cohort-ABCD.csv") != cohort_sha:
        raise ValueError("Frozen common cohort SHA-256 differs from its verified package manifest")
    if package_manifest["files"].get("dataset.csv") != sha256(dataset_path):
        raise ValueError("Frozen 49-scene source dataset SHA-256 differs from its verified package manifest")
    cohort = pd.read_csv(cohort_path)
    cohort["city"] = cohort.city.map(lambda x: CITY_NAMES.get(str(x), str(x)))
    cohort["date"] = pd.to_datetime(cohort.date, errors="raise").dt.strftime("%Y-%m-%d")
    cohort["year"] = pd.to_datetime(cohort.date).dt.year
    keys = ["city", "date", "lat", "lon"]
    if len(cohort) != 9690 or cohort.duplicated(keys).any():
        raise ValueError("Expected 9,690 unique common complete-case observations")
    if cohort.isna().any().any():
        raise ValueError("Frozen common cohort unexpectedly contains missing values")

    dataset = pd.read_csv(dataset_path)
    dataset["city"] = dataset.city.map(lambda x: CITY_NAMES.get(str(x), str(x)))
    enriched = derive_features(cohort)
    audit = audit_tables(dataset, enriched, output)
    (output / "data-audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    references = pd.read_csv(reference_scores_path)
    reference_lookup = {(str(r.city), str(r.group), str(r.model)): r._asdict()
                        for r in references.itertuples(index=False)}
    sets = feature_sets()
    shift_features = list(dict.fromkeys(["lst", *BASE_C, "air", "dew", "dw_max_probability", "dw_entropy_nats",
                                         "doy_sin", "doy_cos", "dewpoint_depression_c",
                                         "rh_estimated_from_daily_means_pct", "vpd_estimated_from_daily_means_kpa"]))
    domain_shift_table(enriched, shift_features).to_csv(output / "domain-shift.csv", index=False)

    all_scores: list[dict] = []
    cv_rows: list[dict] = []
    importance_rows: list[dict] = []
    residual_rows: list[dict] = []
    versions: list[dict] = []
    for city in sorted(enriched.city.unique()):
        train = enriched[(enriched.city != city) & (enriched.year <= 2023)].copy()
        test = enriched[(enriched.city == city) & enriched.year.between(2024, 2025)].copy()
        for candidate, (group, features, reference_group) in sets.items():
            for model_name in ("Ridge", "XGBoost"):
                fitted, params, cv = tune_spatial(model_name, train, features, city, candidate)
                cv_rows.extend(cv)
                predicted = fitted.predict(test[features])
                stats = metric_row(test.lst.to_numpy(dtype=float), predicted)
                original = reference_lookup[(city, reference_group, model_name)]
                if model_name == "XGBoost":
                    model_file = candidate_dir / f"{city}-{candidate}-{model_name}.json"
                    fitted.save_model(str(model_file))
                else:
                    import joblib
                    model_file = candidate_dir / f"{city}-{candidate}-{model_name}.joblib"
                    joblib.dump(fitted, model_file, compress=3)
                    restored = joblib.load(model_file)
                    np.testing.assert_allclose(fitted.predict(test[features].head(32)),
                                               restored.predict(test[features].head(32)), rtol=1e-6, atol=1e-6)
                model_hash = sha256(model_file)
                versions.append({"city": city, "candidate": candidate, "group": group,
                                 "model": model_name, "file": model_file.name, "sha256": model_hash,
                                 "feature_names": features, "best_inner_cv_rmse": float(np.mean([r["validation_rmse"] for r in cv if r["params"] == json.dumps(params, sort_keys=True)]))})
                all_scores.append({"city": city, "candidate": candidate, "group": group,
                                   "model": model_name, "train_n": len(train), "test_n": len(test),
                                   "test_years": "2024,2025", "validation_unit": "GroupKFold by connected site/native ERA5 pixel blocks",
                                   "inner_cv_blocks": int(train.validation_block.nunique()),
                                   "selected_params": json.dumps(params, sort_keys=True),
                                   "inner_cv_mean_rmse": versions[-1]["best_inner_cv_rmse"],
                                   **stats, "reference_model": model_name,
                                   "reference_group": reference_group,
                                   "reference_rmse": float(original["rmse"]),
                                   "retrospective_rmse_delta_vs_frozen": float(stats["rmse"] - original["rmse"]),
                                   "retrospective_not_blind": True, "active_model": False,
                                   "model_version": model_hash})
                if model_name == "XGBoost":
                    booster = fitted.get_booster()
                    gain = booster.get_score(importance_type="gain")
                    for feature in features:
                        importance_rows.append({"city": city, "candidate": candidate, "group": group,
                                                "model": model_name, "feature": feature,
                                                "gain": float(gain.get(feature, 0.0)),
                                                "interpretation": "model-native gain; descriptive, not causal; trained data only"})
                    for (row, actual, pred) in zip(test.itertuples(index=False), test.lst.to_numpy(dtype=float), predicted, strict=True):
                        residual_rows.append({"city": city, "date": row.date, "site": row.site,
                                              "row": row.row, "col": row.col, "lat": row.lat, "lon": row.lon,
                                              "group": group, "candidate": candidate, "model": model_name,
                                              "observed_lst_c": float(actual), "predicted_lst_c": float(pred),
                                              "prediction_minus_observation_c": float(pred - actual)})

    pd.DataFrame(all_scores).to_csv(output / "candidate-scores.csv", index=False)
    pd.DataFrame(cv_rows).to_csv(output / "inner-validation.csv", index=False)
    pd.DataFrame(importance_rows).to_csv(output / "feature-importance-training-only.csv", index=False)
    pd.DataFrame(residual_rows).to_csv(output / "residual-points-retrospective.csv.gz", index=False, compression="gzip")

    vpd = enriched.vpd_estimated_from_daily_means_kpa
    rh = enriched.rh_estimated_from_daily_means_pct
    manifest = {
        "schema": "turkiye-lst-v9-spatial-research/v1",
        "created_utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "source_dataset_sha256": sha256(dataset_path),
        "source_common_cohort_sha256": cohort_sha,
        "source_package_manifest_sha256": sha256(package_root / "package-manifest.json"),
        "source_scene_count": 49,
        "source_rows": len(dataset),
        "common_complete_case_rows": len(cohort),
        "unique_outer_test_keys": 2848,
        "outer_test_design": "held-out city AND held-out 2024-2025; all tuning confined to 2018-2023 other-city training rows",
        "inner_validation": "GroupKFold over connected sampling-site and ERA5 native-cell components; no 300 m cells from one component cross folds",
        "candidate_families": ["Ridge", "XGBoost"],
        "feature_candidates": {name: {"ABCD_group": value[0], "features": value[1], "frozen_reference": value[2]} for name, value in sets.items()},
        "weather_transforms": {
            "input_source": "ECMWF/ERA5_LAND/DAILY_AGGR; existing air/dew columns only",
            "native_resolution": "approximately 9-11 km; cells sharing era5_cell_id are grouped; no downscaling or new observation",
            "rh_formula": "Magnus saturation-vapour-pressure ratio from daily aggregate air and dew-point values; an estimate from daily means, not the mean of hourly relative humidity",
            "vpd_formula": "e_s(Tair)-e_s(Tdew), kPa; derived from existing daily mean air/dew values",
            "rh_test_min_max": [float(rh.min()), float(rh.max())],
            "rh_over_100_n": int((rh > 100.0).sum()),
            "vpd_test_min_max": [float(vpd.min()), float(vpd.max())],
            "no_hourly_overpass_match": True,
            "not_in_source_table": ["solar radiation", "soil moisture", "wind", "precipitation"],
        },
        "dynamic_world": {
            "input_bands": DW,
            "input_semantics": "cell means of nine Dynamic World class probabilities; not categorical ground truth or surveyed area fractions",
            "dominant_variant": "one-hot argmax of per-cell mean probabilities plus maximum probability and Shannon entropy",
            "no_imputation": True,
        },
        "test_interpretation": "2024-2025 rows were previously evaluated; scores are retrospective and not a new blind confirmation. Candidate variants were not selected using these rows.",
        "model_selection": "best mean inner spatial-block RMSE by predeclared small parameter grid; no test-set tuning",
        "model_activation": False,
        "new_remote_data_downloaded": False,
        "gee_queries_started": False,
        "candidate_model_versions": versions,
        "test_keys_sha256": hashlib.sha256(
            enriched.loc[enriched.year.between(2024, 2025), ["city", "date", "lat", "lon"]]
            .sort_values(["city", "date", "lat", "lon"]).to_csv(index=False, lineterminator="\n").encode("utf-8")
        ).hexdigest(),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    file_hashes = {p.relative_to(output).as_posix(): sha256(p)
                   for p in sorted(output.rglob("*")) if p.is_file() and p.name != "SHA256SUMS.json"}
    (output / "SHA256SUMS.json").write_text(json.dumps({"files": file_hashes}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"output": str(output), "scores": len(all_scores), "inner_validation_rows": len(cv_rows),
            "candidate_models": len(versions), "outer_test_keys": 2848, "cohort_sha256": cohort_sha,
            "manifest_sha256": sha256(output / "manifest.json"), "results_sha256": sha256(output / "SHA256SUMS.json")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", type=Path, default=Path("results/spatial-experiments/gee49-abcd-20261205-v1/cohort-ABCD.csv"))
    parser.add_argument("--dataset", type=Path, default=Path("results/spatial-experiments/gee49-abcd-20261205-v1/dataset.csv"))
    parser.add_argument("--reference-scores", type=Path, default=Path("results/spatial-experiments/gee49-abcd-20261205-v1/scores.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/v9-20261213"))
    args = parser.parse_args()
    print(json.dumps(run(args.cohort, args.dataset, args.reference_scores, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
