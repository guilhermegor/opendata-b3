# #263 — Workflows de política de PR

Branch: `ci/263-pr-policy-workflows`. Fatia 2 de #263, segunda parte.

## Checklist

- [x] Nome da branch, título, corpo, responsável e issue de cada PR conferidos na CI
- [x] Branch de PR fechado sem merge apagada pela CI
- [x] URLs das docstrings conferidas uma vez por semana

## Decisões

- Ficaram de fora os workflows que pedem segredos novos e os que repetem o `pr-gate.yaml` e o
  `pr-reconcile.yml`.
