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
    from .adaptive_contract import policy_check, AUTHOR_MODELS, AUTHOR_MAX_CALLS, GUIDED_REVISION, EVIDENCE_SCHEME
    policy_check(policy)
    if args.preview:
        if "reel:editorial-rare-earths-value-chain" in (policy.get("owner_per_content_authorization") or {}).get("excluded_ids",[]):
            print("MANUAL_ONLY_REEL_PREVIEW_RETIRED");return
        from .reel_preview import preview_plan
        plan=preview_plan()
    else:
        from .reel_editorial import select as select_editorial, load_docket
        from .reel_editorial_readiness import assess, load_reviews
        reviews=load_reviews()
        semantic=lambda candidate, now: assess(candidate,reviews,now)
        docket=load_docket()
        if (args.out/"adaptive_docket.json").is_file():
            generated=load(args.out/"adaptive_docket.json")
            if generated.get("revision")!="adaptive-contextual-v1" or generated.get("guided_revision")!=GUIDED_REVISION or generated.get("evidence_scheme")!=EVIDENCE_SCHEME or generated.get("publish_allowed") is not False:
                raise ValueError("invalid adaptive author result")
            if generated.get("api_calls") not in range(AUTHOR_MAX_CALLS+1):
                raise ValueError("adaptive author call budget invalid")
            if generated.get("api_calls",0)>0:
                if generated.get("attempted_models")!=list(AUTHOR_MODELS[:generated["api_calls"]]):
                    raise ValueError("adaptive author attempt sequence invalid")
                if generated["api_calls"]==2 and generated.get("primary_error",{}).get("http_status")!=503:
                    raise ValueError("adaptive failover without 503")
                if generated.get("model")!=generated["attempted_models"][-1]:
                    raise ValueError("adaptive generating model mismatch")
            if generated.get("api_calls",0)>0:
                packet=load(args.out/"adaptive_author_packet.json")
                offered=packet["documents"]
                if generated.get("offered_source_ids")!=[d["id"] for d in offered] or not 1<=len(offered)<=3 or len({d["id"] for d in offered})!=len(offered):raise ValueError("adaptive offered source packet mismatch")
                if any(r.get("research_support",{}).get("document") not in offered for r in generated["candidates"]):raise ValueError("adaptive source document not offered")
            if len(generated["candidates"])>1 or any(r.get("guided",{}).get("revision")!=GUIDED_REVISION or r.get("guided",{}).get("evidence_scheme")!=EVIDENCE_SCHEME or r.get("research_support",{}).get("document",{}).get("id")!=generated.get("selected_source_id") for r in generated["candidates"]):
                raise ValueError("guided selected source or manuscript contract mismatch")
            if any(r.get("research_support",{}).get("author_model")!=generated.get("model") for r in generated["candidates"]):
                raise ValueError("adaptive dossier model provenance mismatch")
            # Persisted docket records are canonical; unreviewed fresh manuscripts
            # are private artifacts until the independent supervisor commits them.
            existing={r["id"] for r in docket["candidates"]}
            docket={**docket,"candidates":docket["candidates"]+[r for r in generated["candidates"] if r["id"] not in existing]}
        from .reel_social_caption import REVISION as CAPTION_REVISION
        from .politizei import current
        # Do not restore an older summary-only draft as a production fallback.
        docket={**docket,"candidates":[r for r in docket["candidates"] if r.get("caption_revision")==CAPTION_REVISION and current(r,"reel",now_local())]}
        plan,audit=select_editorial(load("data/state.json"),now_local(),docket=docket,
            excluded=(policy.get("owner_per_content_authorization") or {}).get("excluded_ids",[]),semantic=semantic)
        args.out.mkdir(parents=True,exist_ok=True)
        save(args.out/"editorial_selection.json",{"revision":"editorial-docket-v1","checked_at":now_local().isoformat(),"decisions":audit})
        # No rule-based or carousel fallback. Absence of a contextual manuscript
        # is a normal deferred state, not permission to generate generic copy.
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
