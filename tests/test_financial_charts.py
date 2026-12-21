import json
import os
import sys
import unittest
from decimal import Decimal
from importlib.util import find_spec
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/personal-data-analysis/scripts"))
from financial_charts import calculate, dupont, number, sankey, unique_keys

KAI = Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts/simkai.ttf"


class ChartChecks(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((ROOT / "examples/financial.json").read_text(encoding="utf-8"))

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"costs":{"A":1,"A":2}}', object_pairs_hook=unique_keys)

    def test_rounding(self):
        self.assertEqual(number(Decimal(1000)), "1,000")
        self.assertNotEqual(number(Decimal("0.0001")), "0")

    def test_category_limit(self):
        with self.assertRaisesRegex(ValueError, "12"):
            sankey(dict(self.raw, costs={str(i): 1 for i in range(13)}), None)

    @unittest.skipUnless(KAI.exists() and find_spec("PIL") and find_spec("fontTools"),
                         "Requires KaiTi and drawing dependencies")
    def test_render(self):
        with self.assertRaisesRegex(ValueError, "楷体"):
            dupont(calculate(self.raw, "dupont"), ROOT / "missing.ttf")
        self.assertEqual(dupont(calculate(self.raw, "dupont"), KAI).size, (3360, 1800))
        zero = dict(self.raw, expenses=0, tax=0, net_profit=0, costs={"人工": 1000})
        self.assertEqual(sankey(calculate(zero, "sankey"), KAI).width, 3360)
        many = dict(self.raw, revenues={f"业务{i}": 100 for i in range(10)})
        self.assertGreater(sankey(calculate(many, "sankey"), KAI).height, 3000)
