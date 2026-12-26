import json, unittest
from pathlib import Path
import duckdb, numpy as np, pandas as pd
from bikeflow.experiment import ROOT, Models, transform, busy_ids
class SQL(unittest.TestCase):
    def test_validity_conservation_zeros_exclusive_end_and_duplicate(self):
        values=[
          ("a","JC001","One","2024-01-01 00:12","40.7","-74.02"),
          ("a","JC001","One","2024-01-01 00:12","40.7","-74.02"),
          ("b","HB102","Two","2024-01-01 01:11","40.7","-74.02"),
          ("c","other","X","2024-01-01 00:00",None,None),
          ("d","JC001","One","2024-01-01 03:00",None,None),
          ("e","JC001","One","bad",None,None),("","JC001","One","2024-01-01 00:00",None,None)]
        df=pd.DataFrame(values,columns="ride_id start_station_id start_station_name started_at start_lat start_lng".split());c=duckdb.connect()
        try:
            c.register("trips",df); g,n=transform(c,pd.Timestamp("2024-01-01"),pd.Timestamp("2024-01-01 03:00"))
            self.assertEqual(n,2); self.assertEqual(len(g),6); self.assertEqual(sum(g.y==0),4);self.assertEqual(n,g.y.sum())
            self.assertEqual(len(g.drop_duplicates(["station","ts"])),len(g))
        finally:c.close()
class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        df=pd.DataFrame({"ts":pd.date_range("2024-01-01",periods=336,freq="h")})
        cls.tr=pd.concat([df.assign(station=s,y=(df.ts.dt.hour%4+k)) for s,k in [("a",4),("b",0)]],ignore_index=True)
        cls.m=Models().fit(cls.tr)
    def test_lookup_and_positive(self):
        q=self.tr.head(5);base,pred=self.m.predict(q)
        np.testing.assert_allclose(base,q.y);self.assertTrue(np.all((pred>=0)&np.isfinite(pred)))
    def test_unseen_station_fallback(self):
        b,p=self.m.predict(self.tr.head(1).assign(station="unknown"));self.assertAlmostEqual(b[0],self.tr.y.mean());self.assertTrue(np.isfinite(p[0]))
    def test_label_independence(self):
        rows=self.tr.iloc[-3:].copy()
        before=self.m.predict(rows);rows["y"]=1000000
        for a,b in zip(before,self.m.predict(rows)):np.testing.assert_allclose(a,b)
    def test_busy_cohort(self):
        self.assertEqual(busy_ids(self.tr),["a"])
class PublishedAnalysis(unittest.TestCase):
    def test_metrics_consistency(self):
        d=json.loads((ROOT/"results/metrics.json").read_text())
        self.assertEqual(d["valid_trips"],d["panel_departures"]);self.assertLess(d["zero_station_hours"],d["panel_rows"])
        self.assertEqual(d["overall"]["n"],d["stations"]*168);self.assertEqual(d["busy"]["n"],len(d["busy_stations"])*168)
    def test_offline_data_is_fictional_complete_and_nonnegative(self):
        d=json.loads((ROOT/"web/atlas.json").read_text());self.assertEqual(d["mode"],"synthetic")
        for s in d["stations"]:
            self.assertTrue(s["id"].startswith("SIM-"));self.assertEqual(len(s["p"]),168);self.assertGreaterEqual(min(s["p"]),0)
    def test_vendor_and_boundaries(self):
        self.assertTrue((ROOT/"web/vendor/LEAFLET-LICENSE.txt").is_file());self.assertGreater(len(json.loads((ROOT/"web/water.geojson").read_text())["features"]),0)
if __name__=="__main__":unittest.main()
