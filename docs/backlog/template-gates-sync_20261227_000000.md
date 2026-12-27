# #263 — fatia A: gates de `bin/` e seus testes

Branch: `chore/263-bin-gates-sync`. Comparado com o BlueprintX v5.0.17 (`9df9e2a5`), usando
`674f6306` como base do merge de três vias (as fatias 1 a 5 partiram dele). O
`blueprintx_commit` do carimbo não avança.

## Checklist

- [x] Gates de `bin/` sincronizados, com a lógica local preservada
- [x] Testes do template no lugar dos três `test_check_*` antigos
- [x] `tests/integration/test_bin_scripts.py` do template, sem os testes do que não existe aqui

## Mantido local

- `bin/pr_gate.py`: sem as funções de arm e polling do template.
- `check_all_exports`, `check_docs_code_refs`, `check_unreachable_modules`: isenção para
  `__all__` montado por descoberta.
- `bin/lib/wheelhouse_select.py` não entra: só o `build_wheelhouse.sh` das camadas de serviço o usa.
- `test_sql_guards_gate.py` entra junto com o `check_sql_guards.py`, na fatia C.

## Fica para depois

- Fatias C (ligar gates) e E (`mypy.ini` estrito).
