---
nav: "Tarifas de renda variável (TX)"
nav_order: 1
readme_order: 1
readme: |
  [`EquitiesFeePublicInformationReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/equities_fee_public_information/) — tarifas públicas de renda variável do `TX` (BVBG.072, mensal).
---

# **Tarifas públicas de renda variável (BVBG.072)**

`EquitiesFeePublicInformationReader` lê o `TX{aammdd}.zip` da Pesquisa por Pregão: XML ISO-20022
dentro de um ZIP duplo, com as tarifas por grupo de mercado, _day trade_, tipo de taxa, faixa de
volume e categoria do cliente.

> **Veja também:** [Visão geral da seção](index.md) · [Tarifação (DI, UN, VA)](fee_files.md).

## Fonte do layout

- O catálogo oficial (_Catálogo de Mensagens Tarifação_ v2.16, de 14/02/2025) **existe**, mas está
  atrás do login do portal B3 Clientes e **não foi lido**.
- Os nomes das colunas vêm das _tags_ dos arquivos reais.
- A página de download da B3 chama o arquivo de `BVBG.072.01`; desde 2025-08 o arquivo servido é o
  `BVBG.072.02`.

## Meses conferidos

O primeiro dia útil de cada mês de 2023-01 a 2026-12 (48 arquivos):

| Mensagem | Meses | Linhas em cada arquivo conferido pelo leitor |
|----------|-------|----------------------------------------------|
| `bvmf.181.01` (`BVBG.072.01`) | 2023-01 a 2025-07 (31) | 80 em `TX250701` |
| `bvmf.181.02` (`BVBG.072.02`) | 2025-08 a 2026-12 (17) | 47 em `TX261201` |

O arquivo é **mensal**. Nas demais datas a B3 devolve um ZIP vazio de 22 bytes e o leitor levanta
`ValueError`, em vez de devolver um _frame_ vazio.

## Colunas

- **Relatório:** `FRQCY`, `RPT_NB`, `RPT_DT`, `VLDTY_FR_DT`, `VLDTY_TO_DT` e `MSG_DEF_IDR` (a
  mensagem de origem, `bvmf.181.01` ou `bvmf.181.02`).
- **Chaves:** `FEE_GRP_MKT`, `DAY_TRAD_IND` (`false` normal, `true` _day trade_), `FEE_TP`,
  `CLNT_CTGY`.
- **Valores (`Decimal`, cada um com `_CCY`):** `TIER_INITL_VAL`, `TIER_FNL_VAL`, `FEE_COST_VAL`.
  A faixa mais alta termina em `999999999999.00`.
- **Nulos:** no `TX261201`, faixas e `CLNT_CTGY` só existem nas 30 linhas do grupo `2`; as outras 17
  são nulas.
- **`072.01`:** um preço que vale para as categorias 1 e 2 vira duas linhas.

## Colunas inferidas

`INFERRED_FEE_GRP_MKT_NM` e `INFERRED_FEE_TP_NM` **não estão no arquivo**. Os códigos foram casados
com a apresentação pública da B3 _Nova Tarifação de Equities_ (PDF de 2025-07-01, lâmina do
`BVBG.072.02`):

| `FEE_GRP_MKT` | Nome | | `FEE_TP` | Nome |
|---|---|---|---|---|
| `1` | Vista, fracionário, exercício de opções, ETF de renda fixa e leilão tipos 50 e 54 | | `1` | Taxa de negociação |
| `2` | Opções sobre ações | | `2` | Taxa de liquidação |
| `9` | Leilão de abertura e fechamento | | `3` | Taxa de registro |
| `10` | Exercício de opção de índice | | `7` | CCP |
| `12` | Blocos | | `8` | TTA |

- A apresentação descreve só a `bvmf.181.02`; nas linhas `072.01` as duas colunas são nulas.
- `CLNT_CTGY` não tem lista pública de códigos e fica com o código da fonte.
- Conferência de valores, contra a
  [tabela pública de tarifas](https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/listados-a-vista-e-derivativos/renda-variavel/)
  (consultada em 2026-12-26): no grupo `1`, não _day trade_, `TX261201` traz 0,005% (`1`), 0,0224%
  (`7`) e 0,0026% (`8`), iguais à primeira faixa de negociação, CCP e TTA.

## Exemplo

```python
from datetime import date
from opendata_b3.search_trading_session import EquitiesFeePublicInformationReader

df = EquitiesFeePublicInformationReader(date(2026, 12, 1)).read()
print(df[["FEE_GRP_MKT", "DAY_TRAD_IND", "FEE_TP", "FEE_COST_VAL"]].head())
```

