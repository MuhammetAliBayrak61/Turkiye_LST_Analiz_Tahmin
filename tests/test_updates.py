import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from check_environment import check
from score_temporal import summarize

class UpdateTests(unittest.TestCase):
    def test_modis_change_detection_returns_exact_new_dates(self):
        from pipeline import plan
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/"baseline.csv"
            pd.DataFrame({"date":["2025-12-27"]}).to_csv(source,index=False)
            inventory=[{"properties":{"start_datetime":date+"T00:00:00Z"}} for date in ["2026-01-01","2026-01-09"]]
            summary={"last_date":"2025-12-27","sha256":"a"*64}
            with patch("pipeline.report",return_value=summary), patch("pipeline.source_inventory",return_value=inventory):
                result=plan(source)
            self.assertTrue(result["new_data"])
            self.assertEqual(result["new_dates"],["2026-01-01","2026-01-09"])
            self.assertEqual(result["new_period_count"],2)
            self.assertRegex(result["inventory_sha256"],r"^[a-f0-9]{64}$")

    def test_modis_change_detection_stops_on_historical_gap(self):
        from pipeline import plan
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/"baseline.csv"
            pd.DataFrame({"date":["2026-01-01","2026-01-17"]}).to_csv(source,index=False)
            inventory=[{"properties":{"start_datetime":"2026-01-09T00:00:00Z"}}]
            summary={"last_date":"2026-01-17","sha256":"b"*64}
            with patch("pipeline.report",return_value=summary), patch("pipeline.source_inventory",return_value=inventory):
                with self.assertRaisesRegex(RuntimeError,"explicit backfill"):
                    plan(source)

    def test_update_lock_is_released_when_task_raises(self):
        from isolated_pipeline import run_lock
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"pipeline.lock"
            with self.assertRaisesRegex(RuntimeError,"stop"):
                with run_lock(path):
                    raise RuntimeError("stop")
            with run_lock(path):
                self.assertTrue(path.is_file())

    def test_status_update_preserves_last_successful_candidate(self):
        from update_status import complete, fail, start
        with tempfile.TemporaryDirectory() as folder:
            status=Path(folder)/"status.json"
            candidate={"release_id":"candidate-1","last_observation_date":"2026-01-01"}
            start(status,"run-1","prepare")
            complete(status,"run-1","prepare",candidate=candidate,state="candidate_ready")
            start(status,"run-2","detect")
            fail(status,"run-2","detect","TimeoutError")
            saved=json.loads(status.read_text(encoding="utf-8"))
            self.assertEqual(saved["state"],"failed")
            self.assertEqual(saved["last_successful_candidate"],candidate)
            self.assertEqual(saved["failure"]["error_type"],"TimeoutError")

    def test_persistent_candidate_checkpoint_is_verified_before_reuse(self):
        from isolated_pipeline import _resolve_baseline, _checkpoint_path
        from provenance import atomic_json
        from registry import sha256
        from data_quality import report
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=Path.cwd(); work=root/'work'; work.mkdir()
            data=work/'run-1'/'incoming'/'data.csv'; data.parent.mkdir(parents=True)
            data.write_bytes((source/'data/province-modis.csv').read_bytes())
            summary=report(data)
            atomic_json(_checkpoint_path(work),dict(data_path=str(data),data_sha256=sha256(data),last_observation_date=summary['last_date']))
            run=root/'run-2'; run.mkdir()
            selected=_resolve_baseline(source,work,'data/province-modis.csv',run)
            self.assertEqual(selected,data.resolve())
            data.write_text('tampered',encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError,'checksum failed'):
                _resolve_baseline(source,work,'data/province-modis.csv',run)

    def test_supplied_candidate_keeps_verified_earth_engine_receipt(self):
        from isolated_pipeline import _copy_supplied_candidate
        from registry import sha256
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source=root/'candidate.csv'
            destination=root/'incoming'/'data.csv'
            destination.parent.mkdir()
            source.write_text('city,date,lst\nTest,2026-01-01,1.0\n',encoding='utf-8')
            receipt=Path(str(source)+'.source.json')
            receipt.write_text(json.dumps({'candidate_sha256':sha256(source),'collection':'MODIS/061/MOD11A2'}),encoding='utf-8')
            _copy_supplied_candidate(source,destination)
            copied=Path(str(destination)+'.source.json')
            self.assertEqual(sha256(destination),sha256(source))
            self.assertEqual(json.loads(copied.read_text(encoding='utf-8'))['candidate_sha256'],sha256(source))
            receipt.write_text(json.dumps({'candidate_sha256':'0'*64}),encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError,'checksum does not match'):
                _copy_supplied_candidate(source,root/'incoming'/'rejected.csv')

    def test_windows_isolated_workspace_uses_private_copies_without_symlink_privilege(self):
        import isolated_pipeline
        if os.name!='nt': self.skipTest('Windows-only workspace copy fallback')
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/'source'; work=root/'work'
            for name in ['scripts','data','models','results','web/src']:
                (source/name).mkdir(parents=True,exist_ok=True)
            (source/'scripts'/'marker.py').write_text('value=1\n',encoding='utf-8')
            (source/'data'/'marker.csv').write_text('value\n1\n',encoding='utf-8')
            (source/'models'/'marker.json').write_text('{}',encoding='utf-8')
            (source/'results'/'marker.json').write_text('{}',encoding='utf-8')
            spatial=source/'results'/'spatial-experiments'/'current-id'
            spatial.mkdir(parents=True)
            (spatial/'package-manifest.json').write_text('{}',encoding='utf-8')
            (source/'results'/'spatial-experiment-current.json').write_text(
                json.dumps({'experiment_id':'current-id'}),encoding='utf-8')
            scratch=source/'results'/'audit-not-required'
            scratch.mkdir()
            (scratch/'large-unused.bin').write_bytes(b'x')
            (source/'web'/'index.html').write_text('<main/>',encoding='utf-8')
            (source/'web'/'src'/'App.tsx').write_text('export {}',encoding='utf-8')
            (source/'requirements.txt').write_text('pandas==2.0.0\n',encoding='utf-8')
            run=isolated_pipeline.workspace(source,work,'unit-copy-test')
            self.assertEqual((run/'scripts'/'marker.py').read_text(encoding='utf-8'),'value=1\n')
            self.assertFalse((run/'scripts').is_symlink())
            self.assertEqual((run/'results'/'marker.json').read_text(encoding='utf-8'),'{}')
            self.assertTrue((run/'results'/'spatial-experiments'/'current-id'/'package-manifest.json').is_file())
            self.assertFalse((run/'results'/'audit-not-required').exists())
            self.assertEqual((run/'requirements.txt').read_text(encoding='utf-8'),'pandas==2.0.0\n')

    def test_atomic_scene_cache_is_reused_only_after_hash_validation(self):
        import province_archive
        from registry import sha256
        with tempfile.TemporaryDirectory() as folder:
            cache=Path(folder)
            scene="MOD11A2.A2026001.h19v04.061.2026002012345"
            scene_dir=cache/"scenes"/scene
            scene_dir.mkdir(parents=True)
            aggregate=scene_dir/"aggregate.csv"
            aggregate.write_text("city,date,pixels,valid_pixels,total_c,tile\n",encoding="utf-8")
            sidecar=scene_dir/"source.json"
            sidecar.write_text(json.dumps({"scene_id":scene,"aggregate_sha256":sha256(aggregate),"raw_sha256":{"LST":"a"*64,"QC":"b"*64}}),encoding="utf-8")
            with patch("province_archive.CACHE",cache):
                self.assertEqual(province_archive.process({"id":scene},"unused-token"),aggregate)
                aggregate.write_text("corrupted",encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError,"checksum failed"):
                    province_archive.process({"id":scene},"unused-token")

    def test_environment_reports_incompatible_initializer_version(self):
        from importlib.metadata import version as real_version
        def version(name):
            return "3.0.0" if name=="keras" else real_version(name)
        with patch("check_environment.version",side_effect=version):
            with self.assertRaisesRegex(RuntimeError,"keras: beklenen"):
                check()

    def test_paired_features_use_identical_observations(self):
        with tempfile.TemporaryDirectory() as folder:
            summarize(["common","multi"],Path(folder)/"scores.csv")
            data=pd.read_csv(Path(folder)/"scores.csv")
            self.assertEqual(set(data.h),{1,2,3,4})
            self.assertEqual(set(data.season.dropna()),{"Kış","İlkbahar","Yaz","Sonbahar"})

    def test_saved_common_model(self):
        from predict import forecast
        actual=forecast("data/modis-multi.csv","common")
        expected=pd.read_csv("results/future-common.csv")
        actual["date"]=actual.date.astype(str)
        joined=expected.merge(actual,on=["city","date","model","h"],validate="one_to_one")
        self.assertEqual(len(joined),len(expected))
        np.testing.assert_allclose(joined.prediction_x,joined.prediction_y,atol=.0001)

    def test_summer_holdout_is_disjoint(self):
        data=pd.read_csv("data/summer.csv",parse_dates=["date"])
        for city in data.city.unique():
            train=data[(data.city!=city)&(data.date.dt.year<=2023)]
            test=data[(data.city==city)&(data.date.dt.year>=2024)]
            self.assertGreater(len(test.dropna()),0)
            self.assertLess(train.date.max(),test.date.min())
            self.assertTrue(set(train.city).isdisjoint(test.city))

    def test_new_forecasts_have_version_and_quality(self):
        for path in Path("results").glob("latest-*.csv"):
            df=pd.read_csv(path)
            self.assertTrue(df.version.str.fullmatch("[a-f0-9]{64}").all())
            approved=df[df.publishable]
            self.assertTrue((approved.recent_n>=4).all())
            self.assertTrue((approved.n>=12).all())
            self.assertTrue(approved.prediction.between(-50,85).all())

    def test_past_target_forecasts_are_archived_and_never_publishable(self):
        from update_forecasts import publication_state

        frame=pd.DataFrame({
            "date":["2026-12-05","2026-12-06","2026-12-07"],
            "recent_n":[8,8,8],"n":[20,20,20],"prediction":[10.0,11.0,12.0],
        })
        publishable, archived=publication_state(frame,as_of="2026-12-06")
        self.assertEqual(publishable.tolist(),[False,True,True])
        self.assertEqual(archived.tolist(),[True,False,False])
    def test_province_observation_quality(self):
        df=pd.read_csv("data/province-modis.csv")
        self.assertEqual(df.city.nunique(),81)
        self.assertFalse(df.duplicated(["city","date"]).any())
        self.assertTrue((df.valid_pixels<=df.total_pixels).all())
        np.testing.assert_allclose(df.valid_fraction,df.valid_pixels/df.total_pixels)
        insufficient=(df.valid_fraction<.5)|(~df.complete_tiles)
        self.assertTrue(df.loc[insufficient,"lst"].isna().all())

    def test_province_models_reload(self):
        from predict import forecast
        actual=forecast("data/province-modis.csv","province")
        actual["date"]=actual.date.astype(str)
        expected=pd.read_csv("results/future-province.csv")
        joined=expected.merge(actual,on=["city","date","model","h"],validate="one_to_one")
        self.assertEqual(len(joined),len(expected))
        np.testing.assert_allclose(joined.prediction_x,joined.prediction_y,atol=.0001)

if __name__=="__main__":unittest.main()
