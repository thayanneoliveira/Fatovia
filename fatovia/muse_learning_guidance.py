"""Editorial learning feedback, not additional publication criteria."""
from datetime import date

START = date(2026, 12, 26)

CAROUSEL = (
    "Além dos critérios existentes, registre em media_notes qual informação concreta o leitor "
    "consegue usar, guardar ou compartilhar depois de ler a peça, e qual card a entrega. "
    "Confira se a capa promete o que os cards realmente entregam e se o fechamento explica por que "
    "vale salvar e para quem compartilhar, com fluxo, condições, prazo, consulta, documento, "
    "indicador ou pergunta de acompanhamento somente quando forem naturais e sustentados. "
    "Não exija tutorial, checklist, números ou ação que não se aplique à pauta. "
    "Em propostas, diferencie acompanhamento e vigência; nunca sugira acesso a direito ainda inexistente. "
    "A legenda social complementa, não transcreve os cards. Se uma oportunidade de utilidade for apenas "
    "melhoria desejável, anote-a sem bloquear. Se houver erro factual, promessa enganosa ou "
    "falha material, use o critério de revisão já existente. Não crie critério booleano adicional nem reescreva."
)

REEL = (
    "Além dos critérios existentes, identifique em media_notes o efeito do gancho observado: "
    "consequência prática, dilema/curiosidade cotidiana, ou outro caminho natural. "
    "Indique o que os primeiros segundos ajudam a entender e se a abertura corresponde à história. "
    "Preserve clareza primeiro, ritmo depois e riqueza visual útil; não exija uma família de gancho, "
    "personagem, proporção de diagramas, duração ou número de cortes. "
    "Não use opinião editorial, visualizações ou estimativas como retenção medida. "
    "Registre oportunidades de melhora sem criar um novo gate nem reabrir um parecer factual válido."
)


def feedback(day: str, fmt: str) -> str:
    """Apply prospectively; prior verified manifests and gates remain unchanged."""
    if date.fromisoformat(day) < START:
        return ""
    return "\n" + {"carousel": CAROUSEL, "reel": REEL}.get(fmt, "")
