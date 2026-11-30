import unittest
from datetime import datetime, timezone
from fatovia.engine import from_camara
from fatovia.reel_research_draft import draft
from fatovia.reel_semantic_review import evaluate, CRITERIA

class SemanticReviewTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,11,30,tzinfo=timezone.utc)
        self.item=from_camara({"id":123,"siglaTipo":"PL","numero":123,"ano":2026,
            "ementa":"Dispõe sobre a divulgação de indicadores de atendimento em unidades de saúde públicas."},
            {"dataHora":"2026-11-30T00:00:00","descricaoTramitacao":"Apresentação"})
        self.plan=draft(self.item,self.now)
    def fixture(self,plan):
        return {"criteria":{k:{"verdict":"pass","evidence":plan["script"].splitlines()[0],
            "reason":"Resultado sintético para verificar o contrato do auditor.",
            "source_evidence":self.item["summary"]} for k in CRITERIA}}
    def test_valid_contract_not_publication(self):
        result=evaluate(self.plan,self.now,self.fixture)
        self.assertEqual(result["decision"],"semantic_checks_passed")
        self.assertFalse(result["publish_allowed"])
    def test_rejected_criterion(self):
        def model(plan):
            row=self.fixture(plan)
            row["criteria"]["narrative_quality"]["verdict"]="fail"
            return row
        self.assertIn("narrative_quality:rejected",evaluate(self.plan,self.now,model)["issues"])
    def test_fabricated_evidence_rejected(self):
        def model(plan):
            row=self.fixture(plan)
            row["criteria"]["factual_accuracy"]["source_evidence"]="Fonte inventada inexistente"
            return row
        self.assertIn("factual_accuracy:missing_source_anchor",evaluate(self.plan,self.now,model)["issues"])
    def test_model_unavailable_fails_closed(self):
        def model(plan):
            raise TimeoutError()
        self.assertEqual(evaluate(self.plan,self.now,model)["decision"],"rejected")
