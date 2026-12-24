"""One-period, read-only Earth Engine source for the 81-province MODIS archive.

The module never starts OAuth itself, exports an image, or substitutes missing
pixels. It uses the caller's normal Earth Engine credentials and a bounded
8-day date window after the last committed observation.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path

import pandas as pd

COLLECTION = "MODIS/061/MOD11A2"
PROJECT_DEFAULT = "turkiye-lst-bitirme"
MAX_PROVINCES = 81
MAX_PERIODS = 1
MAX_REDUCTIONS = 1
LST_BAND = "LST_Day_1km"
QA_BAND = "QC_Day"


def next_period_window(after: str) -> tuple[str, str]:
    """Bound catalogue lookup to the next MODIS 8-day composite start."""
    last = dt.date.fromisoformat(str(after)[:10])
    start = last + dt.timedelta(days=1)
    end = start + dt.timedelta(days=8)
    return start.isoformat(), end.isoformat()


def valid_pixel(raw: int | None, qc: int | None) -> bool:
    """Match the project's existing MOD11A2 mandatory QA and LST filters."""
    return bool(
        raw is not None and qc is not None
        and 9158 <= raw <= 17907
        and (qc & 3) <= 1
        and ((qc >> 2) & 3) == 0
        and (qc >> 6) <= 1
    )


def source_fingerprint(metadata: dict, bands: list[str], projection: dict) -> str:
    payload = {
        "collection": COLLECTION,
        "metadata": metadata,
        "bands": bands,
        "projection": projection,
        "qa": "raw[9158,17907];(QC&3)<=1;((QC>>2)&3)==0;(QC>>6)<=1",
        "scale": "raw*0.02-273.15",
        "reducer": "unweighted pixel-centre sum on native MODIS projection; new per-province denominator is an independently reduced geometry count",
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _initialize(ee_module=None):
    if ee_module is None:
        import ee as ee_module
    project = os.environ.get("LST_EE_PROJECT", PROJECT_DEFAULT)
    # Use existing ADC/earthengine-api credentials. Never launch a hidden or
    # unattended OAuth flow; the documented `earthengine authenticate` command
    # must be run by the user in a normal browser when credentials are absent.
    ee_module.Initialize(project=project)
    if getattr(ee_module,"__name__",None)=="ee":
        ee_module.data.setMaxRetries(0)
        ee_module.data.setDeadline(90000)
    return ee_module, project


def _collection(ee, start: str, end: str):
    return (
        ee.ImageCollection(COLLECTION)
        .filterDate(start, end)
        .sort("system:time_start")
        .limit(1)
    )


def _first_metadata(ee, collection):
    # limit(1) bounds this probe; ask for the count before dereferencing first()
    # so an empty date window is a normal no-data outcome rather than an error.
    if int(collection.size().getInfo()) == 0:
        return {"empty": True}
    keys = ["system:index", "system:time_start"]
    return collection.first().toDictionary(keys).getInfo()


def detect(after: str, *, ee_module=None) -> dict:
    """Read metadata for at most the next period; no raster/reduction request."""
    ee, project = _initialize(ee_module)
    start, end = next_period_window(after)
    collection = _collection(ee, start, end)
    metadata = _first_metadata(ee, collection)
    if not metadata or metadata.get("empty"):
        return {
            "new_data": False,
            "last_local": str(after)[:10],
            "last_source": None,
            "source_period_count": 0,
            "new_period_count": 0,
            "new_dates": [],
            "source": COLLECTION,
            "query_start": start,
            "query_end_exclusive": end,
            "project": project,
            "max_periods": MAX_PERIODS,
            "metadata_requests": 1,
            "eecu_measured": False,
            "eecu_note": "Earth Engine workload EECU was not measured; Cloud Monitoring access is unavailable.",
        }
    time_ms = int(metadata["system:time_start"])
    observed = dt.datetime.fromtimestamp(time_ms / 1000, tz=dt.timezone.utc).date().isoformat()
    if not (start <= observed < end):
        raise RuntimeError("Earth Engine returned a MODIS date outside the bounded next-period window")
    return {
        "new_data": True,
        "last_local": str(after)[:10],
        "last_source": observed,
        "source_period_count": 1,
        "new_period_count": 1,
        "new_dates": [observed],
        "source": COLLECTION,
        "source_index": metadata.get("system:index"),
        "query_start": start,
        "query_end_exclusive": end,
        "project": project,
        "max_periods": MAX_PERIODS,
        "metadata_requests": 2,
        "eecu_measured": False,
        "eecu_note": "Earth Engine workload EECU was not measured; Cloud Monitoring access is unavailable.",
    }


def _features(ee, geojson: dict):
    features = geojson.get("features", [])
    names = [item.get("properties", {}).get("name") for item in features]
    if len(features) != MAX_PROVINCES or len(set(names)) != MAX_PROVINCES or None in names:
        raise ValueError("Expected exactly 81 uniquely named province polygons")
    return ee.FeatureCollection([
        ee.Feature(ee.Geometry(item["geometry"]), {"name": item["properties"]["name"]})
        for item in features
    ])


def _baseline_support(baseline: Path) -> dict[str, dict[str, int | str]]:
    """Return historical support for audit, not as the new scene's denominator.

    The archived COG pipeline rasterized provinces into exclusive labels across
    six MODIS tiles. Earth Engine region reductions count pixel centres inside
    each polygon independently, including shared-border pixels in both
    neighbouring provinces. The two counts can differ at boundaries, so new
    observations must use an Earth Engine geometry count on the exact same
    native grid as their source and QA counts.
    """
    frame = pd.read_csv(baseline, usecols=["city", "date", "total_pixels"])
    frame["date"] = pd.to_datetime(frame.date, errors="raise")
    latest = frame.sort_values("date").groupby("city", as_index=False).tail(1)
    if latest.city.nunique() != MAX_PROVINCES or latest.total_pixels.isna().any():
        raise ValueError("Baseline does not contain complete 81-province pixel support")
    if latest.date.nunique() != 1:
        raise ValueError("Baseline latest dates are not aligned across all 81 provinces")
    values = {
        row.city: {"date": row.date.date().isoformat(), "exclusive_total_pixels": int(row.total_pixels)}
        for row in latest.itertuples()
    }
    if any(value["exclusive_total_pixels"] <= 0 for value in values.values()):
        raise ValueError("Baseline contains a non-positive expected province pixel count")
    return values


def _region_counts(props: dict, city: str) -> tuple[int, int, int]:
    """Validate source/QA counts against an independently reduced geometry count."""
    source_count = int(round(float(props.get("pixels", 0) or 0)))
    valid_count = int(round(float(props.get("valid_pixels", 0) or 0)))
    geometric_count = int(round(float(props.get("geometric_pixels", 0) or 0)))
    if geometric_count <= 0 or source_count < 0 or valid_count < 0 or valid_count > source_count or source_count > geometric_count:
        raise RuntimeError(
            f"Invalid source/QC/geometric pixel counts for {city}: "
            f"source={source_count}, valid={valid_count}, geometry={geometric_count}"
        )
    return source_count, valid_count, geometric_count


def _region_observation(props: dict, city: str, date: str, lst_sum: float) -> tuple[dict, int, float]:
    """Build the archive row with masked pixels represented by coverage, not fabricated LST."""
    source_count, valid_count, geometric_count = _region_counts(props, city)
    source_fraction = source_count / geometric_count
    valid_fraction = valid_count / geometric_count
    # For the global GEE asset, tile presence is distinct from per-pixel QA.
    # The valid fraction controls whether a temperature mean is publishable.
    complete = geometric_count > 0
    lst = lst_sum / valid_count if complete and valid_count > 0 and valid_fraction >= 0.5 else None
    return ({
        "city": city,
        "date": date,
        "pixels": geometric_count,
        "valid_pixels": valid_count,
        "total_pixels": geometric_count,
        "valid_fraction": valid_fraction,
        "complete_tiles": complete,
        "lst": lst,
        "scope": "province",
        "source": "MOD11A2.061 Terra",
    }, source_count, source_fraction)


def reduce_period(expected_date: str, baseline: Path, *, ee_module=None, geojson_path="data/provinces.geojson"):
    """Return one scene's 81 aggregate rows using the exact native image grid."""
    ee, project = _initialize(ee_module)
    day = dt.date.fromisoformat(expected_date)
    start, end = day.isoformat(), (day + dt.timedelta(days=8)).isoformat()
    collection = _collection(ee, start, end)
    metadata = _first_metadata(ee, collection)
    if not metadata or metadata.get("empty"):
        raise RuntimeError("The selected MODIS period is no longer available in Earth Engine")
    timestamp = int(metadata["system:time_start"])
    actual_date = dt.datetime.fromtimestamp(timestamp / 1000, tz=dt.timezone.utc).date().isoformat()
    if actual_date != expected_date:
        raise RuntimeError("MODIS period changed between detection and reduction")
    image = ee.Image(collection.first())
    bands = image.bandNames().getInfo()
    if LST_BAND not in bands or QA_BAND not in bands:
        raise RuntimeError("Required MOD11A2 LST/QC bands are absent")
    raw = image.select(LST_BAND)
    quality = image.select(QA_BAND)
    projection = raw.projection()
    projection_info = projection.getInfo()
    transform = projection_info.get("transform")
    crs = projection_info.get("crs")
    if not crs or not isinstance(transform, list) or len(transform) != 6:
        raise RuntimeError("MODIS native projection metadata is incomplete")

    source_mask = raw.mask().And(quality.mask())
    valid = (
        raw.gte(9158).And(raw.lte(17907))
        .And(quality.bitwiseAnd(3).lte(1))
        .And(quality.rightShift(2).bitwiseAnd(3).eq(0))
        .And(quality.rightShift(6).bitwiseAnd(3).lte(1))
        .And(source_mask)
    )
    source_pixels = source_mask.unmask(0).rename("pixels")
    valid_pixels = valid.unmask(0).rename("valid_pixels")
    geometry_pixels = ee.Image.constant(1).rename("geometric_pixels").reproject(
        crs=crs, crsTransform=transform
    )
    lst_c = raw.multiply(0.02).subtract(273.15).updateMask(valid).rename("lst_sum")
    reduction_image = geometry_pixels.addBands(source_pixels).addBands(valid_pixels).addBands(lst_c)
    geojson = json.loads(Path(geojson_path).read_text(encoding="utf-8"))
    provinces = _features(ee, geojson)
    # Unweighted reduction includes pixels by their centre and matches the
    # project's existing centre-in-polygon rasterization policy. The native
    # affine transform avoids resampling 1 km data to an arbitrary scale.
    reducer = ee.Reducer.sum().unweighted()
    reduced = reduction_image.reduceRegions(
        collection=provinces,
        reducer=reducer,
        crs=crs,
        crsTransform=transform,
        tileScale=2,
    ).getInfo()
    rows = reduced.get("features", [])
    if len(rows) != MAX_PROVINCES:
        raise RuntimeError(f"Expected 81 reduced province rows; received {len(rows)}")
    baseline_support = _baseline_support(Path(baseline))
    if set(baseline_support) != {item["properties"]["name"] for item in geojson["features"]}:
        raise RuntimeError("Baseline and province geometry names do not match")
    fingerprint = source_fingerprint(metadata, bands, projection_info)
    output = []
    seen = set()
    source_counts_by_city = {}
    source_coverage_by_city = {}
    for feature in rows:
        props = feature.get("properties", {})
        city = props.get("name")
        if city not in baseline_support or city in seen:
            raise RuntimeError("Earth Engine reducer returned an unknown or duplicate province")
        seen.add(city)
        observation, source_count, source_fraction = _region_observation(
            props, city, expected_date, float(props.get("lst_sum", 0) or 0)
        )
        source_counts_by_city[city] = source_count
        source_coverage_by_city[city] = source_fraction
        output.append(observation)
    return output, {
        "project": project,
        "collection": COLLECTION,
        "image_index": metadata.get("system:index"),
        "image_date": actual_date,
        "bands": bands,
        "projection": projection_info,
        "reducer": "sum.unweighted; MODIS native crs and affine transform; pixel-centre inclusion",
        "max_provinces": MAX_PROVINCES,
        "period_count": MAX_PERIODS,
        "reduction_count": MAX_REDUCTIONS,
        "source_fingerprint_sha256": fingerprint,
        "rows": len(output),
        "geometry_pixel_total": sum(int(row["total_pixels"]) for row in output),
        "source_pixel_total": sum(source_counts_by_city.values()),
        "valid_pixel_total": sum(int(row["valid_pixels"]) for row in output),
        "valid_province_count": sum(row["lst"] is not None for row in output),
        "masked_province_count": sum(row["lst"] is None for row in output),
        "source_pixels_by_province": source_counts_by_city,
        "source_coverage_fraction_by_province": source_coverage_by_city,
        "complete_tiles_semantics": "single global MODIS composite is present for the province; source-pixel masks are tracked separately and are not required to be 100% unmasked",
        "coverage_definition": "per-province pixel-centre geometry count on the native MODIS grid; shared-border pixels count independently in each province",
        "baseline_coverage_definition": "exclusive polygon rasterization across six COG tiles; retained unchanged for historical rows",
        "baseline_latest_date": next(iter({value["date"] for value in baseline_support.values()})),
        "baseline_exclusive_total_pixels": {city: value["exclusive_total_pixels"] for city, value in baseline_support.items()},
        "geometry_total_pixels": {row["city"]: row["total_pixels"] for row in output},
        "eecu_measured": False,
        "eecu_note": "No workload-scoped EECU measurement was available; no cost estimate is inferred.",
    }


def download(expected_date: str, baseline: Path, output: Path, *, ee_module=None, geojson_path="data/provinces.geojson"):
    baseline, output = Path(baseline), Path(output)
    if output.exists():
        raise FileExistsError(f"Candidate output already exists and is preserved: {output}")
    old = pd.read_csv(baseline)
    last = pd.to_datetime(old.date, errors="raise").max().date().isoformat()
    if expected_date <= last:
        raise ValueError("Selected source period must be strictly newer than the baseline")
    rows, receipt = reduce_period(expected_date, baseline, ee_module=ee_module, geojson_path=geojson_path)
    new = pd.DataFrame(rows, columns=old.columns)
    combined = pd.concat([old, new], ignore_index=True)
    if combined.duplicated(["city", "date"]).any():
        raise ValueError("Candidate contains duplicate city/date observations")
    from data_quality import validate, report
    validate(combined, "province")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    combined.to_csv(temporary, index=False)
    temporary.replace(output)
    from registry import sha256
    receipt.update({
        "status": "candidate_validated",
        "baseline_path": str(baseline.resolve()),
        "baseline_sha256": sha256(baseline),
        "candidate_sha256": sha256(output),
        "quality": report(output),
        "created_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "no_imputation": True,
        "oauth_flow_started": False,
        "request_budget": {"metadata_max": 2, "band_metadata_max": 1, "projection_max": 1, "reduce_regions_max": 1},
    })
    Path(str(output) + ".source.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return receipt


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    detect_parser = sub.add_parser("detect")
    detect_parser.add_argument("--after", required=True)
    download_parser = sub.add_parser("download")
    download_parser.add_argument("--after", required=True)
    download_parser.add_argument("--baseline", type=Path, required=True)
    download_parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = detect(args.after) if args.command == "detect" else download(args.after, args.baseline, args.output)
    print(json.dumps(result, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
