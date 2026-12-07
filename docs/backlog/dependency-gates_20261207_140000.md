# #263 — Verificações de dependências e de módulos sem uso

Branch: `ci/263-dependency-gates`. Fatia de #263.

## Checklist

- [x] `bin/lint_deps.sh` (`deptry`) no pre-commit, no `poe lint` e na CI
- [x] `bin/check_unreachable_modules.py` no pre-commit, no `poe lint` e na CI

## Decisões

- `numpy` e `openpyxl` são exceções do `deptry`: o primeiro vem com o `pandas` e tem alternativa
  no código quando falta; o segundo é carregado pelo `pandas`.
