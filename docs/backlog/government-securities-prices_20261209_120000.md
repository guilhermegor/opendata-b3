# #86 — Preços referenciais de títulos públicos

Branch: `feat/86-government-securities-prices`.

## Checklist

- [x] Contrato `SECURITIES_MARKET_GOVERNMENT_SECURITIES_PRICES` (layout `PUWEB.xls` da B3)
- [x] `SecuritiesMarketGovernmentSecuritiesPricesReader` (`PU{aammdd}.ex_`, `.ex_` aberto como ZIP, nunca executado)
- [x] Página `docs/api/search_trading_session/securities_market_government_securities_prices.md`
- [x] Testes unitários offline, com trechos do `PU261208` real
- [x] Registro nos arquivos compartilhados
- [ ] PR aberto e CI verde

## Decisões

- Fonte do layout: `Layout Mercado de Títulos Públicos - Preços Referenciais para Títulos Públicos`
  (`PUWEB.xls`, válido desde 15.12.2003), em "Layout dos arquivos" da Pesquisa por Pregão.
- Colunas = rótulos do documento em UPPER_SNAKE (arquivo posicional/delimitado sem identificadores).
- Divergência: as posições do documento se sobrepõem e não descrevem o arquivo real, delimitado por
  `;`; o _reader_ segue o arquivo e os nomes do documento.
