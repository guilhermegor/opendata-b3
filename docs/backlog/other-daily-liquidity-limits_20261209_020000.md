# #82 — Outros limites diários de liquidez

Branch: `feat/82-other-daily-liquidity-limits`.

## Checklist

- [x] Contrato `OTHER_DAILY_LIQUIDITY_LIMITS` e `OtherDailyLiquidityLimitsReader`
- [x] Página `docs/api/search_trading_session/other_daily_liquidity_limits.md`
- [x] Testes unitários offline, conferidos contra cinco `LA` reais (2025-11-28 a 2026-12-07)
- [x] Registro nos arquivos compartilhados (seção, contratos, índice, `mkdocs.yml`, README)

## Decisões

- Colunas seguem os rótulos do layout da B3 (decisão do dono, 2026-12-08): `DATA`,
  `IDENTIFICACAO_CAMARA`, `ORIGEM_INSTRUMENTO`, `IDENTIFICACAO_INSTRUMENTO`,
  `SIMBOLO_INSTRUMENTO`; as duas últimas são `INFERIDO_`.
- O `LA` não tem layout próprio; usa a planilha do `LD`, que documenta cinco campos. O arquivo
  traz seis e nenhum `;` terminador. O quinto é sempre `0`: `INFERIDO_CAMPO_5`, texto. O sexto
  **não** é o limite do `LD` (em 2026-12-03 a 2026-12-09, `LA` tem `0` onde o `LD` traz limite
  em quase todos os ~8,5 mil instrumentos): `INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL`, `Decimal`.
- A base `_BasePregaoTerminatedTextReader` exige o `;` por padrão; o reader sobrescreve só o
  gancho `_split_record` (#359). O `_to_csv` (linhas físicas, data com BOM/espaços) é da base.

## Aberto

- Conferir a data da primeira linha contra `date_ref` na base (comentário da #359): não há
  divergência observada (LA e LD de 2026-12-03 a 2026-12-09 batem com o nome do arquivo; dia
  sem pregão volta um zip vazio), então ficou fora da #359 e segue em aberto.
