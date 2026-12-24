"""Budget documentary context, never change the full validated source or media.
Long documents are reduced to complete relevant legal articles and bounded
context windows. The reviewer must refuse when contextual evidence is insufficient.
"""
import re,hashlib
MAX_TOTAL=22000
MAX_DOC=10000
ARTICLE=re.compile(r"(?<!\w)(?:Art\.|ART\.|Artigo)\s*(\d+[A-Za-z-]*)(?:[º°o.]?)\s")
REF=re.compile(r"\barts?\.?\s*(\d+(?:\s*(?:,|e|a)\s*\d+)*)",re.I)
WORD=re.compile(r"[\wÀ-ÿ]+",re.UNICODE)
STOP=set("a o e de da do das dos em por que com na no as os para ao à se um uma uns umas é ser são ou esse essa neste pelo pela sua seu seus suas mais como tem faz não sim".split())

def normalize(s):return " ".join(s.split())
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def matches(text,phrase):
    phrase=normalize(phrase)
    if len(phrase)<12:return []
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
def compact_document(doc,row,budget,primary=False):
    text=normalize(doc["text"])
    if len(text)<=budget:
        return {**doc,"text":text,"context_sha256":digest(text),"context_scope":"full"}
    arts=[(m.start(),m.group(1)) for m in ARTICLE.finditer(text)]
    wanted={n for g in REF.findall(row.get("reference","")+" "+row.get("caption","")) for n in re.findall(r"\d+",g)}
    spans=[];required=[]
    for _,quote in row["claims"]:
        places=matches(text,quote)
        if primary and not places:raise ValueError("primary claim missing in source context")
        if places:
            # The first exact occurrence carries its complete surrounding article.
            s=interval(text,places[0],len(normalize(quote)),arts)
            required.append(s)
    spans=merge(required)
    # Referenced articles are mandatory where the actual article heading exists.
    for j,(start,num) in enumerate(arts):
        if num in wanted:
            spans.append((start,arts[j+1][0] if j+1<len(arts) else len(text)))
    spans=merge(spans)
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
    if primary and any(not matches(value,quote) for _,quote in row["claims"]):
        raise ValueError("primary claim fell outside review context")
    return {**doc,"text":value,"context_sha256":digest(value),"context_scope":"selected_complete_articles_and_windows"}
def prepare_context(docs,row):
    if not docs:raise ValueError("missing documents")
    # Short documents consume only their real length. Distribute the remaining
    # budget among long documents so one short source cannot starve another.
    lengths=[len(normalize(d['text'])) for d in docs]
    remaining=MAX_TOTAL;pending=set(range(len(docs)));budgets={}
    while pending:
        share=min(MAX_DOC,remaining//len(pending))
        if share<500:raise ValueError('context budget too small')
        short=[i for i in pending if lengths[i]<=share]
        if not short:
            for i in pending:budgets[i]=share
            break
        for i in short:
            budgets[i]=lengths[i];remaining-=lengths[i];pending.remove(i)
    selected=[compact_document(d,row,budgets[i],i==0) for i,d in enumerate(docs)]
    if sum(len(d["text"]) for d in selected)>MAX_TOTAL:raise ValueError("context budget")
    return selected
