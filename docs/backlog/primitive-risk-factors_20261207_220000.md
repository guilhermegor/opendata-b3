# #84 — Fatores primitivos de risco

Branch: `feat/84-primitive-risk-factors`.

## Checklist

- [x] Base `_base_pregao_text_reader` para arquivos `.txt` sem cabeçalho de colunas
- [x] Contrato `PRIMITIVE_RISK_FACTORS` e `PrimitiveRiskFactorsReader`
- [x] Página `docs/api/search_trading_session/primitive_risk_factors.md`
- [x] Testes unitários com excerto do arquivo real de 04/12/2026
- [x] Registro nos arquivos compartilhados

## Decisões

- Documento de layout: `FatoresPrimitivosdeRisco-Atualizado2.xlsx` (sem data), confirmado pelo
  dono.
- O _seam_ `read_table` só lê sem cabeçalho em `.csv` e com `list_columns`, que a base
  `_BasePregaoReader` não repassa. A nova base grava um `.csv` com cabeçalho gerado e deixa os dois
  intactos.
- A data do registro `01` entra como coluna `DT_REF`, lida com `dd/mm/aaaa`, pois o `to_datetime`
  padrão leria o dia como mês.
- Divergências entre documento e arquivo (grupo vazio, base `0`) ficam descritas na página.
