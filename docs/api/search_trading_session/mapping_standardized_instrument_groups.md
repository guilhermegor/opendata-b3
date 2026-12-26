---
nav: Grupos de instrumentos padronizados
nav_order: 39
readme_order: 39
readme: |
  [`MappingStandardizedInstrumentGroupsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/mapping_standardized_instrument_groups/) — mapeamento dos grupos de instrumentos padronizados para fórmulas de risco e FPR (`MP{aammdd}.zip`).
---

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
| `DATA` | Data do registro de cabeçalho (`dd/mm/aaaa`), repetida em toda linha | `datetime.date` |
| `TIPO` | Tipo do registro (fixo `02`) | texto |
| `ID_DO_GRUPO_DE_INSTRUMENTOS` | ID do grupo de instrumentos | `Int64` |
| `ID_DA_FORMULA_DE_RISCO` | ID da fórmula de risco | `Int64` |
| `ID_DO_FPR` | ID do FPR | `Int64` |
| `ID_DO_QUALIFICADOR` | ID do qualificador | `Int64` |
| `DESCRICAO_DO_QUALIFICADOR` | Descrição do qualificador | texto |
| `DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS` | Data de início do intervalo de vencimentos | `datetime.date` anulável |
| `DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS` | Data final do intervalo de vencimentos | `datetime.date` anulável |
| `INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO` | Indicador de FPR independente (0 ou 1) | `Int64` |
| `INFERIDO_CLASSE_TRATAMENTO_FPR` | **Fora do layout da B3** (nome inferido dos dados) | `Int64` anulável |
| `INFERIDO_ID_CONJUNTO_FPR` | **Fora do layout da B3** (nome inferido dos dados) | `Int64` anulável |

Nenhuma coluna é decimal. As datas do intervalo vêm em `dd/mm/aaaa` e são lidas dia primeiro.

### Colunas inferidas (fora do layout da B3)

O layout da B3 não traz os dois últimos campos do registro `02`. O _reader_ os devolve **crus**,
como inteiros, em `INFERIDO_CLASSE_TRATAMENTO_FPR` e `INFERIDO_ID_CONJUNTO_FPR`; os **nomes** foram
inferidos dos dados (prefixo `INFERIDO_`) e **não** vêm da B3. Nos arquivos de 9 campos ficam nulos.

Evidência: 53.379 registros de 5 pregões de 2026 (05/01, 02/03, 01/06, 01/10 e 04/12), todos
com 11 campos.

- **`INFERIDO_CLASSE_TRATAMENTO_FPR`** assume `0` (50.172 registros), `1` (3.118) e `2` (89).
  O valor `1` coincide exatamente com `INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO = 1` (3.118 de 3.118, sem exceção).
  O valor `2` só ocorre com `INDICADOR_FPR_INDEPENDENTE_MODELO_GENERICO = 0`, nas fórmulas `61` e `10` e nos qualificadores
  _Ativo-objeto_, _Taxa de Juros_, _Volatilidade_ e _Curva Forward de Preços_. Leitura: classe
  de tratamento do FPR (`0` padrão, `1` independente, `2` outra forma de vínculo).
- **`INFERIDO_ID_CONJUNTO_FPR`** é `0` em todos os registros em que a classe não é `2`; quando é `2`,
  vale de `1` a `5` (40, 19, 14, 8 e 8 registros para `2`, `1`, `5`, `3` e `4`), sempre nos mesmos
  qualificadores. Leitura: índice de conjunto dentro da classe `2`.
- Nenhum dos dois parece data, identificador único ou texto; a cardinalidade é mínima.

A confiança é **baixa**: a evidência é estrutural e não fecha o significado, então os nomes podem
mudar se a B3 passar a documentar os campos.

### Diferenças entre o documento e o arquivo real

- O arquivo tem 11 campos desde 05/01/2026. Os pregões de 02/01, 02/06, 01/08, 02/09, 02/10,
  03/11 e 01/12/2025 têm 9 campos (conferido em 01/12/2025) e **são lidos**: `INFERIDO_CLASSE_TRATAMENTO_FPR` e
  `INFERIDO_ID_CONJUNTO_FPR` vêm nulos (`Int64`), com as mesmas colunas e a mesma ordem. Só 9 ou 11 campos são
  aceitos; qualquer outra largura levanta `ValueError`.
- `DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS` e `DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS` vêm vazios na grande maioria dos registros.
- `TIPO` é constante (`02`) no arquivo observado.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import MappingStandardizedInstrumentGroupsReader

df = MappingStandardizedInstrumentGroupsReader(date(2026, 12, 4)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
