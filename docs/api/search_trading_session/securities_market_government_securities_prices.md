---
nav: "Títulos públicos — Preços referenciais"
nav_order: 36
readme_order: 36
readme: |
  [`SecuritiesMarketGovernmentSecuritiesPricesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/securities_market_government_securities_prices/) — preços referenciais (PU) dos títulos públicos: LTN, LFT, NTN-B, NTN-F e NTN-C (`PU{aammdd}.ex_`).
---

# **Mercado de títulos públicos — preços referenciais**

Leitura do arquivo `PU{aammdd}.ex_` da Pesquisa por Pregão: o PU (preço unitário) de mercado, em
cenário de estresse e para D+1 de cada título público, por vencimento.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`SecuritiesMarketGovernmentSecuritiesPricesReader` baixa o arquivo do pregão de `date_ref` e
devolve um `DataFrame` tipado e com proveniência. O layout vem do documento da B3 `PUWEB.xls`
("Layout Mercado de Títulos Públicos - Preços Referenciais para Títulos Públicos", válido a partir
de 15.12.2003); um arquivo real (`PU261208`, 218 registros) conferiu com o documento em ordem e
significado dos campos.

O download é um ZIP com um `.ex_`, um executável autoextraível cujo final é outro ZIP com o texto
`PUWEB.txt`. O _reader_ abre o `.ex_` como ZIP em memória e **nunca o executa**. O texto é
delimitado por `;` e começa por um registro de cabeçalho (`01;aaaammdd;PUWEB.TXT`), validado e
descartado; cada título é um registro `02`. Cada coluna leva o rótulo do campo no documento da B3.

| Coluna | Tipo | Campo do documento |
|---|---|---|
| `TIPO_DE_REGISTRO` | `string` | Tipo de registro (fixo `02`) |
| `CODIGO_DO_TITULO` | `string` | Código do título |
| `DESCRICAO_DO_TITULO` | `string` | Descrição do título (`LTN`, `LFT`, `NTN-B`, `NTN-F`, `NTN-C`) |
| `DATA_DE_EMISSAO_DO_TITULO` | `date` | Data de emissão do título |
| `DATA_DE_VENCIMENTO_DO_TITULO` | `date` | Data de vencimento do título |
| `VALOR_DE_MERCADO_EM_PU` | `Decimal` | Valor de mercado em PU (8 casas) |
| `VALOR_DO_PU_EM_CENARIO_DE_ESTRESSE` | `Decimal` | Valor do PU em cenário de estresse (8 casas) |
| `VALOR_DE_MERCADO_EM_PU_PARA_D_MAIS_1` | `Decimal` | Valor de mercado em PU para D+1 (8 casas) |

Os valores em PU são lidos do texto da fonte, nunca via `float`. Nenhuma coluna chega toda nula.

### Divergências entre o documento e o arquivo

- As posições de início e fim do documento são inconsistentes (a descrição ocupa 11–40 e a data
  de emissão 11–18) e não descrevem o arquivo real, que é delimitado por `;` e tem larguras
  variáveis (`LTN`, não 30 caracteres). O _reader_ segue o arquivo.
- A data de geração do cabeçalho (`01`) não vira coluna: é a data do pregão, já conhecida por
  `date_ref`.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import SecuritiesMarketGovernmentSecuritiesPricesReader

df = SecuritiesMarketGovernmentSecuritiesPricesReader(date_ref=date(2026, 12, 8)).read()
print(df[["DESCRICAO_DO_TITULO", "DATA_DE_VENCIMENTO_DO_TITULO", "VALOR_DE_MERCADO_EM_PU"]].head())
```
