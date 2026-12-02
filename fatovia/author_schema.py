"""Compact provider transport schemas; local canonical validators remain authoritative."""
from .reel_guided import MATRICES, TOPICS, KINDS
def string(values=None):
    return {"type":"string",**({"enum":list(values)} if values is not None else {})}
def obj(**props):
    return {"type":"object","properties":props,"required":list(props)}
def arr(item,lo=None,hi=None):
    return {"type":"array","items":item,**({"minItems":lo} if lo is not None else {}),**({"maxItems":hi} if hi is not None else {})}
def reel_schema():
    # The author does not duplicate actor labels and role/status flags.
    normal=obj(text=string(),role=string(("context","mechanism","consequence","reflection")),kind=string(sorted(KINDS)),evidence_ids=arr(string()),visual=string())
    perspective=obj(text=string(),actor=string(),kind=string(("documentary","interpretation","hypothetical")),evidence_ids=arr(string()),visual=string())
    draft=obj(source_id=string(),title=string(),topic=string(TOPICS),reason=string(),matrix=string(MATRICES),matrix_reason=string(),caption_context=string(),before=arr(normal),perspectives=arr(perspective),after=arr(normal),counterpoint_reason=string())
    return obj(manuscripts=arr(draft,0,1),rejected=arr(obj(source_id=string(),reason=string()),0,1))
def canonical_reel(raw):
    """Only transform transport fields; never generate, rewrite or omit narrative."""
    if not isinstance(raw,dict):raise ValueError("manuscript shape")
    if not any(k in raw for k in ("before","perspectives","after")):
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
    return {**{k:v for k,v in raw.items() if k not in ("before","perspectives","after","counterpoint_reason")},"blocks":blocks,"counterpoint":{"status":"applicable" if views else "not_applicable","reason":raw["counterpoint_reason"]}}
def carousel_schema():
    from .carousel_guided import MATRICES as C,ROLES
    visual=obj(kind=string(("none","comparison","flow")),labels=arr(string()),purpose=string())
    card=obj(role=string(ROLES),label=string(),headline=string(),body=string(),evidence_ids=arr(string()),visual=visual)
    draft=obj(id=string(),version=string(),matrix=string(C),matrix_reason=string(),cards=arr(card,7,7),counterpoint=obj(status=string(("applicable","not_applicable")),reason=string()),save_cta=string(),share_cta=string(),caption_context=string())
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
    return {**raw,"cards":[{**c,"role":"hook" if i==0 else "closing" if i==6 else c.get("role")} for i,c in enumerate(cards)]}
