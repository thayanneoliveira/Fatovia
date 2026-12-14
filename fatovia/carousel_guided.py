"""FatoVia clean, continuous carousel contract. Author does not approve.
Seven cards, versioned private narrative, independent semantic and exact JPEG gates.
"""
import json,hashlib,copy,re,unicodedata
from datetime import datetime
from pathlib import Path
from .reel_guided import source_spans,reject_unbound_attribution
REVISION="guided-carousel-v2"
REVIEW="carousel-semantic-v1"
LEGACY_CAPTION_CONTRACT="carousel-operative-caption-v1"
OPERATIVE_CAPTION_CONTRACT="carousel-contextual-caption-v2"
MATRICES=("cotidiano_politica","quebra_percepcao","perspectivas","descoberta","explicacao_legislativa")
ROLES=("hook","context","mechanism","policy","consequence","perspective","limit","reflection","closing")
CRITERIA=("factual_accuracy","neutrality","continuity","clarity","one_idea_per_card","contextual_counterpoint","visual_relevance","closing")
DRAFTS=Path("data/carousel_guided_drafts.json")
REVIEWS=Path("data/carousel_semantic_reviews.json")
MEDIA_REVIEWS=Path("data/carousel_visual_reviews.json")
VISUAL_CONTRACT="carousel-visual-v1"
def sha(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def read(path,key):
    if not Path(path).is_file():return []
    d=json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("revision")!=REVISION or not isinstance(d.get(key),list):raise ValueError("invalid carousel ledger")
    return d[key]
def enabled(policy):
    return policy.get("autonomy_contract",{}).get("carousel_narrative",{}).get("status")=="enabled_after_ci"
def source(item):
    from . import cnj_carousel_pilot as cnj
    d={k:item.get(k) for k in ("id","version","title","summary","stage","stage_date","source_url","public_url","observation")}
    if cnj.is_cnj(item):
        d.update(topic_id=item.get("topic_id"),dossier_sha256=cnj.DOSSIER,claims_sha256=cnj.CLAIMS)
    return d
def catalog(item, source_context=None):
    from . import cnj_carousel_pilot as cnj
    if cnj.is_cnj(item):
        if source_context is not None:
            raise ValueError("CNJ must use its documentary dossier")
        return cnj.catalog(item)
    d={k:{"excerpt":v,"url":item["source_url"]} for k,v in source_spans(item).items()}
    if str(item["id"]).startswith("civic:"):
        from .civic import cards,METHODS,key
        for i,(head,body,_) in enumerate(cards(item),1):
            d["C"+str(i)]={"excerpt":head+" | "+body,"url":METHODS[key(item)],"kind":"controlled_explanation"}
    else:
        d["S1"]={"excerpt":item["title"]+" | "+item["stage_date"]+" | "+item["stage"],"url":item["source_url"],"kind":"procedural_record"}
    if source_context is not None:
        from .carousel_source import evidence
        d.update(evidence(item,source_context))
    return d
def clean(x,lo,hi,words=None):
    return isinstance(x,str) and lo<=len(x)<=hi and x==x.strip() and not re.search(r"[\r\n]",x) and (words is None or len(x.split())<=words)
def _guard_annual_need(text):
    """The source makes the annual condition about the need, not contract term."""
    folded="".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))
    if re.search(r"contratos?(?: temporarios?)?\s+(?:para|por|de|com prazo de)\s+todo o ano letivo\b",folded):
        raise ValueError("annual_need_is_not_nominal_contract_term")

def _caption_refs(item,draft,context,evidence,annual_need):
    contract=draft.get("operative_caption_contract")
    from . import cnj_carousel_pilot as cnj
    if cnj.is_cnj(item):
        if contract!=cnj.CAPTION_CONTRACT or context is not None:
            raise ValueError("CNJ caption dossier binding required")
        from .reel_social_caption import validate_context_references
        ids=validate_context_references(draft["caption_context"],draft.get("caption_evidence"),
                 {k:v["excerpt"] for k,v in evidence.items()},metadata=item["title"],
                 operative_ids={"C1","C2","C3"})
        if not ids:
            raise ValueError("CNJ caption evidence missing")
        reject_unbound_attribution(draft["caption_context"],[evidence[k]["excerpt"] for k in ids])
        return ids
    if contract is None:
        return None   # Historical draft bytes, matrices, and independent reviews remain exact.
    if contract not in (LEGACY_CAPTION_CONTRACT,OPERATIVE_CAPTION_CONTRACT) or context is None or not item["id"].startswith("camara:"):
        raise ValueError("carousel caption evidence contract")
    from .reel_social_caption import numerals, sentence_units, validate_context_references
    if contract==OPERATIVE_CAPTION_CONTRACT:
        ids=validate_context_references(draft["caption_context"],draft.get("caption_evidence"),
               {k:v["excerpt"] for k,v in evidence.items()},metadata=item["title"])
        reject_unbound_attribution(draft["caption_context"],[evidence[k]["excerpt"] for k in ids])
        if annual_need:_guard_annual_need(draft["caption_context"])
        return ids
    # Keep the old form readable for already produced and reviewed media only.

    units=sentence_units(draft["caption_context"])
    rows=draft.get("caption_evidence")
    if not isinstance(rows,list) or not 1<=len(units)<=8 or len(rows)!=len(units):
        raise ValueError("carousel caption needs one exact evidence row per sentence")
    for unit,row in zip(units,rows):
        if not isinstance(row,dict) or set(row)!={"quote","evidence_ids"} or row["quote"]!=unit:
            raise ValueError("carousel caption quote does not cover final text")
        ids=row["evidence_ids"]
        if (not isinstance(ids,list) or not 1<=len(ids)<=4
                or any(not isinstance(k,str) or k not in evidence for k in ids)
                or len(set(ids))!=len(ids) or not any(k.startswith("D") for k in ids)):
            raise ValueError("legislative caption requires operative evidence IDs")
        excerpts=[evidence[k]["excerpt"] for k in ids]
        reject_unbound_attribution(unit,excerpts)
        # Token matching flags unsupported explicit numbers; it cannot prove entailment.
        if numerals(unit)-numerals(" ".join([item["title"],*excerpts])):
            raise ValueError("caption numeric claim missing from cited evidence")
    if annual_need:_guard_annual_need(draft["caption_context"])
    return rows

def validate(item,draft):
    if not isinstance(draft,dict) or draft.get("revision")!=REVISION or draft.get("source_sha256")!=sha(source(item)) or draft.get("id")!=item["id"] or draft.get("version")!=item["version"] or draft.get("publish_allowed") is not False:raise ValueError("carousel source or revision mismatch")
    if draft.get("matrix") not in MATRICES or not clean(draft.get("matrix_reason"),12,300):raise ValueError("carousel matrix")
    cards=draft.get("cards"); context=draft.get("source_context"); evidence=catalog(item,context)
    annual_need=(draft.get("operative_caption_contract") in (LEGACY_CAPTION_CONTRACT,OPERATIVE_CAPTION_CONTRACT)
                 and item["id"].startswith("camara:") and any(
                     "necessidade que se estenda por todo o ano letivo" in v["excerpt"].casefold()
                     for k,v in evidence.items() if k.startswith("D")))
    if not isinstance(cards,list) or len(cards)!=7:raise ValueError("seven cards required")
    for i,c in enumerate(cards):
        if not isinstance(c,dict) or c.get("role") not in ROLES:raise ValueError("carousel role")
        if (i==0)!=(c["role"]=="hook") or (i==6)!=(c["role"]=="closing"):raise ValueError("carousel opening/closing")
        if not clean(c.get("label"),3,32,5) or not clean(c.get("headline"),8,90,15) or not clean(c.get("body"),0 if i==6 else 12,210,32):raise ValueError("carousel text budget")
        ids=c.get("evidence_ids")
        if not isinstance(ids,list) or not 1<=len(ids)<=4 or any(not isinstance(k,str) or k not in evidence for k in ids) or len(set(ids))!=len(ids):raise ValueError("carousel evidence IDs")
        authored=c["headline"]+" "+c["body"]
        reject_unbound_attribution(authored,[evidence[k]["excerpt"] for k in ids])
        if annual_need:_guard_annual_need(authored)
        if context is not None and c["role"] in ("mechanism","policy","consequence","limit") and not any(k.startswith("D") for k in ids):
            raise ValueError("legislative explanation requires the operative text")
        if item["id"].startswith("civic:") and c["role"] in ("mechanism","policy","consequence","perspective") and not any(k.startswith("C") for k in ids):
            raise ValueError("civic explanation must reference specific controlled context, not just observation")
        visual=c.get("visual")
        if not isinstance(visual,dict) or visual.get("kind") not in ("none","comparison","flow"):raise ValueError("carousel visual type")
        if visual["kind"]=="none":
            if visual.get("labels",[])!=[]:raise ValueError("unnecessary visual labels")
        else:
            labels=visual.get("labels")
            if not isinstance(labels,list) or len(labels)!=2 or any(not clean(v,2,32,5) for v in labels) or labels[0]==labels[1]:raise ValueError("carousel visual labels")
            if not clean(visual.get("purpose"),12,180):raise ValueError("carousel visual purpose")
    if not any(c["role"] in ("mechanism","policy") for c in cards[1:6]):raise ValueError("specific mechanism missing")
    if len({c["headline"].casefold() for c in cards})!=7:raise ValueError("repeated headline")
    cp=draft.get("counterpoint")
    if not isinstance(cp,dict) or cp.get("status") not in ("applicable","not_applicable") or not clean(cp.get("reason"),20,450):raise ValueError("counterpoint insufficient or unjustified")
    if cp["status"]=="applicable":
        if not any(c["role"]=="perspective" for c in cards[1:6]):raise ValueError("counterpoint must be narrated, not merely a procedural limit")
        if not any(c["role"] in ("mechanism","consequence","policy","perspective") for c in cards[1:6]):raise ValueError("counterpoint needs mechanism")
    for k in ("save_cta","share_cta"):
        if not clean(draft.get(k),12,115,19):raise ValueError("CTA budget")
    if not clean(draft.get("caption_context"),30,650,100):raise ValueError("complementary caption required")
    _caption_refs(item,draft,context,evidence,annual_need)
    return draft
def bind(item,draft):
    validate(item,draft)
    return {"id":item["id"],"version":item["version"],"draft_sha256":sha(draft),"source_sha256":sha(source(item))}
def assessment(item,draft,now,reviews=None):
    binding=bind(item,draft)
    rows=[r for r in (read(REVIEWS,"reviews") if reviews is None else reviews) if all(r.get(k)==v for k,v in binding.items())]
    if not rows:return "pending_independent_semantic_review"
    try:
        if len(rows)!=1:raise ValueError("ambiguous review")
        r=rows[0]
        if r.get("reviewer")!="fatovia_supervisor" or r.get("contract")!=REVIEW or r.get("publish_allowed") is not False:raise ValueError("reviewer")
        checked=datetime.fromisoformat(r["checked_at"])
        if checked.tzinfo is None or checked>now:raise ValueError("timestamp")
        criteria=r["criteria"]; checks=r["cards"]
        if set(criteria)!=set(CRITERIA) or len(checks)!=7:raise ValueError("criteria or cards")
        corpus=" ".join(c["headline"]+" "+c["body"] for c in draft["cards"])+" "+draft["caption_context"]+" "+draft["save_cta"]+" "+draft["share_cta"]
        def valid(x,text):
            return x.get("decision") in ("approved","rejected") and clean(x.get("quote"),8,220) and x["quote"] in text and clean(x.get("reason"),25,650)
        if any(not valid(x,corpus) for x in criteria.values()):raise ValueError("criterion evidence")
        for i,(card,check) in enumerate(zip(draft["cards"],checks),1):
            if check.get("card")!=i or not valid(check,card["headline"]+" "+card["body"]):raise ValueError("card evidence")
        if criteria["contextual_counterpoint"].get("applicability")!=draft["counterpoint"]["status"]:raise ValueError("counterpoint review")
        ok=all(x["decision"]=="approved" for x in list(criteria.values())+checks)
        if r["decision"]!=("approved" if ok else "rejected"):raise ValueError("inconsistent verdict")
        return "semantic_approved" if ok else "semantic_rejected"
    except (ValueError,KeyError,TypeError,AttributeError):return "invalid_independent_review"
def select(item,now,drafts=None,reviews=None):
    rows=[d for d in (read(DRAFTS,"drafts") if drafts is None else drafts) if d.get("id")==item["id"] and d.get("version")==item["version"] and d.get("source_sha256")==sha(source(item))]
    for d in reversed(rows):
        try:
            if assessment(item,d,now,reviews)=="semantic_approved":return d
        except (ValueError,KeyError,TypeError):continue
    return None
def caption(item,d):
    civic=item["id"].startswith("civic:")
    context="Fonte oficial: "+item["public_url"]+"\nAPI: "+item["source_url"]
    from . import cnj_carousel_pilot as cnj
    if cnj.is_cnj(item):
        context=item["title"]+" | "+cnj.NORM+"\nResolução CNJ 215/2015 | "+cnj.CONSOLIDATED+"\nPainel CNJ | "+cnj.PANEL
    elif civic:
        from .civic import METHODS,key
        context+="\nMetodologia: "+METHODS[key(item)]
    else:
        if d.get("source_context") is not None: context+="\nInteiro teor: "+d["source_context"]["url"]
        context+="\n"+item["title"]+" | Registro de "+item["stage_date"]+". Proposta não equivale a lei vigente."
    return d["cards"][0]["headline"]+"\n\n"+d["caption_context"]+"\n\n"+d["save_cta"]+" "+d["share_cta"]+"\n\n"+context+"\nID editorial: "+item["id"]+"/"+item["version"]+"/"+REVISION+"\n#FatoVia #Cidadania #PoliticasPublicas"
def matrix(item,d):
    validate(item,d)
    evidence=catalog(item,d.get("source_context"))
    result={"policy":REVISION,"document_id":item["id"],"version":item["version"],"draft_sha256":sha(d),"entries":[{"location":"card_%02d"%i,"text":c["headline"]+" | "+c["body"],"visual":c["visual"],"evidence":[evidence[k] for k in c["evidence_ids"]]} for i,c in enumerate(d["cards"],1)],"caption":caption(item,d),"limitation":"Literal source binding is not entailment; independent semantic review required."}
    if d.get("operative_caption_contract")==LEGACY_CAPTION_CONTRACT:
        result["caption_evidence"]=[{"quote":row["quote"],"evidence":[evidence[k] for k in row["evidence_ids"]]} for row in d["caption_evidence"]]
    elif d.get("operative_caption_contract") in (OPERATIVE_CAPTION_CONTRACT,"cnj-pilot-context-v1"):
        result["caption_evidence"]=[evidence[key] for key in d["caption_evidence"]]
    return result

def media_assessment(item,hashes,now,reviews=None):
    """Independent review of actual card bytes, not a claim that reconstruction proves quality."""
    binding={**bind(item,item["guided_carousel"]),"card_sha256":hashes}
    rows=[r for r in (read(MEDIA_REVIEWS,"reviews") if reviews is None else reviews) if all(r.get(k)==v for k,v in binding.items())]
    if not rows:return "pending_independent_visual_review"
    try:
        if len(rows)!=1:raise ValueError("ambiguous visual review")
        r=rows[0]
        if r.get("reviewer")!="fatovia_supervisor" or r.get("contract")!=VISUAL_CONTRACT or r.get("publish_allowed") is not False:raise ValueError("visual reviewer")
        stamp=datetime.fromisoformat(r["checked_at"])
        if stamp.tzinfo is None or stamp>now:raise ValueError("timestamp")
        checks=r["cards"]
        if len(hashes)!=7 or len(checks)!=7:raise ValueError("visual cards")
        for i,(x,h) in enumerate(zip(checks,hashes),1):
            if x.get("card")!=i or x.get("sha256")!=h or not clean(x.get("reason"),25,650):raise ValueError("visual card evidence")
            if any(type(x.get(k)) is not bool for k in ("complete_text","legible","no_overlap","explanatory_visual")):raise ValueError("visual criteria")
        ok=all(x[k] for x in checks for k in ("complete_text","legible","no_overlap","explanatory_visual"))
        if r.get("decision")!=("approved" if ok else "rejected"):raise ValueError("visual decision")
        return "visual_approved" if ok else "visual_rejected"
    except (ValueError,KeyError,TypeError,AttributeError):return "invalid_independent_visual_review"

def attempted(item,jobs):
    return sum(any(sha(d)==sha(source(item)) for d in j.get("documents",[])) for j in jobs)
