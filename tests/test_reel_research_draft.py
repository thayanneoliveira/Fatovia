import unittest
from datetime import datetime, timezone
from fatovia.engine import from_camara
from fatovia.reel_research_draft import draft, select

class ResearchDraftTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026,11,30,tzinfo=timezone.utc)
        self.item = from_camara({"id":123,"siglaTipo":"PL","numero":123,"ano":2026,
            "ementa":"Dispõe sobre a divulgação de indicadores de atendimento em unidades de saúde públicas."},
            {"dataHora":"2026-11-30T00:00:00","descricaoTramitacao":"Apresentação"})
    def test_draft_remains_private_and_source_bound(self):
        plan=draft(self.item,self.now)
        self.assertEqual(plan["scope"],"research_draft")
        self.assertFalse(plan["publish_allowed"])
        self.assertIn(self.item["summary"],plan["script"])
        self.assertEqual(len(plan["shots"]),12)
        self.assertEqual(plan["voice"],"Algenib")
    def test_changed_source_rejected(self):
        plan, decisions=select({"candidates":[{"id":self.item["id"],"document":self.item}]},self.now,live=lambda item:False)
        self.assertIsNone(plan)
        self.assertEqual(decisions[0]["decision"],"ineligible")
    def test_verified_source_selected(self):
        plan, decisions=select({"candidates":[{"id":self.item["id"],"document":self.item}]},self.now,live=lambda item:True)
        self.assertFalse(plan["publish_allowed"])
        self.assertEqual(decisions[0]["decision"],"private_draft_selected")
