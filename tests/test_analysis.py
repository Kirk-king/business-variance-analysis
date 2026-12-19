import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/personal-data-analysis/scripts"))
import analyze as a


class AnalysisQuestions(unittest.TestCase):
    def test_risk_and_impact(self):
        result = a.risk({"A": dict(total=20, events=6, pending=5),
                         "B": dict(total=100, events=9)})
        self.assertAlmostEqual(result["rate"], 15 / 115)
        self.assertEqual(result["groups"]["A"]["rate"], 0.4)
        self.assertEqual(result["groups"]["B"]["event_share"], 0.6)
        self.assertIsNone(a.risk({"C": dict(total=3, events=0, pending=3)})["rate"])
        with self.assertRaises(ValueError):
            a.risk({"D": dict(total=3, events=2, pending=2)})

    def test_peak_depends_on_order(self):
        events = [["am","in",50],["pm","out",40]]
        first = a.capacity(70,100,events,80)
        last = a.capacity(70,100,events[::-1],80)
        self.assertEqual((first["peak"], first["end"], first["steps"][0]["unmet"]), (100,60,20))
        self.assertEqual((last["peak"],last["end"],last["beyond_warning"]), (80,80,0))

    def test_distinguish_null_and_zero(self):
        self.assertEqual(a.profile([0,None,4])["median"],2)
        self.assertEqual(a.profile([0,0,0,0,100])["outside_iqr"],1)
        self.assertIsNone(a.pareto({"a":0})[0]["share"])
        self.assertAlmostEqual(a.pareto({"a":1,"b":3})[0]["share"],0.75)

    def test_cohort(self):
        flow = a.funnel([["view",100],["activate",30],["return",10]])
        self.assertEqual(flow["conversion"],0.1)
        self.assertAlmostEqual(flow["steps"][1]["loss_rate"],2/3)
        with self.assertRaises(ValueError):
            a.funnel([["open",5],["buy",7]])

    def test_seasonal_baseline(self):
        forecast = a.trend([5,10,6,8,5,9],2)
        self.assertEqual((forecast["next_baseline"],forecast["mae"]),(5,1.25))
        with self.assertRaises(ValueError):
            a.trend([1,2,3],2)

    def test_pair_coverage(self):
        r = a.relation([[3,8],[1,4],[None,1],[2,6]])
        self.assertEqual((r["matched"], r["omitted"]), (3,1))
        self.assertAlmostEqual(r["pearson"],1)
        self.assertIsNone(a.relation([[2,1],[2,3],[2,1]])["pearson"])
