---
nav: Ações mais negociadas a termo
nav_order: 4
readme_order: 6
readme: |
  [`BdiDerivativesForwardsMostTradedReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/derivatives_forwards_most_traded/) — as ações de maior volume no mercado a termo no pregão (`Forward`).
---

# **Ações mais negociadas no mercado a termo — BDI**

Leitura do ranking das **ações** de maior volume no **mercado a termo** no pregão (tabela
`Forward` da B3), publicado no Boletim Diário do Pregão.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

`BdiDerivativesForwardsMostTradedReader` baixa a tabela do pregão, valida o **contrato** de colunas,
aplica os **tipos declarados** — nunca a inferência do pandas — e devolve um `DataFrame` com, em
geral, uma linha por ativo (ver o aviso sobre repetições): prazo do termo, preço de fechamento, quantidade negociada, volume e participação.

O ranking é curto (de cinco a sete linhas entre 27/11/2026 e 23/12/2026) e cabe em **uma página**. Pedir a página 2 não
encerra a leitura: o endpoint devolve de novo a página 1. Por isso o _reader_ lê só a primeira.

É um **contrato de coluna completa**: as 7 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna ausente vira `ContractError`; uma coluna acrescentada pela
B3 não gera erro e chega ao `DataFrame` com o valor como a fonte enviou, sem tipo declarado.
A B3 não publica glossário para esta tabela: o **layout foi inferido do _payload_ ao vivo**
(09/12/2026), cujos rótulos de coluna (`friendlyNamePt`) descrevem quatro dos campos. `COD`,
`CLOSING` e `TRAD_QTY` chegam sem rótulo e marcados como ocultos (`hideColumn`) pela fonte, mas
trazem dado em todas as linhas e por isso são mantidos. Cada linha traz ainda um oitavo valor sem
coluna, sempre nulo, que o _reader_ descarta.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `TCKR_SYMB` | `str` | Nome do ativo com a classe ("Ação"), com o preenchimento de espaços da B3. |
| `COD` | `str` | Classe do ativo (por exemplo `ON      NM`), sem rótulo na fonte. |
| `TERM` | `Int64` | Prazo do termo, em dias ("Prazo"). |
| `CLOSING` | `Decimal` | Preço de fechamento, em R$, sem rótulo na fonte. |
| `TRAD_QTY` | `Int64` | Quantidade negociada, sem rótulo na fonte. |
| `VLM_TRADED_DAY` | `Decimal` | Volume negociado, em R$ mil. |
| `PART` | `Decimal` | Participação, em %, com a precisão que a fonte envia. O denominador é desconhecido (ver abaixo). |

**Não há chave única.** Em 19 pregões, o mesmo ativo veio com dois prazos em quatro deles e, em outros
dois (30/11 e 07/12/2026), a B3 repetiu a mesma linha com dois valores de `COD` (`PN  ED  N2` e `PN      N2`).
Somar o volume nesses dias conta o negócio em dobro. O _reader_ entrega as linhas como a fonte as envia e registra **um aviso** (nível `warning`, no
`cls_logger`) com os ativos das linhas iguais em todas as colunas da fonte, exceto `COD` e `PART`.

**`PART` não é a fatia de um total único.** A B3 não diz qual é o denominador, e `VLM_TRADED_DAY / PART`
dá um valor diferente em cada linha. Não some a coluna nem a use para comparar ativos. A ordem das
linhas é a da fonte, que não é a do volume: ordene antes de pegar os maiores.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiDerivativesForwardsMostTradedReader

df = BdiDerivativesForwardsMostTradedReader(date(2026, 12, 9)).read()
print(df[["TCKR_SYMB", "TERM", "CLOSING", "VLM_TRADED_DAY"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data. A B3 mantém uma janela
curta de datas (`D-21`).

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiDerivativesForwardsMostTradedReader(
    date(2026, 12, 9), path_raw=Path("/data/bronze/b3")
).read()
```
