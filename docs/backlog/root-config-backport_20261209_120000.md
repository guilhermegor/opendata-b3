# #347 — portar a configuração da raiz do BlueprintX (fatia 9 de #263)

Branch: `chore/347-backport-root-config`.

## Checklist

- [x] Arquivos ausentes adicionados: `.cz.toml`, `.docs-coupling.yaml`, `.layer-policy.yaml`, `.review-bots.yaml`, `PRINCIPLES.md`, `.greptile/`, `.specs/`
- [x] `[tool.commitizen]` saiu do `pyproject.toml` para `.cz.toml` (mesmas chaves; o `cz` lê um só)
- [x] `.layer-policy.yaml` descreve as camadas reais (leitores públicos, `_internal/utils`, `_internal/config`)
- [ ] Conflitos resolvidos mantendo as regras locais: `.gitignore`, `.pre-commit-config.yaml`, `ruff.toml`, `mypy.ini`, `.coderabbit.yaml`, `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, `poe_tasks.lint.toml`, `poe_tasks.repo.toml`
- [ ] `pre-commit run --all-files` e `pytest tests/unit` passam

## Decisões

- `.layer-policy.yaml`: o gate `check_layer_imports` passa com esta política (192 módulos), mas não foi ligado aqui; isso é o #348.
- `.review-bots.yaml` vem de `review-bots-optout.yaml` (o carimbo diz `review_bot_roster: false`).

## Aberto

- Ligar `check_layer_imports` ao pre-commit (#348).
