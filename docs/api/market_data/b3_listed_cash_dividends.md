---
nav: Proventos em dinheiro
nav_order: 6
---

# **Proventos em dinheiro**

Leitura dos proventos em dinheiro, do endpoint `listedCompaniesProxy/CompanyCall/GetListedCashDividends` da B3.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md)

> **Dados cadastrais da CVM:** o cadastro de companhias abertas vive no `opendata-cvm` (`cad_cia_aberta`). Una os dois conjuntos por `CODE_CVM` ↔ `CD_CVM` em vez de duplicar o cadastro aqui.

---

## Descrição

`B3ListedCashDividendsReader` recebe os **nomes de pregão** (`TRADING_NAME` de [Empresas listadas](b3_listed_companies.md)) e devolve um provento por linha. Nada é baixado em massa: sem nomes, o construtor levanta `ValueError`. A resposta da B3 não traz o emissor, então o _reader_ acrescenta `TRADING_NAME`. Um nome sem proventos não gera linhas; se nenhum gerar, o resultado é um `DataFrame` vazio e tipado.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TRADING_NAME` | `str` | Nome de pregão pedido (acrescentado). |
| `TYPE_STOCK` | `str` | Espécie (`ON`, `PN`). |
| `DATE_APPROVAL` | `date` | Data de aprovação. |
| `VALUE_CASH` | `Decimal` | Valor em dinheiro, escala da fonte (até oito casas). |
| `RATIO` | `Decimal` | Razão. |
| `CORPORATE_ACTION` | `str` | `DIVIDENDO`, `JRS CAP PROPRIO`, `RENDIMENTO`. |
| `LAST_DATE_PRIOR_EX` | `date` | Última data com direito. |
| `DATE_CLOSING_PRICE_PRIOR_EX_DATE` | `date` | Data do preço de fechamento. |
| `CLOSING_PRICE_PRIOR_EX_DATE` | `Decimal` | Preço de fechamento. |
| `QUOTED_PER_SHARES` | `Decimal` | Cotação por quantidade de ações. |
| `CORPORATE_ACTION_PRICE` | `Decimal` | Pode ser nulo. |
| `LAST_DATE_TIME_PRIOR_EX` | `datetime` | Último instante com direito. |

Valores em vírgula decimal viram `Decimal` a partir do texto, nunca de `float`. A paginação usa `pageSize=100`, começa na página 1 e termina em `totalPages`.

---

## Exemplos

```python
from opendata_b3.market_data import B3ListedCashDividendsReader

df = B3ListedCashDividendsReader(trading_names=["PETROBRAS"]).read()
```
