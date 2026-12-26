---
nav: Valores de referência de ETFs
nav_order: 21
readme_order: 17
readme: |
  [`BdiIndexesOchlReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_ochl/) — os valores de referência (IOPV) das cotas dos ETFs no pregão (`IOPV`).
---

# **Valores de referência de ETFs — BDI**

Leitura da tabela `IOPV` da B3, publicada no Boletim Diário do Pregão: os valores de referência (IOPV) das cotas dos ETFs no pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiIndexesOchlReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. A B3 não publica documento de layout para esta tabela: o
**layout foi inferido do _payload_ ao vivo**.

Apesar do nome do módulo (`indexes_ochl`), a tabela **não traz OHLC de índices**: a B3 a chama
"Comportamento dos valores de referência das cotas dos ETFs (IOPV)". Há uma linha por código
(`TCKR_SYMB` é único em cada um dos 19 pregões de 27/11/2026 a 23/12/2026), de 68 a 72 linhas.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Código de 4 ou 5 caracteres ("Código IF"). |
| `OPENING` | `Decimal` | "Preço abertura". |
| `MINIMUM` | `Decimal` | "Preço minímo" (grafia da B3). |
| `AVERAGE` | `Decimal` | "Preço médio". |
| `MAXIMUM` | `Decimal` | "Preço máximo". |
| `CLOSING` | `Decimal` | "Último preço". |
| `OSCILLATION` | `str` | "Oscilação (%)". Ver abaixo. |

`OSCILLATION` **chega como texto** e por isso fica como texto: em 13 das 1.346 linhas vem `=`
(12) ou `-` (1) no lugar de um número. Nas 12 linhas com `=`, o último preço é igual ao do pregão
anterior; na única com `-` (11/12/2026, `FIND`) foi de 159,41 para 159,42. Para converter, trate
esses dois sinais antes. Nas demais linhas o número bate (tolerância de 0,011 ponto) com a
variação de `CLOSING` sobre o pregão anterior em 1.258 de 1.260 comparações.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiIndexesOchlReader

df = BdiIndexesOchlReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "CLOSING", "OSCILLATION"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiIndexesOchlReader(date(2026, 12, 22), path_raw=Path("/data/bronze/b3")).read()
```
