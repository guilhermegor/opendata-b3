---
nav: Cenários de superfície
nav_order: 36
readme_order: 36
readme: |
  [`SurfaceScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/surface_scenarios/) — superfície de volatilidade diária e cenários de estresse por fator de risco, lidos por _byte range_ do ZIP de 24 GB (`CenariosTipoSuperficie{aammdd}.zip`).
---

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

### Colunas

A B3 publica o layout (`CenariosdoTipoSuperficie-Atualizado2.xlsx`) só com rótulos em português,
sem nomes de coluna. Cada coluna é o rótulo em MAIÚSCULAS com `_`, sem acentos, sem tradução e sem
abreviação. Todas têm rótulo no layout, então nenhuma leva o prefixo `INFERIDO_`.
`DELTA_PRECO_DE_EXERCICIO`, `VALOR_EM_PHI1` e `VALOR_EM_PHI2` são `Decimal` exatos (17,4 na B3) e os
demais numéricos, `Int64`.

| Rótulo da B3 | Coluna | Tipo B3 | Tipo no pacote |
|--------------|--------|---------|----------------|
| Cabeçalho: Data (dd/mm/aaaa) | `DATA` | Date 10 | `date` |
| Corpo: Tipo (fixo "02") | `TIPO` | Numérico 2 | `string` |
| ID do FPR | `ID_DO_FPR` | Numérico 10 | `Int64` |
| ID do Cenário | `ID_DO_CENARIO` | Numérico 10 | `Int64` |
| Tipo do Cenário (1 Envelope, 2 Coerente, 3 Zig Zag) | `TIPO_DO_CENARIO` | Numérico 1 | `Int64` |
| Dia do Holding Period | `DIA_DO_HOLDING_PERIOD` | Numérico 2 | `Int64` |
| Delta/Preço de Exercício | `DELTA_PRECO_DE_EXERCICIO` | Numérico 17,4 | `Decimal` |
| Dias Corridos do Vértice | `DIAS_CORRIDOS_DO_VERTICE` | Numérico 6 | `Int64` |
| Dias de Saque do Vértice | `DIAS_DE_SAQUE_DO_VERTICE` | Numérico 6 | `Int64` |
| Valor em Phi1 | `VALOR_EM_PHI1` | Numérico 17,4 | `Decimal` |
| Valor em Phi2 | `VALOR_EM_PHI2` | Numérico 17,4 | `Decimal` |

**Inferência, não documentada pela B3:** "Dias de Saque do Vértice" é lido como os dias úteis do
vértice (par dos "Dias Corridos"), por isso o nome da coluna segue o rótulo
(`DIAS_DE_SAQUE_DO_VERTICE`) e não essa leitura.

### Proveniência

`read_day0` e `iter_scenarios` carimbam as linhas com `url` (o ZIP), `updated_at` (momento da
coleta), `source_key`, `package_version` e `ingestion_run_id`. Em `read_day0`, `content_hash` é o
_hash_ das linhas lidas. Em `iter_scenarios`, cada bloco traz ainda `member` (o membro do ZIP de
onde vieram as linhas) e `content_hash` nulo, pois o _hash_ de um membro só existe ao fim do
fluxo; `updated_at` e `ingestion_run_id` são os mesmos em todos os blocos de uma chamada.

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
print(fatores[["ID_DO_FPR", "name", "COMPRESSED_BYTES"]].head(10))

ids = fatores["ID_DO_FPR"].head(3).tolist()
cenarios_dia0 = reader.read_day0(ids)                    # dia 0, só esses fatores
for bloco in reader.iter_scenarios(ids[:1], days=[5]):   # cenários completos do dia 5
    print(len(bloco))
```

### Guardar em Parquet e consultar com DuckDB

Exemplo de armazenamento (nem `pyarrow` nem `duckdb` são dependências do pacote). O dia 0 de todos
os fatores soma 41.211 linhas: cerca de 100 KB em Parquet com `zstd`, contra 1,3 MB em CSV.

```python
from datetime import date
import duckdb
from opendata_b3.search_trading_session import SurfaceScenariosReader

reader = SurfaceScenariosReader(date(2026, 12, 7))
fatores = reader.list_factors()
print(fatores[["ID_DO_FPR", "name", "COMPRESSED_BYTES"]].head(10))

ids = fatores["ID_DO_FPR"].head(3).tolist()
cenarios_dia0 = reader.read_day0(ids)
cenarios_dia0.to_parquet("cenarios_dia0.parquet", index=False)

print(duckdb.sql("""
    SELECT ID_DO_FPR, DIAS_CORRIDOS_DO_VERTICE, DELTA_PRECO_DE_EXERCICIO, VALOR_EM_PHI1
    FROM 'cenarios_dia0.parquet'
    WHERE ID_DO_FPR = 10840
    ORDER BY DIAS_CORRIDOS_DO_VERTICE, DELTA_PRECO_DE_EXERCICIO
""").df())
```

Para o fator 10840 e o vértice de 11 dias corridos, `VALOR_EM_PHI1` vai de 0,5697 (delta 0,01) a
0,3485 (0,25), 0,3567 (0,50), 0,4154 (0,75) e 0,6055 (0,99).
