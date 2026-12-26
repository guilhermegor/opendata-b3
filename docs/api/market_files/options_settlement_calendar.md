---
nav: Calendário de vencimentos de opções
nav_order: 1
---

# **Calendário de vencimentos de opções**

Leitura da página _Calendário de vencimentos de opções sobre ações e índices_ da B3 (PUMA Trading
System > Calendário de negociação > Vencimentos).

> **Veja também:** [Visão geral da seção](index.md)

---

## Descrição

`OptionsSettlementCalendarReader` devolve **uma linha por vencimento**, de todos os anos que a
página publica (2026 e 2027 em 08/12/2026, em abas por ano). A página já traz a data completa; o
_reader_ não reconstrói ano nem data. A B3 não publica documento de layout: o cabeçalho da página
é o contrato, e a leitura falha com `ContractError` se ele mudar. A página não tem data de
referência; o `updated_at` da proveniência é o momento da coleta.

## Colunas

Os nomes são os rótulos do cabeçalho da página, em `UPPER_SNAKE`.

| Coluna | Tipo | Rótulo da B3 |
|--------|------|--------------|
| `MES` | `str` | Mês (nome do mês, ex.: `Janeiro`) |
| `DIA` | `date` | Dia (publicado como `dd/mm/yyyy`) |
| `DETALHE` | `str` | Detalhe: `Vencimento de opções sobre ações`, `... sobre Ibovespa` ou `... sobre Índice Brasil-50` |

## Exemplo

```python
from opendata_b3.market_files import OptionsSettlementCalendarReader

df = OptionsSettlementCalendarReader().read()
print(df[["DIA", "DETALHE"]].head())
```
