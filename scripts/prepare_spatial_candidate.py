"""Prepare a new immutable release snapshot; this script never activates or publishes it."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from dashboard_data import add_spatial_experiment
from provenance import atomic_json, now
from registry import sha256
from release import validate_snapshot
from spatial_release import load_current_spatial_cell_maps


def prepare(source: Path, output: Path, release_id: str = "candidate-spatial-abcd-gee49-20261205") -> Path:
    source = Path(source)
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Aday yayın klasörü zaten var; korunuyor: {output}")
    snapshot = json.loads(source.read_text(encoding="utf-8"))
    source_hash = sha256(source)
    experiment_regions = add_spatial_experiment(snapshot["regions"], Path("results"))
    cell_maps, cell_map_metadata = load_current_spatial_cell_maps(Path("results"))
    if not cell_maps:
        raise ValueError("Doğrulanmış 49-sahne hücre kaynağı bulunamadı; aday yayın hazırlanmadı")
    for city, cells in cell_maps.items():
        if city not in snapshot["regions"]:
            raise ValueError(f"Hücre haritası snapshot ilini bulamadı: {city}")
        snapshot["regions"][city]["experimentCells"] = cells
    snapshot["release"] = {
        **snapshot.get("release", {}),
        "id": release_id,
        "created_at": now(),
        "status": "prepared-not-activated",
        "spatial_cell_map": cell_map_metadata,
    }
    count = validate_snapshot(snapshot)
    output.mkdir(parents=True, exist_ok=False)
    snapshot_path = output / "snapshot.json"
    atomic_json(snapshot_path, snapshot)
    atomic_json(output / "manifest.json", {
        "release_id": release_id,
        "status": "prepared-not-activated",
        "created_at": snapshot["release"]["created_at"],
        "source_snapshot_sha256": source_hash,
        "snapshot_sha256": sha256(snapshot_path),
        "spatial_experiment_id": "gee49-abcd-20261205-v1",
        "spatial_experiment_cities": len(experiment_regions),
        "validated_forecasts": count,
        "database_published": False,
        "offline_html_built": False,
    })
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-id", default="candidate-spatial-abcd-gee49-20261205")
    args = parser.parse_args()
    stage = prepare(args.source, args.output, args.release_id)
    print(json.dumps({"candidate": str(stage), "status": "prepared-not-activated"}, ensure_ascii=True))


if __name__ == "__main__":
    main()
