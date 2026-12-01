"""V6 documentary Reel planner. Only already reviewed official documents; never posts."""
import argparse, hashlib, json, re
from pathlib import Path
from .engine import load, save, now_local
from .editorial_audit import approved
from .evidence import verify_live
from .reel_narrative import narrative_for,validate,REVISION
from .reel_strategy import choose

TAGS={
 "economia":["Economia","Impostos","EconomiaBrasileira"],
 "saude":["SaudePublica","SUS","DireitoASaude"],
 "educacao":["Educacao","Escola","PoliticasEducacionais"],
 "seguranca":["SegurancaPublica","Direitos","Cidadania"],
 "ambiente":["MeioAmbiente","Sustentabilidade","PoliticaAmbiental"],
 "tecnologia":["Tecnologia","Inovacao","DireitosDigitais"],
 "infraestrutura":["Infraestrutura","Mobilidade","ServicosPublicos"],
}
SHOTS=["human_hook","context_detail","street","document","document_detail","mechanism","mechanism_detail","people","tradeoff","comparison","questions","reflection"]
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()
def caption(plan):
    qs=plan["questions"]
    tags=list(dict.fromkeys(["FatoVia",*TAGS[plan["topic"]],"PoliticasPublicas"]))[:5]
    text="\n\n".join([plan["hook"],plan["proposal"]+" "+plan["conditional"],
        "\n".join(qs)+"\nConta nos comentários qual ponto você considera mais importante e por quê.",
        "Proposta em discussão; não é uma mudança já confirmada. Fonte oficial: "+plan["source"]["public_url"],
        "ID editorial: "+plan["id"]+"/"+plan["version"]," ".join("#"+t for t in tags)])
    if not 50<=len(text)<=2200 or len(re.findall(r"(?<!\w)#[\w]+",text))>5:raise ValueError("caption invalid")
    return text
def build_plan(item, manuscript):
    row=validate(item,manuscript)
    selected=choose(row)
    row=validate(item,selected)
    topic=next((x for x in item["topics"] if x in TAGS),None)
    if not topic:raise ValueError("no thematic art profile")
    qs=row["questions"]
    hook=row["hook"];proposal=row["proposal"];conditional=row["conditional"]
    script="\n".join(row["beats"])+"\n"
    seed=digest(item["id"]+"/"+item["version"])
    plan={"schema":1,"id":"reel:"+item["id"].replace(":","-"),"version":digest(script+seed+REVISION+row["approach"]+"V6-caption3")[:14],
        "narrative_revision":REVISION,"approach":row["approach"],"approach_reason":row["approach_reason"],"topic":topic,"seed":seed,"hook":hook,"proposal":proposal,"conditional":conditional,
        "questions":qs,"source":item,"script":script,"script_sha256":digest(script),
        "shots":[{"kind":k,"line":i,"art_seed":digest(seed+k)[:16]} for i,k in enumerate(SHOTS)],
        "voice":"Algenib","visual_revision":"V6","status":"draft_requires_independent_review"}
    plan["caption"]=caption(plan)
    return plan
def select(state,now,check=approved,live=verify_live,reviewer=narrative_for,excluded=()):
    used={x.get("id") for key in ("published","reel_pending","withdrawn_publications") for x in state.get(key,[])}
    for item in sorted(state.get("pending",[]),key=lambda x:(-x.get("editorial_score",0),x["id"])):
        if item["id"] in excluded or "reel:"+item["id"].replace(":","-") in excluded or item["id"] in used or "reel:"+item["id"].replace(":","-") in used:continue
        try:
            if not check(item,now) or not live(item):continue
            row=reviewer(item)
            if row:return build_plan(item,row)
        except (ValueError,TypeError,KeyError,OSError):continue
    return None
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);ap.add_argument("--preview",action="store_true");args=ap.parse_args()
    policy=load("data/multiformat_experiment.json")
    if args.preview:
        if "reel:editorial-rare-earths-value-chain" in (policy.get("owner_per_content_authorization") or {}).get("excluded_ids",[]):
            print("MANUAL_ONLY_REEL_PREVIEW_RETIRED");return
        from .reel_preview import preview_plan
        plan=preview_plan()
    else:
        from .reel_editorial import select as select_editorial
        plan,audit=select_editorial(load("data/state.json"),now_local(),excluded=(policy.get("owner_per_content_authorization") or {}).get("excluded_ids",[]))
        args.out.mkdir(parents=True,exist_ok=True)
        save(args.out/"editorial_selection.json",{"revision":"editorial-docket-v1","checked_at":now_local().isoformat(),"decisions":audit})
        from .reel_editorial_readiness import assess, load_reviews
        reviews=load_reviews()
        semantic=lambda candidate, now: assess(candidate,reviews,now)
        static_pending=None
        if plan:
            readiness=semantic(plan,now_local())
            if not readiness["render_allowed"]:
                if readiness["status"]=="pending_independent_semantic_review": static_pending=plan
                plan=None
        if not plan and (args.out/"research.json").is_file():
            from .reel_research_draft import select as select_research_draft
            from .reel_documentary_review import review
            state = load("data/state.json")
            history = [item for key in ("published","reel_pending","withdrawn_publications") for item in state.get(key,[])]
            plan, research_audit = select_research_draft(load(args.out/"research.json"), now_local(),
                review=lambda candidate, now: review(candidate, now, history=history), semantic=semantic)
            save(args.out/"research_draft_selection.json", {"decisions":research_audit,"publish_allowed":False})
        if static_pending and (not plan or not semantic(plan,now_local())["render_allowed"]):
            plan=static_pending
    if not plan:
        args.out.mkdir(parents=True,exist_ok=True)
        save(args.out/"factory_status.json",{"status":"no_eligible_manuscript","publish_allowed":False,"checked_at":now_local().isoformat()})
        print("NO_SOURCE_APPROVED_REEL_MANUSCRIPT");return
    args.out.mkdir(parents=True,exist_ok=True)
    save(args.out/"factory_status.json",{"status":"private_research_draft_selected" if plan.get("scope")=="research_draft" else "draft_selected","publish_allowed":False,"id":plan["id"],"version":plan["version"],"checked_at":now_local().isoformat()})
    if plan.get("pre_render_review"):
        save(args.out/"pre_render_review.json",plan["pre_render_review"])
    save(args.out/"plan.json",plan)
    (args.out/"script.txt").write_text(plan["script"],encoding="utf-8")
    (args.out/"caption.txt").write_text(plan["caption"],encoding="utf-8")
    print(plan["id"],plan["version"])
if __name__=="__main__":main()
