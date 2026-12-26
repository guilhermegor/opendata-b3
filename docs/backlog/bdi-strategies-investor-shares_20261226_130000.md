# #42, #213, #214 — estratégias e participação dos investidores

Branch: `feat/42-bdi-strategies-investor-shares`. Layout aprovado pelo dono em 26/12/2026.

## Checklist

- [x] `BdiStocksTradedStrategiesReader` (`NegotiStrategi`, #42)
- [x] `BdiSharesInvesVolumReader` (`SharesInvesVolum`, #213), com `REFERENCE_DATE`
- [x] `BdiSharesInvesVolumMonthlyReader` (`SharesInvesVolumMonthly`, #214), com `REFERENCE_MONTH`
- [x] Contratos, páginas, testes com trechos reais e estado em `bin/bdi_catalog.py`
- [x] Afirmações conferidas nas 19 sessões servidas (27/11 a 23/12/2026)
- [x] Os três lidos ao vivo na sessão de 22/12/2026

## Decisões

- Em `NegotiStrategi` os códigos de campo da B3 são mantidos; os rótulos de `Qtde` e `NNeg` é que
  estão trocados.
- Em `SharesInvesVolum` os códigos é que estão errados, então os nomes seguem os rótulos.
- As colunas de agrupamento, sempre nulas, são mantidas como a fonte as envia.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
