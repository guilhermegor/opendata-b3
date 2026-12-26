# #347 — portar a configuração da raiz do BlueprintX (fatia 9 de #263)

Branch: `chore/347-backport-root-config`.

## Checklist

- [x] Arquivos ausentes adicionados: `.cz.toml`, `.docs-coupling.yaml`, `.layer-policy.yaml`, `.review-bots.yaml`, `PRINCIPLES.md`, `.greptile/`, `.specs/`
- [x] `[tool.commitizen]` saiu do `pyproject.toml` para `.cz.toml` (mesmas chaves; o `cz` lê um só). Uma diferença de valor: `tag_format` era `"v"` no `pyproject.toml` (o `envsubst` do gabarito comeu o `$version`) e agora é `"v$version"`, o formato real das tags
- [x] `.layer-policy.yaml` descreve as camadas reais (leitores públicos, `_internal/utils`, `_internal/config`)
- [x] Conflitos resolvidos mantendo as regras locais: `.pre-commit-config.yaml` (`docs-gap`, `exclude: ^\.specs/`), `ruff.toml` (`W`, `RET`, `A`, `BLE`, `N`), `poe_tasks.lint.toml` (5 tarefas) e `AGENTS.md`; `CLAUDE.md` ficou só com `@AGENTS.md` (sem o import de `PRINCIPLES.md`)
- [x] Mantidos como estão, por divergência deliberada: `.gitignore`, `mypy.ini`, `.coderabbit.yaml`, `CONTRIBUTING.md`, `poe_tasks.repo.toml`
- [x] `pre-commit run --all-files` e `pytest tests/unit` passam (1384 testes)

## Decisões

- `.layer-policy.yaml`: o gate `check_layer_imports` passa com esta política (192 módulos), mas não foi ligado aqui; isso é o #348.
- `.review-bots.yaml` vem de `review-bots-optout.yaml` (o carimbo diz `review_bot_roster: false`).

- `ruff.toml`: o gabarito também liga `PL` (171 achados) e `PT` (144) em `src/` e `tests/`; ficam de fora porque corrigi-los é código, não configuração.
- `poe_tasks.lint.toml`: só entram tarefas cujo script já existe; as de `check_function_length`, `check_complexity`, `check_comment_budget` e `check_env_docs_sync` dependem de `bin/` (#345/#350).
- `.pre-commit-config.yaml`: `check-comment-language` não foi ligado, porque acusa 14 comentários em `src/` que citam texto em português.
- `bump_version` fica de fora: o gabarito só o entrega a projetos offline.

## Aberto

- Ligar `check_layer_imports` ao pre-commit (#348).
- Ligar `check-comment-language` depois de marcar com `lang:pt-ok` os 14 comentários que citam português.
- Habilitar `PL` e `PT` no `ruff.toml` depois de corrigir os achados.
