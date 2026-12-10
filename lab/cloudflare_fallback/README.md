# Reserva de autoria, laboratório FatoVia

Ensaio isolado: não instala serviços, não contém credenciais, não grava fila nem muda a produção.
O diário SQLite mantém o pacote antes da chamada, registra sua identidade e acolhe um único rascunho por pacote/formato.
No 503 explícito o Reel pode usar duas tentativas Gemini espaçadas, e o carrossel uma; a reserva Cloudflare executaria uma vez.
A espera é persistida para outro processo retomar. Uma resposta ambígua não provoca nova chamada automática.
Fonte alterada, janela expirada ou franquia grátis não confirmada impedem chamadas.
O adaptador devolve o objeto JSON sem alterar os critérios editoriais. Todos os rascunhos do ensaio ficam privados.

## Reproduzir

```sh
PYTHONPATH=lab/cloudflare_fallback:tests python -m unittest discover -s lab/cloudflare_fallback -v
```

Os dois casos de conteúdo usam fixtures e os contratos locais reais. Nenhum é evidência de inferência Cloudflare,
aprovação independente, entrega ou publicação. O transporte aceita um verificador externo do plano; antes de uso real,
é obrigatório obter a evidência do Workers Free efetivo da conta e ligar um verificador fail-closed, sem incluir segredos em arquivos.
Também é necessário homologar a nova proveniência do autor, testar a voz alternativa com licença e aceite e conectar os gatilhos
em armazenamento durável real da nuvem: arquivo SQLite dentro de runner efêmero não sobrevive à próxima execução.
