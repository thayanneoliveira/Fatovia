"""Budget documentary context, never change the full validated source or media.
Long documents are reduced to complete relevant legal articles and bounded
context windows. The reviewer must refuse when contextual evidence is insufficient.
"""
import re,hashlib
from .muse_document_text import normalize_layout
MAX_TOTAL=22000
MAX_DOC=10000
ARTICLE=re.compile(r"(?<!\w)(?:Art\.|ART\.|Artigo)\s*(\d+[A-Za-z-]*)(?:[º°o.]?)\s")
REF=re.compile(r"\barts?\.?\s*(\d+(?:\s*(?:,|e|a)\s*\d+)*)",re.I)
WORD=re.compile(r"[\wÀ-ÿ]+",re.UNICODE)
STOP=set("a o e de da do das dos em por que com na no as os para ao à se um uma uns umas é ser são ou esse essa neste pelo pela sua seu seus suas mais como tem faz não sim".split())

def normalize(s):return normalize_layout(s)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def matches(text,phrase,min_length=12):
    phrase=normalize(phrase)
    if len(phrase)<min_length:return []
    return [m.start() for m in re.finditer(re.escape(phrase),text,re.I)]
def merge(spans):
    out=[]
    for a,b in sorted(spans):
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(b,out[-1][1]))
        else:out.append((a,b))
    return out
def render(text,spans):
    return "\n[… seção não selecionada …]\n".join(text[a:b] for a,b in merge(spans))
def terms(row):
    raw=" ".join([row.get("name",""),row.get("reference",""),row.get("caption",""),
        *[str(label)+" "+str(quote) for label,quote in row.get("claims",[])]])
    words=WORD.findall(raw)
    candidates={}
    for n in (4,3,2):
        for i in range(len(words)-n+1):
            p=words[i:i+n];phrase=" ".join(p)
            if p[0].casefold() in STOP or p[-1].casefold() in STOP or len(phrase)<13:continue
            if sum(w.casefold() not in STOP and len(w)>3 for w in p)<2:continue
            candidates[phrase.casefold()]=phrase
    return sorted(candidates.values(),key=lambda s:(-len(s.split()),-len(s),s))[:550]
def interval(text,pos,extent,articles):
    # Legal sections remain complete; never slice through a selected article.
    for i,(start,number) in enumerate(articles):
        end=articles[i+1][0] if i+1<len(articles) else len(text)
        if start<=pos<end:
            return (start,end)
    a=max(0,pos-500);b=min(len(text),pos+extent+500)
    # Web prose: expand to nearby sentence boundary when present.
    lo=text.rfind(". ",max(0,a-160),a)
    hi=text.find(". ",b,min(len(text),b+160))
    return (lo+2 if lo>=0 else a,hi+1 if hi>=0 else b)
def required_spans(text,row,primary=False,anchors=()):
    arts=[(m.start(),m.group(1)) for m in ARTICLE.finditer(text)]
    wanted={n for g in REF.findall(row.get("reference","")+" "+row.get("caption","")) for n in re.findall(r"\d+",g)}
    spans=[];required=[]
    for _,quote in row["claims"]:
        places=matches(text,quote,1)
        if primary and not places:raise ValueError("primary claim missing in source context")
        if places:
            # The first exact occurrence carries its complete surrounding article.
            s=interval(text,places[0],len(normalize(quote)),arts)
            required.append(s)
    for anchor in anchors:
        # Short identity markers (e.g. a program name) have already been
        # validated against the full retrieval; they are not evidence anchors.
        if len(normalize(anchor))<20:continue
        places=matches(text,anchor)
        if not places:raise ValueError('required source anchor missing')
        required.append(interval(text,places[0],len(normalize(anchor)),arts))
    spans=merge(required)
    # Referenced articles are mandatory where the actual article heading exists.
    for j,(start,num) in enumerate(arts):
        if num in wanted:
            spans.append((start,arts[j+1][0] if j+1<len(arts) else len(text)))
    return arts,merge(spans)

def compact_document(doc,row,budget,primary=False):
    text=normalize(doc['text'])
    if len(text)<=budget:
        if primary and any(not matches(text,quote,1) for _,quote in row['claims']):
            raise ValueError('primary claim missing in source context')
        return {**doc,'text':text,'context_sha256':digest(text),'context_scope':'full'}
    arts,spans=required_spans(text,row,primary,doc.get('context_anchors',()))
    if len(render(text,spans))>budget:
        raise ValueError("required official context exceeds review budget")
    # Supplement with relevant rare multi-word anchors in the supplied story.
    # Complete additional articles, no arbitrary cut or invented citation.
    candidates=[]
    seen=set(spans)
    for phrase in terms(row):
        locs=matches(text,phrase)
        if not locs or len(locs)>8:continue
        for pos in locs[:3]:
            span=interval(text,pos,len(phrase),arts)
            if span in seen:continue
            seen.add(span)
            candidates.append((len(locs),-len(phrase),span))
    for _,__,span in sorted(candidates):
        trial=merge(spans+[span])
        if len(render(text,trial))<=budget:spans=trial
    if not spans:raise ValueError("no relevant official section identified")
    value=render(text,spans)
    if primary and any(not matches(value,quote,1) for _,quote in row["claims"]):
        raise ValueError("primary claim fell outside review context")
    return {**doc,"text":value,"context_sha256":digest(value),"context_scope":"selected_complete_articles_and_windows"}
def prepare_context(docs,row):
    if not docs:raise ValueError("missing documents")
    # Reserve all mandatory evidence first. A fixed equal share can reject
    # a complete article even when there is space elsewhere in the packet.
    # Allocate the remaining global budget without omitting any mandatory span.
    lengths=[len(normalize(d['text'])) for d in docs]
    ceilings=[min(MAX_DOC,n) for n in lengths]
    minimum=[]
    for i,d in enumerate(docs):
        t=normalize(d['text'])
        _,spans=required_spans(t,row,i==0,d.get('context_anchors',()))
        required=len(render(t,spans))
        # The per-document cap is a soft cap for optional context only.
        # A complete required article may exceed it, never the global cap.
        ceilings[i]=max(ceilings[i],required)
        minimum.append(max(min(500,lengths[i]),required))
    remaining=MAX_TOTAL-sum(minimum)
    if remaining<0:
        raise ValueError('required official context exceeds total review budget')
    budgets=minimum[:]
    # Incremental water-fill keeps the cap while using slack from short files
    # and from files with smaller mandatory sections.
    pending={i for i in range(len(docs)) if budgets[i]<ceilings[i]}
    while remaining and pending:
        share=max(1,remaining//len(pending))
        for i in sorted(pending):
            inc=min(share,ceilings[i]-budgets[i],remaining)
            budgets[i]+=inc;remaining-=inc
            if not remaining:break
        pending={i for i in pending if budgets[i]<ceilings[i]}
    selected=[compact_document(d,row,budgets[i],i==0) for i,d in enumerate(docs)]
    if sum(len(d["text"]) for d in selected)>MAX_TOTAL:raise ValueError("context budget")
    return selected
