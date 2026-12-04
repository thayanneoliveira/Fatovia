# Recuperação editorial isolada do Reel

## Rollout
Este adaptador inicia desligado. Não altera agendamentos, fila, publicação ou aprovação. Antes de integrar o workflow, confirme que o Reel atualmente na fila saiu normalmente. A política opt-in, em `autonomy_contract.reel_editorial_repair`, precisa declarar:
  
    {"revision":"reel-editorial-repair-v1","enabled":true,"max_spend_brl":0,
     "max_daily_calls":1,"max_attempts_per_source":1}

O limite acima é de reparos. O orquestrador deve executar a recuperação dentro do orçamento compartilhado de autoria, sem acumulá-la com uma sequência de tentativas ou com outro job de autoria. A tentativa é consumida mesmo na indisponibilidade do provedor. Não há fallback.

## Parecer
Um parecer obedece ao contrato independente atual, cita linha textual exata e vincula plano/roteiro/legenda/fonte/versão aos hashes. Apenas o revisor independente pode acrescentar `repair` a **cada** critério reprovado, por exemplo:

    {"decision":"rejected","quote":"O trecho literal do roteiro...",
     "reason":"O texto omitiu a condição que delimita a proposta.",
     "repair":{"action":"restore_condition","evidence_ids":["E3"],
               "instruction":"Explicitar a condição registrada na ementa."}}

As ações aceitas são controladas por critério em `ACTIONS`. Os IDs devem resolver na mesma ementa. Sem escopo inequívoco ou evidência disponível, não há correção automática; a pauta permanece fora da fila. Pareceres antigos não precisam migrar. O autor não produz a aprovação e seu retorno só contém as edições para os alvos autorizados. A atribuição de qualquer problema à fonte ainda deve ser julgada pela revisão.

## Contrato com o workflow
Na main, job único, primeira execução do run, namespace de saída exclusivo:
1. Sincronizar com main. Executar `python -m fatovia.reel_editorial_repair prepare --out reel-repair`. Produz solicitação privada `editorial_repair_request.json` ou null. Se elegível, modifica somente o ledger local `data/reel_editorial_repairs.json`.
2. Gravar a reserva em main com compare-and-swap/fast-forward a partir do HEAD efetivamente lido. Se falhar, parar sem rebase cego, sem chamada. Não apagar nem expirar reservas para tentar novamente. A janela de recência é de até 24 horas após o parecer.
3. Com o commit da reserva no HEAD e ainda sendo dono do job, rodar `rewrite --out reel-repair`. A rotina checa política, dia de Brasília, versão, parecer, fonte viva, atestação e consumo único; um retorno não utilizável não habilita outro POST. O marcador exclusivo fica em RUNNER_TEMP, independente de --out. O workflow deve ter um único job executor por execução (sem matriz) e nunca apagar o marcador. O token e a resposta bruta do provedor não vão ao console.
4. Atualizar a visão de main e executar `install --out reel-repair`: se apto, emite apenas `editorial_repair_docket.json`, sem escrever no original. Validar e aplicar somente após comparar HEAD; concorrência ou alteração da pauta interrompe. Não alterar `state.json`, ledgers de aprovação ou horários. A nova versão precisa do parecer independente normal antes de renderização; mantém-se a checagem técnica/audiovisual e a publicação já existentes.

Não homologar produção por passar testes sintéticos. Registrar a prova somente quando um erro real for corrigido, revisado sob a nova versão e seguir pela janela regular com Media ID/permalink; isso não deve confundir execução assistida com autonomia de autoria.


Após a publicação já enfileirada estar confirmada, revisar e habilitar a política para novos itens. O workflow recorda o limite em main antes de chamar o autor; falha na atualização concorrente bloqueia execução e nenhuma etapa altera a fila.

Para a revisão de legenda de post (não a legenda sincronizada), use o critério
`social_caption` do plano `reel-social-caption-v1` e cite o corpo da legenda.
Se reprovado, `rewrite_social_caption` devolve somente o corpo da legenda ao
autor com os identificadores de evidência. A narração não muda por essa
correção e a nova versão exige nova revisão, sem reutilizar aprovações.
