"""Prepare one complete Terra collection 6.1 composite from public COGs, with immutable provenance."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

import province_archive as archive
from data_quality import report
from provenance import atomic_json, new_directory, now
from registry import sha256

TILES = {f"h{h}v{v:02d}" for h in (19, 20, 21) for v in (4, 5)}
FIELDS = ("id,properties.proj:transform,properties.proj:wkt2,properties.start_datetime,"
          "assets.LST_Day_1km.href,assets.QC_Day.href")


def catalogue(start, end):
    query = dict(collections="modis-11A2-061", bbox="25,35.5,45,42.5", limit=200,
                 datetime=f"{start}T00:00:00Z/{end}T23:59:59Z", fields=FIELDS,
                 query=json.dumps({"platform": {"eq": "terra"}}))
    url = archive.PC + "/stac/v1/search?" + urlencode(query)
    items = {}
    while url:
        page = json.loads(archive.read(url))
        for item in page["features"]:
            parts = item["id"].split(".")
            if parts[0] != "MOD11A2" or parts[3] != "061" or parts[2] not in TILES:
                continue
            day = item["properties"]["start_datetime"][:10]
            previous = items.setdefault(day, {}).get(parts[2])
            if previous is None or previous["id"] < item["id"]:
                items[day][parts[2]] = item
        url = next((entry["href"] for entry in page.get("links", []) if entry["rel"] == "next"), None)
    return items


def prepare(baseline, destination, cache, selected, items):
    if Path(destination).exists():
        raise FileExistsError("Existing candidate is preserved")
    if set(items) != TILES:
        raise ValueError("Expected all six native MODIS tiles")
    old = pd.read_csv(baseline)
    if selected <= old.date.max():
        raise ValueError("Forward update must start after the verified baseline")
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    archive.CACHE = cache
    ordered = [items[tile] for tile in sorted(items)]
    for item in ordered:
        if item["properties"]["start_datetime"][:10] != selected:
            raise ValueError("Mixed dates in period")
    atomic_json(cache / f"items-{selected}.json", ordered)
    token = json.loads(archive.read(archive.PC + "/sas/v1/token/modiseuwest/modis-061-cogs"))["token"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda item: archive.process(item, token), ordered))
    with new_directory(destination) as stage:
        target = stage / "province.csv"
        archive.combine(target, baseline, {item["id"] for item in ordered})
        new = pd.read_csv(target)
        history = new[new.date < selected].sort_values(["city", "date"]).reset_index(drop=True)
        pd.testing.assert_frame_equal(old.sort_values(["city", "date"]).reset_index(drop=True),
                                      history[old.columns], check_exact=False, rtol=1e-12, atol=1e-12)
        latest = new[new.date == selected]
        if len(latest) != 81 or latest.city.nunique() != 81 or not latest.complete_tiles.all():
            raise ValueError("Incomplete province coverage")
        receipts = [json.loads((cache / "scenes" / item["id"] / "source.json").read_text()) for item in ordered]
        audit = dict(provider="Microsoft Planetary Computer", collection="modis-11A2-061",
                     observed=selected, checked_at=now(), scenes=receipts, baseline_sha256=sha256(baseline),
                     valid_cities=int(latest.lst.count()), masked_cities=int(latest.lst.isna().sum()),
                     quality=report(target), sha256=sha256(target))
        atomic_json(stage / "manifest.json", audit)
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--through", default=date.today().isoformat())
    args = parser.parse_args()
    last = pd.read_csv(args.baseline, usecols=["date"]).date.max()
    available = catalogue(last, args.through)
    newer = [day for day in sorted(available) if day > last]
    if not newer:
        print("No new published Terra MOD11A2 period")
        return
    result = prepare(args.baseline, args.output, args.cache, newer[0], available[newer[0]])
    print(json.dumps({k: result[k] for k in ("observed", "valid_cities", "masked_cities", "sha256")}))


if __name__ == "__main__":
    main()
