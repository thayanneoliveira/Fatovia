import unittest
from datetime import datetime, timezone
from fatovia.engine import from_camara
from fatovia.reel_research_draft import draft, select
from fatovia.reel_documentary_review import review, digest

class DocumentaryReviewTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,11,30,tzinfo=timezone.utc)
        self.item=from_camara({"id":123,"siglaTipo":"PL","numero":123,"ano":2026,
            "ementa":"Dispõe sobre a divulgação de indicadores de atendimento em unidades de saúde públicas."},
            {"dataHora":"2026-11-30T00:00:00","descricaoTramitacao":"Apresentação"})
        self.plan=draft(self.item,self.now)
    def check(self,plan,**kwargs):
        return review(plan,self.now,live=lambda item:True,**kwargs)
    def test_pass_is_not_semantic_or_publication_approval(self):
        result=self.check(self.plan)
        self.assertEqual(result["decision"],"documentary_checks_passed",result)
        self.assertEqual(result["semantic_review"],"required")
        self.assertFalse(result["publish_allowed"])
    def test_tampered_quote(self):
        self.plan["documentary_excerpt"]="invented claim"
        self.assertEqual(self.check(self.plan)["decision"],"rejected")
    def test_unsupported_number_and_guarantee(self):
        self.plan["script"]=self.plan["script"].replace("Não basta conhecer o objetivo: é preciso entender as regras de implementação.","A medida garante 999 benefícios para todas as pessoas.")
        self.plan["script_sha256"]=digest(self.plan["script"])
        self.assertIn("risk_triage",self.check(self.plan)["issues"])
    def test_live_change_rejected(self):
        self.assertIn("source",review(self.plan,self.now,live=lambda item:False)["issues"])
    def test_duplicate_rejected(self):
        self.assertIn("not_exact_duplicate",self.check(self.plan,history=[{"script_sha256":self.plan["script_sha256"]}])["issues"])
    def test_fallback_after_audit_rejection(self):
        item2=dict(self.item,id="camara:124",source_url="https://dadosabertos.camara.leg.br/api/v2/proposicoes/124",public_url="https://www.camara.leg.br/propostas-legislativas/124")
        plan, rows=select({"candidates":[{"id":i["id"],"document":i} for i in [self.item,item2]]},self.now,
            live=lambda i:True,review=lambda p,n:review(p,n,live=lambda i:i["id"]=="camara:124"))
        self.assertIsNotNone(plan)
        self.assertEqual(plan["source"]["id"],"camara:124")
        self.assertEqual(rows[0]["decision"],"rejected")
