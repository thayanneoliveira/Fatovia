"""Render independently reviewable private previews, never write docs/media."""
import hashlib,json
from pathlib import Path
from .engine import load,save,now_local,fresh_stage,validate_candidate
from .evidence import verify_live
from .carousel_guided import DRAFTS,REVIEWS,MEDIA_REVIEWS,source,sha,assessment,media_assessment,read,bind,REVISION
from .carousel_clean_render import render

def pending_previews(state,rows,reviews,now):
    published={(p["id"],p["version"]) for p in state.get("published",[])}
    tx=state.get("publishing") or {}
    held={(h.get("transaction",{}).get("id"),h.get("transaction",{}).get("version")) for h in state.get("publication_holds",[]) if h.get("resolution") is None}
    held.add((tx.get("id"),tx.get("version")))
    queue=[]
    for p in state.get("pending",[]):
        if (p["id"],p["version"]) in published|held or p.get("template_revision")==REVISION or validate_candidate(p) or not fresh_stage(p,now):continue
        matches=[d for d in rows if d.get("source_sha256")==sha(source(p))]
        if not matches:continue
        d=matches[-1]
        try:
            verdict=assessment(p,d,now,reviews)
            if verdict in ("semantic_rejected","invalid_independent_review"):continue
        except (ValueError,KeyError,TypeError):continue
        priority=(verdict!="pending_independent_semantic_review", d.get("author")!="gemini_carousel_author")
        queue.append((priority,p,d))
    for _,p,d in sorted(queue,key=lambda x:x[0]):
        yield p,d

def main():
    root=Path("carousel-production-preview");root.mkdir(exist_ok=True)
    now=now_local();state=load("data/state.json")
    rows=read(DRAFTS,"drafts");reviews=read(REVIEWS,"reviews")
    result=[];rejected=[];sources=[];drafts=[]
    from .politizei import current
    for p,d in pending_previews(state,[d for d in rows if current(d,"carousel",now)],reviews,now):
        if len(result)>=4:break
        try:
            if not verify_live(p):raise ValueError("source_changed_or_unavailable")
            item=render({**p,"guided_carousel":d},root/"cards")
            hashes=[hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in item["cards"]]
            result.append({**bind(p,d),"cards":item["cards"],"card_sha256":hashes,"caption":item["caption"],"publish_allowed":False})
            sources.append(p);drafts.append(d)
        except Exception as exc:rejected.append({"id":p["id"],"reason":str(exc)})
    save(root/"sources.json",{"items":sources,"publish_allowed":False})
    save(root/"drafts.json",{"drafts":drafts,"publish_allowed":False})
    save(root/"report.json",{"items":result,"rejected":rejected,"publish_allowed":False})
    print(json.dumps({"private_previews":len(result),"rejected":rejected,"publish_allowed":False},ensure_ascii=False))
if __name__=="__main__":main()
