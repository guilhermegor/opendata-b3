---
nav: Negócios consolidados do after-market
nav_order: 33
readme_order: 33
readme: |
  [`BdiConsolidatedTradesAfterMktReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/consolidated_trades_after_mkt/) — os negócios consolidados do after-market por instrumento (`TradeInformationConsolidatedAfterHoursFile`), via `arquivos.b3.com.br/api/download`: preços, quantidade de negócios e volume financeiro.
---

# **Negócios consolidados do after-market — `TradeInformationConsolidatedAfterHoursFile`**

Leitura do arquivo de negócios consolidados do pregão _after-market_, publicado em
`arquivos.b3.com.br`. Traz, por instrumento, as estatísticas de preço, a quantidade de negócios e o
volume financeiro da sessão.

> **Veja também:** [Visão geral da seção](index.md) · [Negócios consolidados do pregão](consolidated_trades.md) · [Uso](../../usage.md).

---

## Descrição

`BdiConsolidatedTradesAfterMktReader` tem o **mesmo layout e o mesmo download** do arquivo do pregão
regular ([`consolidated_trades`](consolidated_trades.md)); muda apenas o `fileName` pedido. São 15
colunas, em coluna completa, nos nomes do arquivo em `UPPER_SNAKE_CASE` (`TckrSymb` vira
`TCKR_SYMB`): `RPT_DT`, `TCKR_SYMB`, `ISIN`, `SGMT_NM`, `MIN_PRIC`, `MAX_PRIC`, `TRAD_AVRG_PRIC`,
`LAST_PRIC`, `OSCN_PCTG`, `ADJSTD_QT`, `ADJSTD_QT_TAX`, `REF_PRIC`, `TRAD_QTY`, `FIN_INSTRM_QTY` e
`NTL_FIN_VOL`. O significado de cada uma está na página do pregão regular.

O download tem dois passos (`requestname` devolve um _token_, `api/download/?token=…` serve o CSV).
A primeira linha do CSV é a de status (`Status do Arquivo: Final`): o _reader_ a exige, a guarda em
`str_file_status` e avisa no log se o status não for `Final`.

| Tipagem | Colunas |
|---------|---------|
| `datetime.date` | `RPT_DT` |
| `decimal.Decimal` exato | `MIN_PRIC`, `MAX_PRIC`, `TRAD_AVRG_PRIC`, `LAST_PRIC`, `OSCN_PCTG`, `ADJSTD_QT`, `ADJSTD_QT_TAX`, `REF_PRIC`, `NTL_FIN_VOL` |
| `Int64` | `TRAD_QTY`, `FIN_INSTRM_QTY` |

As demais colunas preservam o texto exato da fonte; a vírgula decimal vira ponto **como texto**,
então nenhum valor passa por `float`.

### O que o arquivo não traz

Nos pregões de 04, 18, 22 e 23/12/2026, o arquivo só trouxe instrumentos do segmento
`AGRIBUSINESS`. As ações do after-market (tabela `ConsolidatedTradesRVAfter` do BDI) não estão nele.

### Colunas não documentadas

Nenhuma. O arquivo real de 11/12/2026 traz exatamente as 15 colunas, com 54 instrumentos.
Instrumentos sem negócio na sessão chegam com preços, quantidades e volume vazios (nulos), e só
`ADJSTD_QT` preenchido.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiConsolidatedTradesAfterMktReader

reader = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11))
df = reader.read()
print(reader.str_file_status)  # "Final"
print(df[["TCKR_SYMB", "LAST_PRIC", "NTL_FIN_VOL"]].head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data. Com `path_raw=Path(...)`, ficam no
disco a resposta JSON do pedido e o CSV exatamente como a B3 o serviu.
