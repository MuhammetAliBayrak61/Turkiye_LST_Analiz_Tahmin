"""Integration checks for the versioned real-data spatial experiment package."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from release import validate_snapshot
from dashboard_data import add_spatial_experiment
from prepare_spatial_candidate import prepare
from spatial_release import _verified_package, load_current_spatial_experiment, load_current_spatial_cell_maps


class SpatialReleaseTests(unittest.TestCase):
    def test_current_package_hashes_and_common_sample_are_valid(self):
        experiments = load_current_spatial_experiment(Path("results"))
        self.assertEqual(set(experiments), {"Antalya", "Erzurum", "İstanbul"})
        expected_n = {"Antalya": 491, "Erzurum": 944, "İstanbul": 1413}
        for city, experiment in experiments.items():
            self.assertEqual(experiment["experiment_id"], "gee49-abcd-20261205-v1")
            self.assertEqual(experiment["dataset_rows"], 19600)
            self.assertEqual(experiment["common_rows"], 9690)
            self.assertEqual(experiment["train_years"], [2018, 2019, 2020, 2021, 2022, 2023])
            self.assertEqual(experiment["test_years"], [2024, 2025])
            self.assertEqual(len(experiment["scores"]), 20)
            self.assertEqual({r["group"] for r in experiment["scores"]}, {"A", "B", "C", "D"})
            self.assertEqual({r["model"] for r in experiment["scores"]},
                             {"Mean", "LinearRegression", "Ridge", "RandomForest", "XGBoost"})
            self.assertEqual({r["n"] for r in experiment["scores"]}, {expected_n[city]})
            self.assertEqual({r["common_sample_sha256"] for r in experiment["scores"]},
                             {experiment["common_sample_sha256"]})
            self.assertTrue(all(len(r["model_version"]) == 64 for r in experiment["scores"]))

    def test_verified_experiment_map_contains_all_real_source_grid_cells(self):
        maps, metadata = load_current_spatial_cell_maps(Path("results"))
        self.assertEqual(metadata["scene_count"], 49)
        self.assertEqual(metadata["cell_count"], 19_600)
        self.assertEqual(metadata["dataset_sha256"], "cb74775bb394821ba94ee83a4b90dbdd1c662c3acffdf423010c14d121080b5d")
        self.assertEqual({city: len(cells) for city, cells in maps.items()},
                         {"Antalya": 6_400, "Erzurum": 6_400, "İstanbul": 6_800})
        self.assertEqual({city: len({cell["date"] for cell in cells}) for city, cells in maps.items()},
                         {"Antalya": 16, "Erzurum": 16, "İstanbul": 17})
        for city, cells in maps.items():
            for date in {cell["date"] for cell in cells}:
                grid = [cell for cell in cells if cell["date"] == date]
                self.assertEqual(len(grid), 400)
                self.assertEqual({(cell["row"], cell["col"]) for cell in grid},
                                 {(row, col) for row in range(20) for col in range(20)})
        istanbul = [cell for cell in maps["İstanbul"] if cell["date"] == "2023-08-03"]
        self.assertEqual(sum(cell["lst"] is not None for cell in istanbul), 221)
        self.assertEqual(sum(cell["lst"] is None for cell in istanbul), 179)

    def test_candidate_snapshot_exposes_results_and_keeps_legacy_scores(self):
        snapshot = json.loads(Path("release/snapshot.json").read_text(encoding="utf-8"))
        snapshot = copy.deepcopy(snapshot)
        old_scores = {city: copy.deepcopy(snapshot["regions"][city].get("summerScores"))
                      for city in ("Antalya", "Erzurum", "İstanbul")}
        add_spatial_experiment(snapshot["regions"], Path("results"))
        snapshot["release"] = {**snapshot["release"], "id": "test-spatial-abcd-candidate"}
        self.assertGreater(validate_snapshot(snapshot), 0)
        for city in ("Antalya", "Erzurum", "İstanbul"):
            region = snapshot["regions"][city]
            self.assertEqual(len(region["spatialExperiments"]), 1)
            self.assertEqual(region.get("summerScores"), old_scores[city], "legacy published scores must remain available")
            self.assertEqual(len(region["spatialExperiments"][0]["scores"]), 20)

    def test_release_rejects_a_spatial_metric_bound_to_another_sample(self):
        candidate = json.loads(Path("release/snapshot.json").read_text(encoding="utf-8"))
        candidate = copy.deepcopy(candidate)
        add_spatial_experiment(candidate["regions"], Path("results"))
        candidate["regions"]["Antalya"]["spatialExperiments"][0]["scores"][0]["common_sample_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "ortak örneklem"):
            validate_snapshot(candidate)

    def test_package_loader_rejects_tampered_file_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package-manifest.json").write_text(json.dumps({
                "schema": "turkiye-lst-spatial-experiment-package/v1",
                "experiment_id": "fixture-v1",
                "files": {"scores.csv": "0" * 64},
            }), encoding="utf-8")
            (root / "scores.csv").write_text("real test fixture\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash uyuşmazlığı"):
                _verified_package(root)

    def test_current_pointer_rejects_path_traversal(self):
        from spatial_release import current_experiment_dir
        with tempfile.TemporaryDirectory() as directory:
            results = Path(directory)
            (results / "spatial-experiment-current.json").write_text(json.dumps({
                "experiment_id": "../outside", "package_manifest_sha256": "a" * 64,
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "işaretçisi geçersiz"):
                current_experiment_dir(results)

    def test_candidate_preparation_is_immutable_and_never_activates(self):
        source = Path("release/snapshot.json")
        before = source.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "candidate"
            source_snapshot = json.loads(source.read_text(encoding="utf-8"))
            legacy_cells = {city: copy.deepcopy(source_snapshot["regions"][city].get("cells"))
                            for city in ("Antalya", "Erzurum", "İstanbul")}
            stage = prepare(source, output, "test-abcd-candidate-v1")
            manifest = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
            candidate = json.loads((stage / "snapshot.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["status"], "prepared-not-activated")
            self.assertFalse(manifest["database_published"])
            self.assertEqual(manifest["spatial_experiment_cities"], 3)
            self.assertEqual(validate_snapshot(candidate), manifest["validated_forecasts"])
            self.assertEqual(candidate["release"]["spatial_cell_map"]["cell_count"], 19_600)
            self.assertEqual({city: len(candidate["regions"][city]["experimentCells"])
                              for city in ("Antalya", "Erzurum", "İstanbul")},
                             {"Antalya": 6_400, "Erzurum": 6_400, "İstanbul": 6_800})
            for city in legacy_cells:
                self.assertEqual(candidate["regions"][city].get("cells"), legacy_cells[city],
                                 "existing single-scene samples must remain unchanged")
            self.assertEqual(source.read_bytes(), before)
            with self.assertRaises(FileExistsError):
                prepare(source, output, "test-abcd-candidate-v2")


if __name__ == "__main__":
    unittest.main()
