"""Render held-out 300 m true/predicted cell maps without retraining or imputation."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from spatial_feature_importance import digest, verified_package


def render(experiment_root: Path, output: Path) -> dict:
    experiment_root = Path(experiment_root).resolve(strict=True)
    package, experiment = verified_package(experiment_root)
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Output is preserved; choose a new versioned path: {output}")

    test = pd.read_csv(experiment_root / "test.csv.gz", encoding="utf-8")
    dataset = pd.read_csv(experiment_root / "dataset.csv", encoding="utf-8")
    test = test[(test["group"] == "D") & (test["model"] == "XGBoost")].copy()
    if test.empty or set(test["city"]) != {"Antalya", "Erzurum", "İstanbul"}:
        raise ValueError("Expected held-out D/XGBoost predictions for all three pilot cities")
    test_years = set(pd.to_datetime(test["date"], errors="raise").dt.year)
    if test_years != {2024, 2025}:
        raise ValueError(f"Unexpected held-out years: {sorted(test_years)}")
    split = pd.read_csv(experiment_root / "split-manifest.csv.gz", encoding="utf-8")
    required_split = {"city", "held_out_city", "date", "split"}
    if not required_split.issubset(split.columns):
        raise ValueError("Cross-city split manifest is missing required fields")
    cross_city_checks = []
    for city in ("Antalya", "Erzurum", "İstanbul"):
        fold = split[split["held_out_city"] == city]
        test_fold = fold[fold["split"] == "test"]
        train_fold = fold[fold["split"].isin(["train", "validation", "inner_train"])]
        test_fold_years = sorted(pd.to_datetime(test_fold["date"], errors="raise").dt.year.unique().tolist())
        train_fold_years = sorted(pd.to_datetime(train_fold["date"], errors="raise").dt.year.unique().tolist())
        if test_fold.empty or not test_fold["city"].eq(city).all() or train_fold["city"].eq(city).any():
            raise ValueError(f"Held-out city appears in its own training data: {city}")
        if test_fold_years != [2024, 2025] or train_fold_years != [2018, 2019, 2020, 2021, 2022, 2023]:
            raise ValueError(f"Unexpected city/year partition for {city}")
        cross_city_checks.append({
            "held_out_city": city,
            "test_rows": int(len(test_fold)),
            "test_city_mismatch_rows": int((test_fold["city"] != city).sum()),
            "test_years": test_fold_years,
            "train_validation_rows": int(len(train_fold)),
            "held_out_city_leak_rows": int(train_fold["city"].eq(city).sum()),
            "train_years": train_fold_years,
            "training_cities": sorted(train_fold["city"].unique().tolist()),
        })
    keys = ["city", "date", "lat", "lon"]
    grid = dataset[keys + ["row", "col"]]
    rows = test.merge(grid, on=keys, how="left", validate="one_to_one", indicator=True)
    if len(rows) != len(test) or not rows["_merge"].eq("both").all():
        raise ValueError("Held-out prediction keys do not resolve to source 300 m grid cells")
    if rows[["lst", "pred", "row", "col"]].isna().any().any():
        raise ValueError("Missing held-out observation/prediction or source grid index")

    selections: list[tuple[str, str, pd.DataFrame]] = []
    for city in ("Antalya", "Erzurum", "İstanbul"):
        by_date = rows[rows.city == city].groupby("date", sort=True).size()
        chosen_date = min(by_date.index[by_date == by_date.max()])
        scene = rows[(rows.city == city) & (rows.date == chosen_date)].copy()
        if scene.duplicated(["row", "col"]).any():
            raise ValueError(f"Repeated grid cell in held-out scene: {city} {chosen_date}")
        selections.append((city, chosen_date, scene))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm

    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
    try:
        cmap = plt.get_cmap("viridis").copy()
        cmap.set_bad("#d9d9d9")
        err_cmap = plt.get_cmap("coolwarm").copy()
        err_cmap.set_bad("#d9d9d9")
        fig = plt.figure(figsize=(15, 11), constrained_layout=True)
        grid_spec = fig.add_gridspec(3, 5, width_ratios=[1, 1, 1, 0.06, 0.06])
        axes = np.empty((3, 3), dtype=object)
        for row_index in range(3):
            for column_index in range(3):
                axes[row_index, column_index] = fig.add_subplot(grid_spec[row_index, column_index])
        lst_bar = fig.add_subplot(grid_spec[:, 3])
        error_bar = fig.add_subplot(grid_spec[:, 4])
        last_lst = last_error = None
        selected_records: list[dict] = []
        summary = []
        model_versions = {(r["city"], r["group"], r["model"]): r["version"] for r in experiment["model_versions"]}
        for index, (city, chosen_date, scene) in enumerate(selections):
            actual = np.full((20, 20), np.nan, dtype=float)
            predicted = np.full((20, 20), np.nan, dtype=float)
            for row in scene.itertuples(index=False):
                y, x = int(row.row), int(row.col)
                if not (0 <= y < 20 and 0 <= x < 20):
                    raise ValueError(f"Grid index outside 20×20 cell array: {(y, x)}")
                actual[y, x] = float(row.lst)
                predicted[y, x] = float(row.pred)
                selected_records.append({
                    "city": city, "date": chosen_date, "row": y, "col": x,
                    "lat": float(row.lat), "lon": float(row.lon),
                    "observed_lst_c": float(row.lst), "predicted_lst_c": float(row.pred),
                    "prediction_minus_observation_c": float(row.pred) - float(row.lst),
                })
            error = predicted - actual
            valid = np.isfinite(actual) & np.isfinite(predicted)
            mae = float(np.mean(np.abs(error[valid])))
            rmse = float(np.sqrt(np.mean(np.square(error[valid]))))
            bias = float(np.mean(error[valid]))
            summary.append({"city": city, "date": chosen_date, "test_cells": int(valid.sum()),
                            "mae_c": mae, "rmse_c": rmse, "bias_c": bias,
                            "model_sha256": model_versions[(city, "D", "XGBoost")]})
            axes[index, 0].imshow(actual, vmin=10, vmax=60, cmap=cmap, interpolation="nearest")
            axes[index, 0].set_title(f"Gözlenen LST · {city}\n{chosen_date} · n={int(valid.sum())}", fontsize=10)
            last_lst = axes[index, 1].imshow(predicted, vmin=10, vmax=60, cmap=cmap, interpolation="nearest")
            axes[index, 1].set_title(f"D · XGBoost tahmini · {city}\n{chosen_date} · n={int(valid.sum())}", fontsize=10)
            last_error = axes[index, 2].imshow(error, norm=TwoSlopeNorm(vmin=-10, vcenter=0, vmax=10),
                                              cmap=err_cmap, interpolation="nearest")
            axes[index, 2].set_title(f"Tahmin − ölçüm · {city}\nMAE {mae:.2f} · RMSE {rmse:.2f} °C · bias {bias:+.2f} °C", fontsize=9)
            for ax in axes[index, :]:
                ax.set_xlabel("Grid sütunu (300 m)")
                ax.set_ylabel("Grid satırı (300 m)")
                ax.set_xticks([0, 4, 9, 14, 19])
                ax.set_yticks([0, 4, 9, 14, 19])
        fig.colorbar(last_lst, cax=lst_bar, label="LST (°C)")
        fig.colorbar(last_error, cax=error_bar, label="Tahmin − ölçüm (°C)")
        fig.suptitle("A/B/C/D ortak örneklemi · D / XGBoost · 2024–2025 test hücreleri\n"
                     "Gri hücre: bu tarihte test örneği yok; enterpolasyon veya doldurma yapılmadı", fontsize=11)
        image_path = stage / "heldout-D-XGBoost-cellmaps.png"
        fig.savefig(image_path, dpi=180)
        plt.close(fig)

        cells_path = stage / "heldout-map-cells.csv"
        pd.DataFrame(selected_records).to_csv(cells_path, index=False, encoding="utf-8")
        manifest = {
            "schema": "turkiye-lst-heldout-cellmaps/v1",
            "experiment_id": package["experiment_id"],
            "experiment_package_manifest_sha256": digest(experiment_root / "package-manifest.json"),
            "dataset_sha256": digest(experiment_root / "dataset.csv"),
            "test_predictions_sha256": digest(experiment_root / "test.csv.gz"),
            "split_manifest_sha256": digest(experiment_root / "split-manifest.csv.gz"),
            "cohort_sha256": experiment["input_sha256"],
            "selection_rule": "For each city, choose the held-out date with the largest D/XGBoost test-cell count; ties choose the earliest date.",
            "heldout_years": [2024, 2025],
            "model_selection_performed": False,
            "retraining_performed": False,
            "imputation_or_spatial_interpolation": False,
            "cross_city_split_checks": cross_city_checks,
            "maps": summary,
            "cell_table_sha256": digest(cells_path),
            "figure_sha256": digest(image_path),
            "limitation": "These are descriptive maps of the already-used 2024–2025 exploratory holdout, not a new blind test or an estimate for every city cell/date.",
        }
        (stage / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(stage, output)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(render(args.experiment, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
