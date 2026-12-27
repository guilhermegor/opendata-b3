# #320 — colunas das carteiras teóricas seguem as chaves do JSON

Branch: `refactor/320-portfolio-column-names`.

## Checklist

- [x] Chaves conferidas ao vivo nos três índices (`IBOV`, `IBRA`, `IBXL`)
- [x] Contratos, _reader_ base, testes e páginas
- [x] Mesmas páginas brutas, antes e depois: valores, ordem, tipos e `content_hash` iguais

## Decisões

- `theoricalQty` mantém a grafia da B3; a do cabeçalho vira `HEADER_THEORICAL_QTY`.
- `INDEX` é a chave `index` do pedido, não uma coluna da resposta.
