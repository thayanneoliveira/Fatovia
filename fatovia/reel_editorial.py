"""Independent Reel editorial docket. Never consumes the carousel pending queue.
A candidate is a researched manuscript, NOT an approval to publish.
"""
import hashlib,json,re,unicodedata
from urllib.parse import urljoin
from .preview_evidence import cached_source,TRANSIENT_HTTP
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
STORY_SHOTS=["phone_story","global_market","applications","deposit_level","cocoa_trade","value_capture","brazil_china","magnets_industry","processing_chain","strategy","economic_choice","closing_choice"]
def hash_text(s):return hashlib.sha256(s.encode()).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def load_docket():
    row=json.loads(DOCKET.read_text(encoding="utf-8"))
    if row.get("schema")!=1 or row.get("revision")!=REVISION or row.get("weights")!=WEIGHTS or row.get("minimum_score")!=MIN_SCORE or row.get("max_age_hours")!=MAX_AGE or not isinstance(row.get("candidates"),list) or not isinstance(row.get("rejected"),list):raise ValueError("invalid editorial docket")
    return row
def rejected(ident,run_id=None,docket=None,version=None):
    d=load_docket() if docket is None else docket
    return any((run_id is not None and r.get("run_id")==run_id) or
               (ident is not None and r.get("id")==ident and (r.get("scope")!="revision" or version==r.get("version"))) for r in d["rejected"])
def script_lock(ident):
    data=json.loads((ROOT/"data/reel_locked_scripts.json").read_text(encoding="utf-8"))
    if data.get("schema")!=1 or not isinstance(data.get("locks"),dict):raise ValueError("invalid script lock manifest")
    return data["locks"].get(ident.removeprefix("reel:editorial-"))
def enforce_lock(row):
    lock=script_lock(row["id"])
    if lock is None:
        if row.get("script_lock"):raise ValueError("script lock not registered")
        return
    if row.get("script_lock")!=lock["revision"] or row.get("alternatives") or "\n".join(row["beats"])+"\n"!=lock["script"] or row["shot_kinds"]!=lock["shot_kinds"] or row["art_profile"]!=lock["art_profile"]:
        raise ValueError("locked script or scene plan changed")

def score(row):
    s=row["scores"]
    if set(s)!=set(WEIGHTS) or any(type(v) is not int or not 0<=v<=5 for v in s.values()):raise ValueError("invalid relevance signals")
    return sum(WEIGHTS[k]*s[k]/5 for k in WEIGHTS)
def trusted_url(url):
    p=urlsplit(url)
    h=p.hostname or ""
    return p.scheme=="https" and not p.username and not p.password and p.port in (None,443) and ((h=="dadosabertos.camara.leg.br" and re.fullmatch(r"/api/v2/proposicoes/[0-9]+",p.path) is not None and not p.query and not p.fragment) or h.endswith(".gov.br") or h=="gov.br" or h in {"www2.camara.leg.br","legis.senado.gov.br","www.iea.org","www.ilo.org","www.oecd.org","www.worldbank.org","www.imf.org","www.who.int","www.bcb.gov.br","www.ibge.gov.br"})
# Explicit same-law mirrors, not arbitrary search results or substitute claims.
LAW_URL="https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15506.htm"
LAW_MIRRORS=("https://www2.camara.leg.br/legin/fed/lei/2026/lei-15506-16-setembro-2026-799928-publicacaooriginal-181356-pl.html","https://legis.senado.gov.br/norma/43923839")
def normalized(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())
def probe(url,anchors,session):
    result={"url":url}
    if not trusted_url(url):return {**result,"reason":"untrusted_url","transient":False}
    try:
        # Only follow same-host HTTPS redirects with identical path apart from trailing slash.
        current=url
        for hop in range(3):
            with session.get(current,timeout=(8,20),stream=True,allow_redirects=False,headers={"User-Agent":"FatoVia-Editorial/1.1 (public-source verification)","Accept":"text/html,application/xhtml+xml"}) as r:
                status=r.status_code
                if status in (301,302,303,307,308):
                    target=urljoin(current,r.headers.get("Location",""))
                    a,b=urlsplit(current),urlsplit(target)
                    if not trusted_url(target) or a.hostname!=b.hostname or a.path.rstrip("/")!=b.path.rstrip("/") or a.query!=b.query or target==current:
                        return {**result,"reason":"redirect_not_authorized","http_status":status,"transient":False}
                    current=target
                    continue
                if status!=200:return {**result,"reason":"http_error","http_status":status,"transient":status in TRANSIENT_HTTP}
                ct=r.headers.get("Content-Type","").lower()
                if not any(x in ct for x in ("text/html","application/xhtml+xml")):return {**result,"reason":"unexpected_content_type","transient":False}
                raw=bytearray()
                for part in r.iter_content(65536):
                    raw.extend(part)
                    if len(raw)>5_000_000:return {**result,"reason":"response_too_large","transient":False}
                texts=[normalized(source_text(raw.decode(enc,errors="replace"))) for enc in ("utf-8","latin-1")]
                missing=[a for a in anchors if not any(normalized(a) in t for t in texts)]
                if missing:return {**result,"reason":"missing_anchors","missing_anchors":missing,"http_status":200,"transient":False}
                return {**result,"mode":"live","resolved_url":current,"sha256":hashlib.sha256(raw).hexdigest(),"http_status":200}
        return {**result,"reason":"redirect_limit","transient":False}
    except requests.exceptions.SSLError:return {**result,"reason":"tls_error","transient":False}
    except (requests.Timeout,requests.ConnectionError) as exc:return {**result,"reason":type(exc).__name__,"transient":True}
    except (requests.RequestException,OSError,ValueError) as exc:return {**result,"reason":type(exc).__name__,"transient":False}
def verify_source(s,session=requests):
    if "document" in s:
        from .evidence import verify_live, source_ok
        from .reel_guided import SOURCE_CONTEXT, literal_source_anchor, source_spans
        from .carousel_source import SourceUnavailable, official_context
        doc=s["document"]
        def failed(reason):
            return {"name":s["name"],"url":s["url"],"mode":"failed","reason":reason}
        try:
            catalog=source_spans(doc)
            if not source_ok(doc) or s["url"]!=doc["source_url"] or not all(literal_source_anchor(doc,a,catalog) for a in s["anchors"]):
                return failed("source_snapshot_mismatch")
            if not verify_live(doc):
                return failed("official_document_changed_or_unavailable")
            if SOURCE_CONTEXT in doc and official_context(doc,session=session)!=doc[SOURCE_CONTEXT]:
                return failed("official_operative_document_changed")
        except (SourceUnavailable, KeyError, TypeError, ValueError):
            return failed("official_document_changed_or_unavailable")
        return {"name":s["name"],"url":s["url"],"mode":"live","verified_url":s["url"],"sha256":hash_text(canonical(doc)),"evidence_kind":"revalidated_document_snapshot_not_raw_http"}
    # A successful official mirror must independently contain every original anchor.
    # Never treat a missing anchor, 404, TLS error, or changed content as transient.
    attempts=[]
    endpoints=[s["url"]]
    if s["url"]==LAW_URL and set(s["anchors"])=={"15.506","PNMCE","CIMCE"}:endpoints.extend(LAW_MIRRORS)
    for url in endpoints:
        r=probe(url,s["anchors"],session);attempts.append(r)
        if r.get("mode")=="live":
            return {"name":s["name"],"url":s["url"],"mode":"live","verified_url":r["resolved_url"],"sha256":r["sha256"],"attempts":attempts}
        if not r.get("transient"):break
        # Retry at most once for transport errors/5xx; not rate limit or access denial.
        if r.get("http_status") in (408,500,502,503,504) or r.get("reason") in ("Timeout","ReadTimeout","ConnectTimeout","ConnectionError"):
            r=probe(url,s["anchors"],session);attempts.append(r)
            if r.get("mode")=="live":return {"name":s["name"],"url":s["url"],"mode":"live","verified_url":r["resolved_url"],"sha256":r["sha256"],"attempts":attempts}
            if not r.get("transient"):break
    return {"name":s["name"],"url":s["url"],"mode":"failed","reason":attempts[-1]["reason"],"transient":all(a.get("transient") is True for a in attempts),"attempts":attempts}
def live_valid(result,s):
    return isinstance(result,dict) and result.get("mode")=="live" and result.get("url")==s["url"] and re.fullmatch(r"[a-f0-9]{64}",str(result.get("sha256",""))) is not None
def draft_evidence(plan,s,result,now):
    # The old private-preview excerpts may support PRIVATE RENDERING ONLY.
    # The exact same dossier must still pass reconstruct() with live sources
    # before host/queue; no cache is recognized by release or publishing.
    if plan.get("id")!="reel:editorial-rare-earths-value-chain" or not isinstance(result,dict) or result.get("mode")!="failed" or result.get("transient") is not True or result.get("url")!=s["url"]:return None
    # Bind cached evidence to the original reviewed anchors, not a changed or empty list.
    preview=json.loads((ROOT/"data/reel_rare_earth_preview.json").read_text(encoding="utf-8"))
    if s not in preview.get("sources",[]):return None
    cached=cached_source(s,"rare-earths-20261128",now=now.date())
    if not cached:return None
    return {**cached,"mode":"private_render_cache","publish_allowed":False,"live_failure":result}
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
    enforce_lock(row)
    chosen=choose(row);enforce_lock(chosen);beats=chosen["beats"];shots=chosen["shot_kinds"]
    # Preserve the legacy contract; adaptive narration is evaluated by substance and actual duration.
    adaptive=row.get("manuscript_origin")=="adaptive-contextual-v1"
    if len(beats)!=12 or len(set(beats))!=12 or any(not isinstance(b,str) or b.strip()!=b or "\\n" in b or not 4<=len(b.split())<=45 for b in beats):raise ValueError("oral manuscript")
    if not adaptive and not 90<=sum(len(b.split()) for b in beats)<=250:raise ValueError("legacy oral manuscript")
    if len(shots)!=len(beats) or (chosen["art_profile"]=="minerals_value_chain" and (row["id"]!="rare-earths-value-chain" or shots!=MINERAL_SHOTS)) or (chosen["art_profile"]=="generic_documentary" and not set(shots)<=GENERIC_SHOTS) or (chosen["art_profile"]=="minerals_story_v2" and (row["id"]!="rare-earths-value-chain" or shots!=STORY_SHOTS)) or chosen["art_profile"] not in {"minerals_value_chain","minerals_story_v2","generic_documentary"}:raise ValueError("art profile")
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
    if "caption_revision" in row:
        from .reel_social_caption import REVISION as CAPTION_REVISION, validate as validate_caption
        if row["caption_revision"] != CAPTION_REVISION:
            raise ValueError("unrecognized social caption revision")
        validate_caption(row["caption_context"], script)
    elif row["questions"]:parts.append("\n".join(row["questions"])+"\nConte nos comentários o que você pensa.")
    source_urls=[s["url"] for s in row["sources"]]
    if row.get("manuscript_origin")=="adaptive-contextual-v1":
        from .reel_guided import SOURCE_CONTEXT, source_spans
        doc=row["research_support"]["document"]
        if SOURCE_CONTEXT in doc:
            source_spans(doc)  # Do not expose a URL until the source binding is validated.
            source_urls.append(doc[SOURCE_CONTEXT]["url"])
    parts.extend(["Fontes: "+" | ".join(source_urls),"ID editorial: "+ident+"/"+version," ".join("#"+t for t in tags)])
    caption="\n\n".join(parts)
    if not 50<=len(caption)<=2200:raise ValueError("caption length")
    plan={"schema":1,"id":ident,"version":version,"scope":"editorial_draft","publish_allowed":False,"editorial_revision":REVISION,"dossier_sha256":dossier_hash,"relevance_score":score(row),"narrative_revision":"oral-story-v1","approach":row["approach"],"approach_reason":row["approach_reason"],"topic":row["topic"],"seed":seed,"hook":row["beats"][0],"questions":row["questions"],"source":{"id":"editorial:"+row["id"],"title":row["title"],"topics":[row["topic"]],"editorial_score":score(row)},"sources":row["sources"],"claim_sources":row["claim_sources"],"public_connection":row["public_connection"],"script":script,"script_sha256":hash_text(script),"caption":caption,"art_profile":row["art_profile"],"shots":[{"kind":k,"line":i,"art_seed":hash_text(seed+str(i)+k)[:16]} for i,k in enumerate(row["shot_kinds"])],"voice":"Algenib","visual_revision":"V6","status":"draft_requires_independent_review"}
    if row.get("manuscript_origin")=="politizei":
        plan.update(manuscript_origin="politizei",author="Muse",scene_intents=row.get("scene_intents",[]))
    if "caption_revision" in row:
        plan["caption_revision"] = row["caption_revision"]
    if "caption_evidence" in row:
        plan["caption_evidence"] = row["caption_evidence"]
    if row.get("manuscript_origin")=="adaptive-contextual-v1":
        plan.update(manuscript_origin=row["manuscript_origin"],author=row["author"],author_model=row["research_support"]["author_model"],guided=row["guided"],source={**row["research_support"]["document"],"topics":[row["topic"]],"editorial_score":score(row)},beat_evidence=row["beat_evidence"],scene_intents=row["scene_intents"])
    if row.get("manuscript_origin")=="adaptive-contextual-v1":
        from .adaptive_contract import plan_hash
        plan_hash(plan)
    return plan
def select(state,now,excluded=(),docket=None,check=verify_source,semantic=None):
    d=load_docket() if docket is None else docket
    used={x.get("id") for k in ("published","reel_pending","withdrawn_publications") for x in state.get(k,[])}
    audit=[];ranked=[];pending=None
    for row in d["candidates"]:
        try:
            plan=build(row,now)
            if plan["id"] in used or plan["id"] in excluded or rejected(plan["id"],docket=d,version=plan["version"]):raise ValueError("used or rejected")
            if row.get("manuscript_origin")=="adaptive-contextual-v1":
                from .reel_research import source_ids
                aliases=source_ids(plan["source"])
                if any(aliases & source_ids({"id":v}) for v in used | set(excluded)):raise ValueError("used or excluded source")
            if semantic is not None:
                readiness=semantic(plan,now)
                if readiness["status"] in ("semantic_rejected","invalid_independent_review"):
                    audit.append({"id":plan["id"],"version":plan["version"],"decision":readiness["status"]});continue
            ranked.append((plan,row))
        except (KeyError,TypeError,ValueError,AttributeError) as e:audit.append({"id":row.get("id"),"decision":"ineligible","reason":str(e)})
    ranked.sort(key=lambda x:(-x[0]["relevance_score"],x[0]["id"],x[0]["version"]))
    for plan,row in ranked:
        evidence=[check(s) for s in plan["sources"]]
        resolved=[]
        for s,e in zip(plan["sources"],evidence):
            if live_valid(e,s):resolved.append(e)
            else:resolved.append(draft_evidence(plan,s,e,now) or (e if isinstance(e,dict) else {"name":s["name"],"url":s["url"],"mode":"failed","reason":"no_detail"}))
        if all(live_valid(e,s) or (e.get("mode")=="private_render_cache" and e.get("publish_allowed") is False) for e,s in zip(resolved,plan["sources"])):
            cached=any(e.get("mode")=="private_render_cache" for e in resolved)
            audit.append({"id":plan["id"],"decision":"selected_private_render_cache" if cached else "selected","score":plan["relevance_score"],"evidence":resolved,"publish_allowed":False})
            if semantic is not None and not semantic(plan,now)["render_allowed"]:
                if pending is None:pending=plan
                continue
            audit.extend({"id":p["id"],"decision":"lower_rank","score":p["relevance_score"]} for p,_ in ranked if p["id"]!=plan["id"] and not any(a["id"]==p["id"] for a in audit))
            return plan,audit
        audit.append({"id":plan["id"],"decision":"source_not_verified","score":plan["relevance_score"],"evidence":resolved})
    return pending,audit
def reconstruct(plan,now,check=verify_source):
    if plan.get("scope")!="editorial_draft" or plan.get("editorial_revision")!=REVISION or rejected(plan.get("id"),version=plan.get("version")):raise ValueError("retired or rejected editorial plan")
    rows=[]
    for row in load_docket()["candidates"]:
        try:
            rebuilt=build(row,now)
            if rebuilt==plan:rows.append(rebuilt)
        except (ValueError,TypeError,KeyError,AttributeError):continue
    if len(rows)!=1:raise ValueError("editorial plan not reconstructible")
    for s in plan["sources"]:
        r=check(s)
        if not live_valid(r,s):raise ValueError("live source check failed: "+s["name"]+" / "+str(r.get("reason","unverified") if isinstance(r,dict) else "unverified"))
    return rows[0]
