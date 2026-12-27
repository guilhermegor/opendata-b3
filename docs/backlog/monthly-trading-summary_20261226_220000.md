# #418 — resumo mensal de negociação por companhia e mercado

Branch: `feat/418-monthly-trading-summary-reader`.

## Checklist

- [x] `B3MonthlyTradingSummaryReader`, contrato, testes offline e página de documentação
- [x] Redirecionamento recusado por `download_file` volta a levantar `OSError`
- [x] `User-Agent` do pacote em um só lugar, enviado só quando pedido
- [x] Conferência contra a fonte real em 26/12/2026

## Decisões

- Um _reader_ para as duas tabelas, sem as linhas percentuais (dono, 26/12/2026).
- A página é lida no lugar do download, que repete as mesmas tabelas.
