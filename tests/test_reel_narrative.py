import unittest
import json
from pathlib import Path
from fatovia.reel_narrative import narrative_for,validate,REVISION
from fatovia.reel_factory import build_plan
from test_reel_factory import ITEM,REVIEW

class ReelNarrativeTests(unittest.TestCase):
    def bundle(self,*rows):
        return {"revision":REVISION,"items":list(rows)}
    def test_missing_and_duplicate(self):
        self.assertIsNone(narrative_for(ITEM,self.bundle()))
        with self.assertRaises(ValueError):narrative_for(ITEM,self.bundle(REVIEW,REVIEW))
    def test_stale_source_and_anchor(self):
        with self.assertRaises(ValueError):narrative_for({**ITEM,"summary":"other"},self.bundle(REVIEW))
        with self.assertRaises(ValueError):validate(ITEM,{**REVIEW,"anchors":["not in source"]})
    def test_card_heading_rejected(self):
        beats=list(REVIEW["beats"]);beats[5]="O que está sendo proposto?"
        with self.assertRaises(ValueError):validate(ITEM,{**REVIEW,"beats":beats})
    def test_checked_in_manuscripts(self):
        data=json.loads(Path("data/reel_narratives.json").read_text())
        self.assertGreaterEqual(len(data["items"]),4)
        for row in data["items"]:
            item={**{k:row[k] for k in ("id","version","title","summary","stage","stage_date")},"topics":["economia"],"public_url":"https://example.invalid","source_url":"https://example.invalid"}
            self.assertEqual(narrative_for(item,data),row)
            self.assertEqual(len(build_plan(item,row)["shots"]),12)
