"""Independent pre-render documentary review. No authoring imports or publish calls."""
import hashlib
import json
import re
from .engine import validate_candidate, fresh_stage
from .evidence import verify_live, source_ok
from .claim_audit import RULES, norm, numbers

REVISION = "reel-documentary-review-v1"
def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()
def snapshot(item):
    return digest(json.dumps(item,ensure_ascii=False,sort_keys=True,separators=(",",":")))

def review(plan, now, live=verify_live, history=()):
    item=plan.get("source",{})
    result={"revision":REVISION,"reviewer":"independent_documentary_rules",
            "id":plan.get("id"),"version":plan.get("version"),
            "checked_at":now.isoformat(),"decision":"rejected","publish_allowed":False,
            "semantic_review":"required","issues":[],"checks":{},
            "limitations":"Documentary and mechanical checks only; semantic accuracy, narrative originality and audiovisual quality require separate review."}
    issues=result["issues"]
    checks=result["checks"]
    try:
        script=plan["script"]; caption=plan["caption"]; excerpt=plan["documentary_excerpt"]
        result.update(script_sha256=digest(script),caption_sha256=digest(caption),source_sha256=snapshot(item))
        checks["identity"]=(plan.get("scope")=="research_draft" and plan.get("publish_allowed") is False
            and plan["id"]=="reel:"+item["id"].replace(":","-") and source_ok(item))
        checks["integrity"]=(plan["script_sha256"]==digest(script) and
            plan["source_snapshot_sha256"]==digest(item["summary"]))
        checks["source"]=(not validate_candidate(item) and fresh_stage(item,now) and live(item))
        lines=script.splitlines()
        checks["structure"]=(len(lines)==12 and len(set(lines))==12 and
            90<=len(script.split())<=250 and all(4<=len(l.split())<=45 for l in lines)
            and len(plan["shots"])==12 and plan["voice"]=="Algenib" and plan["visual_revision"]=="V6")
        checks["attribution"]=(isinstance(excerpt,str) and bool(excerpt.strip()) and excerpt in item["summary"]
            and any('"'+excerpt+'"' in l and ("ementa" in l.casefold()) for l in lines)
            and '"'+excerpt+'"' in caption and item["public_url"] in caption and item["title"] in script
            and (excerpt==item["summary"] or ("trecho" in script.casefold() and "texto integral" in caption.casefold())))
        checks["substantive_anchor"]=(len(excerpt.split())>=8 and any(
            len(word)>=6 for word in re.findall(r"\w+",excerpt) if word.casefold() not in {"dispõe","sobre","projeto","proposição","altera"}))
        checks["questions"]=(len(plan["questions"])==2 and len(set(plan["questions"]))==2
            and all(q.endswith("?") and q in lines for q in plan["questions"]))
        # Exclude attributed exact source text and a narrowly defined explicit uncertainty sentence.
        # Rules flag risky claims; absence of matches does not prove semantic neutrality.
        safe_uncertainty="O documento, sozinho, não diz se a medida ainda está em discussão ou já entrou em vigor."
        authored=script.replace('"'+excerpt+'"',"").replace(safe_uncertainty,"")+"\n"+caption.replace('"'+excerpt+'"',"")
        findings=[k for k,p in RULES.items() if re.search(p,norm(authored))]
        # The caption contains its own editorial identifier, not a substantive number.
        authored=authored.replace("ID editorial: "+plan["id"]+"/"+plan["version"],"").replace(item["public_url"],"")
        allowed={re.sub(r"\s+","",v) for v in numbers(item["title"]+" "+item["summary"]+" "+item["stage"]+" "+item["stage_date"])}
        unexpected={re.sub(r"\s+","",v) for v in numbers(authored)}-allowed
        checks["risk_triage"]=not findings and not unexpected
        result["risk_findings"]=findings
        result["unexpected_numbers"]=sorted(unexpected)
        checks["not_exact_duplicate"]=not any(isinstance(h,dict) and h.get("script_sha256")==result["script_sha256"] for h in history)
        checks["documentary_status_caution"]="não diz se a medida ainda está em discussão" in script and "não comprova aprovação" in caption
        checks["caption_bounds"]=50<=len(caption)<=2200
        issues.extend(k for k,v in checks.items() if not v)
    except (KeyError,TypeError,ValueError,AttributeError,OSError) as exc:
        issues.append("invalid_review_input:"+type(exc).__name__)
    if not issues:
        result["decision"]="documentary_checks_passed"
    return result
