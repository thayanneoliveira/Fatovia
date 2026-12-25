# Ensaio de narrativa causal FatoVia — licença-paternidade

Laboratório privado, sem envio à Meta, sem alterações em fila, cron ou fluxo principal.
Fonte documental já revisada: Lei 15.371/2026 (art. 11) e Decreto 13.213/2026, dossiê Peca2 de 24/12.

## Matriz
- A: S1 + ilustração explicativa (controle visual recriado em 2D, não um vídeo antigo).
- B: S1 + ações encadeadas/continuidade visual (mesmos bytes da voz de A).
- C: S2 + mesma gramática visual e elenco de B (a narrativa muda). As duas narrações usam Algenib, mesma abertura e pergunta final, fatos equivalentes, duração aproximada.

O motor de laboratório trabalha com batidas e cenas específicas. Não é um compositor generalizado de qualquer tema ainda. Ele testa a gramática de abertura pela consequência, objetivo, obstáculo, decisão, consequência e pergunta, sem exigir essa ordem em todas as pautas. A validação compara entradas, não substitui revisão editorial nem mede retenção.

## Reprodução
Instalar Pillow e FFmpeg. Na raiz do repositório: `cd lab/palou-stories && PYTHONPATH=../.. python -m unittest -v test_story_contract`. Com `voice/S1`, `voice/S2` e `timing/S1.json`,`timing/S2.json` de artefatos exatos de voz e ASR (arquivos não versionados), `PYTHONPATH=../.. python render_test.py A`, idem B e C. O `--test` valida todas as mudanças de caption e salva storyboard. `reconcile_asr.py` é diagnóstico específico do ensaio: usa as duas transcrições, conserva originais, registra divergências e não relaxa a verificação numérica. Não reaproveitar essa regra de reconciliação em outras pautas automaticamente.

## Julgamento
Apresentar amostras com nomes neutros e ordem variável. Julgar entendimento inicial sem som, se o próximo plano justifica assistir, ação/continuidade (não só câmera), clareza dos limites e debate concreto. Nenhuma estimativa humana ou de IA equivale a retenção medida. Texto da versão S2 é conhecido pela autora, portanto o cegamento não é pleno; evitar revelar o rótulo experimental até a avaliação. Liberar produção somente após decisão da titular e ensaios adicionais em pauta diferente.
