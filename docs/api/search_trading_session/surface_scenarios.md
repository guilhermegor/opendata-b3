# **Cenários de superfície**

Leitura da superfície de volatilidade diária e dos cenários de estresse por fator de risco,
publicados em `CenariosTipoSuperficie{aammdd}.zip`
(`download.bmfbovespa.com.br/FTP/IPNv2/RISCO/`).

> **Veja também:** [Visão geral da seção](index.md).

---

## Descrição

O ZIP tem cerca de 24 GB (198 GB descompactado) e um membro por fator de risco
(`SCENARIO_SURFACE_P0000_FPR_<id>.txt`, de 3,7 MB a 117 MB compactado). O servidor aceita
_byte ranges_ (HTTP 206), então `SurfaceScenariosReader` **nunca baixa o arquivo**: lê o diretório
central do ZIP (últimos 64 KB) e depois apenas os bytes dos fatores pedidos, descompactando em
fluxo com `zlib`. Nada é gravado em disco (o _cache_ cabe aos pacotes `hub-*`).

| Método | O que faz | Custo medido (2026-12-07) |
|--------|-----------|---------------------------|
| `list_factors()` | Fatores do dia: id, tamanhos e nome (do `FP` do mesmo dia) | 1 requisição de 64 KB (0,18 s) + o `FP` |
| `read_day0(fpr_ids=None)` | Dia 0 de cada fator (padrão: todos) | ~25 KB por fator; 445 fatores = 11,1 MB |
| `iter_scenarios(fpr_ids, days=None)` | Cenários **completos** (~10 mil por fator e dia), em blocos | até 117 MB por fator (850 MB inflados) |
| `read()` | Igual a `read_day0()` de todos os fatores | 11,1 MB |

**Dia 0 é a superfície do dia — inferido, não documentado pela B3.** Em seis membros completos
(40 a 850 MB), o dia 0 teve zero divergências entre todos os cenários; por isso `read_day0` para
no primeiro bloco de dia 0. Os dias 1 a 10 são os cenários de estresse, entregues por
`iter_scenarios`, sempre por fator pedido: nunca se baixa todo membro por padrão.

Colunas: `DT_REF`, `RCRD_TP`, `FPR_ID`, `SCNR_ID`, `SCNR_TP`, `HLDNG_PRD_DAYS` (dia),
`DELTA_STRK`, `CLNDR_DAYS`, `BUS_DAYS` (vértice), `PHI1`, `PHI2`. `DELTA_STRK`, `PHI1` e `PHI2` são
`Decimal` exatos; os demais, `Int64`. `read_day0` acrescenta as colunas de proveniência; os blocos
de `iter_scenarios` não, pois o _hash_ do conteúdo só existe ao fim do fluxo.

### Nomes dos fatores

`list_factors` traz `name` e `name_status`. A consulta ao `FP` tem _timeout_ de 300 s e 2 novas
tentativas com _backoff_. Se falhar, `name` fica nulo e `name_status` diz por quê: `OK`,
`FP_TIMEOUT`, `FP_HTTP_ERROR`, `FP_PARSE_ERROR` ou `NOT_IN_FP`. Com `on_fp_error="raise"` o erro
é propagado.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import SurfaceScenariosReader

reader = SurfaceScenariosReader(date(2026, 12, 7))
fatores = reader.list_factors()
ids = fatores.loc[fatores["name"].str.startswith("VLR", na=False), "FPR_ID"].tolist()

superficie = reader.read_day0(ids)                       # dia 0, só esses fatores
for bloco in reader.iter_scenarios(ids[:1], days=[5]):   # cenários completos do dia 5
    print(len(bloco))
```

### Guardar em Parquet e consultar com DuckDB

Exemplo de armazenamento (nem `pyarrow` nem `duckdb` são dependências do pacote). O dia 0 de todos
os fatores soma 41.211 linhas: cerca de 100 KB em Parquet com `zstd`, contra 1,3 MB em CSV.

```python
import duckdb

reader.read().to_parquet("superficie_2026-12-07.parquet", compression="zstd")
duckdb.sql(
    "SELECT FPR_ID, DELTA_STRK, PHI1 FROM 'superficie_2026-12-07.parquet' "
    "WHERE BUS_DAYS = 9 ORDER BY FPR_ID, DELTA_STRK"
).show()
```
