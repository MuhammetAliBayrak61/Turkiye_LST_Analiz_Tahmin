import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from province_archive import qc_mask
from enrich_summer import validate_features,DW,utm_crs,common_abcd_report,select_scene_rows,normalize_gee_features,require_scene_coverage
from spatial_validation import blocks,splits,assign_validation_blocks

class ValidationTests(unittest.TestCase):
    def test_utm_crs_uses_valid_north_and_south_epsg_codes(self):
        self.assertEqual(utm_crs(28.97,41.0),"EPSG:32635")
        self.assertEqual(utm_crs(30.0,36.0),"EPSG:32636")
        self.assertEqual(utm_crs(-70.0,-20.0),"EPSG:32719")
    def test_modis_qc_bits_and_temperature_range(self):
        raw=np.array([15000,15000,15000,15000,7500,25000])
        quality=np.array([0,1,3,128,0,0],dtype=np.uint8)
        np.testing.assert_equal(qc_mask(raw,quality),[True,True,False,False,False,False])
    def test_dynamic_world_requires_probability_mass(self):
        frame=pd.DataFrame([{**{x:1/9 for x in DW},'id':'synthetic-test','air':20.,'dew':10.,'height':120.,'slope':5.}])
        self.assertEqual(validate_features(frame)['complete'],1)
        frame.loc[0,DW[0]]=2
        with self.assertRaisesRegex(ValueError,'olasılık'):validate_features(frame)
    def test_era5_kelvin_or_wrong_dewpoint_rejected(self):
        frame=pd.DataFrame([{**{x:1/9 for x in DW},'id':'synthetic-test','air':293.,'dew':280.,'height':120.,'slope':5.}])
        with self.assertRaisesRegex(ValueError,'ERA5'):validate_features(frame)
        frame.loc[0,['air','dew']]=[20,24]
        with self.assertRaisesRegex(ValueError,'ERA5'):validate_features(frame)
    def test_srtm_height_and_slope_ranges(self):
        frame=pd.DataFrame([{**{x:1/9 for x in DW},'id':'synthetic-test','air':20.,'dew':10.,'height':120.,'slope':5.}])
        self.assertEqual(validate_features(frame)['complete'],1)
        frame.loc[0,'slope']=91
        with self.assertRaisesRegex(ValueError,'SRTM'):validate_features(frame)
        frame.loc[0,'slope']=5;frame.loc[0,'height']=10000
        with self.assertRaisesRegex(ValueError,'SRTM'):validate_features(frame)
    def test_missing_features_reported_not_imputed(self):
        frame=pd.DataFrame([{**{x:np.nan for x in DW},'id':'synthetic-test','air':20.,'dew':10.,'height':np.nan,'slope':np.nan}])
        result=validate_features(frame)
        self.assertEqual(result['complete'],0)
        self.assertEqual(result['missing_fraction']['water'],1)
    def test_masked_gee_weather_columns_are_nan_not_fabricated(self):
        properties={'id':'synthetic-test',**{x:1/9 for x in DW},'height':68.,'slope':2.}
        frame=normalize_gee_features([{'properties':properties}])
        self.assertTrue(frame[['air','dew']].isna().all().all())
        result=validate_features(frame)
        self.assertEqual(result['complete'],0)
        self.assertEqual(result['missing_fraction']['air'],1)
        self.assertEqual(result['missing_fraction']['dew'],1)
    def test_zero_complete_scene_requires_explicit_evidence_flag(self):
        report={'complete':0}
        with self.assertRaisesRegex(ValueError,'Tam C/D'):
            require_scene_coverage(report)
        require_scene_coverage(report,allow_no_complete_observations=True)
    def test_inner_folds_keep_repeated_sites_together(self):
        df=pd.read_csv('data/summer.csv')
        for city in df.city.unique():
            train=df[(df.city!=city)&(pd.to_datetime(df.date).dt.year<=2023)]
            for a,b in splits(train):
                self.assertTrue(set(blocks(train.iloc[a])).isdisjoint(blocks(train.iloc[b])))
                self.assertNotIn(city,set(train.iloc[a].city)|set(train.iloc[b].city))
    def test_inner_folds_keep_shared_era5_pixels_and_sites_together(self):
        frame=pd.DataFrame({
            'city':['Antalya']*6,
            'site':['s1','s1','s2','s3','s4','s4'],
            'era5_cell_id':['c1','c2','c2','c3','c4','c5'],
        })
        prepared=assign_validation_blocks(frame)
        labels=blocks(prepared)
        self.assertEqual(labels.iloc[0],labels.iloc[1])
        self.assertEqual(labels.iloc[1],labels.iloc[2])
        self.assertEqual(labels.iloc[4],labels.iloc[5])
        self.assertEqual(labels.nunique(),3)
        for a,b in splits(prepared):
            self.assertTrue(set(labels.iloc[a]).isdisjoint(labels.iloc[b]))
    def test_spatial_tuning_is_skipped_with_only_two_independent_blocks(self):
        from spatial_validation import select
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import Ridge
        frame=pd.DataFrame({'city':['A']*4,'site':['s1','s1','s2','s2'],
            'era5_cell_id':['c1','c1','c2','c2'],'x':[0.,1.,2.,3.],'lst':[10.,11.,12.,13.]})
        model=make_pipeline(StandardScaler(),Ridge(alpha=10))
        selected,rows=select(model,'Ridge',frame,['x'],'A','D')
        self.assertIs(selected,model)
        self.assertEqual(rows[0]['selection_status'],'skipped_insufficient_independent_blocks')
        self.assertEqual(rows[0]['independent_blocks'],2)
    def test_spatial_feature_groups_are_cumulative_and_require_srtm(self):
        from spatial_research import feature_groups,DW
        columns=['ndvi','ndbi','height','slope',*DW,'air','dew']
        groups=feature_groups(columns,require_all=True)
        self.assertEqual(groups['A'],['ndvi','ndbi'])
        self.assertEqual(groups['B'],['ndvi','ndbi','height','slope'])
        self.assertEqual(groups['C'],groups['B']+DW)
        self.assertEqual(groups['D'],groups['C']+['air','dew'])
        with self.assertRaisesRegex(ValueError,'SRTM'):
            feature_groups(['ndvi','ndbi',*DW,'air','dew'],require_all=True)
    def test_scene_filters_select_an_exact_batch_scene(self):
        frame=pd.DataFrame({
            "city":["Antalya","Antalya","Erzurum","Erzurum"],
            "site":["elmali","elmali","merkez","merkez"],
            "date":["2018-06-28","2018-06-28","2018-08-21","2018-08-21"],
            "sentinel_date":["2018-06-29","2018-06-29","2018-08-21","2018-08-21"],
            "cell":[0,1,0,1],
        })
        selected=select_scene_rows(frame,"Erzurum","2018-08-21","merkez","2018-08-21")
        self.assertEqual(selected.cell.tolist(),[0,1])
        self.assertEqual(len(frame),4)
        with self.assertRaisesRegex(ValueError,"kaynak hücre yok"):
            select_scene_rows(frame,"Antalya","2018-06-28","beykoz","2018-06-29")

    def test_abcd_comparison_uses_one_complete_case_sample_without_imputation(self):
        from spatial_research import common_complete_cases,feature_groups
        rows=[]
        columns=["ndvi","ndbi","height","slope",*DW,"air","dew"]
        for key in ["all-valid","missing-DW","missing-NDVI","missing-LST"]:
            row={name:1.0 for name in columns}
            row.update(id=key,city="Antalya",date="2024-06-01",lat=36.7,lon=30.0,lst=25.0)
            rows.append(row)
        rows[1]["water"]=np.nan
        rows[2]["ndvi"]=np.nan
        rows[3]["lst"]=np.nan
        frame=pd.DataFrame(rows)
        groups=feature_groups(frame.columns,require_all=True)
        cohort,fields,required=common_complete_cases(frame,groups)
        self.assertEqual(cohort.id.tolist(),["all-valid"])
        self.assertEqual(len(set(cohort.id)),len(cohort))
        self.assertEqual(set(fields),set(columns))
        self.assertTrue(cohort[required].notna().all().all())
        for features in groups.values():
            self.assertTrue(cohort[features].notna().all().all())
        self.assertTrue(frame.loc[1,"water"]!=frame.loc[1,"water"])

    def test_abcd_audit_counts_target_and_predictors_separately(self):
        columns=["ndvi","ndbi","height","slope",*DW,"air","dew"]
        rows=[]
        for key in range(3):
            row={name:1.0 for name in columns}
            row.update(city="pilot",lst=25.0)
            rows.append(row)
        rows[1]["water"]=np.nan
        rows[2]["lst"]=np.nan
        audit=common_abcd_report(pd.DataFrame(rows))
        self.assertEqual(audit["target_landsat_rows"],2)
        self.assertEqual(audit["all_abcd_predictors_rows"],2)
        self.assertEqual(audit["common_abcd_observation_rows"],1)
        self.assertEqual(audit["common_abcd_cohort_by_city"]["pilot"]["dynamic_world_incomplete_rows"],1)

    def test_spatial_bootstrap_pairs_groups_by_site(self):
        from spatial_research import paired_block_bootstrap
        rows=[]
        for site in range(3):
            for day in range(2):
                actual=20.+site+day
                for group,error in [('A',1.),('B',.8),('C',.5),('D',.2)]:
                    rows.append(dict(city='fixture',model='XGBoost',group=group,block=f'site-{site}',
                                     date=f'2024-06-{10+day:02d}',lat=float(site),lon=float(day),lst=actual,pred=actual+error))
        first=paired_block_bootstrap(pd.DataFrame(rows),n_resamples=200,seed=42)
        second=paired_block_bootstrap(pd.DataFrame(rows),n_resamples=200,seed=42)
        self.assertEqual(len(first),3)
        self.assertTrue((first.rmse_delta<0).all())
        self.assertTrue(first.limited_clusters.all())
        pd.testing.assert_frame_equal(first,second)
    def test_spatial_xgboost_artifact_uses_portable_json_and_roundtrips(self):
        from tempfile import TemporaryDirectory
        from xgboost import XGBRegressor
        from spatial_research import save_model_artifact
        features=pd.DataFrame({'ndvi':[.1,.2,.3,.4,.5,.6],'ndbi':[.5,.4,.3,.2,.1,0.]})
        target=np.array([15.,17.,19.,21.,23.,25.])
        model=XGBRegressor(n_estimators=5,max_depth=2,n_jobs=1,random_state=42).fit(features,target)
        expected=model.predict(features)
        with TemporaryDirectory() as folder:
            artifact,restored,artifact_format=save_model_artifact(model,'XGBoost',Path(folder)/'candidate.joblib')
            self.assertEqual(artifact.suffix,'.json')
            self.assertEqual(artifact_format,'xgboost-json')
            self.assertTrue(artifact.is_file())
            np.testing.assert_allclose(expected,restored.predict(features),rtol=1e-6,atol=1e-6)
    def test_no_new_data_short_circuits(self):
        from pipeline import plan
        with patch('pipeline.source_inventory',return_value=[{'properties':{'start_datetime':'2025-12-27'}}]):
            self.assertFalse(plan('data/province-modis.csv')['new_data'])
    def test_archive_outputs_unchanged_by_2026_candidate(self):
        old=pd.read_csv('data/province-modis.csv');new=pd.read_csv('results/revision/incoming/province-modis-2026.csv')
        prior=new[new.date<='2025-12-31']
        pd.testing.assert_frame_equal(old.sort_values(['city','date']).reset_index(drop=True),prior[old.columns].sort_values(['city','date']).reset_index(drop=True),check_exact=False,atol=1e-9,rtol=1e-9)
if __name__=='__main__':unittest.main()
