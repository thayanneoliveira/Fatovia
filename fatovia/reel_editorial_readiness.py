"""Pre-render editorial states; technical success is not publication authorization."""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

REVISION = "semantic-review-contract-v1"
REVIEWER = "fatovia_supervisor"
CRITERIA = ("factual_accuracy", "neutrality", "specific_explanation",
            "narrative_quality", "balanced_questions", "source_context")
DEFAULT_LEDGER = Path("data/reel_semantic_reviews.json")

def criteria_for(plan):
    from .adaptive_contract import adaptive
    from .reel_social_caption import REVISION as CAPTION_REVISION
    base = CRITERIA+("contextual_counterpoint",) if adaptive(plan) else CRITERIA
    return base + ("social_caption",) if plan.get("caption_revision") == CAPTION_REVISION else base

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def bindings(plan):
    source = {k: plan.get(k) for k in ("source", "sources", "claim_sources")}
    from .adaptive_contract import adaptive, plan_hash
    return {**({"plan_sha256":plan_hash(plan)} if adaptive(plan) else {}), "id": plan["id"], "version": plan["version"],
            "script_sha256": digest(plan["script"]), "caption_sha256": digest(plan["caption"]),
            "source_sha256": digest(json.dumps(source, ensure_ascii=False, sort_keys=True, separators=(",", ":")))}

def load_reviews(path=DEFAULT_LEDGER):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("revision") != REVISION or not isinstance(data.get("reviews"), list):
        raise ValueError("invalid review ledger")
    if any(not isinstance(row, dict) for row in data["reviews"]):
        raise ValueError("invalid review record")
    return data["reviews"]

def assess(plan, reviews=(), now=None):
    now = now or datetime.now(timezone.utc)
    bound = bindings(plan)
    if plan.get("publish_allowed") is not False or plan.get("script_sha256") != bound["script_sha256"]:
        raise ValueError("invalid draft integrity or authorization")
    if plan.get("scope") not in ("research_draft", "editorial_draft"):
        raise ValueError("unsupported editorial scope")
    if plan["scope"] == "research_draft":
        doc = plan.get("pre_render_review", {})
        if (doc.get("decision") != "documentary_checks_passed" or doc.get("issues") != []
            or doc.get("publish_allowed") is not False
            or any(doc.get(k) != bound[k] for k in ("id","version","script_sha256","caption_sha256"))):
            raise ValueError("documentary review missing or unbound")
    report = {"revision": REVISION, **bound, "technical_status": "draft_integrity_verified",
              "status": "pending_independent_semantic_review", "render_allowed": False,
              "publish_allowed": False, "checked_at": now.isoformat(), "reason": "no current matching independent review"}
    required=criteria_for(plan)
    report["required_criteria"]=list(required)
    matching = [row for row in reviews if all(row.get(k) == v for k,v in bound.items())]
    if not matching:
        return report
    try:
        if len(matching) != 1:
            raise ValueError("ambiguous review records")
        row = matching[0]
        if row.get("reviewer") != REVIEWER or row.get("revision") != REVISION or row.get("scope") != "independent_pre_render":
            raise ValueError("reviewer or contract not recognized")
        if row.get("publish_allowed") is not False:
            raise ValueError("unexpected publication permission")
        timestamp = datetime.fromisoformat(row["checked_at"])
        if timestamp.tzinfo is None or timestamp > now:
            raise ValueError("invalid review timestamp")
        verdict = row["decision"]
        if verdict not in ("approved","rejected"):
            raise ValueError("invalid review decision")
        criteria = row["criteria"]
        if set(criteria) != set(required):
            raise ValueError("incomplete criteria")
        for key in required:
            item = criteria[key]
            quote = item["quote"]
            if not isinstance(quote, str) or len(quote.strip()) < 8 or not (quote in plan["script"] or quote in plan["caption"]):
                raise ValueError("unbound review quotation: "+key)
            if key == "social_caption":
                paragraphs = plan["caption"].split("\n\n")
                # Title, three copy paragraphs, followed by sources, ID, and tags.
                if len(paragraphs) != 7 or not any(quote in p for p in paragraphs[1:4]):
                    raise ValueError("social caption review must quote the post copy")
            if not isinstance(item["reason"],str) or len(item["reason"].strip()) < 25 or item["decision"] not in ("approved","rejected"):
                raise ValueError("invalid review evidence: "+key)
        approved = all(criteria[k]["decision"] == "approved" for k in required)
        if "contextual_counterpoint" in required:
            item=criteria["contextual_counterpoint"]
            expected=plan["guided"]["counterpoint"]
            if item.get("applicability")!=expected["status"] or not isinstance(item.get("perspectives_checked"),list):
                raise ValueError("counterpoint applicability not independently reviewed")
            if item["decision"]=="approved" and set(item["perspectives_checked"])!={v["actor"] for v in expected["views"]}:
                raise ValueError("counterpoint perspectives not independently reviewed")
        if approved != (verdict == "approved"):
            raise ValueError("inconsistent review decision")
        if verdict == "approved" and (now-timestamp).total_seconds() > 86400:
            report["reason"] = "approval expired; new independent review required"
            return report
        # An exact rejected revision stays rejected; a changed script needs new review.
        report.update(status="semantic_approved" if approved else "semantic_rejected",
                      render_allowed=approved, reason="independent review record verified",
                      reviewer=REVIEWER, review_checked_at=row["checked_at"])
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        report.update(status="invalid_independent_review", reason=str(exc))
    return report

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--ledger",type=Path,default=DEFAULT_LEDGER)
    args=parser.parse_args()
    root=args.out
    if not (root/"plan.json").is_file():
        factory=json.loads((root/"factory_status.json").read_text())
        if factory.get("status")!="no_eligible_manuscript" or factory.get("publish_allowed") is not False:
            raise ValueError("missing expected manuscript")
        report={"revision":REVISION,"technical_status":"no_eligible_manuscript",
                "status":"no_eligible_manuscript","render_allowed":False,"publish_allowed":False}
    else:
        plan=json.loads((root/"plan.json").read_text())
        if (root/"script.txt").read_bytes()!=plan["script"].encode() or (root/"caption.txt").read_bytes()!=plan["caption"].encode():
            raise ValueError("draft artifact mismatch")
        report=assess(plan,load_reviews(args.ledger))
    (root/"editorial_readiness.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Technical:",report["technical_status"],"; Editorial:",report["status"],"; render_allowed:",report["render_allowed"],"; publish_allowed: false")
    if report["status"]!="semantic_approved":
        print("::notice::Editorial release remains blocked: "+report["status"])
    output=os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output,"a",encoding="utf-8") as f:
            f.write("render_allowed="+str(report["render_allowed"]).lower()+"\neditorial_status="+report["status"]+"\n")
    if report["status"]=="invalid_independent_review":
        raise SystemExit("Invalid independent review evidence")

if __name__=="__main__":
    main()
