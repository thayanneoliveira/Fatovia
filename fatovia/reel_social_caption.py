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
