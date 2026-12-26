---
nav: Negócio a negócio de renda variável
nav_order: 26
readme_order: 31
readme: |
  [`BdiTickByTickVariableIncomeReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/tick_by_tick_variable_income/) — todos os negócios do pregão em renda variável (ações e opções sobre elas), um por linha, em blocos de tamanho limitado.
---

# **Negócio a negócio de renda variável — BDI**

Leitura do _Negócio a negócio_ do Boletim Diário, classificação _Resumo de ações_
(`TickByTickVariableIncome`): todos os negócios de um pregão, um por linha.

> **Veja também:** [Visão geral da seção BDI](index.md) · [Uso](../../usage.md) ·
> [Negócio a negócio de derivativos](tick_by_tick_derivatives.md)

---

!!! warning "O arquivo da B3 pode vir incompleto"
    Para o pregão de 23/12/2026 a B3 serve um arquivo com 3.759 negócios, todos a partir das 16:31,
    enquanto o próprio boletim conta 3.179.347 negócios no dia (medido em 26/12/2026). O arquivo é
    bem formado e não declara quantidade, então o _reader_ devolve o que a B3 envia, sem erro.

    Para conferir uma sessão, compare a quantidade de linhas lidas com `NMBR_TRADES_DAY` da linha
    `TOTAL GERAL` (o `TCKR_SYMB` vem com espaços no fim) do `BdiOperationsSummaryReader`, outro
    _reader_ (tabela `StocksOperationSummary`,
    [PR #400](https://github.com/guilhermegor/opendata-b3/pull/400)). Os dois números não são
    iguais: nos pregões de 27/11, 08/12 e 22/12 o arquivo tinha de 98,9% a 99,8% desse total. É o
    que foi medido nesses três dias, não uma regra.

## Descrição

A tabela do BDI responde HTTP 500, então a fonte é o arquivo que a B3 publica por pregão:
`https://drp.b3.com.br/rapinegocios/tickercsv/<AAAA-MM-DD>?type=2`, um ZIP com um texto separado
por `;` (preço com vírgula decimal). O leiaute é o do glossário _Negócio a negócio - Listados_
(15/05/2023) mais a 12ª coluna do arquivo, `TipoDoCanal`, que o glossário não lista.

Fora o caso acima, são milhões de linhas por pregão (3,5 a 7 milhões em 27/11, 08/12 e 22/12).
Use `iter_trades()`, que entrega blocos de até 250.000 linhas. `read()` monta o pregão inteiro em um
`DataFrame`. Medido em 22/12/2026 (3.536.548 linhas): `iter_trades()` levou 24 s com pico de
331 MiB de memória; `read()`, 24 s com pico de 1,4 GiB.

Antes do primeiro bloco o arquivo inteiro é conferido: ZIP incompleto ou danificado, texto que não é UTF-8 ou tem
byte nulo, linha com
outra quantidade de campos, última linha sem quebra ou arquivo sem negócio levantam
`ContractError`. Preço, quantidade ou data vazios ou que não convertem, e uma `DATA_REFERENCIA`
diferente do dia pedido, levantam `ContractError` quando o seu bloco é lido, e
invalidam os blocos já recebidos.

Um dia sem pregão responde HTTP 404 (`OSError`). Um pregão fora da janela que a B3 mantém responde
um corpo vazio (`ContractError`).

## Colunas

| Coluna | Tipo | Observação |
|--------|------|------------|
| `DATA_REFERENCIA` | `date` | Data de referência; é a data pedida nas quatro sessões medidas |
| `CODIGO_INSTRUMENTO` | `str` | Código do instrumento |
| `ACAO_ATUALIZACAO` | `str` | `0` = negócio novo, `2` = cancelado |
| `PRECO_NEGOCIO` | `Decimal` | Três casas |
| `QUANTIDADE_NEGOCIADA` | `Int64` | Quantidade do negócio (ver abaixo) |
| `HORA_FECHAMENTO` | `str` | `HHMMSSNNN` (UTC-3), com o zero à esquerda |
| `CODIGO_IDENTIFICADOR_NEGOCIO` | `str` | Número do negócio |
| `TIPO_SESSAO_PREGAO` | `str` | `1` = regular, `6` = _after-market_; há também `0` (ver abaixo) |
| `DATA_NEGOCIO` | `date` | Data do pregão do negócio |
| `CODIGO_PARTICIPANTE_COMPRADOR` | `str` | Vazio em raras linhas |
| `CODIGO_PARTICIPANTE_VENDEDOR` | `str` | Vazio em raras linhas |
| `TIPO_DO_CANAL` | `str` | `2` nas quatro sessões medidas; a B3 não o documenta |

## Pontos de atenção

Medidos nos pregões de 27/11, 08/12, 22/12 e 23/12/2026:

- O glossário chama `QuantidadeNegociada` de "Quantidade de negócios no dia", mas cada linha é um
  negócio e o valor é a quantidade dele.
- `TIPO_SESSAO_PREGAO` aparece como `0` em 6 linhas de 08/12; o glossário só lista `1` e `6`.
- Em 27/11, 14.701 linhas têm `DATA_NEGOCIO` anterior à `DATA_REFERENCIA`.
- Um cancelamento é uma linha com `ACAO_ATUALIZACAO` `2`; o negócio original nem sempre está no
  mesmo arquivo (em 08/12, nenhum dos dois estava). Nenhuma linha é removida.
- Código e número do negócio não são chave: em 27/11, 6.548 linhas repetem o par.

## Exemplo

```python
from datetime import date

from opendata_b3.daily_bulletin import BdiTickByTickVariableIncomeReader

reader = BdiTickByTickVariableIncomeReader(date(2026, 12, 22))
for df in reader.iter_trades():
    print(df[["CODIGO_INSTRUMENTO", "PRECO_NEGOCIO", "QUANTIDADE_NEGOCIADA"]].head())
```
