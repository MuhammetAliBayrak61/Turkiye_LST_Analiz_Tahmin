"""V11.6 günlük tahmin: takvim, dört dönem sınırı, kaynak koruması ve tekrar çalıştırma.

Benzetilen tarihler yalnızca test içindir; sonuçları yayına veya raporlara yazılmaz.
"""
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import daily_inference
from dec21_estimates import infer

SOURCE = Path("results/v10/province-source.csv")


def on(year, month, day, hour=8):
    return datetime(year, month, day, hour, tzinfo=timezone.utc)


class DailyInferenceTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(ROOT)

    def test_targets_follow_the_modis_calendar_across_new_year(self):
        record = infer(SOURCE, on(2026, 12, 22))
        self.assertEqual(len(record["rows"]), 324)
        self.assertEqual(sum(bool(r["values"]) for r in record["rows"]), 316)
        antalya = [r for r in record["rows"] if r["city"] == "Antalya"]
        self.assertEqual([r["target"] for r in antalya],
                         ["2026-12-30", "2027-01-07", "2027-01-15", "2027-01-23"])
        self.assertEqual((antalya[-1]["period"], antalya[-1]["end"]), ("2027-01-17", "2027-01-24"))
        self.assertEqual(set(antalya[-1]["values"]), {"LSTM", "XGBoost"})

    def test_no_value_is_produced_once_input_is_four_periods_old(self):
        record = infer(SOURCE, on(2026, 12, 27))
        self.assertEqual(len(record["rows"]), 324)
        self.assertFalse(any(r["values"] for r in record["rows"]))
        self.assertEqual({r["missing"] for r in record["rows"] if r["last"] == "2026-11-25"}, {4})

    def test_day_changes_at_istanbul_midnight(self):
        self.assertEqual(infer(SOURCE, on(2026, 12, 21, 20))["as_of"], "2026-12-21")
        self.assertEqual(infer(SOURCE, on(2026, 12, 21, 21))["as_of"], "2026-12-22")

    def test_observation_after_the_issue_date_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Future observation"):
            infer(SOURCE, on(2026, 11, 1))

    def test_repeat_run_keeps_the_archived_record_and_rejects_changed_candidate(self):
        with TemporaryDirectory() as folder:
            work = Path(folder) / "work"
            status = Path(folder) / "status"
            (work / "state").mkdir(parents=True)
            status.mkdir()
            env = dict(LST_ROOT=str(ROOT), LST_WORK_ROOT=str(work), LST_BASELINE=SOURCE.as_posix(),
                       LST_UPDATE_STATUS_PATH=str(status / "status.json"))
            # Tam sürüm özetleri dosya adında Windows'un 260 karakter sınırını aşar; test kısa kimlik kullanır.
            short = lambda mode, model: {"version": "test-" + model}
            with patch.dict(os.environ, env), patch.object(daily_inference, "datetime") as clock, \
                    patch.object(daily_inference, "verify", short), patch("dec21_estimates.verify", short):
                clock.now.return_value = on(2026, 12, 22)
                daily_inference.run()
                first = (status / "daily.json").read_bytes()
                with patch("dec21_estimates.infer", side_effect=AssertionError("Tekrar hesaplanmamalı")):
                    daily_inference.run()
                self.assertEqual((status / "daily.json").read_bytes(), first)
                self.assertEqual(len(list((status / "daily-history").iterdir())), 1)
                self.assertEqual(json.loads(first)["as_of"], "2026-12-22")

                candidate = work / "candidate.csv"
                pd.DataFrame({"city": ["Test"], "date": ["2026-11-25"], "lst": [1.0]}).to_csv(candidate, index=False)
                (work / "state/last-successful-candidate.json").write_text(
                    json.dumps(dict(data_path=str(candidate), data_sha256="0" * 64)))
                with self.assertRaisesRegex(ValueError, "Invalid candidate"):
                    daily_inference.run()
                self.assertEqual((status / "daily.json").read_bytes(), first)


if __name__ == "__main__":
    unittest.main()
