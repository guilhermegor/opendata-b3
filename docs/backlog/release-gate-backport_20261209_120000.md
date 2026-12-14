# #341 — gate de lançamento da 1.0.0 e template da issue Cut 1.0.0

Branch: `chore/341-release-gate-backport`. Backport do BlueprintX 1.0.0.

## Checklist

- [x] `bin/check_release_gate.py` e seus testes unitários
- [x] Job `1.0.0 release gate` só em `release-pypi.yaml`, antes de `setup_and_build`
- [x] Template `release-1-0-0.md` e `docs/releasing-1-0-0.md` (pt-BR, no nav e no contributing)
- [x] Label `post-1.0` já existe no repositório

## Decisões

- O gate exclui a issue #342 pelo título `Cut 1.0.0`, como no template.
- `release-test-pypi.yaml` não muda: o ensaio no Test PyPI fica sem gate.

Concluído: mantido como registro.
