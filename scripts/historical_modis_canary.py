"""Read exactly one missing historical Terra composite without advancing the live cursor."""
import argparse
import datetime as dt
import json
from pathlib import Path
import pandas as pd
from data_quality import validate, report
from gee_modis_source import reduce_period
from provenance import atomic_json, now
from registry import sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=dt.date.fromisoformat, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    day = args.date.isoformat()
    old = pd.read_csv(args.baseline)
    validate(old)
    if not old.date.min() < day < old.date.max() or day in set(old.date):
        raise ValueError("Historical period must be absent from the entire archived series")
    if (args.date.timetuple().tm_yday - 1) % 8:
        raise ValueError("Date must be a Terra composite start")
    target = args.output
    target.mkdir(parents=True, exist_ok=False)
    atomic_json(target / "request.json", dict(day=day, baseline_sha256=sha256(args.baseline),
        started=now(), maximum_reductions=1, max_provinces=81, network_retries=0))
    import ee
    try:
        rows, receipt = reduce_period(day, args.baseline)
        delta = pd.DataFrame(rows).sort_values("city")
        validate(delta)
        if len(delta) != 81 or not delta.date.eq(day).all() or set(delta.city) != set(old.city):
            raise ValueError("Incomplete historical observation keys")
        delta.to_csv(target / "observations.csv", index=False)
        atomic_json(target / "source.json", receipt)
        base_support = delta.city.map(receipt["baseline_exclusive_total_pixels"])
        diff = delta.total_pixels - base_support
        result = dict(status="verified_independent_candidate", finished=now(), day=day,
            collection=receipt["collection"], source_sha256=sha256(target / "source.json"),
            quality=report(target / "observations.csv"), valid=int(delta.lst.count()),
            masked=int(delta.lst.isna().sum()), support_difference_cities=int(diff.ne(0).sum()),
            largest_relative_support_difference=float((diff.abs()/base_support).max()),
            eecu_measured=False, merged_into_active=False)
        atomic_json(target / "manifest.json", result)
        print(json.dumps({k:v for k,v in result.items() if k!="quality"}, ensure_ascii=False))
    except Exception as exc:
        atomic_json(target / "failure.json", dict(status="failed", kind=type(exc).__name__, time=now()))
        raise


if __name__ == "__main__":
    main()
