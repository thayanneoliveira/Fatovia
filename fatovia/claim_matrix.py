"""Claim/evidence ledger for the approved documentary template only.

Free-form draft claims are not approved by this module. An exact excerpt is
evidence of what a source says, never proof that its contents are true.
"""
import hashlib
import json
from .evidence import source_ok

POLICY="documentary-claims-v2-hooks"

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def build(item):
    if item.get("guided_carousel") is not None:
        from .carousel_guided import matrix
        return matrix(item,item["guided_carousel"])
    if str(item.get("id","")).startswith("civic:"):
        from .civic import matrix
        return matrix(item)
    if not source_ok(item):
        raise ValueError("source_identifier_mismatch")
    from .render import cards_for, editorial_hook
    cards=cards_for(item)
    if len(cards)!=7:
        raise ValueError("unexpected_template")
    summary=item["summary"].strip()
    source=item["source_url"]
    entries=[]
    def add(loc,text,kind,field=None,excerpt=None,limit=None):
        row={"location":loc,"text":text,"type":kind,"limitation":limit}
        if field:
            original=item[field]
            if not isinstance(original,str) or not excerpt or excerpt not in original:
                raise ValueError("excerpt_not_in_source")
            offset=original.index(excerpt)
            row["evidence"]={"url":source,"field":field,"excerpt":excerpt,
                "start":offset,"end":offset+len(excerpt),"field_sha256":digest(original)}
        else:
            row["evidence"]=None
        entries.append(row)
    from .didactic import reviewed,REVISION
    row=reviewed(item)
    if row:
        for i,c in enumerate(row["cards"],1):
            for anchor in row["anchors"]:
                add(f"card_{i:02}",c["headline"]+" | "+c["body"],"reviewed_"+c["kind"],"summary",anchor,
                    "Paráfrase, explicação geral ou cenário condicional; âncora não comprova impacto.")
        add("card_06",item["stage"],"procedural_record","stage",item["stage"],"Registro de tramitação.")
        add("card_06",item["stage_date"],"record_date","stage_date",item["stage_date"],"Não comprova vigência.")
        add("card_07",item["title"],"source_reference","title",item["title"],"Fonte para leitura integral.")
        add("caption",row["cards"][1]["body"],"reviewed_proposal","summary",row["anchors"][0],"Paráfrase revisada.")
        add("caption",row["cards"][3]["body"],"reviewed_conditional","summary",row["anchors"][-1],"Impacto potencial.")
        from .premium_carousel import REVISION as PREMIUM, closing
        if item.get("template_revision")==PREMIUM:
            add("card_07",closing(item),"contextual_cta",limit="Convite não factual; não comprova vigência ou impacto.")
            add("caption",closing(item),"contextual_cta",limit="Convite não factual.")
        return {"policy":REVISION,"document_id":item["id"],"version":item["version"],"source_url":source,
                "entries":entries,"unverified_dimensions":["legal_effect","implementation","budget","causality","social_impact"],
                "limitation":"Revisão editorial de narrativa controlada; não verifica impacto real ou texto integral."}
    hook,anchors=editorial_hook(item)
    for anchor in anchors:
        add("card_01",hook,"controlled_question_anchor","summary",anchor,"Pergunta controlada, não demonstra efeito ou aprovação.")
        add("caption",hook,"controlled_question_anchor","summary",anchor,"Pergunta controlada, não demonstra efeito ou aprovação.")
    add("card_01",item["title"],"document_identity","title",item["title"],"Identifica a proposição, não sua aprovação.")
    first=cards[1][1]
    add("card_02",first,"attributed_excerpt","summary",first,"Ementa oficial, não texto integral nem prova de impacto.")
    second=cards[2][1]
    if summary!=first:
        if (first+" "+second).strip()!=summary:
            raise ValueError("summary_coverage_missing")
        add("card_03",second,"attributed_excerpt","summary",second,"Continuação da ementa oficial.")
    else:
        add("card_03",second,"template_explanation",limit="Não acrescenta fatos externos.")
    if len(item["stage"])>340:
        raise ValueError("stage_truncated_context")
    add("card_04",item["stage"],"procedural_record","stage",item["stage"],"Registro de tramitação na data de referência.")
    add("card_04",item["stage_date"],"record_date","stage_date",item["stage_date"],"Data do andamento, não da vigência.")
    add("card_05",cards[4][1],"scope_limitation",limit="Não atribui impacto, vigência ou financiamento.")
    add("card_06",cards[5][1],"open_questions",limit="Questões para acompanhamento, não afirmações comprovadas.")
    add("card_07",item["title"],"source_reference","title",item["title"],"Referência documental.")
    from .premium_carousel import REVISION as PREMIUM, closing
    if item.get("template_revision")==PREMIUM:
        add("card_07",closing(item),"contextual_cta",limit="Convite não factual.")
        add("caption",closing(item),"contextual_cta",limit="Convite não factual.")
    # Caption must be independently reconstructed and checked by editorial_audit.
    add("caption",item["title"],"document_identity","title",item["title"],"Identifica a proposição.")
    add("caption",item["stage_date"],"record_date","stage_date",item["stage_date"],"Data registrada na fonte.")
    return {"policy":POLICY,"document_id":item["id"],"version":item["version"],
            "source_url":source,"entries":entries,
            "unverified_dimensions":["legal_effect","implementation","budget","causality","social_impact"],
            "limitation":"Mapeamento do modelo fixo; não valida narrativa livre, nem o conteúdo substantivo da ementa."}

def draft_matrix(output,document):
    """Unverified free-text questions stay unresolved even when a regex check passes."""
    if not isinstance(output,dict):
        return []
    summary=document.get("summary","")
    quote=output.get("citacao")
    rows=[]
    for field,value in [("titulo",output.get("titulo"))]+[(f"perguntas[{i}]",q) for i,q in enumerate(output.get("perguntas",[]) if isinstance(output.get("perguntas"),list) else [])]:
        rows.append({"location":field,"text":value,"type":"unverified_draft","decision":"requires_semantic_review","evidence":None})
    exact=isinstance(quote,str) and bool(quote.strip()) and isinstance(summary,str) and quote in summary
    rows.append({"location":"citacao","text":quote,"type":"attributed_excerpt",
        "decision":"literal_match_only" if exact else "unverified",
        "evidence":{"url":document.get("source_url"),"field":"summary","excerpt":quote,"start":summary.index(quote),"end":summary.index(quote)+len(quote)} if exact else None})
    return rows
