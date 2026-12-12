import unittest
import json
from pathlib import Path

import analysis_engine as engine
from benchmark import report, run
from studio import NOW


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run(dict(as_of=NOW.isoformat(), **engine.demo()))

    def test_published_results(self):
        fixture = Path(__file__).with_name("metrics.json")
        self.assertEqual(self.result["metrics"], json.loads(fixture.read_text()))

    def test_report_escaping(self):
        page = report({"metrics": {}, "evidence": [{"test": "<svg onload=bad>"}]}, "Demo")
        self.assertNotIn("<svg onload", page)

    def test_oracle(self):
        from itertools import permutations
        from random import Random
        rng = Random(4)
        for n in range(1, 7):
            cost = [[rng.randrange(50) for _ in range(n)] for _ in range(n)]
            def total(slots):
                return sum(cost[i][j] for i,j in enumerate(slots))
            slots, bound = engine.assignment(cost)
            self.assertEqual(sorted(slots), list(range(n)))
            self.assertEqual(total(slots), min(map(total, permutations(range(n)))))
            self.assertEqual(total(slots), bound)

    def test_invalid_budget(self):
        data = engine.demo()
        data["weekly_capacity"] = 0
        with self.assertRaises(ValueError):
            engine.evaluate(data, NOW)

    def test_weight_accounting(self):
        self.assertEqual(sum(x["saved_weighted_seconds"] for x in self.result["evidence"]),
                         (3225-1214)*86400)

    def test_slot_limit(self):
        from collections import Counter
        counts = Counter((r["owner"], r["optimized_finish"]) for r in self.result["evidence"])
        self.assertLessEqual(max(counts.values()), 2)
