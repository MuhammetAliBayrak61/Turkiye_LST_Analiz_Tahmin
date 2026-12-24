import sys
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
import datetime as dt
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from publish import verify_temporal_successor
from catalogue_period import prepare
from temporal_ablation import samples
from provenance import atomic_json


class VersionTests(unittest.TestCase):
    def test_superseded_checkpoint_never_regresses_configured_archive(self):
        from isolated_pipeline import _resolve_baseline, _checkpoint_path
        from registry import sha256
        root=Path.cwd()
        with TemporaryDirectory() as folder:
            work=Path(folder)
            old=work/"jan.csv"
            old.write_bytes((root/"data/province-modis.csv").read_bytes())
            atomic_json(_checkpoint_path(work),dict(data_path=str(old),data_sha256=sha256(old),last_observation_date="2025-12-27"))
            archive="results/audit-2026-11-29/incoming/province-modis-2026-11-17.csv"
            self.assertEqual(_resolve_baseline(root,work,archive,work/"dag"),(root/archive).resolve())

    def test_incomplete_period_rejected_before_asset_requests(self):
        with patch("catalogue_period.archive.read",side_effect=AssertionError("unexpected network")):
            with self.assertRaisesRegex(ValueError,"six"):
                prepare("unused","nonexistent-v8-test-output","unused","2026-11-25",{})

    def test_scope_and_history_are_required_when_old_forecasts_expire(self):
        today=dt.date(2026,12,12)
        row={"date":"2025-12-27","lst":2.4}
        def run(day,publish):return dict(mode="province",model="XGBoost",h=4,date=day,publishable=publish)
        old={"provinceHistory":[row],"runs":[run("2026-01-25",True)]}
        new={"provinceHistory":[dict(row),{"date":"2026-11-25","lst":4.5}],"runs":[run("2026-12-27",True)]}
        snap={"regions":{"Antalya":new}}
        verify_temporal_successor([("Antalya",old)],snap,today)
        new["provinceHistory"][0]["lst"]=2.6
        with self.assertRaisesRegex(ValueError,"Historical"):
            verify_temporal_successor([("Antalya",old)],snap,today)
        new["provinceHistory"][0]=dict(row)
        old["runs"].append(dict(run("2026-12-27",True),model="LSTM"))
        with self.assertRaises(ValueError):
            verify_temporal_successor([("Antalya",old)],snap,today)

    def test_future_label_cannot_change_origin_features(self):
        import numpy as np
        with TemporaryDirectory() as directory:
            grid=[pd.Timestamp(y,1,1)+pd.Timedelta(days=d) for y in (2020,2021) for d in range(0,361,8)]
            path=Path(directory)/"test.csv"
            f=pd.DataFrame({"date":grid,"lst":np.arange(len(grid),dtype=float),"city":"fixture"})
            f.to_csv(path,index=False)
            before=samples(path)
            day=pd.Timestamp("2021-06-02")
            f.loc[f.date>=day,"lst"]+=100
            f.to_csv(path,index=False)
            after=samples(path)
            columns=["current","lag1","past3","past6","sin","cos","seasonal"]
            chosen=(before.origin<day)&(before.date>=day)
            self.assertGreater(chosen.sum(),0)
            pd.testing.assert_frame_equal(before.loc[chosen,columns],after.loc[chosen,columns])
            self.assertTrue((before.loc[chosen,"actual"]!=after.loc[chosen,"actual"]).all())
