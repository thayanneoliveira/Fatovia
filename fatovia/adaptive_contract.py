"""Canonical adaptive narrative handoff. No authoring, network calls or publication."""
import hashlib
import json
from pathlib import Path

REVISION="adaptive-contextual-v1"
CONTRACT="adaptive-chain-v2"
from .reel_guided import REVISION as GUIDED_REVISION, PERSPECTIVE_POLICY, EVIDENCE_SCHEME, MATRICES, validate_plan
PREFIX="reel:editorial-camara-"
AUTHOR_MODELS=("gemini-3.8-flash","gemini-3.5-flash-lite")
AUTHOR_MAX_CALLS=2

def sha(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def adaptive(item):
    return str(item.get("id","")).startswith(PREFIX) or item.get("manuscript_origin")==REVISION

def policy_check(policy):
    p=policy["autonomy_contract"]
    if (p["adaptive_narrative"]["revision"]!=REVISION or p["adaptive_narrative"]["handoff_revision"]!=CONTRACT
        or p["adaptive_narrative"].get("guided_revision")!=GUIDED_REVISION or p["adaptive_narrative"].get("perspective_policy")!=PERSPECTIVE_POLICY or p["adaptive_narrative"].get("evidence_scheme")!=EVIDENCE_SCHEME or p["adaptive_narrative"].get("matrices")!=list(MATRICES)
        or p["adaptive_narrative"].get("author_models")!=list(AUTHOR_MODELS) or p["adaptive_narrative"].get("max_author_calls")!=AUTHOR_MAX_CALLS
        or p["max_spend_brl"]!=0 or p["daily_caps"]!={"carousel":4,"reel":1} or p["no_minimum_count"] is not True):
        raise ValueError("adaptive chain policy mismatch")
    return True

def plan_hash(plan):
    if not adaptive(plan) or plan.get("manuscript_origin")!=REVISION or plan.get("publish_allowed") is not False:
        raise ValueError("not an adaptive manuscript")
    if plan.get("scope")!="editorial_draft" or plan.get("voice")!="Algenib" or plan.get("visual_revision")!="V6":
        raise ValueError("adaptive scope or audiovisual contract")
    if plan.get("author_model") not in AUTHOR_MODELS:raise ValueError("unrecognized adaptive author model")
    shots=plan["shots"]; intents=plan["scene_intents"]; evidence=plan["beat_evidence"]
    if len(shots)!=12 or len(intents)!=12 or len(evidence)!=12 or [x["line"] for x in shots]!=list(range(12)):
        raise ValueError("adaptive scene alignment")
    if any(not isinstance(s,str) or not s.strip() for s in intents):raise ValueError("missing scene intent")
    if hashlib.sha256(plan["script"].encode()).hexdigest()!=plan["script_sha256"]:raise ValueError("adaptive script changed")
    validate_plan(plan)
    return sha(plan)

def review_seal(plan,reviews,now):
    from .reel_editorial_readiness import assess,bindings
    digest=plan_hash(plan)
    verdict=assess(plan,reviews,now)
    if verdict["status"]!="semantic_approved" or verdict["render_allowed"] is not True:
        raise ValueError("adaptive independent semantic review required")
    bound=bindings(plan)
    matches=[row for row in reviews if all(row.get(k)==v for k,v in bound.items())]
    if len(matches)!=1:raise ValueError("ambiguous semantic review")
    return {"revision":CONTRACT,"guided_revision":GUIDED_REVISION,"evidence_scheme":EVIDENCE_SCHEME,"plan_sha256":digest,"review_sha256":sha(matches[0]),
            "id":plan["id"],"version":plan["version"],"script_sha256":plan["script_sha256"],
            "caption_sha256":bound["caption_sha256"],"source_sha256":bound["source_sha256"]}

def queue_matches(item,approval,reviews):
    if not adaptive(item):return True
    seal=item.get("adaptive_handoff")
    if not isinstance(seal,dict) or seal!=approval.get("adaptive_handoff") or seal.get("revision")!=CONTRACT or seal.get("guided_revision")!=GUIDED_REVISION or seal.get("evidence_scheme")!=EVIDENCE_SCHEME:
        return False
    if any(seal.get(k)!=item.get(k) for k in ("id","version","script_sha256")):return False
    if seal.get("caption_sha256")!=hashlib.sha256(item["caption"].encode()).hexdigest():return False
    if any(not isinstance(seal.get(k),str) or len(seal[k])!=64 for k in ("plan_sha256","source_sha256","review_sha256")):return False
    records=[r for r in reviews if all(r.get(k)==seal.get(k) for k in ("id","version","script_sha256","caption_sha256","source_sha256","plan_sha256"))]
    return len(records)==1 and records[0].get("decision")=="approved" and records[0].get("criteria",{}).get("contextual_counterpoint",{}).get("decision")=="approved" and records[0].get("publish_allowed") is False and sha(records[0])==seal["review_sha256"]
