# **Grupos de instrumentos padronizados**

Leitura do arquivo diário de **mapeamento de grupos de instrumentos padronizados** da Pesquisa por
Pregão (`MP{aammdd}.zip`), publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`MappingStandardizedInstrumentGroupsReader` baixa o `MP{aammdd}.zip`, que contém outro ZIP com o
`MapeamentoGruposInstrumentosPadronizados.txt`: um arquivo separado por `;`, **sem linha de
cabeçalho de colunas**. A primeira linha é o registro de cabeçalho (`01;dd/mm/aaaa`) e as demais são
registros `02`, um por combinação de grupo de instrumentos e qualificador.

O documento de layout da B3 descreve **nove** campos; o arquivo real tem **onze**. As colunas
abaixo seguem a ordem do arquivo.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DT_REF` | Data do registro de cabeçalho (`dd/mm/aaaa`), repetida em toda linha | `datetime.date` |
| `RCRD_TP` | Tipo do registro (fixo `02`) | texto |
| `INSTRM_GRP_ID` | ID do grupo de instrumentos | `Int64` |
| `RISK_FRMLA_ID` | ID da fórmula de risco | `Int64` |
| `FPR_ID` | ID do FPR | `Int64` |
| `QLFR_ID` | ID do qualificador | `Int64` |
| `QLFR_DESC` | Descrição do qualificador | texto |
| `MATRTY_INTRVL_START_DT` | Data de início do intervalo de vencimentos | `datetime.date` anulável |
| `MATRTY_INTRVL_END_DT` | Data final do intervalo de vencimentos | `datetime.date` anulável |
| `INDPNDT_FPR_INDCTR` | Indicador de FPR independente (0 ou 1) | `Int64` |
| `UNDOC_1` | **Não documentado pela B3** | `Int64` |
| `UNDOC_2` | **Não documentado pela B3** | `Int64` |

Nenhuma coluna é decimal. As datas do intervalo vêm em `dd/mm/aaaa` e são lidas dia primeiro.

### Campos não documentados

A B3 não documenta os dois últimos campos do registro `02`. O _reader_ os devolve **crus**, como
inteiros, em `UNDOC_1` e `UNDOC_2`, sem renomear nem reinterpretar. Os nomes são provisórios.

Abaixo está uma **inferência** a partir dos dados, não um fato confirmado pela B3. Foram lidos 22
pregões (15 de 2026 com 11 campos, de 05/01/2026 a 04/12/2026, e os 7 de 2025 com 9 campos
listados abaixo), perfilando as duas colunas:

- **Forma:** ambos são inteiros pequenos, nunca vazios. `UNDOC_1` assume `0`, `1` e `2`;
  `UNDOC_2` assume `0` a `5`.
- **`UNDOC_1 = 1` coincide exatamente com `INDPNDT_FPR_INDCTR = 1`** nos registros de 11 campos.
  Só aparece nas fórmulas `90` (valor à vista) e `10` (curva _forward_ de preços).
- **`UNDOC_1 = 2` é novo:** aparece só nas fórmulas `61` e `10`, com os qualificadores
  _Ativo-objeto_, _Taxa de Juros_, _Volatilidade_ e _Curva Forward de Preços_.
- **`UNDOC_2` só é diferente de zero quando `UNDOC_1 = 2`**, e vale então de `1` a `5`. Cada valor
  agrupa conjuntos de FPR parecidos entre vários grupos de instrumentos (o `UNDOC_2` é constante
  dentro de um mesmo grupo).
- Nenhum dos dois parece data, identificador único ou código de texto; a cardinalidade é mínima.

Leitura provável, de **baixa confiança**: `UNDOC_1` seria uma classificação do tratamento do FPR
(`0` padrão, `1` independente, `2` composto ou vinculado) e `UNDOC_2` um índice de conjunto
dentro da classe `2`. Como a evidência não fecha o significado, os nomes `UNDOC_1` e `UNDOC_2`
foram mantidos.

### Diferenças entre o documento e o arquivo real

- O arquivo tem 11 campos desde 05/01/2026. Os pregões de 02/01, 02/06, 01/08, 02/09, 02/10,
  03/11 e 01/12/2025 têm 9 campos (conferido em 01/12/2025) e **são lidos**: `UNDOC_1` e
  `UNDOC_2` vêm nulos (`Int64`), com as mesmas colunas e a mesma ordem. Só 9 ou 11 campos são
  aceitos; qualquer outra largura levanta `ValueError`.
- `MATRTY_INTRVL_START_DT` e `MATRTY_INTRVL_END_DT` vêm vazios na grande maioria dos registros.
- `RCRD_TP` é constante (`02`) no arquivo observado.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import MappingStandardizedInstrumentGroupsReader

df = MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
