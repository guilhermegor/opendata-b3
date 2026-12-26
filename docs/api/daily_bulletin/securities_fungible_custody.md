---
nav: Custódia fungível
nav_order: 22
readme_order: 18
readme: |
  [`BdiSecuritiesFungibleCustodyReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/securities_fungible_custody/) — os prazos de subscrição e cessão de direitos de ativos em custódia fungível (`FugibleCustody`).
---

# **Custódia fungível — BDI**

Leitura da tabela `FugibleCustody` da B3, publicada no Boletim Diário do Pregão: os prazos de subscrição e cessão de direitos de ativos em custódia fungível.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiSecuritiesFungibleCustodyReader` baixa a tabela do pregão (uma página), valida o **contrato** de colunas, aplica os **tipos
declarados** e devolve um `DataFrame`. A B3 não publica documento de layout para esta tabela: o
**layout foi inferido do _payload_ ao vivo**.

Uma linha por direito de subscrição: `ISIN_RIGHT` é único em cada uma das 20 respostas medidas
(27/11/2026 a 24/12/2026), com 2 a 9 linhas.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `SBSCRPTN_DEADLINE` | `date` | "Prazo final subscrição". |
| `DEADLINE_ASSGNMNT` | `date` | "Prazo final cessão". |
| `TCKR_SYMB` | `str` | "Emissor": o **nome** do emissor, não um ticker. |
| `ISIN_ORIGIN` | `str` | ISIN do ativo original. |
| `ISIN_RIGHT` | `str` | ISIN do direito. |
| `ISIN_SBSCRPTN` | `str` | ISIN do ativo a subscrever. |

As datas **chegam como texto** (`2026-12-28T00:00:00`, sempre à meia-noite) e viram `date`. As
duas datas foram iguais nas 132 linhas medidas. Cada campo ISIN traz o ISIN, um espaço e um número
(`BRCPLGCTF006 127`), mantidos como um só texto; a B3 não diz o que é o número.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiSecuritiesFungibleCustodyReader

df = BdiSecuritiesFungibleCustodyReader(date(2026, 12, 22)).read()
print(df[["TCKR_SYMB", "ISIN_RIGHT", "SBSCRPTN_DEADLINE"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiSecuritiesFungibleCustodyReader(
    date(2026, 12, 22), path_raw=Path("/data/bronze/b3")
).read()
```
