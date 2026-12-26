---
nav: Empresas listadas
nav_order: 4
---

# **Empresas listadas**

Leitura do cadastro de companhias listadas, do endpoint `listedCompaniesProxy/CompanyCall/GetInitialCompanies` da B3.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md)

> **Dados cadastrais da CVM:** o cadastro de companhias abertas vive no `opendata-cvm` (`cad_cia_aberta`). Una os dois conjuntos por `CODE_CVM` ↔ `CD_CVM` em vez de duplicar o cadastro aqui.

---

## Descrição

`B3ListedCompaniesReader` devolve um `DataFrame` com **uma linha por companhia**. As colunas são as chaves do JSON da B3 em MAIÚSCULAS_COM_SUBLINHADO, sem tradução. Tudo é texto, exceto `DATE_LISTING` (`date`).

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `CODE_CVM` | `str` | Código CVM da companhia. |
| `ISSUING_COMPANY` | `str` | Prefixo de quatro letras do ticker. |
| `COMPANY_NAME` | `str` | Razão social. |
| `TRADING_NAME` | `str` | Nome de pregão; é a chave de [proventos em dinheiro](b3_listed_cash_dividends.md). |
| `CNPJ` | `str` | CNPJ como a B3 o publica (pode vir `0`). |
| `MARKET_INDICATOR` | `str` | Código numérico em texto. |
| `TYPE_BDR` | `str` | Vazio na maioria das linhas. |
| `DATE_LISTING` | `date` | Data de listagem. A sentinela `31/12/9999` ("sem data") vira **nulo**. |
| `STATUS` | `str` | Situação. |
| `SEGMENT` | `str` | Segmento em português. |
| `SEGMENT_ENG` | `str` | Segmento em inglês, como publicado. |
| `TYPE` | `str` | Código do tipo, em texto. |
| `MARKET` | `str` | Segmento de listagem (`NM`, `N1`, `N2`, `MB`, ...). |

O idioma da requisição é fixo em `pt-br` e a verificação TLS fica ligada.

## Paginação

A leitura começa na página **1** (a página 0 devolve a página 1 de novo), usa `pageSize=100` e termina em `totalPages`. Se a B3 recusar o tamanho de página (resposta vazia com `totalRecords` nulo), o _reader_ levanta `ValueError` em vez de concluir que acabaram os dados.

---

## Exemplos

```python
from opendata_b3.market_data import B3ListedCompaniesReader

df = B3ListedCompaniesReader().read()
print(df[["CODE_CVM", "TRADING_NAME", "DATE_LISTING"]].head())
```
