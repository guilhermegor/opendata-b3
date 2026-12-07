# #263 — gatilho dos workflows de política de PR

Branch: `ci/263-pr-policy-trigger`. Fatia de #263.

## Checklist

- [x] Os três workflows usam `pull_request`

## Decisões

- Desde 2026-12-02 o GitHub bloqueia `pull_request_target` em repositórios públicos, e os três
  workflows falhavam ao iniciar. Eles não usam segredos, então `pull_request` basta e nenhuma
  configuração do repositório muda.
