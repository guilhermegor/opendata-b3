---
nav: "Tarifação (DI, UN, VA)"
nav_order: 1
readme_order: 1
readme: |
  [`FeeDailyUnitCostReader`, `FeeUnitCostReader`, `VariableFeesReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/fee_files/) — tarifação do `DI`, `UN` e `VA` (custo unitário diário, custo unitário e informações variáveis).
---

# **Tarifação — custo unitário e informações variáveis (BVBG.044, 043 e 024)**

Três arquivos XML ISO-20022 de tarifação da Pesquisa por Pregão, publicados em
`www.b3.com.br/pesquisapregao/download`. Os três compartilham o mesmo envelope dos demais arquivos
XML da seção (ZIP, XML, escolha do _snapshot_ pelo `CreDtAndTm`, proveniência e `path_raw`).

> **Veja também:** [Visão geral da seção](index.md).

| Leitor | Arquivo | Mensagem | Periodicidade | Registro |
|--------|---------|----------|---------------|----------|
| `FeeDailyUnitCostReader` | `DI{aammdd}.zip` | `BVBG.044.01` | diária | `FeeInstrmInf` |
| `FeeUnitCostReader` | `UN{aammdd}.zip` | `BVBG.043.01` | mensal | `FeeInstrmInf` |
| `VariableFeesReader` | `VA{aammdd}.zip` | `BVBG.024.01` | mensal | `FeeInf` |

O layout oficial é a taxonomia BVBG de cada mensagem (planilhas _Custo Unitário Diário de
Tarifação_, _Custo Unitário de Tarifação_ e _Informações Variáveis de Tarifação_), conferida contra
`DI261207` (34.945 registros), `UN261201` (304) e `VA261201` (134).

## Colunas

- **`DI` e `UN`:** `RPT_DT`, `INITL_APPL_DT`, `FNL_APPL_DT` (datas), `SGMT`, `MKT`, `ASST`,
  `XPRTN_CD`, `DAY_TRAD_IND`, `TRAD_TX_TP`, `STRTGY_LEG_CD`, `BACEN_AUCTN_IND`,
  `XCHG_FEE_UNIT_COST` e `REGN_FEE_UNIT_COST` (`Decimal`, cada um com `_CCY`). O `UN` acrescenta o
  bloco de rolagem: `RLVR_INITL_DT`, `RLVR_FNL_DT`, `RLVR_XCHG_FEE_UNIT_COST` e
  `RLVR_REGN_FEE_UNIT_COST` (com `_CCY`). `RPT_DT` é a data do pregão **anterior** ao do arquivo.
- **`VA`:** `RPT_DT`, `VLDTY_FR_DT_TM`, `VLDTY_TO_DT_TM`, `SGMT`, `MKT`, `ASST`, e uma **linha larga**
  por `FeeInf` com os blocos opcionais, nulos onde o registro não os tem: cotação de outras tarifas
  (`OTHR_FEE_QTN_*`), prêmio (`PRMC_*`, com `PRMC_RDCTN_FCTR` e `PRMC_DAILY_FIN_VAL`), liquidação
  (`STTLM_*`, com `STTLM_CTRCT_VAL`) e `PHYS_DLVRY_RATE`. `ConvsIndVal` chega como texto e é lido
  como `Decimal`.

Todo valor monetário é `Decimal` (nunca `float`) e leva a moeda numa coluna `<COLUNA>_CCY`.
Booleanos e códigos preservam o texto da fonte.

## Divergências

- `STRTGY_LEG_CD` está em 87% dos registros do `DI` e fora do layout oficial; é lido como coluna
  extra.
- Os arquivos mensais só têm conteúdo no primeiro dia útil do mês. Nas demais datas a B3 devolve
  um ZIP vazio e o leitor levanta `ValueError`, em vez de devolver um _frame_ vazio.

## Exemplo

```python
from datetime import date
from opendata_b3.search_trading_session import FeeDailyUnitCostReader

df = FeeDailyUnitCostReader(date(2026, 12, 7)).read()
print(df[["ASST", "DAY_TRAD_IND", "XCHG_FEE_UNIT_COST", "XCHG_FEE_UNIT_COST_CCY"]].head())
```
