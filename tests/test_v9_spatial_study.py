import unittest
import numpy as np
import pandas as pd

from scripts.v9_spatial_study import DW, derive_features, feature_sets, parameter_grid


def sample_frame():
    row = {name: 0.0 for name in DW}
    row.update({"water": 0.05, "trees": 0.55, "built": 0.40,
                "ndvi": 0.35, "ndbi": 0.02, "height": 100.0, "slope": 2.0,
                "air": 20.0, "dew": 10.0, "date": "2024-06-21"})
    return pd.DataFrame([row])


class V9SpatialFeatureTests(unittest.TestCase):
    def test_dynamic_world_dominant_class_is_one_hot_argmax_and_entropy_is_finite(self):
        result = derive_features(sample_frame())
        active = [name for name in result if name.startswith("dw_dominant_") and result.loc[0, name] == 1]
        self.assertEqual(active, ["dw_dominant_trees"])
        self.assertAlmostEqual(result.loc[0, "dw_max_probability"], 0.55)
        self.assertTrue(np.isfinite(result.loc[0, "dw_entropy_nats"]))
        self.assertGreater(result.loc[0, "dw_entropy_nats"], 0)


    def test_daily_mean_humidity_transforms_are_derived_without_fabricating_observations(self):
        result = derive_features(sample_frame())
        self.assertAlmostEqual(result.loc[0, "dewpoint_depression_c"], 10.0)
        self.assertGreater(result.loc[0, "rh_estimated_from_daily_means_pct"], 0)
        self.assertLess(result.loc[0, "rh_estimated_from_daily_means_pct"], 100)
        self.assertGreater(result.loc[0, "vpd_estimated_from_daily_means_kpa"], 0)


    def test_invalid_or_missing_dynamic_world_values_are_not_imputed(self):
        frame = sample_frame()
        frame.loc[0, "trees"] = np.nan
        with self.assertRaisesRegex(ValueError, r"finite and in \[0,1\]"):
            derive_features(frame)


    def test_research_feature_groups_keep_current_c_and_d_controls(self):
        groups = feature_sets()
        self.assertEqual(groups["C-probability-control"][1], ["ndvi", "ndbi", "height", "slope", *DW])
        self.assertEqual(groups["D-direct-weather-control"][1], ["ndvi", "ndbi", "height", "slope", *DW, "air", "dew"])
        self.assertEqual(groups["C-dominant-plus-entropy"][0], "C")
        self.assertEqual(groups["D-relative-humidity-encoding"][0], "D")


    def test_v9_grid_is_small_and_predeclared(self):
        self.assertEqual(len(parameter_grid("Ridge")), 3)
        self.assertEqual(len(parameter_grid("XGBoost")), 8)


if __name__ == "__main__":
    unittest.main()
