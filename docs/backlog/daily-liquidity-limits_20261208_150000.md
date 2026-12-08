# #45 — Limites diários de liquidez

Branch: `feat/45-daily-liquidity-limits`.

## Checklist

- [x] Base irmã `_base_pregao_terminated_text_reader` (terminador `;` removido, não é coluna)
- [x] Contrato `DAILY_LIQUIDITY_LIMITS` e `DailyLiquidityLimitsReader`
- [x] Página `docs/api/search_trading_session/daily_liquidity_limits.md`
- [x] Testes unitários offline, conferidos contra o `LD261204` real
- [x] Registro nos arquivos compartilhados
- [ ] Dono confirma a fonte do layout do `LD` e os nomes das colunas
- [ ] Dono confirma `LIQUIDITY_LIMIT` como `Int64`

## Decisões

- O `;` final é terminador (decisão do dono): valor depois do último campo documentado levanta
  `ValueError`. A base `_base_pregao_text_reader` ficou intacta.
- Não há documento de layout da B3 para o `LD`; as colunas vêm do arquivo real e do stpstone.
