"""Isolated live proof; no state change, no hosting, no publishing."""
import os,hashlib
from pathlib import Path
from .engine import now_local,load,save,scan_camara,validate_candidate,fresh_stage
from .civic import collect
from .evidence import verify_live
from .free_tier import permitted
from .carousel_author import generate
from .editorial_source_scope import sufficient_for_author
from .carousel_guided import source,bind
from .carousel_clean_render import render
def main():
    root=Path("carousel-live-proof");root.mkdir(exist_ok=True)
    now=now_local();key=os.getenv("FATOVIA_GEMINI_API_KEY","").strip()
    report={"publish_allowed":False,"status":"awaiting_source","api_calls":0}
    save(root/"report.json",report)
    if not permitted(load("data/gemini_free_tier.json"),key,os.getenv("FREE_OVERRIDE","")):raise ValueError("free project attestation missing")
    state=load("data/state.json")
    already={(p["id"],p["version"]) for p in state.get("published",[])}
    # Prefer informative, self-contained abstracts instead of first API row.
    eligible=[p for p in scan_camara(now) if (p["id"],p["version"]) not in already and not validate_candidate(p) and fresh_stage(p,now) and sufficient_for_author(p)]
    eligible.sort(key=lambda p:(-min(len(p["summary"].split()),120),p["id"]))
    legislative=next((p for p in eligible if verify_live(p)),None)
    civic,_=collect(now)
    civic=next((p for p in civic if (p["id"],p["version"]) not in already and verify_live(p)),None)
    # A published civic series can be used only as an isolated regression fixture if all fresh versions were used.
    if civic is None:
        available,_=collect(now)
        civic=next((p for p in available if verify_live(p)),None)
    if not legislative or not civic:raise ValueError("both verified source families required")
    items=[civic,legislative];save(root/"sources.json",{"items":items,"publish_allowed":False})
    report.update(status="provider_requested",api_calls=1);save(root/"report.json",report)
    drafts,rejected=generate({"items":items},key)
    save(root/"drafts.json",{"drafts":drafts,"rejected":rejected,"publish_allowed":False})
    result=[]
    for d in drafts:
        try:
            p=next(x for x in items if (x["id"],x["version"])==(d["id"],d["version"]))
            item=render({**p,"guided_carousel":d},root/"cards")
            result.append({**bind(item,d),"cards":item["cards"],"card_sha256":[hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in item["cards"]],"caption":item["caption"],"semantic_status":"pending_independent_semantic_review","visual_status":"pending_independent_visual_review","publish_allowed":False})
        except Exception as exc:rejected.append({"id":d["id"],"reason":"render_"+str(exc)})
    report.update(status="private_previews_generated" if len(result)==2 else "incomplete_private_proof",items=result,rejected=rejected)
    save(root/"report.json",report)
    print(report)
    if len(result)!=2:raise ValueError("two private previews required; "+str(len(result))+" generated; outcomes: "+str(rejected))
if __name__=="__main__":main()
