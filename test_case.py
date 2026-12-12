import json
import unittest

from case_study import ROOT, evaluate_fixture


class CaseTest(unittest.TestCase):
    def test_decision(self):
        policy = json.loads((ROOT / "case.json").read_text())
        result = evaluate_fixture(policy)
        rows = result["evidence"]
        self.assertEqual(result["metrics"]["Baseline wt. days"], 40)
        self.assertEqual(result["metrics"]["Optimal wt. days"], 6)
        policy["weekly_capacity"] = 2
        self.assertEqual(evaluate_fixture(policy)["metrics"]["Optimal wt. days"], 0)
