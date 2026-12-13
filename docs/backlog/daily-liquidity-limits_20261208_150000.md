# #45 — Limites diários de liquidez

Branch: `feat/45-daily-liquidity-limits`.

## Checklist

- [x] Base irmã `_base_pregao_terminated_text_reader` (terminador `;` removido, não é coluna)
- [x] Contrato `DAILY_LIQUIDITY_LIMITS` e `DailyLiquidityLimitsReader`
- [x] Página `docs/api/search_trading_session/daily_liquidity_limits.md`
- [x] Testes unitários offline, conferidos contra o `LD261204` real
- [x] Registro nos arquivos compartilhados
- [x] Dono confirmou a fonte do layout do `LD` (abaixo) e os nomes das colunas em inglês
- [x] Dono decidiu `LIQUIDITY_LIMIT` como `Decimal` com 4 casas

## Decisões

- O `;` final é terminador (decisão do dono): valor depois do último campo documentado levanta
  `ValueError`. A base `_base_pregao_text_reader` ficou intacta.
- Fonte do layout: planilha **Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx** (aba "Limites de Liquidez Diária"), linkada em "Layout dos
  arquivos" da Pesquisa por Pregão da B3 como "Layout Limites de Liquidez Diária":
  <https://www.b3.com.br/data/files/9D/31/33/D7/416D47108F1C3B47AC094EA8/Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx>. Cabeçalho `Data` (`dd/mm/aaaa`); corpo com `Identificação da Câmara` (alfanumérico, 16),
  `Origem do Instrumento` (alfanumérico, 10; `4` ISIN, `8` Symbol, `H` Clearinghouse),
  `Identificação do Instrumento` (alfanumérico, 255), `Símbolo do Instrumento` (alfanumérico, 255)
  e `Limite de Liquidez` (numérico, **13.4**, formato `9999999999999.9999`). Os exemplos da planilha
  terminam em `;`.
- `LIQUIDITY_LIMIT` é `Decimal` (decisão do dono, 2026-12-08), lido do texto da fonte, nunca via
  `float`; `100.5000` lê como `Decimal("100.5000")` e um inteiro continua exato.
