# #406 — a instalação do Poetry sobrevive a um 503

Branch: `ci/406-poetry-install-retry`. Closes #406.

## Checklist

- [x] Composite action `.github/actions/install-poetry` (pipx, 3 tentativas com espera)
- [x] Os seis workflows usam a action, depois do checkout
- [x] `fail-fast: false` na matriz de testes
- [ ] Matriz completa verde no PR (Windows e macOS só a CI prova)
- [ ] Caminho de release e deploy de docs: provado só na próxima execução deles

## Decisões

- `pipx` a partir do PyPI em vez de repetir a `snok/install-poetry`: o host do instalador
  deixa de ser uma dependência.
- Os releases continuam no Poetry 2.1.2. `docs.yaml` e `deploy-docs.yaml` não fixavam versão e
  passam a usar 2.2.1.
