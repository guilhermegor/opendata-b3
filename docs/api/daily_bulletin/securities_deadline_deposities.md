---
nav: Prazo para depósito de títulos
nav_order: 6
readme_order: 8
readme: |
  [`BdiSecuritiesDeadlineDepositiesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/securities_deadline_deposities/) — os prazos para depositar títulos em custódia e ter direito ao provento (`DeadlineDepositSecurities`).
---

# **Prazo para depósito de títulos — BDI**

Leitura da tabela `DeadlineDepositSecurities` da B3, publicada no Boletim Diário do Pregão: os prazos para depositar títulos em custódia e ter direito ao provento.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiSecuritiesDeadlineDepositiesReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. O **layout foi inferido do _payload_ ao vivo**: não há
documento da B3 que defina estas colunas.

Uma linha por nome, código e evento: (`TCKR_SYMB`, `CODE`, `EARNINGS`) é único em cada uma das 19
respostas com linhas entre 27/11/2026 e 24/12/2026 (de 23 a 338 linhas). (`CODE`, `EARNINGS`)
sozinho **se repete**: em 03/12/2026 o mesmo código aparece com dois nomes de fundo.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `UPDATE_DATE` | `date` | Rotulada "Data". Ver abaixo. |
| `TCKR_SYMB` | `str` | "Empresa": o **nome** da empresa ou fundo, não um ticker. |
| `CODE` | `str` | "Código IF": ISIN, um espaço e um número (`BRRBRRCTF008 210`). |
| `EARNINGS` | `str` | "Tipo de provento" (`RENDIMENTO`, `DIVIDENDO`, `ATUALIZACAO`...). |

`UPDATE_DATE` chega como texto e, nas 19 respostas, foi o **dia útil seguinte** ao pregão pedido,
nunca o próprio pregão. A B3 não diz o que a data representa além do rótulo "Data".

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiSecuritiesDeadlineDepositiesReader

df = BdiSecuritiesDeadlineDepositiesReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "CODE", "EARNINGS"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiSecuritiesDeadlineDepositiesReader(
    date(2026, 12, 22), path_raw=Path("/data/bronze/b3")
).read()
```
