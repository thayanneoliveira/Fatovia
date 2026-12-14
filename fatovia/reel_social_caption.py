"""Social copy is a separate editorial deliverable, not the timed subtitles."""
import re

REVISION = "reel-social-caption-v1"
BRIEF = """Em caption_context escreva exatamente três parágrafos, separados por linhas em branco:
(1) contexto concreto que complemente o vídeo, sem resumir ou copiar a narração;
(2) um aspecto verificável que ajude o leitor a avaliar a proposta, incluindo o estágio
quando relevante, sem inventar fatos ou extrapolar a fonte;
(3) uma única pergunta específica e aberta sobre critério, consequência ou execução, diferente
da pergunta narrada, que convide a comentar sem induzir uma resposta.
Não escreva fontes, links, hashtags nem ID nesse campo: o sistema os anexa."""


def _normalized(s):
    return " ".join(re.findall(r"\w+", s.casefold()))


def validate(context, script):
    if not isinstance(context, str) or re.search(r"https?://|#\w|\b(?:fontes?|id editorial):", context, re.I):
        raise ValueError("social caption metadata is system owned")
    parts = re.split(r"\n[ \t]*\n", context)
    if len(parts) != 3 or any(not p or p != p.strip() or "\n" in p for p in parts):
        raise ValueError("social caption requires three distinct paragraphs")
    if not parts[-1].endswith("?") or context.count("?") != 1 or len(_normalized(parts[-1]).split()) < 6:
        raise ValueError("social caption requires one specific discussion question")
    spoken = " " + _normalized(script) + " "
    for sentence in re.split(r"[.!?\n]+", context):
        words = _normalized(sentence)
        if len(words.split()) >= 6 and " " + words + " " in spoken:
            raise ValueError("social caption repeats the narration")
    return parts


CAPTION_EVIDENCE_BRIEF = """Escreva a legenda como uma conversa natural, uma ideia levando à seguinte. Confira a legenda inteira contra a mesma pauta e seu dossiê: o contexto, os fatos e a premissa da pergunta precisam permanecer dentro do alcance da fonte. Em caption_evidence, liste 1–6 IDs pertinentes ao conjunto, ao menos um artigo D. Não escreva citação por frase nem cite IDs no texto publicado. Hipótese sinalizada, metáfora que não muda a regra e transições não precisam de evidência própria. Não acrescente número, promessa, regra ou premissa sem apoio."""


def sentence_units(context):
    """Protocol segmentation, not semantic extraction; keeps decimals/abbreviations."""
    return [sentence
            for p in context.split("\n\n")
            for sentence in re.split(r"(?<=[.!?]) +(?=[A-ZÀ-ÖØ-Þ])", p)]


def evidence_catalog(document, spans):
    return {**spans, "S1": " | ".join(document[k] for k in ("title", "stage_date", "stage"))}


def numerals(text):
    """Literal numeric tokens only; equivalent interpretations are reviewed independently."""
    return {re.sub(r"\s+", "", value.casefold()).replace("porcento", "%")
            for value in re.findall(r"(?<!\w)\d+(?:[.,]\d+)*(?:\s*(?:%|por cento))?(?!\w)", text, flags=re.I)}


def references(evidence):
    """Legacy sentence maps and current whole-caption references stay distinguishable."""
    if not isinstance(evidence,list) or not evidence:
        return []
    if all(isinstance(key,str) for key in evidence):
        return evidence
    if all(isinstance(row,dict) and isinstance(row.get("evidence_ids"),list) for row in evidence):
        return list(dict.fromkeys(key for row in evidence for key in row["evidence_ids"]))
    return []


def validate_context_references(context, ids, catalog, *, metadata="", operative_ids=None):
    if (not isinstance(ids,list) or not 1<=len(ids)<=6 or
            any(not isinstance(k,str) or k not in catalog for k in ids)
            or len(set(ids))!=len(ids) or not any(
                k.startswith("D") if operative_ids is None else k in operative_ids for k in ids)):
        raise ValueError("caption context needs verified operative evidence IDs")
    excerpts=[catalog[k] for k in ids]
    if numerals(context)-numerals(" ".join([metadata,*excerpts])):
        raise ValueError("caption numeric claim missing from cited evidence")
    return ids


def validate_evidence(context, script, claimed, catalog):
    """Coverage and source-ID integrity only; an independent reader judges entailment."""
    parts = validate(context, script)
    if isinstance(claimed,list) and claimed and all(isinstance(k,str) for k in claimed):
        return validate_context_references(context,claimed,catalog)
    # Historical maps retain the exact prior contract and hash.
    expected = sentence_units(context)
    if not isinstance(claimed, list) or not 3 <= len(expected) <= 12 or len(claimed) != len(expected):
        raise ValueError("caption needs one exact evidence row per sentence")
    for unit, row in zip(expected, claimed):
        if not isinstance(row, dict) or set(row) != {"quote", "evidence_ids"} or row["quote"] != unit:
            raise ValueError("caption evidence quote does not exactly cover the final text")
        ids = row["evidence_ids"]
        if (not isinstance(ids, list) or not 1 <= len(ids) <= 4
                or any(not isinstance(k, str) or k not in catalog for k in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("caption evidence ID is unbound or duplicated")
        if numerals(unit)-numerals(" ".join(catalog[key] for key in ids)):
            raise ValueError("caption numeric claim missing from cited evidence")
    if not any(key.startswith("D") for row in claimed[:len(sentence_units("\n\n".join(parts[:2])))]
               for key in row["evidence_ids"]):
        raise ValueError("caption facts need operative article evidence")
    return claimed
