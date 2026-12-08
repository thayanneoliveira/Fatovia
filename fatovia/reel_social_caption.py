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


CAPTION_EVIDENCE_BRIEF = """Preencha caption_evidence na mesma ordem da legenda: cada linha tem quote literal de uma frase completa e evidence_ids (1–4 IDs da pauta escolhida). Inclua também a pergunta para ancorar sua premissa. Para cada afirmação use os artigos D pertinentes; S1 cobre apenas identificação e estágio oficiais. Ao menos um detalhe substantivo nos dois primeiros parágrafos precisa de D. Não coloque IDs no texto publicado."""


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


def validate_evidence(context, script, claimed, catalog):
    """Coverage and source-ID integrity only; an independent reader judges entailment."""
    parts = validate(context, script)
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
