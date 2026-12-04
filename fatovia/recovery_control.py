"""Read-only recovery supervisor. It decides, journals in memory and reports; it cannot act."""
import argparse
import hashlib
import json
import re

SCHEMA = "recovery-event-v1"
DECISIONS = {
    ("script", "factual_scope"): "repair_stage",
    ("script", "missing_critical_reflection"): "repair_stage",
    ("script", "incomplete_policy_status"): "repair_stage",
    ("script", "verified_editorial_rejection"): "repair_stage",
    ("caption", "verified_editorial_rejection"): "repair_stage",
    ("author", "temporary_unavailable"): "retry_stage",
    ("audio", "document_id_segmentation"): "repair_stage",
    ("visual", "intent_mismatch"): "repair_stage",
    ("publish", "send_uncertain"): "reconcile_only",
    ("publish", "confirmed_absence_after_attempt"): "needs_human",
    # Reconcile fixture adapter domain; same engine, different policy taxonomy.
    ("ingest", "transient_read"): "retry_stage",
    ("ingest", "unsupported_format"): "skip_item",
    ("normalize", "known_csv_dialect"): "repair_stage",
    ("normalize", "invalid_currency"): "needs_human",
    ("match", "duplicate_reference"): "needs_human",
    ("match", "unmatched_reference"): "needs_human",
    ("export", "verification_mismatch"): "repair_stage",
    ("delivery", "acknowledgement_unknown"): "reconcile_only",
}
ACTUATING = ("repair_stage", "retry_stage")
RESULTS = ("verified_recovered", "still_failed", "needs_human")
SHA = re.compile(r"[a-f0-9]{64}\Z")
LABEL = re.compile(r"[a-z][a-z0-9_-]{0,47}\Z")
IDENT = re.compile(r"[a-zA-Z0-9:_./-]{1,120}\Z")
MAX_STAGE_ATTEMPTS = 1


def _digest(fields):
    return hashlib.sha256(json.dumps(fields, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _validate(event):
    fields = {"schema", "work_id", "revision", "stage", "reason", "evidence_sha256", "evidence_origin"}
    if not isinstance(event, dict) or set(event) != fields or event["schema"] != SCHEMA:
        raise ValueError("unknown event format")
    for key in ("work_id", "revision", "stage", "reason", "evidence_sha256"):
        exp = SHA if key == "evidence_sha256" else LABEL if key in ("stage", "reason") else IDENT
        if not isinstance(event[key], str) or not exp.fullmatch(event[key]):
            raise ValueError("invalid " + key)
    if event["evidence_origin"] not in ("synthetic", "production"):
        raise ValueError("evidence origin")
    return dict(event)


def event_key(event):
    # Same artifact, work, revision and failure => same decision envelope.
    return _digest(_validate(event))


class ShadowSupervisor:
    """Small replay ledger. Durable reservation and actual execution belong to adapters."""

    def __init__(self):
        self._cases = {}
        self._results = {}
        self._evidence = {}
        self._attempts = {}

    def observe(self, event):
        event = _validate(event)
        key = event_key(event)
        if key in self._cases:
            return {**self._cases[key], "duplicate": True}
        rule = (event["stage"], event["reason"])
        # An uncertain public effect always routes to read-only reconciliation;
        # no claimed outcome here can authorize directly reissuing the POST.
        action = DECISIONS.get(rule, "needs_human")
        bucket = (event["work_id"], event["stage"])
        count = self._attempts.get(bucket, 0)
        if action in ACTUATING:
            if count >= MAX_STAGE_ATTEMPTS:
                action = "skip_item"
            else:
                count += 1
                self._attempts[bucket] = count
        out = {**event, "action": action, "attempt": count,
               "idempotency_key": key, "mode": "shadow", "execute_allowed": False,
               "publish_allowed": False, "duplicate": False}
        self._cases[key] = out
        return dict(out)

    def verify(self, result):
        fields = {"idempotency_key", "outcome", "result_sha256", "independent_verifier"}
        if not isinstance(result, dict) or set(result) != fields:
            raise ValueError("outcome shape")
        key = result["idempotency_key"]
        if key not in self._cases or result["outcome"] not in RESULTS:
            raise ValueError("unknown decision or outcome")
        if result["independent_verifier"] is not True or not isinstance(result["result_sha256"], str) or not SHA.fullmatch(result["result_sha256"]):
            raise ValueError("result requires independent evidence")
        if result["result_sha256"] == self._cases[key]["evidence_sha256"]:
            raise ValueError("input evidence cannot verify its own outcome")
        used = self._evidence.get(result["result_sha256"])
        if used is not None and used != key:
            raise ValueError("one proof cannot verify multiple decisions")
        if key in self._results and self._results[key] != result:
            raise ValueError("conflicting result")
        self._verifiable_action(self._cases[key], result)
        self._evidence[result["result_sha256"]] = key
        self._results[key] = dict(result)

    @staticmethod
    def _verifiable_action(case, result):
        if result["outcome"] == "verified_recovered" and case["action"] not in (*ACTUATING, "reconcile_only"):
            raise ValueError("non-recovering action cannot be recorded as recovery")

    def report(self):
        groups = {}
        for key, case in self._cases.items():
            group = (case["evidence_origin"], case["stage"], case["reason"])
            g = groups.setdefault(group, {"observed": 0, "verified_recovered": 0, "still_failed": 0, "needs_human": 0, "unverified": 0})
            g["observed"] += 1
            g[self._results.get(key, {}).get("outcome", "unverified")] += 1
        rows = [{"evidence_origin": origin, "stage": stage, "reason": reason, **counts}
                for (origin, stage, reason), counts in sorted(groups.items())]
        candidates = [{"stage": row["stage"], "reason": row["reason"], "requires_policy_review": True}
                      for row in rows if row["evidence_origin"] == "production"
                      and row["verified_recovered"] >= 2 and not (row["still_failed"] or row["needs_human"] or row["unverified"])]
        return {"groups": rows, "policy_review_candidates": candidates, "auto_policy_change": False}


def editorial_failure_events(request, evidence_origin):
    """Classify by the bound edit target, not the reviewer criterion or draft text."""
    if (not isinstance(request, dict) or request.get("revision") != "reel-editorial-repair-v1"
            or request.get("publish_allowed") is not False):
        raise ValueError("untrusted editorial repair request")
    bindings = request.get("bindings")
    targets = request.get("targets")
    if not isinstance(bindings, dict) or not isinstance(targets, dict) or not targets:
        raise ValueError("missing editorial repair bindings or targets")

    result = {}
    for target, findings in targets.items():
        if target == "caption_context":
            stage = "caption"
        elif re.fullmatch(r"block_[0-7]", target):
            stage = "script"
        else:
            raise ValueError("unknown editorial repair target")
        if not isinstance(findings, list) or not findings or any(
            not isinstance(f, dict) or not isinstance(f.get("criterion"), str) for f in findings
        ):
            raise ValueError("missing editorial repair findings")
        result.setdefault(stage, set()).update(f["criterion"] for f in findings)

    records = []
    for stage, criteria in sorted(result.items()):
        reason = "verified_editorial_rejection"
        if stage == "script":
            for criterion, code in (("factual_accuracy", "factual_scope"),
                                    ("source_context", "incomplete_policy_status"),
                                    ("balanced_questions", "missing_critical_reflection")):
                if criterion in criteria:
                    reason = code
                    break
        records.append({"failure": _validate({
            "schema": SCHEMA, "work_id": bindings.get("id"), "revision": bindings.get("version"),
            "stage": stage, "reason": reason, "evidence_origin": evidence_origin,
            "evidence_sha256": request.get("review_sha256"),
        })})
    return records


def media_failure_event(report, evidence_origin):
    """Map a render artifact without granting a resynthesis or publication."""
    if (not isinstance(report, dict) or report.get("revision") != "reel-media-recovery-v1"
            or report.get("status") != "blocked" or report.get("publish_allowed") is not False):
        raise ValueError("untrusted media failure artifact")
    d = report["diagnostic"]
    if d.get("publication_authorized") is not False or type(d.get("external_calls")) is not int or d["external_calls"] != 0:
        raise ValueError("unexpected media diagnostic privileges")
    if not all(isinstance(report.get(k), str) and SHA.fullmatch(report[k]) for k in ("script_sha256", "audio_sha256")):
        raise ValueError("missing media evidence hashes")
    domain = d.get("stage")
    failure = d.get("reason_code")
    if domain == "audio_alignment":
        stage = "audio"
        reason = "changed_quantity" if failure == "numeric_disagreement" else "local_alignment_failed"
    elif domain == "visual_render":
        stage = "visual"
        reason = "intent_mismatch" if failure == "explicit_intent_unsupported" else "visual_renderer_failure"
    else:
        raise ValueError("unknown media stage")
    return _validate({"schema": SCHEMA, "work_id": report["id"], "revision": report["version"],
                      "stage": stage, "reason": reason, "evidence_origin": evidence_origin,
                      "evidence_sha256": _digest(report)})


def compare_policies(baseline, candidate):
    """Evaluate paired holdout results; any regression blocks policy promotion.

    Each row is a fixture result, not an authorization or a production metric.
    Recovery improvement on a failed case cannot compensate for a new bad output.
    """
    keys = {"case", "recovered", "quality_passed", "attempts", "cost_brl", "duplicate_public_effect"}
    def index(rows):
        out = {}
        for row in rows:
            if (not isinstance(row, dict) or set(row) != keys
                    or not isinstance(row["case"], str) or not IDENT.fullmatch(row["case"])
                    or type(row["attempts"]) is not int or row["attempts"] < 0
                    or type(row["cost_brl"]) is not int or row["cost_brl"] < 0
                    or any(type(row[k]) is not bool for k in ("recovered","quality_passed","duplicate_public_effect"))
                    or row["case"] in out):
                raise ValueError("invalid holdout evidence")
            out[row["case"]] = row
        return out
    old, new = index(baseline), index(candidate)
    if set(old) != set(new) or len(old) < 2 or not any(r["quality_passed"] for r in old.values()) or not any(not r["recovered"] for r in old.values()):
        raise ValueError("paired holdout must include healthy and failed cases")
    regressions, improved = [], []
    for key, b in old.items():
        c = new[key]
        if (c["cost_brl"] != 0 or c["attempts"] > MAX_STAGE_ATTEMPTS or c["duplicate_public_effect"]
                or (b["quality_passed"] and not c["quality_passed"])
                or (b["recovered"] and not c["recovered"])
                or (c["recovered"] and not c["quality_passed"])):
            regressions.append(key)
        elif c["recovered"] and not b["recovered"]:
            improved.append(key)
    return {"can_request_policy_review": bool(improved and not regressions),
            "improved": sorted(improved), "regressions": sorted(regressions),
            "auto_policy_change": False}


def replay(records):
    supervisor = ShadowSupervisor()
    decisions = []
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("record shape")
        if set(record) == {"failure"}:
            decisions.append(supervisor.observe(record["failure"]))
        elif set(record) == {"verification"}:
            supervisor.verify(record["verification"])
        else:
            raise ValueError("expected failure or verification")
    return {"mode": "shadow", "decisions": decisions, **supervisor.report()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("events", type=argparse.FileType("r", encoding="utf-8"))
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--editorial-request", action="store_true", help="Export typed rejection records without review text.")
    modes.add_argument("--media-artifact", action="store_true", help="Adapt a versioned render-failure JSON.")
    p.add_argument("--origin", choices=("synthetic", "production"), default="synthetic")
    args = p.parse_args()
    records = json.load(args.events)
    if args.editorial_request:
        print(json.dumps(editorial_failure_events(records, args.origin), indent=2))
        return
    if args.media_artifact:
        records = [{"failure": media_failure_event(records, args.origin)}]
    if not isinstance(records, list) or len(records) > 10000:
        p.error("expected a JSON list of up to 10,000 records")
    print(json.dumps(replay(records), indent=2))


if __name__ == "__main__":
    main()
