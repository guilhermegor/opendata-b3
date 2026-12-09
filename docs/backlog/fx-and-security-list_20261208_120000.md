# #63, #64 e #91 — câmbio (CT, CV) e lista de instrumentos negociáveis

Branch: `feat/63-fx-and-91`.

## Checklist

- [x] _Readers_, contratos e testes de `CT`, `CV` e `SecurityList`
- [x] Páginas de docs e navegação

## Decisões

- `CT`/`CV` usam a base de largura fixa existente (o zip aninhado sem stub `MZ` já é aceito).
- Campo 11 do `CT` é `CODIGO_DO_CENARIO` (Código do cenário), não o nome do seed.
- #91: o cabeçalho de 71 colunas do CSV é o contrato; só o CSV é lido.
