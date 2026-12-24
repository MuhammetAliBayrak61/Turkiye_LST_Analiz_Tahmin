"""Export the frozen V9 research scores for the offline Atlas bundle."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def export(results: Path, output: Path) -> dict:
    scores_path = results / "candidate-scores.csv"
    manifest_path = results / "manifest.json"
    sums_path = results / "SHA256SUMS.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sums = json.loads(sums_path.read_text(encoding="utf-8"))
    if sums["files"].get("candidate-scores.csv") != sha256(scores_path):
        raise ValueError("V9 score CSV does not match its SHA-256 manifest")
    if sums["files"].get("manifest.json") != sha256(manifest_path):
        raise ValueError("V9 manifest does not match its SHA-256 manifest")

    rows = []
    with scores_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("active_model", "").strip().lower() != "false":
                raise ValueError("A V9 candidate is incorrectly marked as active")
            if row.get("retrospective_not_blind", "").strip().lower() != "true":
                raise ValueError("A V9 historical test row is not marked retrospective")
            for name in ("train_n", "test_n", "n", "inner_cv_blocks"):
                row[name] = int(row[name])
            for name in ("inner_cv_mean_rmse", "mae", "rmse", "r2", "bias",
                         "reference_rmse", "retrospective_rmse_delta_vs_frozen"):
                row[name] = float(row[name]) if row[name] not in ("", "nan", "NaN") else None
            row["retrospective_not_blind"] = True
            row["active_model"] = False
            rows.append(row)
    if len(rows) != 42 or len({row["model_version"] for row in rows}) != 42:
        raise ValueError("Expected 42 unique research-only model result rows")

    payload = {
        "schema": "turkiye-lst-v9-offline-research/v1",
        "source_manifest_sha256": sha256(manifest_path),
        "source_scores_sha256": sha256(scores_path),
        "source_test_keys_sha256": manifest["test_keys_sha256"],
        "source_created_utc": manifest["created_utc"],
        "test_interpretation": manifest["test_interpretation"],
        "model_activation": False,
        "rows": rows,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
                      encoding="utf-8")
    return {"output": str(output), "rows": len(rows), "sha256": sha256(output)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results/v9-20261213"))
    parser.add_argument("--output", type=Path, default=Path("web/src/v9-research.json"))
    args = parser.parse_args()
    print(json.dumps(export(args.results, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
