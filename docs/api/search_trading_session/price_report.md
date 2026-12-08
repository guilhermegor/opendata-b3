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

### O que ainda não foi conferido

O arquivo real não pôde ser baixado quando este _reader_ foi escrito: o endpoint da B3 respondeu 524 e
500 em todas as tentativas. As colunas e os caminhos seguem **só o catálogo**, e o nome do elemento de
registro (`PricRpt`) é o do padrão ISO-20022 da família (`IndxRpt` no `IR`), não observado. Uma conferência
contra um `PR` real, com a lista de colunas sempre nulas, está pendente.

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
