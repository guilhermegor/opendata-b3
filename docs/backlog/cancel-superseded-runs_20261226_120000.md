# #392 — cancelar execuções obsoletas de CI em pull requests

Branch: `ci/392-cancel-superseded-runs`. Closes #392.

## Checklist

- [x] `concurrency` nos cinco workflows de leitura disparados por pull request
- [x] Grupo com `run_id` fora de PR: nada é cancelado nem substituído na fila
- [x] `docs/contributing.md`
- [ ] Observar no primeiro PR com dois pushes que a execução antiga é cancelada

## Decisões

- A issue propunha `github.ref` como alternativa ao número do PR. Com um grupo compartilhado, o
  GitHub cancela a execução **pendente** mais antiga mesmo com `cancel-in-progress: false`; por
  isso o `run_id`.
- `pr-body-template.yml` e `pr-title-conventional.yml` usam `pull_request_target`, então a
  condição `github.event_name == 'pull_request'` da issue nunca seria verdadeira neles.
- A correção nos templates é guilhermegor/blueprintx#1454.
