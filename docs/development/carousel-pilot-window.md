# Janela exclusiva de carrossel (piloto)

O workflow de publicação, em `main`, aceita opcionalmente `carousel_window`
em disparo manual. Informar um ID **não** concede autorização: ele deve
coincidir com o registro previamente aprovado em `carousel_pilot_window`
do estado. Esta mudança não cria esse registro nem ativa a publicação.
A janela (máximo de 25 minutos) não contorna a grade, cotas, marca, selo
documental ou os pareceres do publicador atual.

A peça restrita usa `publication_mode: carousel_pilot`, `topic_id`,
`author` e `pilot_evidence` com caminhos de dossiê e afirmações dentro de
`data/carousel-pilot`, e o caminho do logo em `assets`. Essa peça não é
selecionada pelo fluxo regular. O estado aprovado deve vincular
`window_id`, `topic_id`, `id`, `version`, `not_before`, `expires_at`,
`status: open`, `manifest_sha256` e `independent_review` (decisão, lote
cego validado, revisor, data, hash do manifesto, dossiê e afirmações).
Não se deve inserir parecer, prova de lote cego ou autorização sintéticos
no estado real. O hash canônico é calculado por
`carousel_publish_window.digest(carousel_publish_window.manifest(item))`.

Sem peça exata, não há substituição. O envio final reaproveita o checkpoint
durável do Git, confere os JPEGs públicos e o manifesto novamente, e só
prossegue no mesmo run/tentativa que criou os contêineres. Após resposta
ambígua, nenhuma retomada emite outro POST; o fluxo atual de conciliação
pode registrar o post existente mesmo depois do vencimento. Um post
confirmado consome a janela. Legado, horários e limites não são alterados.

Ensaio exclusivamente local:
`python -m unittest discover -s tests -p test_carousel_publish_window.py -v`.
