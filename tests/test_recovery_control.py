import hashlib
import unittest

from fatovia.recovery_control import SCHEMA, ShadowSupervisor, compare_policies, event_key, media_failure_event, replay


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def example(stage="script", reason="factual_scope", work="test:episode", revision="v1", evidence="original", origin="synthetic"):
    return {"schema": SCHEMA, "work_id": work, "revision": revision, "stage": stage,
            "reason": reason, "evidence_sha256": digest(evidence), "evidence_origin": origin}


class ShadowRecoveryTests(unittest.TestCase):
    def test_recovery_replays_each_proven_failure_independently(self):
        events = [
            example(),
            example("audio", "document_id_segmentation"),
            example("visual", "intent_mismatch"),
            example("publish", "send_uncertain"),
            example("author", "temporary_unavailable"),
        ]
        result = replay([{"failure": x} for x in events])
        self.assertEqual([x["action"] for x in result["decisions"]],
                         ["repair_stage", "repair_stage", "repair_stage", "reconcile_only", "retry_stage"])
        self.assertFalse(any(x["execute_allowed"] or x["publish_allowed"] for x in result["decisions"]))
        self.assertEqual(sum(x["unverified"] for x in result["groups"]), 5)

    def test_repeat_and_new_version_cannot_reset_attempt_budget(self):
        e = example()
        s = ShadowSupervisor()
        a, again = s.observe(e), s.observe(e)
        self.assertTrue(again["duplicate"])
        self.assertEqual(a["idempotency_key"], again["idempotency_key"])
        self.assertEqual(s.observe(example(revision="v2", evidence="changed"))["action"], "skip_item")
        self.assertEqual(s.observe(example(work="test:sibling"))["action"], "repair_stage")
        self.assertEqual(s.report()["groups"][0]["observed"], 3)

    def test_wrong_numeric_value_is_not_a_split_token(self):
        self.assertEqual(ShadowSupervisor().observe(example("audio", "changed_quantity"))["action"], "needs_human")

    def test_publish_uncertain_must_only_reconcile(self):
        s = ShadowSupervisor()
        e = example("publish", "send_uncertain")
        key = s.observe(e)["idempotency_key"]
        s.verify({"idempotency_key": key, "outcome": "verified_recovered",
                  "result_sha256": digest("matched external receipt"), "independent_verifier": True})
        self.assertEqual(s.observe(e)["action"], "reconcile_only")
        self.assertEqual(s.observe(example("publish", "confirmed_absence_after_attempt"))["action"], "needs_human")

    def test_verified_learning_needs_distinct_production_proofs(self):
        s = ShadowSupervisor()
        for origin in ("synthetic", "production"):
            for n in range(2):
                e = example(work=f"{origin}:{n}", evidence=f"input-{n}", origin=origin)
                s.observe(e)
                v = {"idempotency_key": event_key(e), "outcome": "verified_recovered",
                     "result_sha256": digest(f"{origin}:checked:{n}"), "independent_verifier": True}
                with self.assertRaises(ValueError):
                    s.verify({**v, "independent_verifier": False})
                with self.assertRaises(ValueError):
                    s.verify({**v, "result_sha256": e["evidence_sha256"]})
                s.verify(v)
            self.assertEqual(len(s.report()["policy_review_candidates"]), int(origin == "production"))
        self.assertFalse(s.report()["auto_policy_change"])

    def test_review_and_reference_fail_closed(self):
        s = ShadowSupervisor()
        with self.assertRaises(ValueError):
            s.observe({**example(), "description": "unstructured provider content"})
        with self.assertRaises(ValueError):
            s.verify({"idempotency_key": digest("missing"), "outcome": "verified_recovered",
                      "result_sha256": digest("proof"), "independent_verifier": True})


    def test_holdout_rejects_cost_duplicates_and_quality_regression(self):
        base=[dict(case="known-bad", recovered=False, quality_passed=False, attempts=0, cost_brl=0, duplicate_public_effect=False),
              dict(case="known-good", recovered=False, quality_passed=True, attempts=0, cost_brl=0, duplicate_public_effect=False)]
        fixed=[{**base[0], "recovered":True, "quality_passed":True, "attempts":1}, base[1]]
        self.assertTrue(compare_policies(base,fixed)["can_request_policy_review"])
        for edit in ({"quality_passed":False},{"cost_brl":1},{"duplicate_public_effect":True},{"attempts":2}):
            with self.subTest(edit=edit):
                self.assertFalse(compare_policies(base,[fixed[0], {**fixed[1],**edit}])["can_request_policy_review"])
        self.assertFalse(compare_policies(base,fixed)["auto_policy_change"])
        with self.assertRaises(ValueError):
            compare_policies(base,fixed[:1])


    def test_reconcile_synthetic_events_use_same_supervisor(self):
        events=[example("normalize", "known_csv_dialect",work="reconcile:csv"),
                example("match", "duplicate_reference",work="reconcile:duplicate"),
                example("delivery", "acknowledgement_unknown",work="reconcile:export")]
        r=replay([{"failure":event} for event in events])
        self.assertEqual([d["action"] for d in r["decisions"]],["repair_stage","needs_human","reconcile_only"])
        self.assertTrue(all(d["evidence_origin"]=="synthetic" and not d["execute_allowed"] for d in r["decisions"]))


    def test_media_diagnostics_map_without_weakening_numeric_guard(self):
        report={"revision":"reel-media-recovery-v1","status":"blocked","id":"reel:case","version":"v1",
                "script_sha256":digest("script"),"audio_sha256":digest("audio"),"publish_allowed":False}
        audio={**report,"diagnostic":{"stage":"audio_alignment","reason_code":"numeric_disagreement",
                                      "external_calls":0,"publication_authorized":False}}
        visual={**report,"diagnostic":{"stage":"visual_render","reason_code":"explicit_intent_unsupported",
                                       "external_calls":0,"publication_authorized":False}}
        supervisor=ShadowSupervisor()
        self.assertEqual(supervisor.observe(media_failure_event(audio,"production"))["action"],"needs_human")
        self.assertEqual(supervisor.observe(media_failure_event(visual,"production"))["action"],"repair_stage")
        with self.assertRaises(ValueError):
            media_failure_event({**visual,"publish_allowed":True},"production")
