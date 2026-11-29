import unittest
from fatovia.reel_strategy import choose,rank
from fatovia.reel_preview import preview_plan
class StrategyTests(unittest.TestCase):
    def test_contradiction_and_perspectives_choose_different(self):
        self.assertEqual(rank({"contradiction":5,"curiosity":5,"tradeoff":4})[0],"discovery")
        self.assertEqual(rank({"stakeholders":5,"daily_life":5,"tradeoff":4})[0],"perspectives")
    def test_selects_authored_variant(self):
        row={"approach":"perspectives","signals":{"contradiction":5,"curiosity":5,"tradeoff":4},"beats":["one"],"alternatives":[{"approach":"discovery","beats":["two"]}]}
        self.assertEqual(choose(row)["beats"],["two"])
        self.assertEqual(choose({**row,"alternatives":[]})["beats"],["one"])
    def test_creative_override(self):
        self.assertEqual(choose({"approach":"new","creative_override":True,"approach_reason":"specific topic"})["approach"],"new")
        with self.assertRaises(ValueError):choose({"approach":"new"})
    def test_preview_fail_closed_and_not_release(self):
        with self.assertRaises(ValueError):preview_plan(lambda s:False)
        p=preview_plan(lambda s:True)
        self.assertEqual(p["approach"],"discovery")
        self.assertTrue(p["id"].startswith("preview:"))
        self.assertFalse(p["publish_allowed"])
        self.assertEqual(len(p["shots"]),12)
        self.assertEqual(len(p["sources"]),3)
