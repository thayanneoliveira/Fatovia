"""Render independently reviewable private previews, never write docs/media."""
import hashlib,json
from pathlib import Path
from .engine import load,save,now_local
from .carousel_guided import DRAFTS,REVIEWS,source,sha,assessment,read,bind
from .carousel_clean_render import render
def main():
    import os
    root=Path("carousel-production-preview");root.mkdir(exist_ok=True)
    now=now_local()
    rows=read(DRAFTS,"drafts");reviews=read(REVIEWS,"reviews")
    jobs=load("data/carousel_author_jobs.json")["jobs"]
    job=next((j for j in jobs if j.get("run_id")==os.getenv("GITHUB_RUN_ID") and j.get("status")=="completed"),None)
    result=[];rejected=[];sources=[];drafts=[]
    if job:
        for p in job["items"]:
            matches=[d for d in rows if d.get("source_sha256")==sha(source(p))]
            if not matches:continue
            d=matches[-1]
            if assessment(p,d,now,reviews) in ("semantic_rejected","invalid_independent_review"):continue
            try:
                item=render({**p,"guided_carousel":d},root/"cards")
                result.append({**bind(p,d),"cards":item["cards"],"card_sha256":[hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in item["cards"]],"caption":item["caption"],"publish_allowed":False})
                sources.append(p);drafts.append(d)
            except Exception as exc:rejected.append({"id":p["id"],"reason":str(exc)})
    save(root/"sources.json",{"items":sources,"publish_allowed":False})
    save(root/"drafts.json",{"drafts":drafts,"publish_allowed":False})
    save(root/"report.json",{"items":result,"rejected":rejected,"publish_allowed":False})
    print(json.dumps({"private_previews":len(result),"rejected":rejected,"publish_allowed":False},ensure_ascii=False))
if __name__=="__main__":main()
