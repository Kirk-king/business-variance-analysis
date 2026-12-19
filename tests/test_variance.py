import unittest
from fractions import Fraction as F
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/business-variance-analysis/scripts"))
from variance import allocate, bridge, components, mix, unique, volume_price


class Analysis(unittest.TestCase):
    def test_lower_units_higher_total(self):
        inputs = dict(parts={"人工":[90,100.8],"包材":[40,43.2],"场地":[50,57.6],"配送":[70,86.4]},
                      units=[100,120], totals=[250,288])
        r = components(**inputs)
        self.assertEqual([d["change"]*100 for d in r["drivers"]], [-6,-4,-2,2])
        self.assertTrue(r["reconciled"])
        v = volume_price(inputs["units"], [r["start"], r["end"]])
        self.assertEqual([i["change"] for i in v["drivers"]], [50,-12])
        self.assertEqual(v["delta"], 38)

    def test_mix_only(self):
        r = mix({"A":{"units":[40,50],"amounts":[80,100]},
                 "B":{"units":[60,50],"amounts":[180,150]}})
        self.assertEqual([x["change"] for x in r["drivers"]], [0,F(-1,10),0,0])

    def test_entry_exit(self):
        r = mix({"A":{"units":[0,8],"amounts":[0,16]},
                 "B":{"units":[5,0],"amounts":[20,0]}})
        self.assertEqual(r["delta"],-2)
        self.assertTrue(r["reconciled"])

    def test_offsets(self):
        r = bridge(4,4,{"up":120,"down":-120})
        self.assertEqual(len(r["drivers"]),2)
        self.assertTrue(all(x["share"] is None for x in r["drivers"]))

    def test_source_mismatch(self):
        self.assertFalse(components({"A":[2,3]},totals=[4,5])["reconciled"])
        self.assertEqual(bridge(5,9,{"A":3})["residual"],1)

    def test_reallocation(self):
        a,b = [allocate(101,{"client":i,"other":19}) for i in (3,11)]
        self.assertEqual(sum(a.values()),101)
        self.assertEqual(b["client"]-a["client"],a["other"]-b["other"])

    def test_undefined(self):
        with self.assertRaises(ValueError):
            components({"A":[0,2]},units=[0,1])
        with self.assertRaises(ValueError):
            mix({"A":{"units":[0,1],"amounts":[2,2]}})
        with self.assertRaises(ValueError):
            allocate(4,{"client":-1,"other":3})
        with self.assertRaises(ValueError):
            unique([("A",1),("A",2)])

    def test_crossing_zero(self):
        r = components({"income":[40,31],"cost":[-30,-35]},totals=[10,-4])
        self.assertEqual((r["delta"],r["drivers"][-1]["level"]),(-14,-4))
