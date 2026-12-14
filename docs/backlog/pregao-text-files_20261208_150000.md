# #85, #78, #87, #67 — Arquivos de texto da Pesquisa por Pregão (FR, MO, AI, PG)

Branch: `feat/85-pregao-text-files`.

## Checklist

- [x] Contratos `RISK_FORMULAS`, `MAPPING_OTC_INSTRUMENT_GROUPS`, `STANDARDIZED_INSTRUMENT_GROUPS`,
  `INSTRUMENT_GROUP_PARAMETERS`
- [x] Leitores sobre `_BasePregaoTextReader` (sem alterar a base)
- [x] Páginas em `docs/api/search_trading_session/`
- [x] Testes unitários em `tests/unit/test_pregao_text_files.py`
- [x] Registro nos arquivos compartilhados

## Decisões

- Colunas = rótulo em português do layout da B3, em MAIÚSCULAS_COM_SUBLINHADO sem acentos (FR, MO, AI, PG)
- PG: datas do intervalo reescritas para ISO em `_to_csv` (padrão do #79); `LIMITE_DE_LIQUIDEZ` como
  `Decimal`, sempre nulo nas amostras.
- Sem divergência entre documento e arquivo em FR, MO e AI; PG só tem a coluna de liquidez sempre vazia.
- O padrão `_to_csv` de datas se repete com o #79; extrair um helper quando #307 for mesclado.
