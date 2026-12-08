# Evidência dos carrosséis legislativos

Para uma pauta da Câmara, a autoria confere a ementa e a identidade no
endpoint oficial. Depois consulta o PDF de inteiro teor indicado naquele
registro, sem seguir redirecionamentos. Os trechos `D1`, `D2` etc. vêm dos
artigos, sem a justificativa. Não inferir que um detalhe não existe só porque
não está na ementa. Se o documento não puder ser lido no orçamento, a pauta
é adiada sem impedir as demais; sem pauta apta não há chamada ao autor.

Os trechos, URL e SHA-256 do PDF ficam no dossiê exato do rascunho, junto de
um hash que também cobre o ID e a versão da fonte. Cards de mecanismo,
regra, consequência e limite precisam referenciar os artigos. A legenda
inclui o link de inteiro teor. Esses vínculos não comprovam interpretação
correta: o supervisor precisa ler a fonte primária, conferir o PDF vinculado,
as afirmações nos cards e legenda, e as imagens reais. Alterar um trecho muda
a versão exata a revisar; não copie o parecer anterior.

Quando a seleção regular permite nova tentativa, envie apenas os motivos do
parecer independente que corresponda ao rascunho anterior do mesmo documento
e versão. O parecer é feedback, não fonte. Não há nova chamada adicional,
mudança de limite, reaproveitamento de aprovação ou reabertura de reserva.

Regressão do PL 6087/2026: o mesmo PDF e a mesma revisão de 05/12, sem chamada
real ao modelo, recuperam 24 meses para o plano, cronograma anual, aprovação e
publicação, exceções aos repasses e início dos efeitos em 2030. Esse teste
não gera carrossel para publicar.

## Reposição sem reabrir tentativas

O Radar tenta migrar os rascunhos revisados primeiro. Depois retira do limite de
oito posições apenas fontes legadas que já consumiram duas reservas para a mesma
versão e não têm rascunho aguardando um parecer válido nem já aprovado. A linha
original vai para `carousel_retired_sources`, sem apagar tentativas ou pareceres.
Trava/negociação de publicação em aberto e carrossel guiado não são removidos.
Redescobrir a mesma versão esgotada não a devolve à fila; entradas novas passam
pelos critérios vigentes antes da autoria. O Radar não dispara o autor nem
aumenta cotas ou janelas. `carousel_retired` e `carousel_discovery_exclusions`
constam no relatório do Radar. O log do autor `carousel-author-selection-v1`
distingue cota diária e primeiro impedimento por fonte/versão, sem expor chaves
ou indicar consulta à fonte quando ela não foi feita.
