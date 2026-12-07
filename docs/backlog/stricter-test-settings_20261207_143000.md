# #263 — Testes mais rígidos e modelos de issue e PR

Branch: `test/263-stricter-test-settings`. Fatia de #263.

## Checklist

- [x] `bin/check_template_drift.py`, sem o qual `bin/template_update.py` não rodava
- [x] Testes do template para cinco verificações e scripts
- [x] Avisos mais rígidos no `pytest.ini` e cobertura de desvios
- [x] Modelo de issue e instruções de fechamento no modelo de PR

## Decisões

- O `tests/conftest.py` e o `mypy.ini` do template ficam para uma fatia posterior.
