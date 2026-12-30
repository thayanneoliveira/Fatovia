# FatoVia | Operação do Politizei

A Muse entrega a edição diária em `intake/politizei/AAAA-MM-DD.md`. A data é de São Paulo. A ausência de edição deixa o formato sem candidato. A fila histórica não substitui a edição.

## Funções

1. O produtor técnico lê a edição e o contexto fixo com `python -m fatovia.muse_edition AAAA-MM-DD`. Prepara o dossiê e o plano de cenas em `issues` e `scenes` neste diretório. Usa o mesmo nome e a mesma ordem das peças da Muse. O campo origin corresponde ao SHA-256 bruto do arquivo recebido. O slug é único por edição, sem espaços. Problemas ficam na peça afetada.
2. A gravação do JSON da edição em main aciona a produção privada. O carrossel tem sete JPEGs. A narração tem chave de cache vinculada ao roteiro. O Reel só aceita a voz selada, o plano correspondente e as legendas alinhadas. A prova inclui legenda integral de entrega, mídia e manifesto. O original longo permanece na entrada.
3. A revisão independente lê os arquivos finais e as fontes. O produtor não pode aprovar. O parecer fica em `data/muse_reviews` e referencia o SHA-256 dos bytes do manifesto. Mudança da mídia ou da legenda exige novo parecer. O parecer anterior não pode ser reaproveitado para bytes diferentes.
4. O fluxo de entrega baixa a prova revisada, reconstitui o manifesto e confere os trechos oficiais. O conteúdo de docs segue para o Pages. A confirmação da hospedagem exige que os bytes públicos sejam iguais aos revisados.
5. O publicador reconfere o dia, a combinação exata, a conta, a janela e a cota. Persiste a reserva e depois o contêiner antes de publicar. A prova de publicação fica em data/state.json, em published, com media_id e permalink. Um trabalho verde ou um endereço do Pages não comprova entrega ao Instagram.

## Janelas e incidentes

Carrosséis às 8h, 11h, 17h e 20h. Reel às 14h. Cada janela termina no minuto 45. O intervalo de três horas conta a partir do horário efetivo. Uma publicação às 14h27 impede a próxima até 17h27. As tentativas seguem o limite do dia e a janela original.

| Ocorrência observada no teste de 20/12 | Resposta |
| --- | --- |
| A revisão leu um elemento curto da página do Senado | Extrair o texto completo e conferir as citações literais |
| A consulta ao Planalto excedeu o prazo | Para a Lei 12.965/2014, consultar o texto atualizado da Câmara e registrar a versão obtida |
| Um pedido de canal de denúncia foi tratado como acusação | Distinguir a expressão genérica de acusações concretas e testar os dois casos |
| A pasta de renderização poderia divergir do slug do dossiê | Usar o identificador da própria peça |
| Uma atualização do radar avançou o repositório | Integrar automaticamente só se os insumos, pareceres e arquivos de entrega permanecerem iguais |

Uma resposta perdida após o envio exige conciliação pelo marcador na Meta. A ausência de confirmação não autoriza um novo POST. Se o conteúdo publicado tiver versão diferente, preservar o histórico e investigar. Nunca reconstruir o estado de publicação a partir de um parecer.

## Teste assistido de 20/12/2026

A integração de hoje teve intervenção técnica na preparação da edição, nas cenas, na recuperação das fontes e na ligação da revisão ao publicador. As provas dos carrosséis saíram na execução 50630547690 e o MP4 na 50650341689. As avaliações independentes estão em data/muse_reviews/2026-12-20. A entrega 50651440602 conferiu as cinco peças e gravou os recibos em data/muse_ready/2026-12-20.

O MP4 medido tem 90,76 segundos, 13 cenas e encerramento. Use a duração e a contagem do arquivo para os dados técnicos. O comentário qualitativo do avaliador confunde a duração da locução com a do arquivo e erra a contagem das telas. Os testes com Meta simulada demonstram as decisões de fila, sem constituir confirmação de publicação. A comprovação de autonomia exige uma nova edição processada sem intervenção.

## Janela assistida de 21/12/2026

A Meta confirmou o Reel às 15h40 de São Paulo na execução 50871157155. Foi uma entrega assistida com autorização excepcional. O vídeo aprovado tem 57,875 s. O arquivo de requisitos fixa a versão corrigida. Um novo parecer só vale para o manifesto efetivamente examinado.

* Produção. Para cenas próprias, use `renderer` igual a `edition-3d` em scenes/AAAA-MM-DD.json e inclua scene_AAAA_MM_DD.py ao lado de vertical.py. Implemente scene(t, kind, dt) devolvendo uma imagem PIL RGB 1080 × 1920. Os tempos são segundos desde o início do vídeo e do plano. Use market-3d apenas para pautas em que o cenário de mercado faça sentido. Grave o plano, módulo e edição no mesmo commit. A capa integral, as legendas progressivas e os cortes pela fala pertencem a vertical.py.
* Revisão. Compare voz e palavras em vários trechos. Duração das trilhas não comprova sincronia verbal. Falha HTTP do auditor exige revisão independente da prova exata. Mudança de etapa volta à Muse e afeta apenas a peça correspondente.
* Publicação. No minuto 20 até o 40 da janela, o monitor v10 pode solicitar publish.yml se houver recibo e parecer compatíveis. O publicador revalida o conteúdo. Nunca use uma exceção passada para recuperar uma janela. Às 17h de hoje ainda não se completaram três horas desde o Reel.
* Conciliação. Compare os disparos com o horário real, depois confira ID, legenda e link na Meta. Se faltar uma publicação histórica no retorno da API, investigue pelo ID sem reenviar. Registre separadamente bloqueio editorial, falta de disparo, intervenção e entrega confirmada. Valide autonomia na próxima edição completa sem intervenção.

## Direção audiovisual a partir de 23/12

O plano de cenas deve partir do mecanismo e da história da pauta, não de uma biblioteca de bonecos ou modelos repetidos. O gancho visual mostra a tensão já nos primeiros 3s; a cada avanço narrativo, o mundo visual também deve avançar. Escolher livremente personagens coerentes, ambientes, ação, objetos, câmera, cortes, diagramas e gráficos explicativos, evitando que o Reel pareça carrossel animado. Alternar cenas humanas com mecanismos visuais concretos é uma opção, não fórmula. Não reutilizar boneco/ambiente de uma pauta anterior por padrão; só quando a continuidade for intencional e natural. A cena de abertura, o meio e o final devem ter funções visuais diferentes. Cortes e movimento devem ter propósito, não apenas variar a tela. A partir de 30/12, a direção aprovada é 2.5D editorial híbrido. O motor hybrid-2d, com bonecos e cenários animados por código, é a base autônoma. Arte estática em camadas é opção somente quando melhora a cena e o orçamento gratuito, a continuidade e a integração foram comprovados. Não obrigar geração de imagens nem depender de RIFE ou vídeo generativo Wan para concluir o Reel. Composição, perspectiva, câmera, planos de profundidade e ação devem acrescentar compreensão. Saída 1080×1920, contornos nítidos, antisserrilhamento e legendas progressivas em zona segura. A capa mantém o gancho.
O revisor independente avalia a peça inteira, inclusive visual_story, visual_variety e edge_quality, exemplificando visualmente as observações de início, meio e final. Se faltar riqueza, progressão, clareza ou nitidez material, indicar a cena e reparo técnico; não reescrever a pauta nem reabrir áudio ou fonte que não mudou. O novo MP4 exige parecer vinculado aos novos bytes; não alterar post anterior.

### Direção visual por avanço narrativo (sem fórmula)
Para a Muse: o plano de cenas deve acompanhar o desenvolvimento do argumento, não
apenas ilustrar palavras ou alternar imagens antigas. Para cada mudança material da
fala, escolha a composição capaz de explicar a nova ideia. Não existe mínimo de
cortes; uma cena contínua é adequada enquanto avança por ação, objetos ou revelação.
Em visual_plan, use layout: illustration, setting, action, cast e purpose
concretos (cada anchor é uma frase literal e única do roteiro).
Contextos disponíveis: town_square (praça), worksite (obra), clinic
(unidade de saúde), civic_desk (mesa pública/documento), public_record
(consulta de indicações), service_queue, service_counter, transit_entry,
report_phone (registro genérico). Alternar com compare, flow, steps ou
calendar quando o mecanismo exigir comparação ou etapas. A composição deve
deixar claro se é ilustração, nunca simular documento/autorização ou resultado
factual específico. O símbolo de lei exige arquivo oficial verificado e vinculante;
não inventar desenhos. sign_detail e sign_limit não estão disponíveis no plano genérico; exigem ligação
explícita ao ativo oficial e à edição cujo anexo já foi verificado. Se faltar contexto adequado, pedir novo
plano antes de sintetizar voz; não substituir obra/hospital por ônibus, consulta
de orçamento por bilhetagem ou figurante infantil sem relação com a história.


### Continuidade visual — decisão de 30/12
O 2.5D deve preservar geometria, identidade, escala, perspectiva, oclusão e contato físico. Não deformar rostos para simular atuação, nem mover mãos e objetos ligados em planos separados. Preparar cenas e cortes conforme a história; não confundir zoom, paralaxe ou repetição de enquadramento com variedade. Escolher por função narrativa: para interação e atuação, bonecos e cenários desenhados e animados por código; para planos de ambientação ou detalhe, arte em camadas se houver ganho verificável e capacidade gratuita. Preservar identidade, paleta, proporções, iluminação e continuidade ao combinar técnicas. Explicar processos com objetos e diagramas quando naturais. Ausência de arte externa não bloqueia o fluxo; não aprovar defeito visual material para cumprir a fila. O revisor já existente deve examinar o MP4, apontar tempos e reparar somente a composição afetada. Sem novos gates, sem horários e sem alterar voz, legenda social, sincronia, provas ou peças antigas. Modelos externos com capacidade gratuita não comprovada (Wan) e interpolação de poses que não produz atuação (RIFE) ficam em laboratório. A integração diária de arte em camadas ainda exige ensaio ponta a ponta; não afirmar que o modo opcional está ativo só porque uma prévia foi produzida. Custo zero é obrigatório.
