# Entrega do rascunho de Reel à revisão

O artefato `reel-v6-draft` é a primeira entrega para a revisão semântica, mesmo
quando ainda não existe MP4. Ele contém o relatório de prontidão, os textos
exatos e o plano. A janela não autoriza publicação e uma execução verde não
equivale a um parecer.

Antes de iniciar outra autoria em `main`, a fábrica procura a primeira
versão elegível produzida nas últimas 24 horas. Um rascunho ainda sem parecer
deixa `reel_review_wait.json` no artefato do ciclo seguinte: o ponteiro carrega
somente IDs e hashes e referencia a entrega original. Este ciclo não chama o
roteirista, não aprova, não renderiza e não publica. Quando encontrar o arquivo
de espera, o supervisor deve baixar e ler o artefato original pelo ID, checar a
fonte e registrar a decisão independente vinculada aos hashes. A ausência de
MP4 não impede esta revisão.

Se o texto for aprovado, persista o dossiê e o parecer juntos pelo fluxo
autorizado que já aciona o teste de revisão da fábrica. Um push com o token
padrão de Actions não substitui esse gatilho. Se houver rejeição reparável,
mantenha o fluxo já delimitado de até uma reescrita e uma nova revisão. O
parecer audiovisual final, a hospedagem, a fila e a confirmação Meta são etapas
separadas. Não copie o texto entre execuções para fabricar outra versão.

O artefato original fica disponível por sete dias conforme a retenção do
workflow; a espera que impede outra autoria dura no máximo 24 horas, sem renovar
a contagem quando o ponteiro é republicado. Divergência de identidade, hash ou
histórico incompleto não autoriza nova chamada baseada no suposto vazio.

Regressão real de 05/12/2026: os runs 47519097159 e 47564723728 produziram
versões diferentes da mesma pauta (PL 6093/2026). O replay local seleciona o
primeiro ZIP verificado (15932391849), sem nova chamada, render ou publicação.
Os testes sintéticos também cobrem corrupção do ZIP, origem diferente e descarte.
