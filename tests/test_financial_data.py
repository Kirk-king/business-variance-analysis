import json
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/personal-data-analysis/scripts"))
from financial_data import calculate


class FinancialData(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/financial.json").read_text(encoding="utf-8"))

    def test_dupont(self):
        result = calculate(self.data, "dupont")
        self.assertEqual(result["margin"], Decimal("0.12"))
        self.assertEqual(result["turnover"], Decimal("1.25"))
        self.assertEqual(result["multiplier"], Decimal("2"))
        self.assertEqual(result["roe"], Decimal("0.30"))
        self.assertEqual(result["margin"] * result["turnover"] * result["multiplier"],
                         result["roe"])

    def test_sankey(self):
        result = calculate(self.data, "sankey")
        self.assertEqual((result["total_cost"], result["gross"], result["pretax"]),
                         (700, 300, 160))
        self.assertEqual(result["pretax"] - result["tax"], result["net_profit"])
        for key in ("revenues", "costs"):
            self.assertTrue(all(isinstance(v, Decimal) for v in result[key].values()))
        for key in ("revenue", "net_profit", "expenses", "tax", "gross", "pretax", "total_cost"):
            self.assertIsInstance(result[key], Decimal)

    def test_independent_inputs_and_losses(self):
        data = dict(source="模拟数据", period="示例年度", unit="元", revenue=10, net_profit=-1)
        result = calculate(dict(data, avg_assets=20, avg_equity=10), "dupont")
        self.assertEqual(result["roe"], Decimal("-0.1"))
        flows = dict(data, revenues={"业务": 10}, costs={"人工": 11}, expenses=0, tax=0)
        with self.assertRaisesRegex(ValueError, "瀑布图"):
            calculate(flows, "sankey")
        result = calculate(dict(flows, net_profit=0, costs={"人工": 10}), "sankey")
        self.assertEqual(result["pretax"], 0)

    def test_exact_flows(self):
        data = dict(self.data, revenues={"甲": 0.1, "乙": 0.2}, revenue=0.3,
                    costs={"人工": "0.1"}, expenses=0, tax=0, net_profit=0.2)
        self.assertEqual(calculate(data, "sankey")["gross"], Decimal("0.2"))
        for change in (dict(revenue=0.31), dict(net_profit="0.20000001"),
                       dict(costs={"人工": 0.4})):
            with self.assertRaises(ValueError):
                calculate({**data, **change}, "sankey")

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            calculate(self.data, "invalid")
        for kind, keys in (("dupont", ["avg_assets", "avg_equity"]),
                           ("sankey", ["revenues", "costs", "expenses", "tax"])):
            for key in keys + ["source", "period", "unit", "revenue", "net_profit"]:
                with self.subTest(kind=kind, key=key), self.assertRaises(ValueError):
                    calculate({k: v for k, v in self.data.items() if k != key}, kind)
        for change in (dict(source=" "), dict(period=1), dict(unit=None),
                       dict(avg_assets=0), dict(avg_equity=-1), dict(revenue=0),
                       dict(net_profit=True), dict(avg_assets="NaN"), dict(revenue=float("inf"))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                calculate({**self.data, **change}, "dupont")
        for change in (dict(revenues={}), dict(costs=[]), dict(revenues={" ": 1000}),
                       dict(costs={"甲": 500, "甲 ": 200}), dict(costs={"甲": -1, "乙": 701}),
                       dict(expenses=-1, tax=181), dict(expenses=181, tax=-1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                calculate({**self.data, **change}, "sankey")
