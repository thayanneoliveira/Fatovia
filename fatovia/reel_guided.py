"""Guided narrative compiler: editorial blocks -> V6 alignment units.
Never writes narration, invents arguments, or approves a manuscript.
"""
import re
from functools import lru_cache

from .carousel_source import evidence as operative_evidence

REVISION="guided-narrative-v1"
MATRICES={
    "perspectives":"Problema concreto, perspectivas relevantes e consequências; comparar sem tomar partido.",
    "discovery":"Partir de algo familiar, revelar a conexão, explicar mecanismo e importância.",
    "perception_reality":"Contrastar percepção e evidência; explicar a diferença sem falsa equivalência.",
    "domino":"Explicar a cadeia causal, condições e possíveis consequências para os atores.",
    "investigation":"Pergunta ou observação relevante, contexto, evidências, limites e implicações.",
}
PERSPECTIVE_POLICY="contextual-counterpoint-v1"
EVIDENCE_SCHEME="numbered-source-spans-v1"
KINDS={"documentary","interpretation","hypothetical","transition"}
ROLES={"context","mechanism","perspective","consequence","reflection"}
SHOTS={
    "context":("human_hook","context_detail","street"),
    "mechanism":("document","document_detail","mechanism","mechanism_detail"),
    "perspective":("people","comparison","tradeoff"),
    "consequence":("mechanism_detail","tradeoff","people"),
    "reflection":("reflection","context_detail","people"),
}
SOURCE_CONTEXT="source_context"
TOPICS=("economia","saude","educacao","seguranca","ambiente","tecnologia","infraestrutura")
def clean(s,minimum=8,maximum=1500):
    return isinstance(s,str) and minimum<=len(s.strip())<=maximum and s==s.strip() and not re.search(r"[\r\n]",s)
def source_spans(document):
    """Stable, overlapping literal word spans; never synthesize source text."""
    summary=document["summary"]
    if not isinstance(summary,str) or not summary.strip():raise ValueError("empty source")
    result={}
    for line in summary.splitlines():
        words=list(re.finditer(r"\S+",line))
        start=0
        while start<len(words):
            end=min(start+18,len(words))
            quote=line[words[start].start():words[end-1].end()]
            if clean(quote,8,10000) and quote not in result.values():
                result["E"+str(len(result)+1)]=quote
            if end==len(words):break
            start=end-5
    if SOURCE_CONTEXT in document:
        result.update({k: v["excerpt"] for k, v in operative_evidence(document, document[SOURCE_CONTEXT]).items()})
    return result

def literal_source_anchor(document, anchor, catalog=None):
    """Older dossiers used exact substrings of ementa; new D anchors are exact excerpts."""
    if not clean(anchor,8,10000):
        return False
    if SOURCE_CONTEXT in document:
        catalog = source_spans(document) if catalog is None else catalog
        return anchor in set(catalog.values())
    return anchor in document["summary"]

def resolve_evidence(blocks,document):
    catalog=source_spans(document)
    if not isinstance(blocks,list):raise ValueError("guided blocks must be an array")
    normalized=[]
    for i,b in enumerate(blocks):
        if not isinstance(b,dict):raise ValueError("guided block shape")
        ids=b.get("evidence_ids")
        if not isinstance(ids,list) or not ids or len(ids)>4 or any(not isinstance(k,str) or k not in catalog for k in ids) or len(set(ids))!=len(ids):
            raise ValueError("source anchor IDs missing or invalid at block "+str(i))
        anchors=[catalog[k] for k in ids]
        if "anchors" in b and b["anchors"]!=anchors:
            raise ValueError("source anchor does not match catalog at block "+str(i))
        normalized.append({**b,"anchors":anchors})
    return normalized

def split_block(words,n):
    """Prefer sentence/punctuation boundaries; never add/delete/reorder words."""
    @lru_cache(None)
    def solve(start,left):
        if not left:return (0,()) if start==len(words) else None
        best=None
        for end in range(start+4,min(start+45,len(words))+1):
            remain=len(words)-end
            if not 4*(left-1)<=remain<=45*(left-1):continue
            tail=solve(end,left-1)
            if tail is None:continue
            penalty=0 if end==len(words) or words[end-1].endswith((".","!","?")) else 2 if words[end-1].endswith((",",";",":")) else 9
            cost=tail[0]+penalty+abs((end-start)-len(words)/n)/10
            candidate=(cost,(end,)+tail[1])
            if best is None or candidate<best:best=candidate
        return best
    solved=solve(0,n)
    if solved is None:return None
    out=[];start=0
    for end in solved[1]:out.append(" ".join(words[start:end]));start=end
    return solved[0],out

def segment(blocks):
    words=[b["text"].split() for b in blocks]
    # No editorial word-count threshold. Bound the actual V6 alignment workload,
    # not the story length: twelve units of 4–45 words; real audio duration is checked separately.
    total=sum(map(len,words))
    if not 12*4<=total<=12*45:raise ValueError("cannot fit twelve V6 alignment units: "+str(total)+" words")
    options=[]
    for group in words:
        row={}
        for n in range(1,min(12,len(group)//4)+1):
            result=split_block(group,n)
            if result is not None:row[n]=result
        options.append(row)
    @lru_cache(None)
    def allocate(i,left):
        if i==len(options):return (0,()) if left==0 else None
        best=None
        for n,(cost,_) in options[i].items():
            if n>left:continue
            tail=allocate(i+1,left-n)
            if tail is None:continue
            candidate=(cost+tail[0],(n,)+tail[1])
            if best is None or candidate<best:best=candidate
        return best
    allocation=allocate(0,12)
    if allocation is None:raise ValueError("guided narrative cannot align without changing text")
    beats=[];evidence=[];shots=[];intents=[];mapping=[]
    for i,(block,n) in enumerate(zip(blocks,allocation[1])):
        kinds=SHOTS[block["role"]]
        for j,text in enumerate(options[i][n][1]):
            line=len(beats);beats.append(text);mapping.append(i)
            evidence.append({"line":line,"kind":block["kind"],"anchors":block["anchors"]})
            shots.append(kinds[j%len(kinds)])
            intents.append(block["visual"]+" | unidade "+str(j+1)+" do bloco "+str(i+1))
    if " ".join(beats)!=" ".join(" ".join(w) for w in words):raise ValueError("compiler changed narrative")
    return beats,evidence,shots,intents,mapping

# Exact previously rejected attribution patterns, not a general truth detector.
# Abstract alone is not a source for group opinions. Independent reviewer remains mandatory.
UNSUPPORTED_ATTRIBUTION=re.compile(r"\b(?:governistas|gestores fiscais|especialistas|economistas|críticos|opositores|defensores|governadores)\s+(?:argumentam|apontam|afirmam|defendem|alertam|sustentam|dizem|avaliam)\b",re.I)
def reject_unbound_attribution(text,anchors):
    for match in UNSUPPORTED_ATTRIBUTION.finditer(text):
        if not any(match.group(0).casefold() in a.casefold() for a in anchors):
            raise ValueError("unsupported group attribution; present conditional consequence instead")
def validate_counterpoint(counterpoint,blocks):
    """Compile the view index from authored blocks, not a second model-produced index."""
    if not isinstance(counterpoint,dict) or not clean(counterpoint.get("reason"),20,600):
        raise ValueError("counterpoint rationale required")
    status=counterpoint.get("status")
    if status=="insufficient_evidence":
        raise ValueError("relevant counterpoint needs more evidence; defer")
    views=[]; actors=set()
    for i,b in enumerate(blocks):
        actor=b.get("actor")
        if b["role"]=="perspective":
            if b["kind"] not in ("documentary","interpretation","hypothetical") or not b["anchors"]:
                raise ValueError("counterpoint must be narrated and anchored")
            if not clean(actor,3,100):raise ValueError("counterpoint actor required in perspective block")
            key=actor.casefold()
            if key in actors:raise ValueError("duplicate counterpoint actor")
            actors.add(key)
            views.append({"actor":actor,"block":i})
        elif actor not in (None,""):
            raise ValueError("counterpoint actor must belong to perspective block")
    if status=="applicable":
        if not 2<=len(views)<=4:raise ValueError("applicable counterpoint requires distinct views; found "+str(len(views))+" perspective blocks")
    elif status=="not_applicable":
        if views:raise ValueError("inconsistent not-applicable counterpoint")
    else:raise ValueError("counterpoint status")
    # Old or extraneous provider view indices are not authoritative.
    return {"status":status,"reason":counterpoint["reason"],"views":views}

def compile_manuscript(raw,document):
    if not isinstance(raw,dict) or raw.get("matrix") not in MATRICES:raise ValueError("choose one allowed narrative matrix")
    if raw.get("topic") not in TOPICS:raise ValueError("choose one allowed topic by actual subject")
    for field in ("title","reason","matrix_reason"):
        if not clean(raw.get(field)):raise ValueError("missing guided "+field)
    caption=raw.get("caption_context")
    if not isinstance(caption,str) or not 8<=len(caption)<=1500 or not all(clean(p,minimum=1) for p in caption.split("\n\n")):
        raise ValueError("missing guided caption_context")
    blocks=raw.get("blocks")
    if not isinstance(blocks,list) or not 4<=len(blocks)<=8:raise ValueError("guided blocks must number 4 to 8")
    blocks=resolve_evidence(blocks,document)
    catalog=source_spans(document)
    for b in blocks:
        if not isinstance(b,dict) or b.get("role") not in ROLES or b.get("kind") not in KINDS:raise ValueError("guided block role or kind")
        if not clean(b.get("text"),12) or not clean(b.get("visual"),12,350):raise ValueError("guided block text or visual")
        anchors=b.get("anchors")
        if not isinstance(anchors,list) or any(not literal_source_anchor(document,a,catalog) for a in anchors):
            raise ValueError("source anchor not literal")
        if b["kind"] in ("documentary","interpretation","hypothetical") and not anchors:
            raise ValueError("grounded block requires literal anchor")
        if (SOURCE_CONTEXT in document and b["role"]=="mechanism"
                and b["kind"] in ("documentary","interpretation")
                and not any(k.startswith("D") for k in b["evidence_ids"])):
            raise ValueError("mechanism requires operative article evidence")
        reject_unbound_attribution(b["text"],anchors)
    if not any(b["role"]=="mechanism" and b["kind"] in ("documentary","interpretation") for b in blocks):
        raise ValueError("specific documented mechanism required")
    if len({a for b in blocks if b["kind"] in ("documentary","interpretation") for a in b["anchors"]})<2:
        raise ValueError("insufficient mechanism evidence")
    counterpoint=validate_counterpoint(raw.get("counterpoint"),blocks)
    beats,evidence,shots,intents,mapping=segment(blocks)
    # Scores are conservative mechanical routing inputs, never quality or engagement claims.
    # Independent editorial review is mandatory regardless of this routing score.
    scores={"reflection":4,"daily_life":4,"curiosity":4,"timeliness":4,"sharing":3}
    return {"source_id":raw["source_id"],"title":raw["title"],"topic":raw["topic"],
            "reason":raw["reason"],"public_connection":raw["reason"],"scores":scores,
            "approach":raw["matrix"],"approach_reason":raw["matrix_reason"],"signals":{},
            "beats":beats,"questions":[],"shot_kinds":shots,"scene_intents":intents,
            "caption_context":raw["caption_context"],"beat_evidence":evidence,
            "guided":{"revision":REVISION,"perspective_policy":PERSPECTIVE_POLICY,"evidence_scheme":EVIDENCE_SCHEME,
                      "matrix":raw["matrix"],"blocks":blocks,"counterpoint":counterpoint,
                      "line_to_block":mapping,"score_origin":"mechanical_routing_not_approval"}}

def validate_plan(plan):
    g=plan.get("guided")
    if not isinstance(g,dict) or g.get("revision")!=REVISION or g.get("perspective_policy")!=PERSPECTIVE_POLICY or g.get("evidence_scheme")!=EVIDENCE_SCHEME or g.get("matrix") not in MATRICES or plan.get("approach")!=g["matrix"]:
        raise ValueError("guided narrative contract missing")
    if "caption_evidence" in plan:
        from .reel_social_caption import evidence_catalog, validate_evidence
        source=plan["source"]
        if SOURCE_CONTEXT not in source:
            raise ValueError("caption lacks operative source")
        context="\n\n".join(plan["caption"].split("\n\n")[1:4])
        validate_evidence(context,plan["script"],plan["caption_evidence"],evidence_catalog(source,source_spans(source)))
    blocks=g["blocks"]
    compiled=compile_manuscript({"source_id":plan["source"]["id"],"matrix":g["matrix"],"topic":plan["topic"],"title":plan["source"]["title"],"reason":plan["public_connection"],"matrix_reason":plan["approach_reason"],"caption_context":"Verificação mecânica do plano editorial.","blocks":blocks,"counterpoint":g["counterpoint"]},plan["source"])
    beats,evidence,shots,intents,mapping= (compiled["beats"],compiled["beat_evidence"],compiled["shot_kinds"],compiled["scene_intents"],compiled["guided"]["line_to_block"])
    if plan["script"]!="\n".join(beats)+"\n" or plan["beat_evidence"]!=evidence or [s["kind"] for s in plan["shots"]]!=shots or g["line_to_block"]!=mapping or plan["scene_intents"]!=intents or g["blocks"]!=compiled["guided"]["blocks"] or g["counterpoint"]!=compiled["guided"]["counterpoint"]:
        raise ValueError("guided plan does not match authored blocks")
    return True
