"""Read-only MODIS change detection for the isolated Airflow candidate pipeline."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import pandas as pd

from data_quality import report
from province_archive import blob_inventory, read, PC
from safe_diagnostics import safe_diagnostic


def source_inventory(year):
    # This requests only the public source catalogue. Raster assets are read later.
    token = json.loads(read(PC + "/sas/v1/token/modiseuwest/modis-061-cogs"))["token"]
    return blob_inventory(year, token, refresh=True)


def plan(source):
    validated = report(source)
    source_kind = os.environ.get("LST_MODIS_SOURCE", "planetary_computer").strip().lower()
    if source_kind == "public_stac":
        from catalogue_period import catalogue, TILES
        last=validated["last_date"]
        until=pd.Timestamp.now(tz="UTC").date().isoformat()
        periods=catalogue(last,until)
        # Check the oldest successor first so a missing intervening period is visible.
        future=sorted(day for day in periods if day>last)
        selected=future[:1]
        if selected and set(periods[selected[0]])!=TILES:
            raise RuntimeError("First published period has incomplete tile coverage")
        return dict(new_data=bool(selected),last_local=last,last_source=max(periods,default=None),
            source_period_count=len(periods),new_period_count=len(selected),new_dates=selected,
            pending_source_periods=len(future),source_sha256=validated["sha256"],source="Terra MOD11A2.061 public STAC")
    if source_kind == "earth_engine":
        from gee_modis_source import detect
        try:
            result = detect(validated["last_date"])
        except Exception as exc:
            detail = safe_diagnostic(str(exc), limit=1800)
            suffix = f": {detail}" if detail else " (no safe diagnostic text was returned)"
            raise RuntimeError(f"Earth Engine bounded metadata detection failed{suffix}") from None
        result.update(source_sha256=validated["sha256"], year=pd.Timestamp.now(tz="UTC").year)
        return result
    if source_kind != "planetary_computer":
        raise ValueError("LST_MODIS_SOURCE must be planetary_computer or earth_engine")
    year = pd.Timestamp.now(tz="UTC").year
    items = source_inventory(year)
    source_dates = sorted({str(pd.Timestamp(item["properties"]["start_datetime"]).date()) for item in items})
    if not source_dates:
        raise RuntimeError(f"{year}: MODIS source inventory contains no observation dates")

    local = pd.read_csv(source, usecols=["date"])
    local_dates = set(pd.to_datetime(local.date, errors="raise").dt.strftime("%Y-%m-%d"))
    local_last = validated["last_date"]
    missing_before_tail = [date for date in source_dates if date not in local_dates and date <= local_last]
    if missing_before_tail:
        raise RuntimeError(
            "Source inventory includes periods missing inside the local archive; explicit backfill is required"
        )
    new_dates = [date for date in source_dates if date not in local_dates and date > local_last]
    inventory_hash = hashlib.sha256(
        json.dumps(items, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return dict(
        new_data=bool(new_dates),
        last_source=source_dates[-1],
        last_local=local_last,
        source_period_count=len(source_dates),
        new_period_count=len(new_dates),
        new_dates=new_dates,
        inventory_sha256=inventory_hash,
        source="MOD11A2.061 Terra public metadata inventory",
        source_sha256=validated["sha256"],
        year=year,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/province-modis.csv")
    args = parser.parse_args()
    print(json.dumps(plan(args.data)))
