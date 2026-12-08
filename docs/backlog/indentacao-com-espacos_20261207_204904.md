# #263 — Python indentado com espaços

Branch: `style/263-space-indent`. Deixa a indentação igual à do template.

## Checklist

- [x] `src/`, `tests/` e três scripts de `bin/` com 4 espaços no lugar de tabs
- [x] `ruff.toml`, `.editorconfig` e `.vscode/settings.json` com a mesma regra

## Decisões

- Vai num PR só, antes dos novos readers: o `ruff format` verifica o repositório inteiro, e um
  reader escrito com tabs entraria em conflito em todas as linhas.
