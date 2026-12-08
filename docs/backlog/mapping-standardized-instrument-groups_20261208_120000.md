# #79 — Grupos de instrumentos padronizados

Branch: `feat/79-mapping-standardized-groups`.

## Checklist

- [x] Contrato `MAPPING_STANDARDIZED_INSTRUMENT_GROUPS` (12 colunas, texto completo)
- [x] `MappingStandardizedInstrumentGroupsReader` sobre `_BasePregaoTextReader`
- [x] Página `docs/api/search_trading_session/mapping_standardized_instrument_groups.md`
- [x] Testes unitários com excerto do arquivo real de 04/12/2026
- [x] Registro nos arquivos compartilhados

## Decisões

- Decisão do dono (2026-12-08): ler os 2 campos extras crus e listá-los como não documentados.
- Inferência a partir de 22 pregões (7 de 2025 com 9 campos, 15 de 2026 com 11): evidência
  estrutural apenas, confiança baixa; nomes mantidos `UNDOC_1` e `UNDOC_2`.
- Decisão do dono (2026-12-08): aceitar também os pregões anteriores a 2026 (9 campos), com
  `UNDOC_1` e `UNDOC_2` nulos. Aceita exatamente 9 ou 11 campos; outra largura levanta
  `ValueError`. Conferido contra o arquivo real de 01/12/2025 (10.479 registros de 9 campos).
