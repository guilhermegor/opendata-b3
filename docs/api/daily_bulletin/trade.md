---
nav: Negócio a negócio de renda fixa
nav_order: 24
readme_order: 20
readme: |
  [`BdiTradeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/trade/) — o negócio a negócio de renda fixa de balcão (`Trade`).
---

# **Negócio a negócio de renda fixa — BDI**

Leitura dos **negócios de renda fixa de balcão**, um a um (tabela `Trade` da B3), publicada no Boletim Diário do Mercado.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A tabela traz um registro por negócio, com quantidade, preço, volume, taxa, origem, horário e
situação. A leitura é **paginada**: 32 387 linhas em 33 páginas em 07/12/2026, e a B3 atualiza o
pregão a cada 15 minutos. O _reader_ lê até a primeira página vazia e ordena por
`TradeCode,IdSer`: o `TradeCode` sozinho se repete em algumas linhas (31 983 códigos distintos em
32 387 linhas), e `IdSer` desempata, sendo único por linha. **Nenhuma linha é removida**: um
`TradeCode` repetido é devolvido como veio.

É um **contrato de coluna completa**. O layout é o glossário oficial _Negócio a negócio
(Balcão)_ (18/03/2026, 14 campos), conferido contra respostas **ao vivo** de 07/12/2026.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data de referência. |
| `DT_REF` | `date` | Coluna oculta da fonte; repete `RPT_DT`. |
| `INSTRUMENT_TYPE`, `ISSUER`, `TCKR_SYMB` | `string` | Instrumento, emissor e código IF. |
| `QUANTITY`, `PRICE`, `VOL` | `Decimal` | Quantidade e preço (até 8 casas) e volume (2 casas). |
| `RATE` | `Decimal` | Taxa; nula em cerca de 63% das linhas. |
| `ORIGIN` | `string` | Origem (`Pre-registro - Voice`, `Registro`). |
| `TRADE_TIME` | `string` | Horário, `HH:MM:SS`, como a fonte envia. |
| `TRADE_DATE` | `date` | Data do negócio. |
| `TRADE_CODE` | `string` | Código identificador do negócio (`#1012138842`). |
| `ISIN` | `string` | ISIN; nulo em cerca de 14% das linhas. |
| `SETTLEMENT_DT` | `date` | Data de liquidação. |
| `SITUATION` | `string` | Situação (`Confirmado`, `Cancelado`). |
| `ID_SER` | `Int64` | Identificador de série, inteiro (não descrito no glossário). |

!!! warning "Divergências em relação ao glossário"
    - A fonte acrescenta `RPT_DT`, `DT_REF` (oculta, repete `RPT_DT`) e `ID_SER`, que o glossário
      não cita.
    - `TRADE_TIME` chega como `HH:MM:SS`, e a fonte declara `HH:mm`; o glossário diz UTC-3.
    - `ORIGIN` e `SITUATION` trazem só alguns dos valores do glossário (que lista também
      _Negociação - Tela_, _Ajustado B3_, _Cancelado B3_ e _Cancelado Parcial B3_). A B3 ajusta
      negócios no dia seguinte.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiTradeReader

df = BdiTradeReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Para um feriado ou fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiTradeReader(date(2026, 12, 7), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
