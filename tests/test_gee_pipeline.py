import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


class _FakeValue:
    def __init__(self, value):
        self.value = value

    def gt(self, other):
        return bool(self.value > other)

    def getInfo(self):
        return self.value


class _FakeImage:
    def toDictionary(self, keys):
        return _FakeValue({key: self.metadata[key] for key in keys})


class _FakeCollection:
    def __init__(self, images):
        self.images = images
        self.calls = []

    def filterDate(self, start, end):
        self.calls.append(("filterDate", start, end))
        return self

    def sort(self, key):
        self.calls.append(("sort", key))
        return self

    def limit(self, count):
        self.calls.append(("limit", count))
        return self

    def size(self):
        return _FakeValue(len(self.images))

    def first(self):
        image = _FakeImage()
        image.metadata = self.images[0] if self.images else {}
        return image


class _FakeEE:
    def __init__(self, images):
        self.collection = _FakeCollection(images)
        self.Algorithms = type("Algorithms", (), {"If": staticmethod(lambda condition, yes, no: yes if condition else no)})
        self._initialized = False

    def Initialize(self, project):
        self._initialized = project == "turkiye-lst-bitirme"

    def ImageCollection(self, name):
        assert name == "MODIS/061/MOD11A2"
        return self.collection

    def Dictionary(self, value):
        return value


class GeePipelineTests(unittest.TestCase):
    def test_next_composite_lookup_is_bounded_to_one_period(self):
        from gee_modis_source import detect, next_period_window

        self.assertEqual(next_period_window("2025-12-27"), ("2025-12-28", "2026-01-05"))
        fake = _FakeEE([{"system:index": "A2026001", "system:time_start": 1767225600000}])
        with patch.dict("os.environ", {"LST_EE_PROJECT": "turkiye-lst-bitirme"}):
            result = detect("2025-12-27", ee_module=fake)
        self.assertTrue(fake._initialized)
        self.assertTrue(result["new_data"])
        self.assertEqual(result["new_period_count"], 1)
        self.assertEqual(result["query_start"], "2025-12-28")
        self.assertEqual(result["query_end_exclusive"], "2026-01-05")
        self.assertIn(("limit", 1), fake.collection.calls)
        self.assertFalse(result["eecu_measured"])

    def test_no_matching_period_stops_without_retry_or_raster_query(self):
        from gee_modis_source import detect

        fake = _FakeEE([])
        result = detect("2026-11-28", ee_module=fake)
        self.assertFalse(result["new_data"])
        self.assertEqual(result["new_period_count"], 0)
        self.assertEqual(result["metadata_requests"], 1)

    def test_pipeline_selects_explicit_earth_engine_provider(self):
        from pipeline import plan
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "baseline.csv"
            pd.DataFrame({"date": ["2026-11-17"]}).to_csv(source, index=False)
            with patch("pipeline.report", return_value={"last_date": "2026-11-17", "sha256": "a" * 64}), \
                 patch("gee_modis_source.detect", return_value={"new_data": False, "new_dates": [], "source": "MODIS/061/MOD11A2"}) as detect:
                with patch.dict("os.environ", {"LST_MODIS_SOURCE": "earth_engine"}):
                    result = plan(source)
            detect.assert_called_once_with("2026-11-17")
            self.assertFalse(result["new_data"])
            self.assertEqual(result["source_sha256"], "a" * 64)

    def test_modis_qa_filter_matches_project_contract(self):
        from gee_modis_source import valid_pixel

        self.assertTrue(valid_pixel(9158, 0))
        self.assertTrue(valid_pixel(17907, 1))
        self.assertFalse(valid_pixel(9157, 0))
        self.assertFalse(valid_pixel(9158, 2))
        self.assertFalse(valid_pixel(9158, 4))
        self.assertFalse(valid_pixel(None, 0))

    def test_missing_or_duplicate_provinces_rejected_before_earth_engine_request(self):
        from gee_modis_source import _features

        fake = _FakeEE([])
        with self.assertRaisesRegex(ValueError, "81"):
            _features(fake, {"features": []})

    def test_new_scene_counts_use_native_geometry_denominator_not_exclusive_baseline(self):
        from gee_modis_source import _region_counts, _region_observation

        # The historical COG rasterization assigns shared-border pixels to a
        # single province. The new per-polygon EE reduction may count them in
        # both regions, so its source count can exceed the historical total.
        self.assertEqual(
            _region_counts({"pixels": 11, "valid_pixels": 7, "geometric_pixels": 12}, "Test Province"),
            (11, 7, 12),
        )
        with self.assertRaisesRegex(RuntimeError, "source=13, valid=7, geometry=12"):
            _region_counts({"pixels": 13, "valid_pixels": 7, "geometric_pixels": 12}, "Test Province")

        row, source_pixels, source_fraction = _region_observation(
            {"pixels": 11, "valid_pixels": 7, "geometric_pixels": 12},
            "Test Province", "2026-01-01", 140.0,
        )
        self.assertEqual((source_pixels, source_fraction), (11, 11 / 12))
        self.assertEqual(row["pixels"], row["total_pixels"])
        self.assertTrue(row["complete_tiles"])
        self.assertAlmostEqual(row["valid_fraction"], 7 / 12)
        self.assertAlmostEqual(row["lst"], 20.0)

        low, _, _ = _region_observation(
            {"pixels": 11, "valid_pixels": 5, "geometric_pixels": 12},
            "Test Province", "2026-01-01", 100.0,
        )
        self.assertIsNone(low["lst"])

    def test_baseline_support_keeps_historical_denominator_for_audit(self):
        from gee_modis_source import _baseline_support

        with tempfile.TemporaryDirectory() as folder:
            baseline = Path(folder) / "baseline.csv"
            pd.DataFrame([
                {"city": f"Province {i}", "date": "2025-12-27", "total_pixels": 100 + i}
                for i in range(81)
            ]).to_csv(baseline, index=False)
            support = _baseline_support(baseline)
        self.assertEqual(len(support), 81)
        self.assertEqual(support["Province 0"], {"date": "2025-12-27", "exclusive_total_pixels": 100})


class ForecastLedgerTests(unittest.TestCase):
    def test_new_observation_verifies_prior_exact_target_forecast_once(self):
        from forecast_ledger import append_forecasts, append_realized_outcomes

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            baseline = root / "baseline.csv"
            candidate = root / "candidate.csv"
            forecasts = root / "latest-province.csv"
            ledger = root / "ledger"
            pd.DataFrame([{"city": "Antalya", "date": "2026-01-01", "lst": 20.0}]).to_csv(baseline, index=False)
            pd.DataFrame([{"city": "Antalya", "date": "2026-01-01", "lst": 20.0},
                          {"city": "Antalya", "date": "2026-01-09", "lst": 23.0}]).to_csv(candidate, index=False)
            pd.DataFrame([{"city": "Antalya", "date": "2026-01-09", "origin": "2026-01-01", "h": 1,
                           "model": "XGBoost", "version": "a" * 64, "data_version": "b" * 64,
                           "prediction": 22.0, "publishable": True, "forecast_generated_at_utc":"2026-01-08T19:00:00Z"}]).to_csv(forecasts, index=False)
            append_forecasts(forecasts, ledger)
            result = append_realized_outcomes(baseline, candidate, ledger)
            self.assertEqual(result["outcomes_added"], 1)
            row = pd.read_csv(ledger / "outcomes.csv").iloc[0]
            self.assertAlmostEqual(row.error_prediction_minus_observation, -1.0)
            self.assertEqual(append_realized_outcomes(baseline, candidate, ledger)["outcomes_added"], 0)

    def test_idempotent_forecast_retry_does_not_duplicate(self):
        from forecast_ledger import append_forecasts

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            forecast = root / "latest-province.csv"
            pd.DataFrame([{"city": "Erzurum", "date": "2026-01-09", "origin": "2026-01-01", "h": 1,
                           "model": "LSTM", "version": "c" * 64, "data_version": "d" * 64,
                           "prediction": 5.0, "publishable": True}]).to_csv(forecast, index=False)
            first = append_forecasts(forecast, root / "ledger")
            second = append_forecasts(forecast, root / "ledger")
            self.assertEqual(first["forecast_rows_added"], 1)
            self.assertEqual(second["forecast_rows_added"], 0)
            self.assertEqual(second["forecast_rows_total"], 1)


if __name__ == "__main__":
    unittest.main()
