import copy
import json
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock

import test_reel_adaptive_author as fixtures
from fatovia import reel_adaptive_author as aa, reel_editorial as ed
from fatovia import reel_editorial_readiness as review, reel_editorial_repair as repair


class EditorialRepairTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.AdaptiveAuthorTests()
        self.f.setUp()
        self.now = self.f.now
        self.row = aa.dossier(self.f.raw, self.f.docs, self.now)
        self.plan = ed.build(self.row, self.now)
        criteria = {k: {"quote": self.plan["caption"].split("\n\n")[1] if k == "social_caption" else self.plan["hook"], "reason": "Parecer sintético somente para teste de contrato.", "decision": "approved"}
                    for k in review.criteria_for(self.plan)}
        criteria["contextual_counterpoint"].update(
            applicability="applicable",
            perspectives_checked=[p["actor"] for p in self.plan["guided"]["counterpoint"]["views"]],
        )
        repair_quote = next(x for x in self.plan["script"].splitlines() if "elevar as penas" in x)
        criteria["factual_accuracy"] = {
            "decision": "rejected", "quote": repair_quote,
            "reason": "Achado simulado: delimitar o contexto da conduta a que se refere a proposta.",
            "repair": {"action": "restore_condition", "evidence_ids": ["E3"],
                       "instruction": "Explicitar a condição de capacidade psicomotora alterada."},
        }
        self.reviews = [{
            **review.bindings(self.plan), "reviewer": review.REVIEWER, "revision": review.REVISION,
            "scope": "independent_pre_render", "checked_at": self.now.isoformat(),
            "decision": "rejected", "publish_allowed": False, "criteria": criteria,
        }]
        self.state = {"published": [], "withdrawn_publications": [], "reel_pending": [], "publishing": None}
        self.docket = {"candidates": [self.row], "rejected": [], "superseded_manuscripts": []}
        self.policy = json.loads(Path("data/multiformat_experiment.json").read_text())
        self.policy["autonomy_contract"]["reel_editorial_repair"] = {
            "revision": repair.REVISION, "enabled": True, "max_spend_brl": 0,
            "max_daily_calls": 1, "max_attempts_per_source": 1,
        }
        self.ledger = {"revision": repair.REVISION, "reservations": []}
        self.run_id = "901"
        self.request = self.prep()
        self.assertIsNotNone(self.request)
        self.response = {"edits": [{"target": "block_2",
            "text": "A proposta aumenta as penas por homicídio ou lesão corporal no trânsito quando a condução ocorre com capacidade psicomotora alterada."}]}

    def prep(self, **kwargs):
        inputs = dict(docket=self.docket, reviews=self.reviews, state=self.state, policy=self.policy,
                      ledger=self.ledger, now=self.now, run_id=self.run_id)
        return repair.prepare(**{**inputs, **kwargs})

    def run_rewrite(self, **kwargs):
        inputs = dict(request=self.request, ledger=repair.reserve(self.ledger, self.request),
                      docket=self.docket, reviews=self.reviews, state=self.state, policy=self.policy,
                      now=self.now, run_id=self.run_id, attestation=self.f.attestation, env=self.f.env,
                      live=lambda d: d == self.f.doc, consume=lambda key: True,
                      call=Mock(return_value=self.response))
        return repair.rewrite(**{**inputs, **kwargs})

    def use_operative_candidate(self):
        doc, raw = self.f.operative_manuscript()
        self.row = aa.dossier(raw,{doc["id"]:doc},self.now)
        self.plan = ed.build(self.row,self.now)
        self.docket["candidates"] = [self.row]
        self.reviews[0].update(review.bindings(self.plan))
        self.reviews[0]["criteria"]["factual_accuracy"]["repair"]["evidence_ids"] = ["D2"]
        self.request = self.prep()
        self.assertIsNotNone(self.request)
        return doc

    def test_repair_uses_same_operational_source_and_rejects_changed_pdf_before_consume(self):
        from fatovia.carousel_source import SourceUnavailable
        doc=self.use_operative_candidate()
        for changed, reason in (
            (Mock(return_value=self.f.operative_packet(suffix="b")), "official_operative_document_changed"),
            (Mock(side_effect=SourceUnavailable("official_document_unavailable")), "official_operative_document_unavailable"),
        ):
            with self.subTest(reason=reason):
                call, consume = Mock(), Mock()
                result=self.run_rewrite(live=lambda d:True,context_loader=changed,call=call,consume=consume)
                self.assertEqual(result["reason"],reason)
                self.assertEqual(result["api_calls"],0)
                call.assert_not_called()
                consume.assert_not_called()
        call=Mock(return_value=self.response)
        result=self.run_rewrite(live=lambda d:True,context_loader=lambda d:doc["source_context"],call=call)
        self.assertEqual(result["status"],"pending_independent_semantic_review",result)
        self.assertEqual(result["api_calls"],1)
        self.assertEqual(call.call_args.kwargs["payload"]["source_spans"]["D2"],doc["source_context"]["excerpts"][1])
        revised=ed.build(result["candidate"],self.now)
        self.assertNotEqual(revised["version"],self.plan["version"])
        self.assertFalse(review.assess(revised,self.reviews,self.now)["render_allowed"])

    def test_assembly_detects_actual_style_of_duplicate_priority_after_scoped_repair(self):
        blocks=[{"text":
                 "Podem destinar até 3% aos programas específicos, com prioridade para a agricultura familiar, pequenas propriedades e povos e comunidades tradicionais."},
                {"text":
                 "Esses recursos são direcionados com prioridade para o desenvolvimento da agricultura familiar, das pequenas propriedades rurais e dos povos e comunidades tradicionais."},
                {"text":
                 "Como acompanhar se os projetos atendem aos públicos prioritários definidos no texto?"}]
        with self.assertRaisesRegex(ValueError,"repeats the same qualification"):
            repair.require_nonrepetitive_assembly(blocks)
        blocks[1]["text"]="O comitê gestor aprovaria cada projeto antes da aplicação, que pode ser direta ou por convênio."
        repair.require_nonrepetitive_assembly(blocks)
        self.response={"edits":[{"target":"block_2","text":self.row["guided"]["blocks"][1]["text"]+" A nova regra poderia ter consequências em um caso concreto."}]}
        out=self.run_rewrite()
        self.assertEqual(out["reason"],"invalid_or_unusable_repair")
        self.assertEqual(out["api_calls"],1)

    def test_caption_repair_maintains_exact_bindings_and_cannot_add_unreviewed_id(self):
        doc,raw=self.f.operative_manuscript()
        raw["caption_evidence"]=self.f.caption_bindings(raw)
        self.row=aa.dossier(raw,{doc["id"]:doc},self.now,new_author=True)
        self.plan=ed.build(self.row,self.now)
        self.docket["candidates"]=[self.row]
        self.reviews[0].update(review.bindings(self.plan))
        criteria=self.reviews[0]["criteria"]
        criteria["factual_accuracy"].update(decision="approved")
        criteria["social_caption"]={
            "decision":"rejected","quote":self.plan["caption"].split("\n\n")[1],
            "reason":"A legenda precisa explicar melhor a condição documentada no artigo.",
            "repair":{"action":"rewrite_social_caption","evidence_ids":["D1"],"instruction":"Explique concretamente a condição do artigo."}}
        self.request=self.prep()
        self.assertIsNotNone(self.request)
        new_text=self.row["caption_context"].replace("Receitas e bulas", "Orientações sobre medicamentos")
        self.response={"edits":[{"target":"caption_context","text":new_text}],
                       "caption_evidence":self.f.caption_bindings({"caption_context":new_text})}
        call=Mock(return_value=self.response)
        run=lambda **extra: self.run_rewrite(live=lambda d:True,context_loader=lambda d:doc["source_context"],**extra)
        correct=run(call=call)
        self.assertEqual(correct["status"],"pending_independent_semantic_review",correct)
        self.assertEqual(correct["candidate"]["caption_evidence"],self.response["caption_evidence"])
        self.assertIn("caption_evidence",call.call_args.kwargs["schema"]["properties"])
        self.response["caption_evidence"][0]["evidence_ids"]=["E1"]
        self.assertEqual(run()["reason"],"invalid_or_unusable_repair")

    def test_recovery_changes_only_selected_narration_and_requires_new_review(self):
        call = Mock(return_value=self.response)
        result = self.run_rewrite(call=call)
        call.assert_called_once()
        self.assertEqual(call.call_args.args[0], [self.f.doc])
        self.assertEqual(result["api_calls"], 1)
        self.assertEqual(result["status"], "pending_independent_semantic_review")
        self.assertFalse(result["publish_allowed"])
        candidate = result["candidate"]
        rebuilt = ed.build(candidate, self.now)
        self.assertNotEqual(rebuilt["version"], self.plan["version"])
        self.assertEqual(candidate["research_support"]["document"], self.f.doc)
        self.assertEqual(candidate["guided"]["blocks"][:2], self.row["guided"]["blocks"][:2])
        self.assertEqual(candidate["guided"]["blocks"][3:], self.row["guided"]["blocks"][3:])
        self.assertFalse(review.assess(rebuilt, self.reviews, self.now)["render_allowed"])
        next_docket = repair.install(self.request, result, repair.reserve(self.ledger, self.request),
            self.docket, self.reviews, self.state, self.policy, self.now, self.run_id)
        self.assertEqual(next_docket["candidates"], [candidate])
        self.assertEqual(next_docket["superseded_manuscripts"], [self.row])
        self.assertEqual(self.docket["candidates"], [self.row])
        poisoned = copy.deepcopy(result)
        poisoned["candidate"]["caption_context"] = "Isto foi adulterado depois da chamada."
        with self.assertRaisesRegex(ValueError, "changed"):
            repair.install(self.request, poisoned, repair.reserve(self.ledger, self.request),
                self.docket, self.reviews, self.state, self.policy, self.now, self.run_id)

    def test_caption_only_repair_preserves_narration_and_requires_new_review(self):
        criteria = self.reviews[0]["criteria"]
        criteria["factual_accuracy"] = {"decision": "approved", "quote": self.plan["hook"],
                                        "reason": "Parecer sintético, só para isolar a decisão de legenda."}
        criteria["social_caption"] = {
            "decision": "rejected", "quote": self.plan["caption"].split("\n\n")[1],
            "reason": "Achado simulado: acrescente orientação para interpretar os limites da ementa.",
            "repair": {"action": "rewrite_social_caption", "evidence_ids": ["E1"],
                       "instruction": "Contextualizar a condição na fonte e manter uma pergunta própria."}}
        self.request = self.prep()
        self.assertIsNotNone(self.request)
        from fatovia.recovery_control import editorial_failure_events, replay
        events = editorial_failure_events(self.request, "synthetic")
        self.assertEqual([e["failure"]["stage"] for e in events], ["caption"])
        self.assertFalse(replay(events)["decisions"][0]["execute_allowed"])
        self.response = {"edits": [{"target": "caption_context",
            "text": self.row["caption_context"].replace("Receitas e bulas", "Orientações sobre medicamentos")}]}
        result = self.run_rewrite()
        self.assertEqual(result["status"], "pending_independent_semantic_review", result)
        self.assertEqual(result["api_calls"], 1)
        revised = ed.build(result["candidate"], self.now)
        self.assertEqual(revised["script_sha256"], self.plan["script_sha256"])
        self.assertEqual(revised["script"], self.plan["script"])
        self.assertNotEqual(revised["caption"], self.plan["caption"])
        self.assertNotEqual(revised["version"], self.plan["version"])
        self.assertFalse(review.assess(revised, self.reviews, self.now)["render_allowed"])

    def test_unreserved_stale_and_duplicate_do_not_call_provider(self):
        call = Mock()
        with self.assertRaisesRegex(ValueError, "not durably"):
            self.run_rewrite(ledger=self.ledger, call=call)
        with self.assertRaisesRegex(ValueError, "eligibility"):
            self.run_rewrite(now=self.now + timedelta(days=1), call=call)
        self.assertEqual(self.run_rewrite(consume=lambda _: False, call=call)["api_calls"], 0)
        saved = repair.reserve(self.ledger, self.request)
        self.assertIsNone(self.prep(ledger=saved, run_id="902"))
        self.assertIsNone(self.prep(ledger=saved, run_id="902", now=self.now + timedelta(days=1)))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            repair.reserve(saved, self.request)
        call.assert_not_called()

    def test_unusable_repair_consumes_one_attempt_no_fallback(self):
        for response in ({"edits": []}, {"edits": [{**self.response["edits"][0], "new_source": "other"}]},
                         {"edits": [{"target": "caption_context", "text": "Alteração não autorizada no parecer."}]}):
            with self.subTest(response=response):
                call = Mock(return_value=response)
                out = self.run_rewrite(call=call)
                self.assertEqual(out["reason"], "invalid_or_unusable_repair")
                self.assertNotIn("candidate", out)
                call.assert_called_once()
        call = Mock(side_effect=aa.AuthorResponseError("author_http_error", http_status=503))
        self.assertEqual(self.run_rewrite(call=call)["reason"], "provider_unavailable")
        call.assert_called_once()

    def test_free_tier_and_same_source_preflight_fail_closed(self):
        call = Mock()
        self.assertEqual(self.run_rewrite(env={}, call=call)["reason"], "free_attestation_missing")
        self.assertEqual(self.run_rewrite(live=lambda _: False, call=call)["reason"], "source_changed_or_unavailable")
        call.assert_not_called()

    def test_protect_queued_published_and_owner_rejected(self):
        self.assertIsNone(self.prep(state={**self.state, "reel_pending": [{"id": "reel:another"}]}))
        self.assertIsNone(self.prep(state={**self.state, "published": [{"id": self.f.doc["id"]}]}))
        self.assertIsNone(self.prep(docket={**self.docket, "rejected": [{"id": self.plan["id"], "scope": "revision",
                                                                      "version": self.plan["version"]}]}))
        off = copy.deepcopy(self.policy)
        off["autonomy_contract"]["reel_editorial_repair"]["enabled"] = False
        self.assertIsNone(self.prep(policy=off))

    def test_no_repair_for_generic_stale_or_unbound_rejection(self):
        for mutate in (
            lambda x: x["criteria"]["factual_accuracy"].pop("repair"),
            lambda x: x["criteria"]["factual_accuracy"]["repair"].update(evidence_ids=["E999"]),
            lambda x: x.update(plan_sha256="0" * 64),
            lambda x: x.update(checked_at=(self.now - timedelta(days=2)).isoformat()),
        ):
            r = copy.deepcopy(self.reviews)
            mutate(r[0])
            self.assertIsNone(self.prep(reviews=r))


if __name__ == "__main__":
    unittest.main()
