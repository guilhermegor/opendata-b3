---
nav: "Preços do pregão"
nav_order: 30
readme_order: 27
readme: |
  [`PriceReportReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/price_report/) — resumo de negociação de cada instrumento no dia, com preços, volumes e ajustes (`PR{aammdd}.zip`).
---

# **Preços do pregão — _price report_ (BVBG.086.01)**

Leitura do arquivo de preços do pregão (`PR{aammdd}.zip`), publicado em
`www.b3.com.br/pesquisapregao/download`. Traz, no fim do dia, o resumo de negociação de **cada
instrumento**: preços, volumes, quantidade de negócios, contratos em aberto e as cotações de ajuste
dos derivativos.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`PriceReportReader` baixa o `PR{aammdd}.zip` (um `.zip` dentro de um `.zip`, com o XML ISO-20022
`PriceReport`) e devolve **uma linha por registro `<PricRpt>`**, isto é, por instrumento.

O layout vem do **Catálogo de Mensagens e Arquivos — Preços e Índices**, v1.3 (07/10/2021),
mensagem `BVBG.086.01` (`bvmf.217.01`, v1.1), campos 1.0 a 5.32. O contrato exige `TRAD_DT`,
`TCKR_SYMB`, `OTHR_ID`, `OTHR_ID_TP` e `MKT_IDR_CD`, os cinco campos `[1..1]` do catálogo. Todo o
resto é `[0..1]`, e a maior parte vale a regra R2 (campo opcional): um instrumento que não tem o
campo fica com a coluna **nula** na sua linha.

| Tipagem | Colunas |
|---------|---------|
| `datetime.date` | `TRAD_DT` |
| `decimal.Decimal` exato | `TRAD_QTY`, os 22 valores monetários (`NTL_FIN_VOL`, `MIN_PRIC`, `MAX_PRIC`, `TRAD_AVRG_PRIC`, `LAST_PRIC`, `ADJSTD_QT`…) e as 7 quantidades (`OPN_INTRST`, `FIN_INSTRM_QTY`, `RGLR_TXS_QTY`, `OSCN_PCTG`…) |

As demais colunas preservam o texto exato da fonte (`DAYS_TO_STTLM`, `MKT_DATA_STRM_ID`,
`ADJSTD_QT_STIN`, `PRVS_ADJSTD_QT_STIN`). Os nomes das colunas são as _tags_ do catálogo em
`UPPER_SNAKE_CASE`.

Cada valor monetário carrega a sua **moeda** numa coluna companheira `<COLUNA>_CCY`
(`MIN_PRIC_CCY`, `ADJSTD_QT_CCY`…): no ISO-20022 a moeda é um *atributo* do elemento. As quantidades
(`OPN_INTRST`, `OSCN_PCTG`…) não têm moeda.

### Conferência com o arquivo real

Conferido contra o `PR261207` real: **50.616 registros** `<PricRpt>` no _snapshot_ mais recente.
Todo elemento e todo atributo do arquivo está no catálogo, nenhum campo do catálogo falta nele, a
ordem dos elementos é a do catálogo e nenhum valor tem mais casas decimais do que o tipo do catálogo
permite. O único atributo é `Ccy`, nos 22 valores monetários. Nenhuma coluna é nula no _frame_
inteiro; cada coluna opcional é nula só nas linhas cujo instrumento não a envia.

### O que o arquivo real traz de irregular

- **Várias versões no mesmo arquivo.** O `.zip` interno traz quatro XML, gerados às 18:37, 19:12, 19:30
  e 20:32. Todos têm os mesmos 50.616 registros, mas os valores de 151 a 320 deles mudam de um para o
  outro. O _reader_ lê o de `CreDtAndTm` mais recente.
- **A data é do registro.** No `PR261207`, 8 contratos futuros chegam com `TRAD_DT` = 2026-12-08, a
  data do pregão seguinte. A coluna não é uma constante do arquivo.
- **O identificador não é único.** Um instrumento do mercado a termo (`MKT_DATA_STRM_ID` = `T`) vem uma
  vez por prazo (`DAYS_TO_STTLM`), com o mesmo `OTHR_ID`. A chave de uma linha é
  `(TRAD_DT, OTHR_ID, DAYS_TO_STTLM)`; no arquivo conferido ela não se repete.
- **Preços negativos.** Preços, limites e oscilações chegam negativos em alguns instrumentos (por
  exemplo `-0.115`); o _reader_ mantém o valor como veio.
- **Moedas além do real.** Os preços e as cotações de ajuste de contratos em moeda estrangeira trazem
  `USD`, `EUR`, `JPY`, `CHF` e outras em `<COLUNA>_CCY`; só `NTL_*` é sempre `BRL` e `INTL_*`, `USD`.
- **Registros quase vazios.** Há instrumentos só com `OPN_INTRST`, e outros sem preço, com só a cotação
  de ajuste.
- **Contagem declarada.** `TtlNbOfMsg` vale 50.616, igual aos registros, então um arquivo incompleto é
  rejeitado por ela. O XML começa com uma marca de ordem de bytes (_BOM_), que o _parser_ aceita.
- **Identificador da mensagem em maiúsculas.** O arquivo traz `BVMF.217.01`; o catálogo escreve
  `bvmf.217.01`. É só a grafia, e nenhum campo depende dela.

---

## Exemplos

### Ler os preços de um pregão

```python
from datetime import date
from opendata_b3.search_trading_session import PriceReportReader

df = PriceReportReader(date(2026, 12, 4)).read()
print(df[["TCKR_SYMB", "FRST_PRIC", "MAX_PRIC", "LAST_PRIC", "LAST_PRIC_CCY"]].head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = PriceReportReader(
    date(2026, 12, 4), path_raw=Path("/data/bronze/b3")
).read()

print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
