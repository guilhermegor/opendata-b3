---
nav: "Margem teórica máxima"
nav_order: 27
readme_order: 30
readme: |
  [`MaximumTheoreticalMarginReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/maximum_theoretical_margin/) — margem teórica máxima (`MT{aammdd}.zip`).
---

# **Margem teórica máxima**

Leitura do arquivo diário de **margem teórica máxima** para posições em aberto da Pesquisa por
Pregão (`MT{aammdd}.zip`), publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`MaximumTheoreticalMarginReader` baixa o `MT{aammdd}.zip`, que contém outro ZIP com o
`MaximumTheoreticalMargin.csv`. O arquivo tem um cabeçalho de três campos
(`aaaa-mm-dd;maximumTheoreticalMargin;1`) e, para cada registro `INSTRUMENT`, dez registros `MTM`
(um por dia de manutenção). O _reader_ devolve **uma linha por instrumento e dia de manutenção**
(cerca de 0,8 a 1,5 milhão de linhas por sessão).

O layout vem de `MargemteoricaMaxima-Atualizado2.xlsx` (aba `MARGEM TEÓRICA MÁXIMA`), conferido
contra sessões de `28/11/2025` a `07/12/2026`. Não é o `RILMargemMaxima.xls` legado.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DT_REF` | Data do cabeçalho | `datetime.date` |
| `INSTRM_ID` | Identificação do instrumento | texto |
| `INSTRM_ORIGIN` | Origem da identificação | texto |
| `CLRG_HOUSE_ID` | Câmara (`BVMF`) | texto |
| `REF_PRIC` | Preço de referência | `Decimal` |
| `TCKR_SYMB` | Código de negociação | texto |
| `HLDG_DAY` | Dia de manutenção | `Int64` |
| `MAX_THEOR_MRGN_BUY_PHI1` | Margem teórica máxima, compra, Phi1 | `Decimal` anulável |
| `MAX_THEOR_MRGN_SELL_PHI1` | Margem teórica máxima, venda, Phi1 | `Decimal` anulável |
| `MIN_MRGN_CRDT_COLTRL_PHI1` | Valor mínimo de garantia, Phi1 | `Decimal` anulável |
| `MIN_MRGN_CRDT_COLTRL_PHI2` | Valor mínimo de garantia, Phi2 | `Decimal` anulável |

A vírgula decimal vira ponto como texto, antes da tipagem; valores negativos existem.

### Diferenças entre o documento e o arquivo real

- O registro `MTM` real tem **sete** campos (um vazio ao final); o layout lista seis. O campo
  extra é ignorado.
- Os campos de margem vêm vazios conforme a classe do instrumento, não conforme compra ou venda.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import MaximumTheoreticalMarginReader

df = MaximumTheoreticalMarginReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
