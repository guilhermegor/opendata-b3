# #291 — `cls_retry_policy` dos leitores de Pesquisa por Pregão

Branch: `fix/291-honour-retry-policy`.

## Checklist

- [x] O download passa a respeitar a política de retentativas do chamador
- [x] Sem política, o cronograma de hoje é mantido (3 tentativas, espera base de 2 s)
- [x] Testes: política própria muda o número de tentativas; sem política continuam 3
- [x] Docstrings batem com o que o argumento faz

## Decisões

- `download_file` perdeu o decorador `@retry_with_backoff` e chama `call_with_backoff`: a
  política do chamador substitui a padrão, sem aninhar (nada de 3 x 3 tentativas).
- `downloader_for(política)` devolve `download_file` puro quando não há política, então os
  leitores e os dublês de teste de `download_file` seguem com a assinatura antiga.
- O leitor do BDI não recebe política e não mudou.
- `index_report.py` também chamava `download_file` sem a política (leitor entrou depois do
  issue); passou a usar `downloader_for` como os demais.

Concluído: mantido como registro.
