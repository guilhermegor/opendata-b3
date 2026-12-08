# #79 — Grupos de instrumentos padronizados

Branch: `feat/79-mapping-standardized-groups`.

## Checklist

- [x] Contrato `MAPPING_STANDARDIZED_INSTRUMENT_GROUPS` (12 colunas, texto completo)
- [x] `MappingStandardizedInstrumentGroupsReader` sobre `_BasePregaoTextReader`
- [x] Página `docs/api/search_trading_session/mapping_standardized_instrument_groups.md`
- [x] Testes unitários com excerto do arquivo real de 04/12/2026
- [x] Registro nos arquivos compartilhados

## Decisões

- Decisão do dono (2026-12-08): ler os 2 campos extras crus. Coluna fora do layout da B3 não se
  chama `UNDOC_*`: leva o prefixo `INFERRED_` e a página explica a evidência.
- Nomes inferidos: `INFERRED_FPR_TREATMENT_CLASS` (campo 10) e `INFERRED_FPR_SET_ID` (campo 11).
  Evidência: 53.379 registros de 5 pregões de 2026; confiança baixa (detalhes na página).
- Decisão do dono (2026-12-08): aceitar também os pregões anteriores a 2026 (9 campos), com
  `INFERRED_FPR_TREATMENT_CLASS` e `INFERRED_FPR_SET_ID` nulos. Aceita exatamente 9 ou 11 campos; outra largura levanta
  `ValueError`. Conferido contra o arquivo real de 01/12/2025 (10.479 registros de 9 campos).
