# Recuperação por etapa: contrato portátil e ensaio isolado

Este núcleo é deliberadamente **somente leitura**. Não importa os publicadores, não chama provedores,
não modifica filas, não executa ações e não substitui revisão independente. O CLI aceita um array
de eventos JSON e devolve decisões candidatas e indicadores:

```sh
python -m fatovia.recovery_control auditoria/recovery-shadow-cases.json
```

Envelope de falha `recovery-event-v1`: identificador do item, revisão, etapa, código de falha,
SHA-256 da evidência e origem `synthetic` ou `production`. Não se transportam texto livre do modelo,
segredos ou dados de clientes. Resultado exige evidência distinta e revisão independente. Tentativas
repetidas não ganham crédito, e trocar a revisão do mesmo item não reinicia o orçamento da etapa.

- `repair_stage`: corrigir só a etapa com falha comprovada.
- `retry_stage`: repetir uma etapa temporariamente indisponível, somente quando o adaptador sob prova
  puder comprovar limite de tentativas, atestado de custo zero e reserva durável.
- `reconcile_only`: consultar recibos/estado antes de considerar outro envio. O núcleo nunca autoriza
  novo POST.
- `skip_item`: preservar as demais pautas quando esgotada a tentativa ou quando a decisão não é segura.
- `needs_human`: falha desconhecida ou efeito que exige confirmação específica. Nunca promover
  automaticamente uma regra, alterar critérios editoriais ou contratar infraestrutura.

O limite de uma recuperação por etapa é simulado neste núcleo; no fluxo real ele deve ser reservado
duravelmente antes de qualquer chamada, com compare-and-swap e sem reset por rerun. Duas recuperações
independentes em produção apenas tornam o caso candidato a revisão de política. Casos sintéticos não
podem contar como autonomia comprovada. Nenhuma implantação altera a mídia, a aprovação ou a fila já
existentes. Primeiro libere a correção do roteiro com revisão nova; depois valide áudio e arte por
etapa. O Reconcile usa o mesmo vocabulário sem tocar em dados ou em artefatos vendidos.


Após conferir a procedência e o hash de um artefato real, inspeção de falha de mídia em observação:

```sh
python -m fatovia.recovery_control media_recovery.json --media-artifact --origin production
```

Leitura não relaxa condições: divergência quantitativa não corrige nem publica, e uma intenção
visual não suportada aconselha revisão do plano. Compare duas saídas em casos pareados antes
de propor nova regra; nenhuma recomendação edita políticas automaticamente.
