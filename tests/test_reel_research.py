import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from fatovia.reel_research import discover, source_ids

class ResearchTests(unittest.TestCase):
    def test_source_aliases(self):
        self.assertIn("camara:12", source_ids({"id":"reel:editorial-camara-12"}))
        self.assertIn("camara:13", source_ids({"source_urls":["https://www.camara.leg.br/propostas-legislativas/13"]}))
    def test_ranks_and_excludes_without_approval(self):
        rows = [{"id":"camara:1","summary":"a b c","topics":["economia"]},
                {"id":"camara:2","summary":"a b c d e","topics":["economia","saude"]},
                {"id":"camara:3","summary":"a","topics":["economia"]},
                {"id":"camara:4","summary":"a b","topics":["economia"]}]
        def scan(now, diagnostics):
            diagnostics["verified"] = len(rows)
            return rows + [rows[1]]
        state = {"published":[{"id":"reel:editorial-camara-1"}], "pending":[]}
        policy = {"owner_per_content_authorization":{"excluded_ids":["camara:3"]}}
        with patch("fatovia.reel_research.validate_candidate",return_value=[]):
            report = discover(state,policy,datetime.now(timezone.utc),scan)
        self.assertEqual([x["id"] for x in report["candidates"]],["camara:2","camara:4"])
        self.assertFalse(report["publish_allowed"])
        self.assertTrue(all(not x["publish_allowed"] for x in report["candidates"]))
    def test_empty_is_explicit(self):
        report = discover({}, {}, datetime.now(timezone.utc), lambda now, diagnostics: [])
        self.assertEqual(report["status"],"no_eligible_research_candidates")
        self.assertFalse(report["publish_allowed"])

if __name__ == "__main__":
    unittest.main()
