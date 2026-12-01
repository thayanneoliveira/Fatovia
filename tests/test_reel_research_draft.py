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
    def test_long_source_is_not_excluded_or_truncated(self):
        summary = "Dispõe sobre a divulgação de indicadores de atendimento em unidades de saúde públicas, " + ("incluindo critérios de transparência, prestação de contas, acompanhamento e avaliação dos serviços, " * 16) + "observadas as condições previstas no documento."
        item = from_camara({"id":124,"siglaTipo":"PL","numero":124,"ano":2026,"ementa":summary},
            {"dataHora":"2026-11-30T00:00:00","descricaoTramitacao":"Apresentação"})
        self.assertGreater(len(item["summary"].split()), 35)
        self.assertGreater(len(item["summary"]), 400)
        plan = draft(item,self.now)
        self.assertEqual(plan["source"]["summary"],item["summary"])
        self.assertFalse(plan["source_quoted_in_narration"])
        self.assertFalse(plan["publish_allowed"])
        self.assertLessEqual(len(plan["script"].split()),250)
        self.assertEqual(len(plan["shots"]),12)
    def test_selection_continues_after_eight_rejections(self):
        rows = [{"id":"bad-"+str(i),"document":{}} for i in range(8)]
        rows.append({"id":self.item["id"],"document":self.item})
        plan, decisions = select({"candidates":rows},self.now,live=lambda item:True)
        self.assertIsNotNone(plan)
        self.assertEqual(len(decisions),9)
        self.assertEqual(decisions[-1]["decision"],"private_draft_selected")

    def test_pending_and_rejected_do_not_block_later_approved_candidate(self):
        items=[from_camara({"id":n,"siglaTipo":"PL","numero":n,"ano":2026,"ementa":self.item["summary"]},
            {"dataHora":"2026-11-30T00:00:00","descricaoTramitacao":"Apresentação"}) for n in (123,124,125)]
        states={"camara:123":"pending_independent_semantic_review","camara:124":"semantic_rejected","camara:125":"semantic_approved"}
        def semantic(plan,now):
            status=states[plan["source"]["id"]]
            return {"status":status,"render_allowed":status=="semantic_approved"}
        plan,decisions=select({"candidates":[{"id":i["id"],"document":i} for i in items]},
            self.now,live=lambda i:True,semantic=semantic)
        self.assertEqual(plan["source"]["id"],"camara:125")
        self.assertIn("semantic_rejected",[r["decision"] for r in decisions])
    def test_pending_returns_private_draft_not_approval(self):
        plan,decisions=select({"candidates":[{"id":self.item["id"],"document":self.item}]},self.now,
            live=lambda i:True,semantic=lambda p,n:{"status":"pending_independent_semantic_review","render_allowed":False})
        self.assertFalse(plan["publish_allowed"])
        self.assertEqual(decisions[-1]["decision"],"pending_draft_selected_for_review")
