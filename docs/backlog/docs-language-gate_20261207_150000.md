# #255 e #262 — idioma da documentação e descrição única

Branch: `chore/255-docs-language-gate`. Fatia 3 de #263.

## Checklist

- [x] #255: rótulo `Histórico de versões` na navegação e no título da página
- [x] #255: `bin/check_docs_language.py` no pre-commit, no `poe lint` e na CI
- [x] #255: `docs/backlog/` já está fora das páginas publicadas (`exclude_docs`)
- [x] #262: uma descrição pt-BR no `pyproject.toml` e no `mkdocs.yml`
- [x] #262: `bin/check_description_sync.sh` no pre-commit, no `poe lint` e na CI
- [x] `CONTRIBUTING.md` em pt-BR, a partir do template
- [ ] #262: campo _About_ do GitHub, que depende do dono do repositório

## Decisões

- `check_docs_gap.py` e `check_comment_language.py` entram só como dependências do gate de idioma.
- Na CI a conferência da descrição roda sem token, para o _About_ não reprovar um PR.
