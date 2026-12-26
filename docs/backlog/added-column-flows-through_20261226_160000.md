# #396 — coluna acrescentada passa adiante, coluna ausente falha

Branch: `docs/396-added-column-flows-through`.

## Checklist

- [x] Páginas do BDI: a coluna ausente vira `ContractError`; a acrescentada chega ao `DataFrame`
- [x] Docstrings dos contratos e do `FileContract`: sem promessa de aviso de coluna nova
- [x] Teste no _reader_ base do BDI: a coluna acrescentada chega com nome e valor
- [x] Passada final com a `main` em 52a8122b (#400, #402, #404): nenhuma frase errada nova; as páginas do #411, ainda aberto, também não a têm

## Decisões

- Só texto e teste. Nenhum _check_ novo aponta coluna acrescentada.
- `bool_full_column` é só uma declaração: nada o lê hoje, em `src/` ou em `bin/`.
