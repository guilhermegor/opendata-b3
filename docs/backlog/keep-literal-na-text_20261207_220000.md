# #289 — texto literal `NA`/`null` sobrevive à leitura de CSV e Excel

Branch: `fix/289-keep-literal-na-text`. Closes #289.

## Checklist

- [x] Teste que reproduz o defeito (falha sem a correção, passa com ela), CSV e Excel
- [x] `_read_raw`: `keep_default_na=False, na_values=[""]` nas três chamadas pandas (2 CSV, 1 Excel)
- [x] Docstring de `read_table` diz quais valores viram ausentes
- [x] Auditoria de todos os chamadores de `read_table`/`_read_raw`
- [x] Suíte (953), ruff e mypy verdes

## O defeito

O pandas, mesmo com `dtype="str"`, converte `NA`, `N/A`, `null`, `None`, `NaN` em ausente.
Códigos, tickers e nomes da B3 podem ser qualquer um desses textos. Agora só o campo vazio é
ausente.

## Auditoria dos chamadores

- **BDI (JSON)**: não passa por CSV nem por `_read_raw`; `json.loads` + `DataFrame` em memória.
  Sem efeito.
- **Pregão em texto (`_base_pregao_text_reader`)**: o CSV derivado é escrito com `csv.writer`
  a partir do texto bruto; nunca grava `None`/`NaN`/`<NA>`. Sem efeito.
- **Pregão CSV/Excel (`_base_pregao_reader`)**: nenhum contrato declara marcador; sem
  dependência encontrada.
- **`instruments_layout_meta` (Excel)**: lê a aba `InstrumentsConsolidatedFile` do arquivo real;
  ela não contém nenhum marcador (as abas com `N/A` são outras). `COLUMN_ORDER` (`Int64`) só
  recebe números ou vazio.
- **XML**: não usa pandas read; sem efeito.
- **JSON em `_read_raw`**: fora do escopo (a issue cita só CSV e Excel); mantém o tratamento do
  pandas.

## Risco residual

Uma coluna tipada não textual (`Decimal`, data, `Int64`) que receba o texto `N/A` deixa de virar
ausente e passa a falhar na conversão, de forma explícita. Nenhum leitor atual recebe isso.
`apply_dtypes` já trata `nan`/`none`/`<na>` como ausente em `Decimal` e data.
