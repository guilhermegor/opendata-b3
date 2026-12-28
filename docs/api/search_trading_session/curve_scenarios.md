---
nav: Cenários de curva
readme: |
  [`CurveScenariosReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/curve_scenarios/) — cenários de risco do tipo curva, por fator, lidos por _byte range_ (`CenariosTipoCurva{aammdd}.zip`).
---

# **Cenários de curva**

Leitura dos cenários de risco do tipo curva, publicados em `CenariosTipoCurva{aammdd}.zip`
(`download.bmfbovespa.com.br/FTP/IPNv2/RISCO/`).

> **Veja também:** [Visão geral da seção](index.md) · [Cenários de superfície](surface_scenarios.md)
> · [Cenários spot](spot_scenarios.md).

---

## Descrição

O ZIP tem um membro por fator de risco (`SCENARIO_CURVE_P0000_FPR_<id>.txt`). Em 2026-12-23 eram
181 membros, 591 MB compactados e 5,4 GB descompactados, o maior com 21 MB (4,73 milhões de
linhas). `CurveScenariosReader` lê por _byte range_ só os fatores pedidos, sem gravar nada em
disco.

| Método | O que faz |
|--------|-----------|
| `list_factors()` | Fatores do dia: id, membro, tamanhos e nome (do `FP` do mesmo dia) |
| `read_day0(fpr_ids=None)` | Dia 0 de cada fator (padrão: todos) |
| `iter_scenarios(fpr_ids, days=None)` | Todos os cenários dos fatores pedidos, em blocos |
| `read()` | Igual a `read_day0()` de todos os fatores |

O leitor entrega os vértices como a B3 publica: **não interpola a curva** nem aplica regra de
margem.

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

A B3 publica o layout `CenariosdoTipoCurva-Atualizado2.xlsx` (página _Layout dos arquivos_ da
Pesquisa por pregão). Cada coluna é o rótulo em MAIÚSCULAS com `_`, sem acentos.

| Rótulo da B3 | Coluna | Tipo B3 | Tipo no pacote |
|--------------|--------|---------|----------------|
| Cabeçalho: Data (dd/mm/aaaa) | `DATA` | Date 10 | `date` |
| Corpo: Tipo (fixo "02") | `TIPO` | Numérico 2 | `string` |
| ID do FPR | `ID_DO_FPR` | Numérico 10 | `Int64` |
| ID do Cenário | `ID_DO_CENARIO` | Numérico 10 | `Int64` |
| Tipo do Cenário (1 Envelope, 2 Coerente, 3 Zig Zag) | `TIPO_DO_CENARIO` | Numérico 1 | `Int64` |
| Dia do Holding Period | `DIA_DO_HOLDING_PERIOD` | Numérico 2 | `Int64` |
| Dias Corridos do Vértice | `DIAS_CORRIDOS_DO_VERTICE` | Numérico 6 | `Int64` |
| Dias de Saque do Vértice | `DIAS_DE_SAQUE_DO_VERTICE` | Numérico 6 | `Int64` |
| Valor em Phi1 | `VALOR_EM_PHI1` | Numérico 17,4 | `Decimal` |
| Valor em Phi2 | `VALOR_EM_PHI2` | Numérico 17,4 | `Decimal` |

As colunas de proveniência, o `NAME_STATUS`, o `on_fp_error` e os demais parâmetros são os mesmos
de [`SurfaceScenariosReader`](surface_scenarios.md).

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import CurveScenariosReader

reader = CurveScenariosReader(date(2026, 12, 23))
fatores = reader.list_factors()
ids = fatores["ID_DO_FPR"].head(3).tolist()
curvas_dia0 = reader.read_day0(ids)                     # dia 0, só esses fatores
for bloco in reader.iter_scenarios(ids[:1], days=[5]):  # todos os cenários do dia 5
    print(len(bloco))
```
