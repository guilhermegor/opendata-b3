---
nav: Negócios de renda fixa no Puma
nav_order: 22
readme_order: 18
readme: |
  [`BdiDebenturesBusinessReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/debentures_business/) — os negócios de renda fixa realizados no Puma (`DebenturesBusiness`).
---

# **Negócios de renda fixa no Puma — BDI**

Leitura dos **negócios de valores mobiliários de renda fixa realizados no Puma** (tabela `DebenturesBusiness` da B3), publicada no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A tabela traz, por instrumento, as cotações de abertura, mínima, máxima, média e final, o preço
de referência de fechamento, as ofertas, a quantidade, o número de negócios e o volume do pregão.
`BdiDebenturesBusinessReader` lê uma página (80 linhas em 07/12/2026). A fonte guarda 18 meses de
histórico (`limitDate` `M-18`).

É um **contrato de coluna completa**. O layout é o glossário oficial _Negócios de VM de renda
fixa realizados no Puma - Balcão_ (17/03/2026), conferido contra respostas **ao vivo** de
07/12/2026: os 14 campos, na mesma ordem e com os mesmos nomes.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data do pregão. |
| `TCKR_SYMB` | `string` | Código IF do instrumento. |
| `COMPANY` | `string` | Nome da empresa. |
| `OPENING`, `MINIMUM`, `MAXIMUM`, `AVERAGE`, `FINAL` | `Decimal` | Preços de abertura, mínimo, máximo, médio e último. |
| `CLOS_REF_PRIC` | `Decimal` | Preço de referência de fechamento (D-1). |
| `PURCHASE_OFFER`, `SALE_OFFER` | `Decimal` | Ofertas de compra e de venda. |
| `QUANT` | `Int64` | Quantidade negociada. |
| `NEG` | `Int64` | Número de negócios. |
| `VOLUME` | `Decimal` | Volume financeiro, em reais. |

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDebenturesBusinessReader

df = BdiDebenturesBusinessReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um feriado ou fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDebenturesBusinessReader(date(2026, 12, 7), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
