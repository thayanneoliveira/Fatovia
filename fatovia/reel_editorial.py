"""Independent Reel editorial docket. Never consumes the carousel pending queue.
A candidate is a researched manuscript, NOT an approval to publish.
"""
import hashlib,json,re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
import requests
from .reel_preview import source_text
from .reel_strategy import choose
ROOT=Path(__file__).resolve().parent.parent
DOCKET=ROOT/"data/reel_editorial_docket.json"
REVISION="editorial-docket-v1"
WEIGHTS={"reflection":25,"daily_life":25,"curiosity":20,"timeliness":15,"sharing":15}
MIN_SCORE=70
MAX_AGE=72
TOPICS={"economia","saude","educacao","seguranca","ambiente","tecnologia","infraestrutura"}
GENERIC_SHOTS={"human_hook","context_detail","street","document","document_detail","mechanism","mechanism_detail","people","tradeoff","comparison","questions","reflection"}
MINERAL_SHOTS=["phone","technologies","deposit","cocoa","chain","exports","imports","magnets","law","choices","partnership","reflection"]
def hash_text(s):return hashlib.sha256(s.encode()).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def load_docket():
    row=json.loads(DOCKET.read_text(encoding="utf-8"))
    if row.get("schema")!=1 or row.get("revision")!=REVISION or row.get("weights")!=WEIGHTS or row.get("minimum_score")!=MIN_SCORE or row.get("max_age_hours")!=MAX_AGE or not isinstance(row.get("candidates"),list) or not isinstance(row.get("rejected"),list):raise ValueError("invalid editorial docket")
    return row
def rejected(ident,run_id=None,docket=None):
    d=load_docket() if docket is None else docket
    return any(r.get("id")==ident or (run_id is not None and r.get("run_id")==run_id) for r in d["rejected"])
def score(row):
    s=row["scores"]
    if set(s)!=set(WEIGHTS) or any(type(v) is not int or not 0<=v<=5 for v in s.values()):raise ValueError("invalid relevance signals")
    return sum(WEIGHTS[k]*s[k]/5 for k in WEIGHTS)
def trusted_url(url):
    p=urlsplit(url)
    h=p.hostname or ""
    return p.scheme=="https" and not p.username and not p.password and p.port in (None,443) and (h.endswith(".gov.br") or h=="gov.br" or h in {"www.iea.org","www.ilo.org","www.oecd.org","www.worldbank.org","www.imf.org","www.who.int","www.bcb.gov.br","www.ibge.gov.br"})
def verify_source(s,session=requests):
    if not trusted_url(s["url"]):return False
    try:
        with session.get(s["url"],timeout=(8,25),stream=True,allow_redirects=False) as r:
            if r.status_code!=200:return False
            raw=bytearray()
            for part in r.iter_content(65536):
                raw.extend(part)
                if len(raw)>5_000_000:return False
            texts=[source_text(raw.decode(enc,errors="replace")) for enc in ("utf-8","latin-1")]
            if not all(any(a.casefold() in t for t in texts) for a in s["anchors"]):return False
            return {"name":s["name"],"url":s["url"],"sha256":hashlib.sha256(raw).hexdigest(),"mode":"live"}
    except (requests.RequestException,OSError,ValueError):return False
def validate(row,now):
    if not re.fullmatch(r"[a-z0-9_-]+",row["id"]) or row.get("status")!="candidate" or row["topic"] not in TOPICS:raise ValueError("candidate identity")
    checked=datetime.fromisoformat(row["checked_at"])
    if checked.tzinfo is None or not 0<=(now-checked).total_seconds()<=MAX_AGE*3600:raise ValueError("stale candidate")
    if score(row)<MIN_SCORE or max(row["scores"]["reflection"],row["scores"]["curiosity"])<4:raise ValueError("weak relevance")
    for k in ("title","reason","public_connection","caption_context","approach_reason","manuscript_origin"):
        if not isinstance(row.get(k),str) or not row[k].strip():raise ValueError("editorial rationale absent")
    sources=row["sources"]
    if not isinstance(sources,list) or not sources or len({s["name"] for s in sources})!=len(sources) or len({s["url"] for s in sources})!=len(sources):raise ValueError("sources")
    for s in sources:
        if not trusted_url(s["url"]) or not isinstance(s["anchors"],list) or not s["anchors"] or not all(isinstance(a,str) and a.strip() for a in s["anchors"]):raise ValueError("source anchors")
    chosen=choose(row);beats=chosen["beats"];shots=chosen["shot_kinds"]
    if len(beats)!=12 or len(set(beats))!=12 or not 90<=sum(len(b.split()) for b in beats)<=250 or any(not isinstance(b,str) or b.strip()!=b or "\\n" in b or not 4<=len(b.split())<=45 for b in beats):raise ValueError("oral manuscript")
    if len(shots)!=len(beats) or (chosen["art_profile"]=="minerals_value_chain" and (row["id"]!="rare-earths-value-chain" or shots!=MINERAL_SHOTS)) or (chosen["art_profile"]=="generic_documentary" and not set(shots)<=GENERIC_SHOTS) or chosen["art_profile"] not in {"minerals_value_chain","generic_documentary"}:raise ValueError("art profile")
    if not isinstance(chosen["questions"],list) or len(chosen["questions"])>2 or not all(isinstance(q,str) and q.endswith("?") for q in chosen["questions"]):raise ValueError("questions")
    names={s["name"] for s in sources};claims=chosen["claim_sources"]
    if not isinstance(claims,list) or not claims or any(not c.get("lines") or not c.get("sources") or not set(c["sources"])<=names or any(type(i) is not int or not 0<=i<len(beats) for i in c["lines"]) for c in claims):raise ValueError("claim mapping")
    return chosen
def build(row,now):
    row=validate(row,now)
    from .reel_factory import TAGS
    script="\n".join(row["beats"])+"\n"
    dossier_hash=hash_text(canonical(row))
    ident="reel:editorial-"+row["id"]
    version=hash_text(REVISION+dossier_hash+script)[:14]
    seed=hash_text(ident)
    tags=list(dict.fromkeys(["FatoVia",*TAGS[row["topic"]],"PoliticasPublicas"]))[:5]
    parts=[row["title"],row["caption_context"]]
    if row["questions"]:parts.append("\n".join(row["questions"])+"\nConte nos comentários o que você pensa.")
    parts.extend(["Fontes: "+" | ".join(s["url"] for s in row["sources"]),"ID editorial: "+ident+"/"+version," ".join("#"+t for t in tags)])
    caption="\n\n".join(parts)
    if not 50<=len(caption)<=2200:raise ValueError("caption length")
    return {"schema":1,"id":ident,"version":version,"scope":"editorial_draft","publish_allowed":False,"editorial_revision":REVISION,"dossier_sha256":dossier_hash,"relevance_score":score(row),"narrative_revision":"oral-story-v1","approach":row["approach"],"approach_reason":row["approach_reason"],"topic":row["topic"],"seed":seed,"hook":row["beats"][0],"questions":row["questions"],"source":{"id":"editorial:"+row["id"],"title":row["title"],"topics":[row["topic"]],"editorial_score":score(row)},"sources":row["sources"],"claim_sources":row["claim_sources"],"public_connection":row["public_connection"],"script":script,"script_sha256":hash_text(script),"caption":caption,"art_profile":row["art_profile"],"shots":[{"kind":k,"line":i,"art_seed":hash_text(seed+str(i)+k)[:16]} for i,k in enumerate(row["shot_kinds"])],"voice":"Algenib","visual_revision":"V6","status":"draft_requires_independent_review"}
def select(state,now,excluded=(),docket=None,check=verify_source):
    d=load_docket() if docket is None else docket
    used={x.get("id") for k in ("published","reel_pending","withdrawn_publications") for x in state.get(k,[])}
    audit=[];ranked=[]
    for row in d["candidates"]:
        try:
            plan=build(row,now)
            if plan["id"] in used or plan["id"] in excluded or rejected(plan["id"],docket=d):raise ValueError("used or rejected")
            ranked.append((plan,row))
        except (KeyError,TypeError,ValueError,AttributeError) as e:audit.append({"id":row.get("id"),"decision":"ineligible","reason":str(e)})
    ranked.sort(key=lambda x:(-x[0]["relevance_score"],x[0]["id"],x[0]["version"]))
    for plan,row in ranked:
        evidence=[check(s) for s in plan["sources"]]
        if all(isinstance(e,dict) and e.get("mode")=="live" and e.get("url")==s["url"] and re.fullmatch(r"[a-f0-9]{64}",str(e.get("sha256",""))) for e,s in zip(evidence,plan["sources"])):
            audit.append({"id":plan["id"],"decision":"selected","score":plan["relevance_score"],"evidence":evidence})
            audit.extend({"id":p["id"],"decision":"lower_rank","score":p["relevance_score"]} for p,_ in ranked if p["id"]!=plan["id"] and not any(a["id"]==p["id"] for a in audit))
            return plan,audit
        audit.append({"id":plan["id"],"decision":"source_not_verified","score":plan["relevance_score"]})
    return None,audit
def reconstruct(plan,now,check=verify_source):
    if plan.get("scope")!="editorial_draft" or plan.get("editorial_revision")!=REVISION or rejected(plan.get("id")):raise ValueError("retired or rejected editorial plan")
    rows=[]
    for row in load_docket()["candidates"]:
        try:
            rebuilt=build(row,now)
            if rebuilt==plan:rows.append(rebuilt)
        except (ValueError,TypeError,KeyError,AttributeError):continue
    if len(rows)!=1:raise ValueError("editorial plan not reconstructible")
    for s in plan["sources"]:
        r=check(s)
        if not isinstance(r,dict) or r.get("mode")!="live" or r.get("url")!=s["url"] or not re.fullmatch(r"[a-f0-9]{64}",str(r.get("sha256",""))):raise ValueError("live source check failed")
    return rows[0]
