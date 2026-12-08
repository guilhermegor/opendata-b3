# **Agrupamento de instrumentos padronizados**

Leitura do arquivo diário **agrupamento de instrumentos padronizados** da Pesquisa por Pregão (`AI{aammdd}.zip`),
publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`StandardizedInstrumentGroupsReader` baixa o `AI{aammdd}.zip`, que contém outro ZIP com o `AgrupamentoInstrumentosPadronizados.txt`: um arquivo
separado por `;`, **sem linha de cabeçalho de colunas**. A primeira linha é o registro de
cabeçalho (`01;dd/mm/aaaa`) e as demais são registros `02`.

O layout vem de `AgrupamentodeInstrumentosPadronizados-Atualizado2.xlsx` (aba `AGRUP INSTRUMENTOS PADRONIZADOS`), conferido contra arquivos reais de cinco sessões
entre 28/11/2025 e 07/12/2026.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DT_REF` | Data do registro de cabeçalho, repetida em toda linha | `datetime.date` |
| `RCRD_TP` | Tipo do registro (fixo `02`) | texto |
| `INSTRM_GRP_ID` | ID do grupo de instrumentos | `Int64` |
| `CHMBR_ID` | Câmara (`BVMF`) | texto |
| `INSTRM_ID` | Identificação do instrumento | texto |
| `INSTRM_ORIGIN` | Origem do instrumento (`8`) | texto |

### Diferenças entre o documento e o arquivo real

- Não é o `MP` (`MappingStandardizedInstrumentGroupsReader`): este arquivo só liga instrumento a grupo.
- O arquivo tem de 100 a 190 mil linhas por sessão.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import StandardizedInstrumentGroupsReader

df = StandardizedInstrumentGroupsReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
