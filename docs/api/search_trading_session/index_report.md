---
nav: "Índices, IOPV e BDR"
nav_order: 2
readme_order: 2
readme: |
  [`IndexReportReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/index_report/) — índices, IOPV de ETFs e preço de referência de BDRs do `IR{aammdd}.zip`, numa só tabela.
---

# **Índices, IOPV e BDR — _index report_ (BVBG.087.01)**

Leitura do arquivo de índices do pregão (`IR{aammdd}.zip`), publicado em
`www.b3.com.br/pesquisapregao/download`. Traz, no fim do dia, o fechamento dos **índices**, o valor
indicativo da carteira dos **ETFs** (IOPV) e o preço de referência dos **BDRs**.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`IndexReportReader` baixa o `IR{aammdd}.zip` (um `.zip` dentro de um `.zip`, com o XML ISO-20022
`IndexReport`), lê a única mensagem `<IndxRpt>` e devolve **uma linha por registro** de cada um dos
três blocos que ela repete lado a lado:

| `BLK_NM` | Bloco | O que é | Linhas em `IR261204` |
|----------|-------|---------|---------------------:|
| `IndxInf` | índices | abertura, mínima, máxima, média, fechamento, liquidação, valor do índice, oscilação, descrição e contagem de ações em alta, baixa e estáveis | 43 |
| `IOPVInf` | ETFs | os mesmos preços do índice, sem descrição nem contagens | 72 |
| `BDRInf` | BDRs | preço de referência (`REF_PRIC`) | 1.123 |

A coluna `BLK_NM` diz de qual bloco a linha veio. Uma coluna que o bloco não declara fica **nula**
nas linhas dele: `REF_PRIC` só existe em `BDRInf`, `ASST_DESC` e as contagens só em `IndxInf`.
Nenhuma coluna é nula no _frame_ inteiro.

O layout vem do **Catálogo de Mensagens e Arquivos — Preços e Índices**, v1.3 (07/10/2021),
mensagem `BVBG.087.01` (`bvmf.218.01`, v1.0), conferido contra um `IR261204` real: todo elemento e
todo atributo do arquivo está no catálogo, e nenhum campo do catálogo falta no arquivo.

O contrato exige `TRAD_DT`, `TCKR_SYMB`, `OTHR_ID`, `OTHR_ID_TP` e `MKT_IDR_CD`, que são `[1..1]`
nos três blocos. Os preços `[0..1]` fluem como colunas tipadas sem serem obrigatórios.

| Tipagem | Colunas |
|---------|---------|
| `datetime.date` | `TRAD_DT` |
| `decimal.Decimal` exato | `OPNG_PRIC`, `MIN_PRIC`, `MAX_PRIC`, `TRAD_AVRG_PRIC`, `PRVS_DAY_CLSG_PRIC`, `CLSG_PRIC`, `INDX_VAL`, `STTLM_VAL`, `REF_PRIC`, `OSCN_VAL`, `RSNG_SHRS_NB`, `FLNG_SHRS_NB`, `STBL_SHRS_NB` |

As demais colunas preservam o texto exato da fonte.

Cada valor monetário carrega a sua **moeda** numa coluna companheira `<COLUNA>_CCY`
(`INDX_VAL_CCY`, `REF_PRIC_CCY`…): no ISO-20022 a moeda é um *atributo* do elemento. No arquivo
conferido todas valem `BRL`. `OSCN_VAL` é uma quantidade, sem moeda.

### O que o arquivo real traz de irregular

- Um índice sem `SttlmVal` e outro sem `TradAvrgPric` (ambos `[0..1]`): as colunas ficam nulas.
- As contagens `RSNG_SHRS_NB`, `FLNG_SHRS_NB` e `STBL_SHRS_NB` chegam **negativas** em alguns
  índices (`-3`, `-4`, `-2`…), embora o catálogo as descreva como número de ações. O _reader_
  mantém o valor como veio.
- O primeiro índice do arquivo é um índice de teste (`TFIX`, descrição `INDICE TESTE`).
- O cabeçalho declara `TtlNbOfMsg` = 1: é a contagem de **mensagens**, não de registros, então
  não serve para detectar download incompleto. Um arquivo truncado falha no _parser_ XML, que não
  consegue fechar os elementos.

---

## Exemplos

### Ler os índices de um pregão

```python
from datetime import date
from opendata_b3.search_trading_session import IndexReportReader

df = IndexReportReader(date(2026, 12, 4)).read()
df_indices = df[df["BLK_NM"] == "IndxInf"]
print(df_indices[["TCKR_SYMB", "ASST_DESC", "INDX_VAL", "INDX_VAL_CCY"]].head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = IndexReportReader(
    date(2026, 12, 4), path_raw=Path("/data/bronze/b3")
).read()

print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
