"""Source-bound, rule-based oral draft generator. No editorial or publication approval."""
import hashlib
import re
from .engine import validate_candidate, fresh_stage
from .evidence import verify_live
from .reel_narrative import validate
from .reel_factory import build_plan
from .claim_audit import audit_draft

ANGLES = {
    "economia": ("Quem paga a conta quando uma política pública muda?", "Como seriam distribuídos os custos e os benefícios?", "Quem poderia ficar de fora da medida?"),
    "saude": ("O que muda entre uma promessa de atendimento e o acesso real?", "Como seria garantido o acesso ao atendimento?", "Que recursos seriam necessários para colocar a medida em prática?"),
    "educacao": ("Como saber se uma proposta para a educação chegaria à sala de aula?", "Como seria medida a melhoria na educação?", "Que obstáculos poderiam dificultar a implementação?"),
    "seguranca": ("Como avaliar uma mudança proposta para a segurança pública?", "Quais indicadores permitiriam avaliar os resultados?", "Que salvaguardas deveriam acompanhar a implementação?"),
    "ambiente": ("Quem acompanha os efeitos de uma decisão sobre o meio ambiente?", "Como seriam fiscalizados os efeitos ambientais?", "Quem assumiria os custos de implementação?"),
    "tecnologia": ("Uma mudança nas regras de tecnologia pode chegar ao nosso cotidiano?", "Como seriam protegidos os direitos das pessoas?", "Quem fiscalizaria o cumprimento das novas regras?"),
    "infraestrutura": ("Como uma proposta de infraestrutura sairia do papel?", "Como seriam definidos os recursos para a execução?", "Quais indicadores permitiriam acompanhar a entrega?")
}

def documentary_excerpt(summary):
    # Explicit partial quotation, never a substitute for the full source.
    words = summary.split()
    if len(words) <= 35 and len(summary) <= 400:
        return summary
    for match in re.finditer(r"[;.!?](?:\s|$)", summary):
        candidate = summary[:match.start()+1].strip()
        if 8 <= len(candidate.split()) <= 30 and len(candidate) <= 320:
            return candidate
        if len(candidate.split()) > 30:
            break
    match = re.match(r"(?:\S+\s+){11,23}\S+", summary)
    return match.group(0).strip() if match else ""

def draft(item, now):
    if validate_candidate(item) or not fresh_stage(item, now):
        raise ValueError("invalid or stale official document")
    topic = next((t for t in item["topics"] if t in ANGLES), None)
    if not topic:
        raise ValueError("no editorial angle")
    summary = item["summary"]
    # No source length gate. The full official text is retained in plan["source"].
    # A short ementa can be read verbatim; a longer one remains documentary
    # evidence, not a truncated quotation or an unsupported paraphrase.
    hook, q1, q2 = ANGLES[topic]
    quote_fits_audio = len(summary.split()) <= 35 and len(summary) <= 400 and not any(ch in summary for ch in '\n\r')
    quote = ('Segundo a ementa oficial: "' + summary + '"' if quote_fits_audio else
             "A ementa completa está no documento oficial indicado na descrição deste vídeo.")
    excerpt = documentary_excerpt(summary)
    if not excerpt:
        raise ValueError("no safely attributable excerpt")
    documentary_beat = (quote if quote_fits_audio else
                        'Um trecho da ementa diz: "' + excerpt + '".')
    if not quote_fits_audio:
        quote = 'Trecho da ementa oficial: "' + excerpt + '". Consulte o texto integral na fonte.'
    beats = [hook, "Para entender o debate, vale começar pelo documento, não pela promessa.",
             "A Câmara dos Deputados registra a seguinte proposição: " + item["title"] + ".",
             documentary_beat, "Esse texto descreve o objeto da proposição, não demonstra seus resultados.",
             "O número do projeto permite acompanhar o texto e suas mudanças na fonte oficial.",
             "Não basta conhecer o objetivo: é preciso entender as regras de implementação.",
             "O documento, sozinho, não permite concluir que uma mudança já esteja em vigor.",
             q1, q2, "Essas perguntas ajudam a separar o objetivo anunciado da execução concreta.",
             "O link do documento oficial está na descrição para você consultar e tirar suas conclusões."]
    row = {**{k:item[k] for k in ("id","version","title","summary","stage","stage_date")},
           "anchors":[summary], "hook":hook, "proposal":quote,
           "conditional":"A ementa não comprova aprovação, vigência ou resultado.",
           "questions":[q1,q2], "beats":beats, "approach":"investigation",
           "approach_reason":"Leitura documental e perguntas sobre implementação.", "signals":{"evidence":5,"mechanism":4,"curiosity":4}}
    # Existing validation expects a conservative status marker; it does not attest legal status.
    row["beats"][7] = "O documento, sozinho, não diz se a medida ainda está em discussão ou já entrou em vigor."
    validate(item,row)
    triage = audit_draft({"titulo":hook,"perguntas":[q1,q2],"citacao":summary},item)
    if triage["findings"]:
        raise ValueError("independent rule triage rejected")
    plan = build_plan(item,row)
    plan.update(scope="research_draft", publish_allowed=False, status="draft_requires_independent_review",
                manuscript_origin="rule_based_source_bound_v1", source_snapshot_sha256=hashlib.sha256(summary.encode()).hexdigest(),
                source_urls=[item["public_url"]], triage=triage, source_quoted_in_narration=quote_fits_audio, documentary_excerpt=excerpt)
    # The legacy caption assumes the bill is still in discussion, which is not established by this adapter.
    plan["caption"] = "\n\n".join([hook, quote, "A ementa não comprova aprovação, vigência ou resultados.", q1+"\n"+q2,
        "Fonte oficial: "+item["public_url"], "ID editorial: "+plan["id"]+"/"+plan["version"], "#FatoVia #PoliticasPublicas"])
    return plan

def select(report, now, live=verify_live, maximum=None, review=None, semantic=None):
    decisions=[]
    pending=None
    for row in report.get("candidates",[])[:maximum]:
        item=row.get("document",{})
        try:
            plan=draft(item,now)
            if not live(item):
                raise ValueError("official source changed or unavailable")
            if review is not None:
                result = review(plan, now)
                decisions.append({"id":item["id"],"decision":result["decision"],"review":result,"publish_allowed":False})
                if result["decision"] != "documentary_checks_passed":
                    continue
                plan["pre_render_review"] = result
            if semantic is not None:
                readiness=semantic(plan,now)
                decisions.append({"id":item["id"],"decision":readiness["status"],"publish_allowed":False})
                if readiness["status"] in ("semantic_rejected","invalid_independent_review"):
                    continue
                if not readiness["render_allowed"]:
                    if pending is None: pending=plan
                    continue
            decisions.append({"id":item["id"],"decision":"private_draft_selected","publish_allowed":False})
            return plan,decisions
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            decisions.append({"id":row.get("id"),"decision":"ineligible","reason":str(exc)})
    if pending is not None:
        decisions.append({"id":pending["source"]["id"],"decision":"pending_draft_selected_for_review","publish_allowed":False})
    return pending,decisions
