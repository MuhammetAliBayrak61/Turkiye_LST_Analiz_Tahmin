"""Listelenmeyen her XGBoost dosyası açılmalı, arşivdekiler değişmemiş olmalı.

Arşivdeki 12 dosya geliştirme bilgisayarında (Windows) açılmıyor, temiz Linux ortamında açılıyor.
Bu yüzden açılmamaları şart koşulmaz.
"""
import hashlib
import json
import unittest
from pathlib import Path

import joblib
from xgboost.core import XGBoostError

ROOT = Path(__file__).resolve().parents[1]


class ArchivedModelTests(unittest.TestCase):
    def test_every_unlisted_xgboost_snapshot_opens_and_archive_is_unchanged(self):
        listed = json.loads((ROOT / "docs/ARSIV_XGBOOST_MODELLERI.json").read_text(encoding="utf8"))["files"]
        unreadable = set()
        for base in ("models", "results"):
            for path in (ROOT / base).rglob("*XGBoost*.joblib"):
                if path.name.endswith("-preprocess.joblib"):
                    continue
                try:
                    joblib.load(path)
                except XGBoostError:
                    unreadable.add(path.relative_to(ROOT).as_posix())
        self.assertLessEqual(unreadable, set(listed))
        for name, record in listed.items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), record["sha256"], name)


if __name__ == "__main__":
    unittest.main()
