# FatoVia: impacto dos artigos operativos no Reel

| Etapa | Mudança e limite |
|---|---|
| Pesquisa | Mantém a seleção oficial, o estágio e a versão da pauta. O pacote da autoria consulta os artigos da Câmara com o leitor limitado já usado pelos carrosséis. |
| Autoria | O resumo (E) contextualiza; os artigos (D) fundamentam a explicação do mecanismo, condições, prazo e escopo. Fonte indisponível adia apenas aquela pauta; sem pacote elegível, zero chamadas. |
| Validação e recuperação | O Reel novo aceita apenas âncoras literais do pacote vinculado. A recuperação confirma a mesma versão oficial antes de reescrever e mantém a reserva vigente, o limite por fonte/dia e a revisão da nova versão. |
| Revisão | Parecer independente continua obrigatório. O documento, seus recortes e o hash acompanham o plano; aprovação antiga não aprova conteúdo reescrito. Os rascunhos já existentes conservam sua identidade e seus pareceres. |
| Render, entrega, fila e publicação | Sem mudanças de versão audiovisual, conta, fila, janela, cota, guardas ou política de publicação. Nada é liberado por recuperar documento ou passar CI. |
| Carrosséis, watchdog e métricas | Sem novas inferências de carrossel, mudança de cron, monitor ou métricas. A implementação de carrossel da PR #46 permanece vigente. |
| Higiene operacional | A fábrica regular mantém revisão em push, agendamento, acionamento por watchdog e testes de PR; as provas de branches datados, autorização extraordinária expirada e prévia de terras raras não executam mais. Registros históricos preservados. |

Testes de regressão: pacote de artigos verificável, deferimento sem chamada, rejeição
de âncora em pacote modificado, recuperação sem chamada quando o PDF muda,
compatibilidade dos dossiês antigos e roteamento dos workflows sem autoria
em push. O preflight é somente leitura das fontes oficiais, sem inferência
ou publicação. O primeiro ciclo regular ainda deve provar o resultado real.
