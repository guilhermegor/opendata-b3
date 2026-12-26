---
nav: Swap
nav_order: 10
readme_order: 12
readme: |
  [`BdiSwapFlexReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/swap_flex/) — os negócios de swap de renda fixa do pregão, por vencimento (`SwapFlex`).
---

# **Swap — BDI**

Leitura da tabela `SwapFlex` da B3, publicada no Boletim Diário do Pregão: os negócios de swap de renda fixa do pregão, por vencimento.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiSwapFlexReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. O **layout foi inferido do _payload_ ao vivo**: não há
documento da B3 que defina estas colunas.

Entre 27/11/2026 e 24/12/2026, 17 pregões vieram com linhas (de 3 a 10) e há pregões **vazios**,
que devolvem um `DataFrame` sem linhas. Nas 91 linhas, `TCKR_SYMB` é `DI1 x PRE` ou `DI1 x IAP`, e
`DUE_DATE` não se repetiu dentro de um pregão (a B3 não promete isso).

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | "Código IF": o par de indexadores do swap, não um ticker. |
| `DUE_DATE` | `date` | "Vencimento" (chega como texto). |
| `NMBR_BUSINESSES` | `Int64` | "Número de negócios". |
| `NATIONAL_VOL` | `Decimal` | "Volume (R$)". |
| `AVRG_DAILY_RATE` | `Decimal` | "Taxa média diária", calculada com as taxas negociadas no dia. |

O texto da tabela aponta para o _Glossário Derivativos de balcão_ (versão 1, dez/2023), que trata
de volume e quantidade e **não define estas colunas**.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiSwapFlexReader

df = BdiSwapFlexReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "DUE_DATE", "AVRG_DAILY_RATE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiSwapFlexReader(date(2026, 12, 22), path_raw=Path("/data/bronze/b3")).read()
```
