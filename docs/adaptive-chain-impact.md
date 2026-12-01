# Mudança transversal 2026-12-01.2 — adaptive-chain-v1

Status: implementação em branch isolada; testes, promoção, deploy e prova real ainda pendentes. Não é certificado de autonomia.

Fonte canônica: data/multiformat_experiment.json → autonomy_contract.adaptive_narrative. Referências de qualidade: escala 5x2 e terras raras; sem fórmulas obrigatórias. R$0 adicional, Algenib/V6, até quatro carrosséis e um Reel por dia, sem mínimo, mesmas janelas.

| Componente | Impacto implementado / justificativa | Evidência ainda necessária |
|---|---|---|
| Pesquisa | reel_research.py verifica política comum e fornece documentos oficiais completos no escopo da ementa, não íntegra do PL | Descoberta ao vivo e ampliação não legislativa |
| Curadoria | reel_adaptive_author.py e reel_editorial.py verificam fontes, formatos de registros antigos e atuais, exclusões, seleção contextual | Prova do autor real e relevância |
| Roteiro | Autor contextual; sem fallback de modelo fixo; dossier com versão, âncoras e intenções visuais | Manuscrito real de qualidade |
| Revisão semântica | reel_editorial_readiness.py vincula revisão à versão, script, legenda, fontes e hash integral do plano, inclusive cenas | Supervisor independente real |
| Render/áudio/legendas | reel_art.py usa ordem dos tipos de cena do plano; reel_render.py exige review antes do TTS e sela resultado; Algenib e alinhamento preservados | MP4 real e inspeção; descrição livre da cena ainda não é executada integralmente pelo motor procedural |
| Revisão audiovisual | reel_release.py mantém seis revisões e integridade; selo adaptativo obrigatório, sem autoaprovação | Inspeção independente de MP4 real |
| Carrosséis | Não aplicar roteiro de Reel aos cards. Renderer premium-editorial-v1 e auditoria mantidos; teste de isolamento adicionado | Homologação da qualidade de carrosséis existentes e readequação dos pendentes |
| Entrega/hospedagem | Release exige reconstrução, revisão e selo do plano; filas e aprovações contêm mesmo selo; verificação pública de bytes mantida | Hospedagem real de novo Reel |
| Publicação | multiformat.py inclui selo no fingerprint e verifica ledger; publisher.py já usa mf.allowed antes de criar mídia e enviar; checkpoints, conta, cotas e reconciliação preservados | Meta ID e permalink reais |
| Watchdog | watchdog/src/index.mjs exige selo compatível para recuperar Reel; carrossel isolado; publicação continua dependente do publicador; CI em PR | Testes, deploy Cloudflare e recuperação real |
| Métricas | Contrato de registro de media ID/permalink não muda; não contar CI, artefato ou revisão como publicação | Insights observados, sem inferir causalidade |
| Supervisão | Atualizar instruções para exigir plan_sha256 e seguir matriz; versões antigas não são promovidas por conveniência | Execução autônoma e handoff verificado |
| Governança/CI | adaptive_contract.py e testes integrados; CI Python e Node; revisão de impacto antes de merge | Resultados no SHA final, promoção e evidências de produção |

Compatibilidade: registros de terras raras preservados, listas de fontes suplementares não são dossiês de Câmara. Histórico de rejeições preservado. Não converter registro reprovado em aprovado. Rejeição bloqueia somente seu conteúdo. Nenhuma revisão sintética é evidência operacional.

Toda alteração futura deve atualizar a fonte canônica e esta matriz (ou justificar ausência de impacto por componente), testar produtores e consumidores, validar dados antigos e pendentes, verificar SHA/deploy e evidência ponta a ponta. Se o contrato não for cumprido, não declarar a autonomia homologada.

## Dependências compartilhadas (01/12)

Incidente de integração: o teste de handoff importou reel_art → v5_legacy.visual_base → numpy, mas o ambiente comum instalava somente Pillow e requests. NumPy agora consta de requirements.txt (>=1.26,<3), utilizado por radar, auditoria editorial, inteligência, pesquisa, preflight, publicação, release, fábrica, prévia privada e CI multiformato. requirements-render.txt estende essa mesma base com faster-whisper e é consumido pelas duas rotas de renderização; preserva FFmpeg/fontes e o modelo ASR anterior. Auditoria isolada de biblioteca padrão e watchdog Node não precisam importar NumPy. Mudanças nos manifestos disparam CI de fábrica/multiformato; nenhum gatilho de publicação ou de preview aposentado foi liberado. Status: correção de dependência implementada em branch; resultado no SHA final e inferência/MP4/publicação reais ainda exigem evidência.

## Prova real e diagnóstico do provedor

Run push 46663613574: verificação de atestação gratuita positiva, uma chamada real, retorno author_unavailable/ValueError; artefato 15494259206 SHA-256 20586a7ba07ab5757fa497bdd1917ade3b72d81f9846352ca7d612eec09a0bd2 conferido. O adaptador anterior ocultava a causa específica. Agora erros HTTP, envelope, término e JSON são classificados em códigos limitados e preservados nos logs e no artefato adaptativo, sem corpo bruto, credencial ou fallback. Fábrica mantém ausência de manuscrito como adiamento, e preflight real falha se não gerar candidato. Supervisor deve consultar runs de push pela listagem de runs do repositório, não apenas wrapper de PR; o watchdog não deve tentar novamente automaticamente em caso de falha do autor. Testes de regressão simulam respostas do provedor e validam redação, fechamento da resposta, chamada única e comportamento fail-closed. Repetição isolada somente para diagnóstico; sem autorização de publicação.

## Resiliência do autor — revisão 2026-12-01.3

Run 46672434754, duas tentativas, confirmou HTTP 503 do Gemini 3.8 Flash com atestação de gratuidade positiva. A política anterior de uma única chamada foi substituída por no máximo duas chamadas por invocação: 3.8 Flash e, somente após 503 explícito, 3.5 Flash-Lite, ambos Standard Free Tier segundo https://ai.google.dev/gemini-api/docs/pricing em 01/12/2026. A mesma chave e o mesmo projeto atestado sem faturamento são obrigatórios; sem nova API, cobrança, grounding, fallback de texto genérico, retry de 429 ou erro de autorização. Se ambos falharem, adiar sem nova tentativa automática pelo watchdog. Autor registra sequência e modelo real; fábrica valida orçamento/proveniência; plano e revisão vinculam o modelo via hash integral; release/publicador exigem os mesmos selos. Watchdog valida a política e não aumenta orçamento de dispatch. Carrosséis não dependem da contingência. TTS Algenib inalterado. Testes novos incluem dupla indisponibilidade, sucesso alternativo, autorização/quota, allowlist e paridade do watchdog. O uso do modelo alternativo não é homologação editorial; requer revisão independente e prova real. Alteração ainda em branch.
