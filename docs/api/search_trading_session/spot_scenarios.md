---
nav: Cenários spot
readme: |
  [`SpotScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/spot_scenarios/) — cenários de risco do tipo spot, por fator, lidos por _byte range_ (`CenariosTipoSpot{aammdd}.zip`).
---

# **Cenários spot**

Leitura dos cenários de risco do tipo spot, publicados em `CenariosTipoSpot{aammdd}.zip`
(`download.bmfbovespa.com.br/FTP/IPNv2/RISCO/`).

> **Veja também:** [Visão geral da seção](index.md) · [Cenários de superfície](surface_scenarios.md)
> · [Cenários de curva](curve_scenarios.md).

---

## Descrição

O ZIP tem um membro por fator de risco. Em 2026-12-23 eram 422 membros, 246 MB compactados e
1,5 GB descompactados: 390 `SCENARIO_SPOT_P0000_FPR_<id>.txt` e 32
`SCENARIO_PRICE_P0000_FPR_<id>.txt`. **O layout da B3 não menciona os membros `PRICE`**; eles têm o
mesmo registro dos `SPOT` e são lidos da mesma forma. A coluna `MEMBER` de `list_factors()` diz de
qual família é cada fator.

`SpotScenariosReader` lê por _byte range_ só os fatores pedidos, sem gravar nada em disco.

| Método | O que faz |
|--------|-----------|
| `list_factors()` | Fatores do dia: id, membro, tamanhos e nome (do `FP` do mesmo dia) |
| `read_day0(fpr_ids=None)` | Dia 0 de cada fator (padrão: todos) |
| `iter_scenarios(fpr_ids, days=None)` | Todos os cenários dos fatores pedidos, em blocos |
| `read()` | Igual a `read_day0()` de todos os fatores |

### Dia 0

`read_day0` lê o dia 0 só do primeiro cenário. **O layout da B3 não diz que o dia 0 é igual em
todos os cenários.** Isso foi verificado em 64 dos 603 membros de curva e spot de cada pregão, em
dois pregões (2026-12-22 e 2026-12-23): 11 de curva, 42 `SPOT` e 11 `PRICE`, todos com o dia 0
idêntico nos 10.000 cenários. Os demais membros não foram lidos.

### O que os arquivos lidos mostraram

Nos mesmos 64 membros: 10.000 cenários, dias 0 a 10; tipo de cenário 2 (coerente) nos cenários 1 a
9.998 e 1 (envelope) nos dois últimos, e **o tipo 3 (zig zag) não apareceu**; `VALOR_EM_PHI2` igual
a zero em todas as linhas. São observações, não garantias da B3.

### Colunas

A B3 publica o layout `CenariosdoTipoSpot-Atualizado2.xlsx` (página _Layout dos arquivos_ da
Pesquisa por pregão). Cada coluna é o rótulo em MAIÚSCULAS com `_`, sem acentos.

| Rótulo da B3 | Coluna | Tipo B3 | Tipo no pacote |
|--------------|--------|---------|----------------|
| Cabeçalho: Data (dd/mm/aaaa) | `DATA` | Date 10 | `date` |
| Corpo: Tipo (fixo "02") | `TIPO` | Numérico 2 | `string` |
| ID do FPR | `ID_DO_FPR` | Numérico 10 | `Int64` |
| ID do Cenário | `ID_DO_CENARIO` | Numérico 10 | `Int64` |
| Tipo do Cenário (1 Envelope, 2 Coerente, 3 Zig Zag) | `TIPO_DO_CENARIO` | Numérico 1 | `Int64` |
| Dia do Holding Period | `DIA_DO_HOLDING_PERIOD` | Numérico 2 | `Int64` |
| Valor em Phi1 | `VALOR_EM_PHI1` | Numérico 17,4 | `Decimal` |
| Valor em Phi2 | `VALOR_EM_PHI2` | Numérico 17,4 | `Decimal` |

As colunas de proveniência, o `NAME_STATUS`, o `on_fp_error` e os demais parâmetros são os mesmos
de [`SurfaceScenariosReader`](surface_scenarios.md).

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import SpotScenariosReader

reader = SpotScenariosReader(date(2026, 12, 23))
fatores = reader.list_factors()
ids = fatores["ID_DO_FPR"].head(3).tolist()
spot_dia0 = reader.read_day0(ids)                       # dia 0, só esses fatores
for bloco in reader.iter_scenarios(ids[:1], days=[5]):  # todos os cenários do dia 5
    print(len(bloco))
```
