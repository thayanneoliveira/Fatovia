# FatoVia | Operação do Politizei

A Muse entrega a edição diária em `intake/politizei/AAAA-MM-DD.md`. A data é de São Paulo. A ausência de edição deixa o formato sem candidato. A fila histórica não substitui a edição.

## Funções

1. O produtor técnico lê a edição e o contexto fixo com `python -m fatovia.muse_edition AAAA-MM-DD`. Prepara o dossiê e o plano de cenas em `issues` e `scenes` neste diretório. Usa o mesmo nome e a mesma ordem das peças da Muse. O campo origin corresponde ao SHA-256 bruto do arquivo recebido. O slug é único por edição, sem espaços. Problemas ficam na peça afetada.
2. A gravação do JSON da edição em main aciona a produção privada. O carrossel tem sete JPEGs. A narração tem chave de cache vinculada ao roteiro. O Reel só aceita a voz selada, o plano correspondente e as legendas alinhadas. A prova inclui legenda integral de entrega, mídia e manifesto. O original longo permanece na entrada.
3. A revisão independente lê os arquivos finais e as fontes. O produtor não pode aprovar. O parecer fica em `data/muse_reviews` e referencia o SHA-256 dos bytes do manifesto. Mudança da mídia ou da legenda exige novo parecer. O parecer anterior não pode ser reaproveitado para bytes diferentes.
4. O fluxo de entrega baixa a prova revisada, reconstitui o manifesto e confere os trechos oficiais. O conteúdo de docs segue para o Pages. A confirmação da hospedagem exige que os bytes públicos sejam iguais aos revisados.
5. O publicador reconfere o dia, a combinação exata, a conta, a janela e a cota. Persiste a reserva e depois o contêiner antes de publicar. A prova de publicação fica em data/state.json, em published, com media_id e permalink. Um trabalho verde ou um endereço do Pages não comprova entrega ao Instagram.

## Direção de cena dos Reels

A produção mantém a locução e o texto final da Muse. O plano liga cada ação a um trecho exato da fala. Em `scenes`, use o índice inicial da palavra, a etapa documental, o objetivo do plano, o detalhe a mostrar e o tipo de ação visual. Escolha pelo que muda na tela: alguém pega um objeto, o pedido avança de uma mesa para outra, o relógio corre, ou a câmera aproxima o dado que explica a fala. A pauta decide os ambientes, ações e enquadramentos; não encadear o mesmo arranjo mudando título e desenho. O render 2D não imprime um rótulo permanente de “cenas ilustrativas”. Se houver risco de confundir exemplo com caso real, deixe essa distinção no texto narrado e devolva ajustes de sentido à Muse para nova versão.

A legenda fica na área inferior reservada, fora do rosto e da ação. O parecer visual identifica uma ação que ajuda a entender cada trecho decisivo (abertura, virada, desfecho), sem contar transições como qualidade. Compare com o som desligado e em tela pequena. Se só o texto mudou de posição, devolva ao plano de cenas. Mudança visual exige parecer da mídia exata; não refazer a locução intacta.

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
