# FatoVia | Arquitetura e regras de operação

**Visão de 08/12/2026 · horário de Brasília.** Fluxo documentado a partir da configuração e do código do projeto. A existência de um fluxo no código e os testes verdes não comprovam que ele chegou à Meta de ponta a ponta.

## 1. Mapa de ponta a ponta

```mermaid
flowchart TD
    FO["Fontes oficiais: Câmara, IBGE, BCB e outras admitidas"]
    FR["Frontier: investigação e hipóteses"]
    RA["Pesquisa e Radar: pauta versionada, fonte e triagem"]
    FR -. "insumo avaliado, não libera publicação" .-> RA
    FO --> RA
    RA --> C["Autor de carrossel: 7 cards + legenda<br/>condições, limites e evidências"]
    RA --> R["Autor de Reel: roteiro + legenda<br/>evidências em cada etapa"]
    C --> JC["Prévia privada: sete JPEGs"]
    JC --> RC["Revisão independente: texto e imagens"]
    R --> RS["Revisão independente: roteiro e legenda"]
    RC -- "reprovação da versão" --> IZ["Motivo registrado; isolar peça"]
    RS -- "reparo elegível" --> RE["Reparo limitado; novo rascunho"]
    RE --> RS
    RS -- "aprovação exata" --> MP["Render privado Algenib/V6"]
    MP --> AV["Observação técnica + revisão audiovisual"]
    RC -- "dois pareceres positivos" --> H["Hospedagem: conferir bytes públicos"]
    AV -- "parecer aprovado e pedido exato" --> H
    H --> Q["Fila durável separada por formato"]
    Q --> P["Publicador: conta, janela, cota, deduplicação"]
    P --> M["Meta: confirmar Media ID e permalink"]
    P -- "resultado incerto" --> L["Reter a pauta; reconciliar sem repetir POST"]
    M --> IN["Métricas 24h/72h e aprendizado"]
    IN -. "sinais, não causalidade" .-> RA
    W["Watchdog: recuperar falhas operacionais sem contornar travas"] -.-> Q
    S["Supervisão: consumir o estado salvo e avançar só o elo pendente"] -.-> RC
    S -.-> RS
    S -.-> AV
```

O Radar, as duas autorias e as duas revisões têm responsabilidades distintas. **O conteúdo de um formato não é convertido automaticamente no outro, e a reprovação de uma peça não trava a irmã.**

## 2. Regras por etapa

| Etapa | Responsável e saída | Regra de passagem e falha |
|---|---|---|
| **1. Insumos** | `research.yml`, `intelligence.yml`, coleta oficial e Frontier separado | Links públicos e indicadores ajudam a escolher pautas; não provam impacto ou causalidade. Frontier é pesquisa, não fila: ler o ciclo já feito, avaliar o que muda no robô, testar hipótese antes de usá-la em conteúdo. Sugestões e Explorar não substituem a fonte primária. |
| **2. Radar e curadoria** | `editorial.yml`; fila de fontes versionadas | Verificar identidade, ementa, tramitação, prazo de atualização, relevância e duplicação. Arquivar versões de carrossel esgotadas sem parecer pendente/positivo; preservar retenções, material já aprovado e histórico. Pauta nova passa pelos critérios normais. |
| **3. Pacote de evidências** | Autor usa cadastro oficial, documento e recortes | Em pauta legislativa, ementa (E) dá contexto; artigos operativos (D) ancoram mecanismo, condições, público, prazos, tetos e exceções. O PDF e os recortes ficam ligados à mesma versão por hash. Norma citada sem contexto suficiente, PDF ilegível ou acima do orçamento: adiar a pauta, não inventar. Para comparações de pesquisa, não tratar limite calculado como percentual observado. |
| **4A. Autor de carrossel** | `carousel-author.yml`; rascunho `guided-carousel-v2` | Até quatro peças por chamada e uma chamada autorizada por dia, R$0; duas reservas pela mesma versão da fonte. Sete cards; cotidiano, mecanismo, consequência e limites; uma ideia por card, comparação visual só se apoiada na fonte, fecho que retoma o gancho. Sem fallback editorial legado. |
| **4B. Autor de Reel** | `reel-factory.yml`; um roteiro original, legenda e plano de cenas | Até três pautas verificadas são oferecidas; uma é selecionada. Modelo primário Lite, contingência Flash só com HTTP 503 explícito no projeto gratuito atestado; não repetir por erro de cota, autenticação ou resposta inválida. Identificar hipótese, explicar consequência concreta, contrapor perspectivas pertinentes sem inventar disputa, terminar com resposta factual ou pergunta genuinamente aberta; legenda acrescenta contexto, não repete o vídeo. Se já há rascunho exato aguardando parecer, não reautorar para preencher a fila. |
| **5A. Prévia e revisão do carrossel** | Sete JPEGs privados; dois pareceres independentes | Texto: exatidão, neutralidade, clareza, continuidade, uma ideia por card, contraponto aplicável, visual pertinente e fecho. Imagem: sete arquivos exatos, legíveis, completos, sem sobreposição e com visual explicativo quando couber. Uma aprovação não substitui a outra; só as duas permitem migrar a peça. |
| **5B. Revisão pré-render do Reel** | Parecer semântico da supervisão | Conferir precisão, neutralidade, mecanismo, narrativa, perguntas, fonte, contraponto e legenda. Vincular plano, narração, legenda e fontes à versão. Autor não se aprova. Uma aprovação pré-render expira após 24h para render; aprovação jamais significa autorização de publicar. |
| **6. Recuperação editorial** | Parecer → autor no fluxo limitado | Carrossel: se ainda houver chance regular, devolver os motivos do parecer exato; parecer não é evidência. Reel: dossiê original e reprovação estruturada permitem uma tentativa por fonte e por dia, atestada a R$0. Texto diferente precisa de novo parecer. Sem alternativa segura ou quota, isolar a peça e seguir outras, sem reabrir limites. |
| **7. Render e revisão audiovisual** | Fábrica V6 e observação independente | Render privado só após parecer; Algenib, Full HD vertical, até 120s, legendas sincronizadas, cenas pertinentes, áudio e logo. Inspecionar o MP4 final, não apenas o roteiro. A observação automática não substitui parecer de áudio, visual, encerramento e técnica. Cache de áudio somente com vínculo exato. |
| **8. Hospedagem e fila** | GitHub Pages e `reel-release.yml` | Conferir bytes públicos e parear hashes com a mídia revisada. Carrossel migra do Radar só com texto e visual aprovados; entrega do Reel requer pedido e MP4 exatos. Fila separada. Reaproveitar prova histórica da Maria só com os mesmos arquivos e recibo; ativos novos passam pela verificação vigente. |
| **9. Publicador e conciliação** | `publish.yml` e Meta | Checar conta, elegibilidade, mídia, janela, intervalo de 3h, cotas e bloqueios. Persistir transação e IDs para não repetir POST. Se resultado for incerto, reter e reconciliar; não tratar log verde como post. Êxito é Media ID e permalink observados. |
| **10. Supervisão e recuperação operacional** | Supervisão agendada e Cloudflare Watchdog | Supervisão lê os registros primeiro e só trata o elo pendente. Se listagem falhar, usar ID conhecido; concluir ou registrar o ponto exato que impede a decisão. Watchdog roda a cada 5 min, recupera disparos dentro de janelas e limites, não aprova, não cria fonte e não contorna guardas. |
| **11. Aprendizado e governança** | Métricas e memória versionada | Coortes de 24h e 72h por Media ID, sem duplicar ponto já salvo nem atribuir causalidade a amostra pequena. Reprovação entra como feedback associado à versão. Mudança de política, fato material novo, fonte alterada, mídia diferente ou parecer inválido/expirado reabrem só o trecho afetado. |

## 3. Janelas e limites

| Relógio (Brasília) | Janelas e regras |
|---|---|
| Radar | Rotina no GitHub às **02:17, 08:17, 14:17 e 20:17**; alterações qualificadas também podem dispará-lo. |
| Autor de carrossel | **05:40, 08:40 e 11:40** como oportunidades de disparo, não autorizações de três inferências. Retomada pelo watchdog é limitada. |
| Fábrica Reel | Disparo rotineiro às **09:05**; watchdog pode recuperar atraso no intervalo configurado. |
| Supervisão | **08:00, 11:00 e 19:00**. São revisões incrementais, não ciclos para rever tudo. |
| Publicação | Carrosséis: **08h, 11h, 17h e 20h**; Reel: **14h**. A etapa veda após o minuto 45; watchdog não dispara após o minuto 40. No máximo **4 carrosséis e 1 Reel por dia**, sem mínimo, intervalo de 3h, sem custo adicional. Horário do cron, atraso, aprovação e caixa vazio podem afetar a janela; não há promessa de post pelo horário. |
| Frontier e métricas | Frontier separado às **07:00**; avaliação do resultado às 08:30, com contingência. Métricas servem como insumo, não aprovam mídias. |

## 4. Memória que não deve ser refeita

- **Selos reutilizáveis:** identidade versionada, hash da fonte/PDF, rascunho/plano, roteiro, legenda e mídia. Os pareceres e registros de reservas não são descartados.
- **Só repetir a etapa afetada:** mesma decisão válida e mesma evidência → continuar o próximo elo. Nova versão ou mudança material → revisar só o que mudou, mantendo os controles exigidos por cada formato.
- **Não confundir com revalidação necessária:** no envio, conferir bytes efetivamente servidos, conta, janela, aprovação e transação vigentes. Uma foto antiga do estado não protege contra duplicação agora.
- **Gates novos não são parecer automático:** exigir que o autor carregue as condições/limites da regra, use a evidência para o contexto da legenda inteira e reavalie a redundância do roteiro inteiro após reparo. A revisão confere a coerência da legenda como um todo com o dossiê, não pede uma citação por frase. Transições, metáforas e exemplos hipotéticos podem dar fluidez sem alterar fatos. As travas não substituem a leitura independente da fonte.

## 5. Onde rastrear

- [Política canônica e limites](../data/multiformat_experiment.json); [fila, histórico e retenções](../data/state.json).
- [Autoria carrossel](../.github/workflows/carousel-author.yml), [parecer textual](../data/carousel_semantic_reviews.json), [parecer visual](../data/carousel_visual_reviews.json) e [evidência dos artigos](../CAROUSEL_SOURCE_EVIDENCE.md).
- [Fábrica Reel](../.github/workflows/reel-factory.yml), [dossiê](../data/reel_editorial_docket.json), [parecer](../data/reel_semantic_reviews.json), [recuperação](../REEL_EDITORIAL_REPAIR.md) e [entrega](../.github/workflows/reel-release.yml).
- [Publicação controlada](../.github/workflows/publish.yml), [watchdog](../watchdog/src/index.mjs) e [auditoria dos ciclos](fatovia-cycle-audit-2026-12-08.md).
