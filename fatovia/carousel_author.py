"""Bounded carousel author. Daily reservation committed BEFORE provider use."""
import argparse,os,json
from pathlib import Path
from .engine import load,save,now_local,fresh_stage,validate_candidate
from .evidence import verify_live
from .editorial_source_scope import sufficient_for_author
from .free_tier import permitted
from .carousel_guided import REVISION,DRAFTS,REVIEWS,source,catalog,sha,validate,assessment,read,enabled,MATRICES,attempted
from .carousel_provider import request_model,FALLBACK_MODEL
from .author_schema import carousel_schema
JOBS=Path("data/carousel_author_jobs.json")
PROMPT="""Você é roteirista de carrosséis FatoVia, não auditor. Escreva em português brasileiro acessível. A referência homologada sobre chuva começa com duas ruas, explica a infiltração, mostra a consequência e só então liga a decisão pública, alternativa, limite e conclusão. Não repita a chuva ou a ordem rigidamente. Escolha uma matriz por pauta. Cada card acrescenta uma ideia necessária ao anterior; não force pergunta final. Sete cards, títulos completos até 90 caracteres/15 palavras, corpo até 210 caracteres/32 palavras (último pode ser vazio), label até 32 caracteres/5 palavras. Gancho concreto, mecanismo inteligível, relação com política pública, limites e contraponto quando pertinente. Não atribua posições sem documento; hipótese explícita, proposta não é lei. Antes de escrever, imagine uma pessoa que não conhece o tema: comece por uma situação ou dúvida concreta, explique em palavras de conversa, e faça cada card responder ao raciocínio anterior. Evite títulos burocráticos como 'O papel oficial', 'Veto ao condicionamento' ou 'Fique por dentro'. Prefira 'O hospital pode exigir que alguém fique com você?' a um título jurídico. Não presuma aprovação futura: diga 'se aprovado' ou 'ainda está em discussão'. Se o contraponto for applicable, ele precisa aparecer claramente no texto dos cards (benefício e limite reais, ou perspectivas distintas sustentadas pela evidência); não basta descrevê-lo nos metadados, nem chamar uma dica prática de perspectiva. Quando applicable, pelo menos um card role perspective precisa explicar a tensão concreta, comparando benefício e risco ou interesses diferentes; um card de tramitação não é contraponto. Se não houver base para atribuir posições, fale em consequências condicionais, não em opiniões de grupos. Se faltarem elementos relevantes, rejeite a pauta. Não invente falas. Quando não há controvérsia relevante, marque not_applicable e explique. Se um mecanismo, diferença ou sequência ficaria mais claro num diagrama, use comparison ou flow com rótulos úteis e fundamentados. Não use diagrama só para preencher. Conclua com o aprendizado específico da história, não com um convite genérico. Não copie ementa em pedaços. Use apenas IDs de evidência recebidos, 1–4 em cada card. Escolha o trecho que realmente sustenta a afirmação particular, não repita E1 indiscriminadamente. Em indicadores cívicos, E descreve somente o dado observado: use C para explicações controladas; não acrescente componentes de custo ou relações causais não sustentadas pelos C disponíveis. Diferença entre conceitos ou dica de comparação não constitui automaticamente dois lados de controvérsia. Se só estiver ensinando a diferença entre duas taxas, prefira not_applicable. Não generalize o que o público acredita. Não escreva "muita gente acha". Abra com uma pergunta ou situação concreta. Não use a data de tramitação como data de apresentação original: diga apenas "registro de andamento em..." se necessário. Para projetos, não confunda ementa com texto integral, não invente critério de avaliação. Não force controvérsia; caso precise de mais fonte, rejeite. Uma comparação deve explicar o que diferencia os conceitos; não basta colocar dois nomes em caixas. Diagramas opcionais: none com labels [], comparison ou flow com exatamente dois rótulos curtos e purpose que explica por que ajudam. Nunca desenhe gráfico inventado, não use arte ornamental. Dois CTAs contextualizados, curtos, sensíveis ao tema. Legenda complementar, não repetir os cards. Se a ementa não permite explicar, rejeite a pauta. Retorne JSON {"drafts":[{"id":"id","version":"version","matrix":"matriz","matrix_reason":"justificativa","cards":[{"role":"hook|context|mechanism|policy|consequence|perspective|limit|reflection|closing","label":"rótulo","headline":"título","body":"texto","evidence_ids":["E1"],"visual":{"kind":"none","labels":[]}}],"counterpoint":{"status":"applicable|not_applicable","reason":"justificativa"},"save_cta":"texto","share_cta":"texto","caption_context":"texto"}],"rejected":[{"id":"id","reason":"motivo"}]}. Cada documento recebido precisa ter exatamente UM resultado: um draft completo de sete cards ou uma entrada rejected com id e motivo específico. Não omita documentos. Se a ementa apenas remete a uma norma cujo conteúdo não consta do pacote, rejeite por falta de contexto. Não declare aprovação."""
def reserve(state,now,run_id,rows,drafts,reviews,live=verify_live):
    day=now.date().isoformat()
    if any(r["day"]==day for r in rows):return None
    published={(x["id"],x["version"]) for x in state.get("published",[])}
    selected=[]
    pool=state.get("carousel_guided_backlog",[])+[p for p in state.get("pending",[]) if p.get("template_revision")!=REVISION]
    tx=state.get("publishing") or {}
    held={(x.get("transaction",{}).get("id"),x.get("transaction",{}).get("version")) for x in state.get("publication_holds",[]) if x.get("resolution") is None}
    held.add((tx.get("id"),tx.get("version")))
    pool=[p for p in pool if (p["id"],p["version"]) not in held]
    for p in sorted(pool,key=lambda p:attempted(p,rows)):
        if attempted(p,rows)>=2:continue
        if (p["id"],p["version"]) in published or validate_candidate(p) or not fresh_stage(p,now) or not sufficient_for_author(p):continue
        if any(x["id"]==p["id"] for x in selected):continue
        matching=[d for d in drafts if d.get("source_sha256")==sha(source(p))]
        if matching:
            try:
                if assessment(p,matching[-1],now,reviews)!="semantic_rejected":continue
            except (ValueError,KeyError,TypeError):continue
        if not live(p):continue
        selected.append(p)
        if len(selected)==4:break
    if not selected:return None
    return {"day":day,"run_id":run_id,"model":FALLBACK_MODEL,"max_calls":1,"documents":[source(p) for p in selected],"items":selected,"status":"reserved","publish_allowed":False}
def generate(job,key,call=request_model):
    items=job["items"];payload={"matrices":MATRICES,"documents":[{"document":source(p),"evidence":catalog(p)} for p in items]}
    out=call([],key,model=FALLBACK_MODEL,prompt=PROMPT,payload=payload,max_tokens=8192,schema=carousel_schema())
    if not isinstance(out,dict) or not isinstance(out.get("drafts"),list) or len(out["drafts"])>len(items):raise ValueError("invalid carousel response")
    by={(p["id"],p["version"]):p for p in items};drafts=[];rejected=[]
    requested={p["id"] for p in items};accounted=set()
    for raw in out["drafts"]:
        try:
            ident=raw["id"]
            if ident in accounted:
                drafts=[d for d in drafts if d["id"]!=ident]
                rejected.append({"id":ident,"reason":"ambiguous duplicate provider outcome"})
                continue
            item=by.pop((ident,raw["version"]))
            accounted.add(item["id"])
            d={**raw,"revision":REVISION,"source_sha256":sha(source(item)),"publish_allowed":False,"author":"gemini_carousel_author","model":FALLBACK_MODEL}
            drafts.append(validate(item,d))
        except (ValueError,KeyError,TypeError,AttributeError) as exc:rejected.append({"id":raw.get("id") if isinstance(raw,dict) else None,"reason":str(exc)})
    # Record explicit deferrals and silent omissions without blocking valid siblings.
    for row in out.get("rejected",[]) if isinstance(out.get("rejected",[]),list) else []:
        if not isinstance(row,dict) or row.get("id") not in requested:continue
        ident=row["id"];reason=row.get("reason")
        if ident in accounted:
            drafts=[d for d in drafts if d["id"]!=ident]
            rejected.append({"id":ident,"reason":"ambiguous duplicate provider outcome"})
        else:
            rejected.append({"id":ident,"reason":reason[:500] if isinstance(reason,str) and reason.strip() else "provider deferral without reason"})
        accounted.add(ident)
    for ident in sorted(requested-accounted):
        rejected.append({"id":ident,"reason":"provider omitted source without explanation"})
    return drafts,rejected
def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("reserve","produce"));a=p.parse_args();now=now_local()
    run_id=os.environ["GITHUB_RUN_ID"]
    policy=load("data/multiformat_experiment.json")
    if not enabled(policy) or os.getenv("GITHUB_RUN_ATTEMPT","1")!="1":return
    key=os.getenv("FATOVIA_GEMINI_API_KEY","").strip()
    if not permitted(load("data/gemini_free_tier.json"),key,os.getenv("FREE_OVERRIDE","")):return
    rows=load(JOBS)["jobs"] if JOBS.is_file() else []
    drafts=read(DRAFTS,"drafts");reviews=read(REVIEWS,"reviews")
    if a.stage=="reserve":
        job=reserve(load("data/state.json"),now,run_id,rows,drafts,reviews)
        if job:rows.append(job);save(JOBS,{"jobs":rows})
        return
    jobs=[r for r in rows if r["run_id"]==run_id and r["status"]=="reserved" and r["day"]==now.date().isoformat()]
    if len(jobs)!=1:return
    job=jobs[0]
    try:
        result,rejected=generate(job,key);drafts.extend(result)
        job.update(status="completed",draft_count=len(result),rejected=rejected)
        save(DRAFTS,{"revision":REVISION,"drafts":drafts})
    except Exception as exc:job.update(status="failed",error_type=type(exc).__name__)
    save(JOBS,{"jobs":rows})
    print(json.dumps({"status":job["status"],"draft_count":job.get("draft_count",0),"rejected":job.get("rejected",[]),"publish_allowed":False},ensure_ascii=False))
if __name__=="__main__":main()
