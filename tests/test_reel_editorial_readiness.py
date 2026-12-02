import unittest
from datetime import datetime, timezone, timedelta
from copy import deepcopy
from fatovia.reel_editorial_readiness import assess, bindings, CRITERIA, REVISION, REVIEWER

class EditorialReadinessTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,1,tzinfo=timezone.utc)
        self.plan={"id":"reel:example","version":"abc","scope":"research_draft",
                   "script":"A proposta precisa ser examinada com atenção.\n",
                   "caption":"Fonte oficial para consulta.", "source":{"summary":"Uma proposta de mudança."},"publish_allowed":False}
        self.plan["script_sha256"]=bindings(self.plan)["script_sha256"]
        self.plan["pre_render_review"]={**bindings(self.plan),"decision":"documentary_checks_passed","issues":[],"publish_allowed":False}
    def record(self):
        return {**bindings(self.plan),"revision":REVISION,"reviewer":REVIEWER,"scope":"independent_pre_render","publish_allowed":False,
                "checked_at":self.now.isoformat(),"decision":"approved","criteria":{
                    k:{"decision":"approved","quote":"A proposta precisa ser examinada","reason":"Evidência sintética exclusivamente para o teste de contrato."} for k in CRITERIA}}
    def test_pending_is_not_technical_failure(self):
        result=assess(self.plan,[],self.now)
        self.assertEqual(result["technical_status"],"draft_integrity_verified")
        self.assertEqual(result["status"],"pending_independent_semantic_review")
        self.assertFalse(result["render_allowed"])
        self.assertFalse(result["publish_allowed"])
    def test_approved_allows_render_only(self):
        result=assess(self.plan,[self.record()],self.now)
        self.assertEqual(result["status"],"semantic_approved")
        self.assertTrue(result["render_allowed"])
        self.assertFalse(result["publish_allowed"])
    def test_rejected_blocks_content_only(self):
        row=self.record();row["decision"]="rejected";row["criteria"]["neutrality"]["decision"]="rejected"
        result=assess(self.plan,[row],self.now)
        self.assertEqual(result["status"],"semantic_rejected")
        self.assertFalse(result["render_allowed"])
    def test_unbound_caption_never_reuses_approval(self):
        row=self.record();p=deepcopy(self.plan);p["caption"]="Novo texto da legenda."
        p["pre_render_review"]["caption_sha256"]=bindings(p)["caption_sha256"]
        self.assertEqual(assess(p,[row],self.now)["status"],"pending_independent_semantic_review")
    def test_expired_approval(self):
        row=self.record();row["checked_at"]=(self.now-timedelta(hours=25)).isoformat()
        self.assertFalse(assess(self.plan,[row],self.now)["render_allowed"])
    def test_invalid_reviewer_and_missing_criteria(self):
        for key,value in (("reviewer","author"),("criteria",{}),("publish_allowed",True)):
            row=self.record();row[key]=value
            self.assertEqual(assess(self.plan,[row],self.now)["status"],"invalid_independent_review")
    def test_fake_quote(self):
        row=self.record();row["criteria"]["neutrality"]["quote"]="Inventado fora do roteiro"
        self.assertFalse(assess(self.plan,[row],self.now)["render_allowed"])
    def test_missing_documentary_audit(self):
        self.plan.pop("pre_render_review")
        with self.assertRaises(ValueError):assess(self.plan,[],self.now)
    def test_conflicting_reviews(self):
        row=self.record()
        self.assertEqual(assess(self.plan,[row,deepcopy(row)],self.now)["status"],"invalid_independent_review")
