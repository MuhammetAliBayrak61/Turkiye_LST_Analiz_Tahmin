import unittest

import pandas as pd

from snapshot import spatial_cell_records


class SpatialCellSnapshotTests(unittest.TestCase):
    def test_masked_landsat_cells_and_grid_indices_are_preserved(self):
        frame=pd.DataFrame([
            {"date":"2023-08-29","sentinel_date":"2023-08-29","lat":36.9146550069,"lon":30.6656428001,
             "row":0,"col":0,"lst":None,"ndvi":0.24,"ndbi":-0.01,"thermal_fraction":0.0,
             "optical_fraction":1.0,"landsat_scene":"LC08_test","sentinel_scene":"S2_test","height":73.1,"slope":4.8},
            {"date":"2023-08-29","sentinel_date":"2023-08-29","lat":36.9147211192,"lon":30.6690079358,
             "row":0,"col":1,"lst":41.25,"ndvi":0.18,"ndbi":0.03,"thermal_fraction":1.0,
             "optical_fraction":1.0,"landsat_scene":"LC08_test","sentinel_scene":"S2_test","height":74.3,"slope":2.9},
        ])
        records=spatial_cell_records(frame)
        self.assertEqual(len(records),2)
        self.assertEqual([(r["row"],r["col"]) for r in records],[(0,0),(0,1)])
        self.assertIsNone(records[0]["lst"])
        self.assertEqual(records[0]["thermal_fraction"],0.0)
        self.assertAlmostEqual(records[0]["lat"],36.9146550069,places=8)
        self.assertEqual(records[1]["lst"],41.25)


if __name__=="__main__":
    unittest.main()
