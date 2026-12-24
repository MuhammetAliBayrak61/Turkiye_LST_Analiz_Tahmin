"""Validate and assemble the 49 approved GEE scene outputs without imputing data."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from spatial_validation import assign_validation_blocks

DW = ["water", "trees", "grass", "flooded_vegetation", "crops",
      "shrub_and_scrub", "built", "bare", "snow_and_ice"]
GROUP_FIELDS = {
    "A": ["ndvi", "ndbi"],
    "B": ["ndvi", "ndbi", "height", "slope"],
    "C": ["ndvi", "ndbi", "height", "slope", *DW],
    "D": ["ndvi", "ndbi", "height", "slope", *DW, "air", "dew"],
}
SOURCE_SHA256 = "06afc5eb785ac0f05991d6351e467029fc55b1e68ba053104749b7e8ceb84911"
GRID = {"crs": "EPSG:4326", "transform": [0.1, 0, -180.05, 0, -0.1, 90.05]}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalized_city(value: object) -> str:
    raw = str(value)
    # The source CSV contains U+FFFD in place of the Turkish capital dotted I.
    # All such rows are the Istanbul sites and coordinates in the approved scene inventory.
    return "İstanbul" if raw == "�stanbul" else raw


def scene_csv(scene: int, gee_root: Path, output_root: Path) -> Path:
    if scene <= 5:
        parent = gee_root / "gee-cd-49batches-20261205b" / "batch-01"
        matches = list(parent.glob(f"scene-{scene:02d}-*.csv"))
    elif scene <= 10:
        parent = gee_root / "gee-cd-49batches-20261205c" / "batch-02"
        matches = list(parent.glob(f"scene-{scene:02d}-*.csv"))
    elif scene == 11:
        parent = gee_root / "gee-cd-49batches-20261205c" / "batch-03"
        matches = list(parent.glob("scene-11-*.csv"))
    elif scene == 12:
        matches = list((gee_root / "gee-cd-scene12-canary-20261205").glob("scene-12-*.csv"))
    elif scene == 17:
        matches = [gee_root / "gee-pilot-erzurum-20261205b.csv"]
    elif scene == 33:
        matches = [gee_root / "gee-pilot-istanbul-20261205b.csv"]
    elif scene in (32, 49):
        matches = list((output_root / "gee-cd-approved-city-canary-evidence-20261205").glob(
            f"scene-{scene:02d}-*.csv"))
    else:
        matches = list((gee_root / "gee-cd-remaining-33-20261205d").glob(
            f"**/scene-{scene:02d}-*.csv"))
    matches = [path for path in matches if path.is_file() and not path.name.endswith(".audit.json")]
    if len(matches) != 1:
        raise RuntimeError(f"Sahne {scene:02d}: beklenen tek onaylı CSV, bulunan={len(matches)}")
    return matches[0]


def compare_numeric(left: pd.Series, right: pd.Series, label: str, scene: int) -> None:
    a = pd.to_numeric(left, errors="coerce").to_numpy(dtype=float)
    b = pd.to_numeric(right, errors="coerce").to_numpy(dtype=float)
    same_missing = np.isnan(a) == np.isnan(b)
    same_values = np.isclose(a, b, rtol=1e-7, atol=1e-7, equal_nan=True)
    if not np.all(same_missing & same_values):
        raise RuntimeError(f"Sahne {scene:02d}: kaynak ile {label} eşleşmiyor")


def validate_scene(scene: int, path: Path, source: pd.DataFrame, source_hash: str) -> tuple[pd.DataFrame, dict]:
    audit_path = Path(str(path) + ".audit.json")
    if not audit_path.is_file():
        raise FileNotFoundError(f"Sahne {scene:02d}: denetim manifesti yok: {audit_path}")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    file_hash = sha256(path)
    audit_hash = sha256(audit_path)
    if audit.get("output_sha256") != file_hash:
        raise RuntimeError(f"Sahne {scene:02d}: CSV SHA-256 manifestle eşleşmiyor")
    if audit.get("source_sha256") != source_hash:
        raise RuntimeError(f"Sahne {scene:02d}: kaynak yazılım tablosu SHA-256 eşleşmiyor")
    if int(audit.get("rows", -1)) != 400:
        raise RuntimeError(f"Sahne {scene:02d}: manifest satır sayısı 400 değil")

    out = pd.read_csv(path, encoding="utf-8")
    required = {"city", "date", "site", "row", "col", "lat", "lon", "lst", "ndvi", "ndbi",
                "height", "slope", *DW, "air", "dew", "landsat_scene", "sentinel_scene"}
    missing = sorted(required - set(out.columns))
    if missing:
        raise RuntimeError(f"Sahne {scene:02d}: gerekli alanlar eksik: {missing}")
    if len(out) != 400 or out.duplicated(["site", "date", "row", "col"]).any():
        raise RuntimeError(f"Sahne {scene:02d}: satır sayısı veya hücre anahtarları geçersiz")
    out["row"] = pd.to_numeric(out.row, errors="raise").astype(int)
    out["col"] = pd.to_numeric(out.col, errors="raise").astype(int)
    out["date"] = pd.to_datetime(out.date, errors="raise").dt.strftime("%Y-%m-%d")
    out["raw_city"] = out.city.astype(str)
    out["city"] = out.raw_city.map(normalized_city)

    src = source.copy()
    src["date"] = pd.to_datetime(src.date, errors="raise").dt.strftime("%Y-%m-%d")
    source_city = normalized_city(src.city.iloc[0])
    site, date = str(src.site.iloc[0]), str(src.date.iloc[0])
    if len(src) != 400 or src.city.map(normalized_city).nunique() != 1 or src.site.nunique() != 1 or src.date.nunique() != 1:
        raise RuntimeError(f"Sahne {scene:02d}: kaynak envanter grubu geçersiz")
    if set(out.city) != {source_city} or set(out.site.astype(str)) != {site} or set(out.date) != {date}:
        raise RuntimeError(f"Sahne {scene:02d}: şehir/site/tarih kaynakla eşleşmiyor")

    key = ["row", "col"]
    src[key] = src[key].astype(int)
    src = src.sort_values(key).reset_index(drop=True)
    out = out.sort_values(key).reset_index(drop=True)
    if not np.array_equal(src[key].to_numpy(), out[key].to_numpy()):
        raise RuntimeError(f"Sahne {scene:02d}: hücre koordinat anahtarları kaynakla eşleşmiyor")
    for coord in ("lat", "lon"):
        compare_numeric(src[coord], out[coord], coord, scene)
    for field in ("lst", "ndvi", "ndbi", "thermal_fraction", "optical_fraction"):
        if field in src.columns and field in out.columns:
            compare_numeric(src[field], out[field], field, scene)
    for field in ("landsat_scene", "sentinel_scene"):
        if field in src.columns and field in out.columns:
            if not np.array_equal(src[field].fillna("").astype(str), out[field].fillna("").astype(str)):
                raise RuntimeError(f"Sahne {scene:02d}: {field} kaynakla eşleşmiyor")

    out["source_scene_index"] = scene
    out["source_csv_sha256"] = file_hash
    out["source_audit_sha256"] = audit_hash
    out["gee_observation_id_raw"] = out.get("id", pd.Series([""] * len(out))).fillna("").astype(str)
    out["observation_id"] = (out.city.astype(str) + "|" + out.site.astype(str) + "|" + out.date.astype(str)
                             + "|" + out.row.astype(str) + "|" + out.col.astype(str))
    out["year"] = pd.to_datetime(out.date).dt.year
    transform = GRID["transform"]
    lon = pd.to_numeric(out.lon, errors="raise").to_numpy(dtype=float)
    lat = pd.to_numeric(out.lat, errors="raise").to_numpy(dtype=float)
    pixel_col = np.floor((lon - transform[2]) / transform[0]).astype(int)
    pixel_row = np.floor((lat - transform[5]) / transform[4]).astype(int)
    out["era5_cell_id"] = [f"r{r}_c{c}" for r, c in zip(pixel_row, pixel_col)]
    out["era5_grid_source"] = "ECMWF/ERA5_LAND/DAILY_AGGR native grid cell ID; coordinate-derived, not a filled observation"
    out["validation_block"] = assign_validation_blocks(out).validation_block

    numeric = ["lst", "ndvi", "ndbi", "height", "slope", *DW, "air", "dew"]
    for field in numeric:
        out[field] = pd.to_numeric(out[field], errors="coerce").replace([np.inf, -np.inf], np.nan)
    dw_valid = out[DW].notna().all(axis=1)
    if dw_valid.any():
        mass = out.loc[dw_valid, DW].sum(axis=1)
        if ((mass - 1.0).abs() > 0.02).any() or (out.loc[dw_valid, DW] < 0).any().any():
            raise RuntimeError(f"Sahne {scene:02d}: Dynamic World olasılık kütlesi doğrulanmadı")

    metrics = {
        "scene": scene, "city": source_city, "site": site, "date": date,
        "source_csv": str(path), "source_csv_sha256": file_hash, "source_audit": str(audit_path),
        "source_audit_sha256": audit_hash, "source_script_sha256": audit.get("script_sha256"),
        "source_rows": len(out), "landsat_lst_valid": int(out.lst.notna().sum()),
        "A_valid": int(out[["lst", *GROUP_FIELDS["A"]]].notna().all(axis=1).sum()),
        "B_valid": int(out[["lst", *GROUP_FIELDS["B"]]].notna().all(axis=1).sum()),
        "C_valid": int(out[["lst", *GROUP_FIELDS["C"]]].notna().all(axis=1).sum()),
        "D_valid": int(out[["lst", *GROUP_FIELDS["D"]]].notna().all(axis=1).sum()),
        "common_ABCD_valid": int(out[["lst", *GROUP_FIELDS["D"]]].notna().all(axis=1).sum()),
        "dynamic_world_valid": int(out[DW].notna().all(axis=1).sum()),
        "srtm_valid": int(out[["height", "slope"]].notna().all(axis=1).sum()),
        "era5_valid": int(out[["air", "dew"]].notna().all(axis=1).sum()),
        "source_output_sha_matches": True,
    }
    for field in numeric:
        metrics[f"{field}_missing"] = int(out[field].isna().sum())
        metrics[f"{field}_missing_fraction"] = float(out[field].isna().mean())
    return out, {"summary": metrics, "audit": audit}


def safe_write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, encoding="utf-8", lineterminator="\n", float_format="%.12g")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-name", default="gee49-spatial-dataset-20261205-v1")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    gee_root = project.parent
    workspace = gee_root.parent
    output_root = workspace / "outputs"
    output_dir = output_root / args.output_name
    if output_dir.exists():
        raise FileExistsError(f"Çıktı dizini korunuyor, üzerine yazılmayacak: {output_dir}")
    source_path = project / "data" / "summer.csv"
    source_hash = sha256(source_path)
    if source_hash != SOURCE_SHA256:
        raise RuntimeError("Onaylı summer.csv SHA-256 değişmiş; birleştirme durduruldu")
    source_all = pd.read_csv(source_path, encoding="utf-8")
    source_all["_normalized_city"] = source_all.city.map(normalized_city)
    groups = list(source_all.groupby(["_normalized_city", "site", "date"], sort=False))
    if len(groups) != 49 or len(source_all) != 19_600:
        raise RuntimeError(f"Kaynak envanteri beklenmeyen: sahne={len(groups)} hücre={len(source_all)}")

    prepared, summaries, audits, inventory = [], [], [], []
    for scene, (_, source) in enumerate(groups, start=1):
        path = scene_csv(scene, gee_root, output_root)
        frame, provenance = validate_scene(scene, path, source, source_hash)
        prepared.append(frame)
        summaries.append(provenance["summary"])
        audits.append({"scene": scene, "path": str(path), "sha256": provenance["summary"]["source_csv_sha256"],
                       "audit_path": provenance["summary"]["source_audit"],
                       "audit_sha256": provenance["summary"]["source_audit_sha256"],
                       "script_sha256": provenance["summary"]["source_script_sha256"],
                       "source_sha256": provenance["audit"].get("source_sha256")})
        inventory.append({"scene": scene, "city": provenance["summary"]["city"],
                          "site": provenance["summary"]["site"], "date": provenance["summary"]["date"],
                          "path": str(path), "rows": len(frame)})

    data = pd.concat(prepared, ignore_index=True, sort=False)
    if len(data) != 19_600 or data.observation_id.duplicated().any():
        raise RuntimeError("Birleştirilmiş veri satır sayısı veya gözlem anahtarı geçersiz")
    data = assign_validation_blocks(data)
    output_dir.mkdir(parents=True)
    dataset_path = output_dir / "gee49-spatial-dataset.csv"
    safe_write_csv(data, dataset_path)
    scenes = pd.DataFrame(summaries)
    safe_write_csv(scenes, output_dir / "scene-coverage.csv")
    year_keys=["city", "site", "year"]
    years = data.groupby(year_keys, as_index=False, sort=True).agg(
        rows=("observation_id", "size"), lst_valid=("lst", "count"))
    # Compute cumulative group availability without discarding rows needed by smaller groups.
    for group, fields in GROUP_FIELDS.items():
        group_counts=data.assign(_ok=data[["lst", *fields]].notna().all(axis=1)).groupby(
            year_keys, sort=True)["_ok"].sum().rename(group + "_valid").reset_index()
        years=years.merge(group_counts,on=year_keys,how="left",validate="one_to_one")
    safe_write_csv(years, output_dir / "city-site-year-coverage.csv")

    target = data[data.lst.notna()].copy()
    common = data[data[["lst", *GROUP_FIELDS["D"]]].notna().all(axis=1)].copy()
    selection = []
    for city, part in target.groupby("city", sort=True):
        selected = common[common.city == city]
        threshold = float(part.lst.quantile(.9))
        hot = part[part.lst >= threshold]
        selected_hot = selected[selected.lst >= threshold]
        selection.append({
            "city": city, "target_valid_n": len(part), "ABCD_common_n": len(selected),
            "retained_fraction_of_target": len(selected) / len(part) if len(part) else np.nan,
            "target_mean_lst_c": float(part.lst.mean()),
            "common_mean_lst_c": float(selected.lst.mean()) if len(selected) else np.nan,
            "common_minus_target_mean_lst_c": float(selected.lst.mean() - part.lst.mean()) if len(selected) else np.nan,
            "target_city_p90_lst_c": threshold, "target_top_decile_n": len(hot),
            "top_decile_retained_n": len(selected_hot),
            "top_decile_excluded_fraction": 1 - len(selected_hot) / len(hot) if len(hot) else np.nan,
            "interpretation": "descriptive complete-case selection diagnostic; clustered cells; no causal inference",
        })
    safe_write_csv(pd.DataFrame(selection), output_dir / "selection-bias-by-city.csv")

    cohort_paths = {}
    metadata = ["city", "raw_city", "site", "date", "lat", "lon", "row", "col", "year",
                "landsat_scene", "sentinel_scene", "era5_cell_id", "validation_block", "observation_id"]
    for label, fields in [("A", GROUP_FIELDS["A"]), ("AB", GROUP_FIELDS["B"]),
                          ("ABC", GROUP_FIELDS["C"]), ("ABCD", GROUP_FIELDS["D"])]:
        subset = data[metadata + ["lst", *fields]].copy()
        subset = subset.dropna(subset=["lst", *fields]).copy()
        path = output_dir / f"cohort-{label}.csv"
        safe_write_csv(subset, path)
        audit_path=Path(str(path)+".audit.json")
        cohort_audit={"rows":len(subset),"output_sha256":sha256(path),"source_dataset_sha256":sha256(dataset_path),
            "source_manifest_scope":"validated 49-scene GEE dataset; no imputation",
            "features":fields,"complete_case_target":"lst","sample_key":["city","date","lat","lon"],
            "validation_block":"connected site and ERA5 native pixel component","assembler_code_sha256":sha256(Path(__file__))}
        audit_path.write_text(json.dumps(cohort_audit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        cohort_paths[label] = {"file": path.name, "rows": int(len(subset)), "sha256": sha256(path),
                               "audit_sha256":sha256(audit_path),
                               "cities": subset.city.value_counts().sort_index().to_dict(),
                               "independent_validation_blocks": int(subset.validation_block.nunique())}

    manifest = {
        "schema": "turkiye-lst-gee49-spatial-dataset/v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "approval_scope": "49 previously approved scenes, 400 cells per scene; no additional GEE processing",
        "source_table": str(source_path), "source_table_sha256": source_hash,
        "scene_count": len(inventory), "cell_rows": len(data), "expected_rows": 19_600,
        "scene_inventory": inventory, "source_files": audits,
        "source_collections": {"lst": "LANDSAT/LC08/C02/T1_L2; LANDSAT/LC09/C02/T1_L2",
            "ndvi_ndbi": "COPERNICUS/S2_SR_HARMONIZED", "srtm": "USGS/SRTMGL1_003",
            "dynamic_world": "GOOGLE/DYNAMICWORLD/V1", "era5_land": "ECMWF/ERA5_LAND/DAILY_AGGR"},
        "era5_native_grid": GRID,
        "era5_cell_id": "coordinate-derived from verified native affine grid; identification metadata only; no neighbor substitution or imputation",
        "missing_data_policy": "source mask remains NaN; no temporal/spatial imputation; A/B/C cohorts retain all rows meeting their own required fields",
        "city_normalization": "raw_city is retained; source U+FFFDstanbul label normalized to İstanbul using approved site and coordinates",
        "validation_block_policy": "connected components over city/site and ERA5 native pixel ID; repeated site dates and every shared source pixel stay together",
        "group_sample_definitions": {"A": "finite Landsat LST + NDVI/NDBI", "AB": "A + SRTM height/slope",
            "ABC": "AB + all nine Dynamic World probabilities", "ABCD": "ABC + ERA5 air/dew point; common direct comparison cohort"},
        "samples": cohort_paths,
        "metrics": {"Landsat_target_valid": int(data.lst.notna().sum()),
            "A": int(data[["lst", *GROUP_FIELDS["A"]]].notna().all(axis=1).sum()),
            "AB": int(data[["lst", *GROUP_FIELDS["B"]]].notna().all(axis=1).sum()),
            "ABC": int(data[["lst", *GROUP_FIELDS["C"]]].notna().all(axis=1).sum()),
            "ABCD_common": int(data[["lst", *GROUP_FIELDS["D"]]].notna().all(axis=1).sum()),
            "Dynamic_World_complete": int(data[DW].notna().all(axis=1).sum()),
            "SRTM_complete": int(data[["height", "slope"]].notna().all(axis=1).sum()),
            "ERA5_complete": int(data[["air", "dew"]].notna().all(axis=1).sum())},
        "selection_bias_file": "selection-bias-by-city.csv",
        "selection_bias_limit": "complete-case differences describe who remains; spatial clustering prevents treating cells as independent and does not establish causal bias",
        "dataset_sha256": sha256(dataset_path),
        "scene_coverage_sha256": sha256(output_dir / "scene-coverage.csv"),
        "city_site_year_coverage_sha256": sha256(output_dir / "city-site-year-coverage.csv"),
        "selection_bias_sha256": sha256(output_dir / "selection-bias-by-city.csv"),
        "assembler_code_sha256": sha256(Path(__file__)),
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output_dir": str(output_dir), "dataset": manifest["dataset_sha256"],
        "rows": len(data), "scene_count": len(inventory), "metrics": manifest["metrics"],
        "samples": cohort_paths, "selection_bias": selection}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
