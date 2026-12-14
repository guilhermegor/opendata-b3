# #328 — leitores de empresas listadas (listedCompaniesProxy)

Branch: `feat/328-listed-companies`. Closes #328.

## Checklist

- [x] Base compartilhada de paginação: começa na página 1, termina em `totalPages`
- [x] `pageSize` recusado (resultados vazios, `totalRecords` nulo) falha alto
- [x] `B3ListedCompaniesReader`, `B3IndustryClassificationReader`, `B3ListedCashDividendsReader`
- [x] Sentinela `31/12/9999` vira nulo; vírgula decimal vira `Decimal`
- [x] Testes unitários, páginas pt-BR e navegação
- [ ] `GetDetail` segue adiado (decisão da descoberta #248)
