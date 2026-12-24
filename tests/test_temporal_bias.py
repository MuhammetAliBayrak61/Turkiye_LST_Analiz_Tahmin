import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from dashboard_data import temporal_scores_with_bias


class TemporalBiasTests(unittest.TestCase):
    def make_results(self,root,sample_count=2):
        scores=[{"city":"Antalya","h":1,"model":"LSTM","n":sample_count,"mae":1.,"rmse":1.,"r2":0.}]
        (root/"temporal-uni.json").write_text(json.dumps(scores),encoding="utf8")
        pd.DataFrame([
            {"city":"Antalya","h":1,"model":"LSTM","actual":10.,"prediction":11.},
            {"city":"Antalya","h":1,"model":"LSTM","actual":12.,"prediction":13.},
        ]).to_csv(root/"backtest-uni.csv",index=False)

    def test_bias_is_computed_from_frozen_test_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make_results(root)
            row=temporal_scores_with_bias("uni",root)[0]
            self.assertEqual(row["bias"],1.)

    def test_mismatched_sample_count_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.make_results(root,sample_count=3)
            with self.assertRaisesRegex(ValueError,"örnek sayıları farklı"):
                temporal_scores_with_bias("uni",root)


if __name__=="__main__":
    unittest.main()
