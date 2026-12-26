---
nav: Negociação de estratégias
nav_order: 3
readme_order: 5
readme: |
  [`BdiStocksTradedStrategiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/stocks_traded_strategies/) — os negócios com estratégias de opções (`NegotiStrategi`).
---

# **Negociação de estratégias — BDI**

Leitura dos **negócios com estratégias** do pregão (tabela `NegotiStrategi` da B3, "Negociação de estratégias"), publicada no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiStocksTradedStrategiesReader` devolve uma linha por linha publicada pela B3, em uma página. Os nomes das colunas são
os **códigos de campo da B3**. Atenção: **os rótulos da B3 para `Qtde` e `NNeg` estão trocados**
(chama `Qtde` de "Número de negócios" e `NNeg` de "Quantidade"). `QTDE` é a **quantidade** e
`NNEG` o **número de negócios**: em 22/12/2026, as 30 linhas tinham um negócio real com
exatamente `QTDE` contratos.

A B3 não publica documento para esta tabela: o **layout inferido do payload ao vivo** (19 sessões,
de 27/11 a 23/12/2026) é o contrato.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `ID_SER` | `Int64` | Número da linha ("Id"), de 1 a n em cada sessão. |
| `TCKR_SYMB` | `str` | Código da estratégia ("Estratégia"); **repete** entre linhas. |
| `SPECIFICATION` | `str` | `COMPRA` ou `VENDA`. |
| `ASSET` | `str` | Ativo. |
| `MARKET` | `str` | `CALL` ou `PUT`. |
| `PEXERC` | `Decimal` | Preço de exercício, em R$. |
| `DUE_DATE` | `date` | Vencimento. |
| `MAXI` | `Decimal` | Máximo; pode ser negativo. |
| `MINI` | `Decimal` | Mínimo; pode ser negativo. |
| `QTDE` | `Int64` | **Quantidade** (rótulo da B3 trocado). |
| `NNEG` | `Int64` | **Número de negócios** (rótulo da B3 trocado). |
| `FINANCIAL_VOL` | `Decimal` | Volume, em R$. |
| `SPREAD` | `str` | Cabeçalho "Preço (R$)" que agrupa `MAXI` e `MINI`; sempre nulo. |

Medido nas 19 sessões:

- De 12 a 241 linhas por sessão (2.130 no total).
- `ID_SER` não repete dentro da sessão. `TCKR_SYMB` repete em 18 das 19 sessões.
- `NNEG` é 1 e `MAXI` é igual a `MINI` em todas as 2.130 linhas.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiStocksTradedStrategiesReader

df = BdiStocksTradedStrategiesReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "SPECIFICATION", "QTDE", "MAXI"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas.
