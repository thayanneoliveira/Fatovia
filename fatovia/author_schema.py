"""Compact provider transport schemas; local canonical validators remain authoritative."""
from .reel_guided import MATRICES, TOPICS, KINDS
def string(values=None):
    return {"type":"string",**({"enum":list(values)} if values is not None else {})}
def obj(**props):
    return {"type":"object","properties":props,"required":list(props)}
def arr(item,lo=None,hi=None):
    return {"type":"array","items":item,**({"minItems":lo} if lo is not None else {}),**({"maxItems":hi} if hi is not None else {})}
def reel_schema(operative=False):
    # The author does not duplicate actor labels and role/status flags.
    normal=obj(text=string(),role=string(("context","mechanism","consequence")),kind=string(sorted(KINDS)),evidence_ids=arr(string()),visual=string())
    perspective=obj(text=string(),actor=string(),kind=string(("documentary","interpretation","hypothetical")),evidence_ids=arr(string()),visual=string())
    reflection=obj(question=string(),answer=string(),kind=string(sorted(KINDS)),evidence_ids=arr(string()),visual=string())
    draft=obj(source_id=string(),title=string(),topic=string(TOPICS),reason=string(),matrix=string(MATRICES),matrix_reason=string(),caption_context=string(),before=arr(normal),perspectives=arr(perspective),after=arr(normal),closing_reflection=reflection,counterpoint_reason=string())
    if operative:
        draft["properties"]["caption_evidence"]=reel_caption_evidence_schema()
        draft["required"].append("caption_evidence")
        draft["properties"]["caption_alternate_context"]=string()
    return obj(manuscripts=arr(draft,0,1),rejected=arr(obj(source_id=string(),reason=string()),0,3))
def reel_caption_evidence_schema():
    return arr(string(),1,6)
def canonical_reel(raw):
    """Only transform transport fields; never generate, rewrite or omit narrative."""
    if not isinstance(raw,dict):raise ValueError("manuscript shape")
    if not any(k in raw for k in ("before","perspectives","after","closing_reflection")):
        # Canonical persisted and older mock responses are validated as-is.
        return raw
    if "blocks" in raw or "counterpoint" in raw:raise ValueError("ambiguous reel transport")
    groups=[raw.get(k) for k in ("before","perspectives","after")]
    if any(not isinstance(g,list) or any(not isinstance(x,dict) for x in g) for g in groups):raise ValueError("invalid reel section arrays")
    before,views,after=groups
    if len(views) not in (0,2,3,4):raise ValueError("paired perspectives required; found "+str(len(views)))
    if any(x.get("role")=="perspective" or x.get("actor") for x in before+after):raise ValueError("perspectives belong in paired section")
    if any("role" in x for x in views):raise ValueError("ambiguous perspective role")
    blocks=[*before,*[{**x,"role":"perspective"} for x in views],*after]
    if "closing_reflection" in raw:
        closing=raw["closing_reflection"]
        if not isinstance(closing,dict) or set(closing)!={"question","answer","kind","evidence_ids","visual"}:
            raise ValueError("invalid structured closing reflection")
        question,answer=closing["question"],closing["answer"]
        if not isinstance(question,str) or question!=question.strip() or not question.endswith("?") or question.count("?")!=1:
            raise ValueError("closing reflection requires one direct question")
        if not isinstance(answer,str) or answer!=answer.strip() or "?" in answer:
            raise ValueError("closing reflection answer must be a statement or empty")
        if not before or any(x.get("role")=="reflection" for x in before+after):
            raise ValueError("closing reflection must be separate from the opening and ordinary blocks")
        blocks.append({k:closing[k] for k in ("kind","evidence_ids","visual")} | {
            "role":"reflection","text":question+(" "+answer if answer else "")})
    return {**{k:v for k,v in raw.items() if k not in ("before","perspectives","after","closing_reflection","counterpoint_reason")},"blocks":blocks,"counterpoint":{"status":"applicable" if views else "not_applicable","reason":raw["counterpoint_reason"]}}
def carousel_schema():
    from .carousel_guided import MATRICES as C,ROLES
    visual=obj(kind=string(("none","comparison","flow")),labels=arr(string()),purpose=string())
    card=obj(role=string(ROLES),label=string(),headline=string(),body=string(),evidence_ids=arr(string()),visual=visual)
    card["properties"]["alternate_headline"]=string()
    draft=obj(id=string(),version=string(),matrix=string(C),matrix_reason=string(),cards=arr(card,7,7),counterpoint=obj(status=string(("applicable","not_applicable")),reason=string()),save_cta=string(),share_cta=string(),caption_context=string(),caption_evidence=arr(string(),1,6))
    # Keep schemas small: per-source accounting and distinct IDs are local checks.
    return obj(drafts=arr(draft),rejected=arr(obj(id=string(),reason=string())))

def canonical_carousel(raw):
    """Opening/closing are position-derived; preserve all authored words, visuals and evidence.
    The independent reviewer still decides whether the opening and ending actually work.
    """
    if not isinstance(raw,dict):raise ValueError("carousel transport shape")
    cards=raw.get("cards")
    if not isinstance(cards,list) or len(cards)!=7 or any(not isinstance(c,dict) for c in cards):
        raise ValueError("seven cards required")
    return {**raw,"cards":[{**{k:v for k,v in c.items() if k!="alternate_headline"},"role":"hook" if i==0 else "closing" if i==6 else c.get("role")} for i,c in enumerate(cards)]}


def bind_offered_sources(schema, catalogs, *, carousel):
    """Constrain provider choices. Local validation still binds each exact source."""
    if not catalogs:
        return schema
    fields = schema["properties"]
    name, ident = ("drafts", "id") if carousel else ("manuscripts", "source_id")
    draft = fields[name]["items"]["properties"]
    ids = sorted({key[0] for key in catalogs})
    draft[ident] = string(ids)
    fields["rejected"]["items"]["properties"][ident] = string(ids)
    evidence = sorted({k for catalog in catalogs.values() for k in catalog})
    if carousel:
        draft["version"] = string(sorted({key[1] for key in catalogs}))
        draft["cards"]["items"]["properties"]["evidence_ids"] = arr(string(evidence), 1, 4)
    if "caption_evidence" in draft and evidence:
        draft["caption_evidence"] = arr(string(evidence), 1, 6)
    return schema
