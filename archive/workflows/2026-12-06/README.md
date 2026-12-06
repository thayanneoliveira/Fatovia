# Fluxos retirados de execução em 06/12/2026

- `reel-private-preview.yml`: prévia exclusiva de terras raras, cujo job de mídia
  já estava permanentemente desabilitado após o encerramento da entrega
  extraordinária. O job restante só duplicava testes da fábrica V6 quando
  arquivos compartilhados mudavam. Nenhum workflow atual usa este YAML.
  O arquivo original permanece aqui para auditoria, fora de `.github/workflows`.
  A fábrica V6 regular, a revisão independente e a entrega controlada continuam
  ativas; o arquivo arquivado não é um fallback, não deve ser disparado e não
  autoriza restaurar a pauta ou mídia antigas.
- Fábrica V6: retirados os jobs de prova que só aceitavam branches datadas e a
  autorização de recuperação de 04/12, cuja única data válida expirou. O YAML
  anterior está no histórico do Git no commit 176ace2a719a6b77003017a28e702011179f3939.
  Os arquivos de solicitação e evidências não foram apagados. Agendamento,
  acionamento do watchdog, render após parecer e CI de PR continuam ativos.
