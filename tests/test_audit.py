"""Contract fixtures are synthetic and are never scientific results."""
import sys
import os
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from evaluation_cohorts import cohorts, summaries,write_reports
from provenance import new_directory


class CohortTests(unittest.TestCase):
    def fixture(self):
        return pd.DataFrame([dict(city='fixture', origin=pd.Timestamp('2026-06-18'),
                                 date=pd.Timestamp(date), h=h, model=model,
                                 actual=20., prediction=prediction, baseline=baseline)
                             for model, prediction in [('LSTM', 22.), ('XGBoost', 21.)]
                             for date, h, baseline in [('2026-06-26', 1, 19.), ('2026-07-04', 2, np.nan)]])

    def test_absent_naive_does_not_remove_real_model_targets(self):
        populations = cohorts(self.fixture())
        self.assertEqual(len(populations['common_three']), 3)
        self.assertEqual(len(populations['paired_models']), 4)
        self.assertEqual(len(populations['without_naive']), 2)
        self.assertEqual(populations['paired_models'].date.max(), pd.Timestamp('2026-07-04'))

    def test_only_identical_keys_are_paired(self):
        populations = cohorts(self.fixture().iloc[:-1])
        self.assertEqual(len(populations['paired_models']), 2)

    def test_entirely_missing_reference_still_reports_both_models(self):
        data=self.fixture();data['baseline']=np.nan
        with tempfile.TemporaryDirectory() as folder:
            populations=write_reports(data,folder)
            self.assertTrue(populations['common_three'].empty)
            self.assertEqual(len(populations['paired_models']),4)
            self.assertTrue(pd.read_csv(Path(folder)/'scores.csv').empty)

    def test_mismatched_actual_and_duplicate_keys_fail(self):
        data = self.fixture()
        data.loc[2, 'actual'] = 100
        with self.assertRaises(AssertionError):
            cohorts(data)
        with self.assertRaises(ValueError):
            cohorts(pd.concat([data, data.iloc[:1]]))

    def test_bias_and_sample_counts(self):
        scores = summaries(self.fixture(), 'fixture')
        row = scores[(scores.dimension == 'model') & (scores.model == 'LSTM')].iloc[0]
        self.assertEqual(row.bias, 2.)
        self.assertEqual(row.rmse, 2.)
        self.assertEqual(row.n, 2)

    def test_failed_output_can_be_retried_without_overwriting(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'evaluation'
            with self.assertRaises(RuntimeError):
                with new_directory(out) as staging:
                    (staging / 'partial.csv').write_text('fixture')
                    raise RuntimeError('injected test failure')
            self.assertFalse(out.exists())
            with new_directory(out) as staging:
                (staging / 'complete.txt').write_text('fixture')
            with self.assertRaises(FileExistsError):
                with new_directory(out):
                    pass
            self.assertEqual((out / 'complete.txt').read_text(), 'fixture')


class AccessAndSafetyTests(unittest.TestCase):
    def test_partial_dynamic_world_values_are_validated(self):
        from enrich_summer import validate_features,DW
        frame=pd.DataFrame([dict(id='fixture',air=20.,dew=10.,height=120.,slope=5.,**{name:np.nan for name in DW})])
        frame.loc[0,'water']=1.2
        with self.assertRaises(ValueError):validate_features(frame)
        frame.loc[0,'water']=np.inf
        with self.assertRaises(ValueError):validate_features(frame)

    def test_ee_temporal_contract_is_directly_usable(self):
        from import_ee import validate_export
        frame=pd.DataFrame([dict(city='fixture',date='2026-01-01',lst=np.nan,scope='province',source='MOD11A2.061 Terra',
                                 valid_fraction=.4,valid_pixels=4,total_pixels=10,complete_tiles=True)])
        self.assertEqual(len(validate_export(frame,'temporal')),1)
        frame['lst']=10.
        with self.assertRaises(ValueError):validate_export(frame,'temporal')

    def test_non_midnight_composite_is_rejected(self):
        from data_quality import validate
        frame=pd.DataFrame([dict(city='fixture',date='2026-01-01 12:00:00',lst=20.)])
        with self.assertRaises(ValueError):validate(frame,'uni')

    def test_publishable_families_detect_disabled_forecasts(self):
        from publish import publishable_families
        old={'runs':[dict(mode='province',model='LSTM',h=1,publishable=True)]}
        new={'runs':[dict(mode='province',model='LSTM',h=1,publishable=False)]}
        self.assertFalse(publishable_families(old)<=publishable_families(new))

    def test_pipeline_rejects_project_writes_and_path_escape(self):
        from isolated_pipeline import workspace
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with self.assertRaises(ValueError):workspace(root,root/'work','run')
            with self.assertRaises(ValueError):workspace(root/'source',root/'work','../escape')

    def test_pipeline_lock_prevents_overlap(self):
        from isolated_pipeline import run_lock
        with tempfile.TemporaryDirectory() as folder:
            lock=Path(folder)/'.task-lock'
            with run_lock(lock):
                with self.assertRaises(RuntimeError):
                    with run_lock(lock):pass
            self.assertTrue(lock.exists())
            with run_lock(lock):pass

    @unittest.skipIf(os.name == 'nt', 'Airflow candidate workspace is a Linux/WSL runtime')
    def test_pipeline_records_failure_and_accepts_retry(self):
        from isolated_pipeline import task
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'source';source.mkdir()
            for name in ['scripts','data','models','results','web']:(source/name).mkdir()
            (source/'data/base.csv').write_text('fixture')
            with patch('isolated_pipeline._status_path',return_value=Path(folder)/'status.json'):
                with patch('isolated_pipeline.report',side_effect=ValueError('injected invalid data')):
                    with self.assertRaises(ValueError):task(source,Path(folder)/'work','fixture','detect','data/base.csv',source/'data/base.csv',False)
            root=Path(folder)/'work/fixture'
            failures=list((root/'failures').glob('detect-*.json'))
            self.assertEqual(len(failures),1)
            self.assertEqual(json.loads(failures[0].read_text(encoding='utf-8'))['error_type'],'ValueError')
            self.assertFalse((root/'detect.json').exists())
            with patch('isolated_pipeline._status_path',return_value=Path(folder)/'status.json'):
                with patch('isolated_pipeline.report',return_value={'last_date':'2026-01-01'}):
                    first=task(source,Path(folder)/'work','fixture','detect','data/base.csv',source/'data/base.csv',False)
                    again=task(source,Path(folder)/'work','fixture','detect','data/base.csv',source/'data/base.csv',False)
            self.assertEqual(first,again)
            self.assertFalse(first['new_data'])
            with patch('isolated_pipeline._status_path',return_value=Path(folder)/'status.json'):
                with self.assertRaises(ValueError):task(source,Path(folder)/'work','fixture','download','data/base.csv',source/'data/base.csv',False)
            (source/'web/package.json').write_text('{}')
            with patch('isolated_pipeline._status_path',return_value=Path(folder)/'status.json'):
                with self.assertRaisesRegex(ValueError,'Run inputs changed'):
                    task(source,Path(folder)/'work','fixture','detect','data/base.csv',source/'data/base.csv',False)


if __name__ == '__main__':
    unittest.main()
