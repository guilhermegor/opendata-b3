---
nav: Negócio a negócio de derivativos
nav_order: 27
readme_order: 29
readme: |
  [`BdiTickByTickDerivativesReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/tick_by_tick_derivatives/) — todos os negócios do pregão em derivativos de bolsa, um por linha, em blocos de tamanho limitado.
---

# **Negócio a negócio de derivativos — BDI**

Leitura do _Negócio a negócio_ do Boletim Diário, classificação _Derivativos de bolsa_
(`TickByTickDerivatives`): todos os negócios de um pregão, um por linha.

> **Veja também:** [Visão geral da seção BDI](index.md) · [Uso](../../usage.md) ·
> [Negócio a negócio de renda variável](tick_by_tick_variable_income.md)

---

## Descrição

A tabela do BDI responde HTTP 500, então a fonte é o arquivo que a B3 publica por pregão:
`https://drp.b3.com.br/rapinegocios/tickercsv/<AAAA-MM-DD>?type=1`, um ZIP com um texto separado
por `;` (preço com vírgula decimal). O leiaute é o do glossário _Negócio a negócio - Listados_
(15/05/2023) mais a 12ª coluna do arquivo, `TipoDoCanal`, que o glossário não lista.

São milhões de linhas por pregão (de 4,7 a 10,1 milhões nos pregões de 27/11, 08/12, 22/12 e
23/12/2026). Use `iter_trades()`, que entrega blocos de até 250.000 linhas. `read()` monta o pregão
inteiro em um `DataFrame`. Medido em 22/12/2026 (6.656.391 linhas): `iter_trades()` levou 42 s com
pico de 338 MiB de memória; `read()`, 45 s com pico de 2,7 GiB.

Antes do primeiro bloco o arquivo inteiro é conferido: ZIP incompleto ou danificado, texto que não é UTF-8 ou tem
byte nulo, linha com
outra quantidade de campos, última linha sem quebra ou arquivo sem negócio levantam
`ContractError`. Preço, quantidade ou data vazios ou que não convertem, e uma `DATA_REFERENCIA`
diferente do dia pedido, levantam `ContractError` quando o seu bloco é lido, e
invalidam os blocos já recebidos. O arquivo não declara a quantidade de linhas: um negócio que a B3
deixe de fora de um arquivo bem formado não é detectável.

Um dia sem pregão responde HTTP 404 (`OSError`). Um pregão fora da janela que a B3 mantém responde
um corpo vazio (`ContractError`).

## Colunas

| Coluna | Tipo | Observação |
|--------|------|------------|
| `DATA_REFERENCIA` | `date` | Data de referência; é a data pedida nas quatro sessões medidas |
| `CODIGO_INSTRUMENTO` | `str` | Código do instrumento |
| `ACAO_ATUALIZACAO` | `str` | `0` = negócio novo, `2` = cancelado |
| `PRECO_NEGOCIO` | `Decimal` | Três casas; pode ser negativo |
| `QUANTIDADE_NEGOCIADA` | `Int64` | Quantidade do negócio (ver abaixo) |
| `HORA_FECHAMENTO` | `str` | `HHMMSSNNN` (UTC-3), com o zero à esquerda |
| `CODIGO_IDENTIFICADOR_NEGOCIO` | `str` | Número do negócio |
| `TIPO_SESSAO_PREGAO` | `str` | `1` = regular, `6` = _after-market_ (glossário) |
| `DATA_NEGOCIO` | `date` | Data do pregão do negócio |
| `CODIGO_PARTICIPANTE_COMPRADOR` | `str` | Vazio em parte das linhas |
| `CODIGO_PARTICIPANTE_VENDEDOR` | `str` | Vazio em parte das linhas |
| `TIPO_DO_CANAL` | `str` | `1` nas quatro sessões medidas; a B3 não o documenta |

## Pontos de atenção

Medidos nos pregões de 27/11, 08/12, 22/12 e 23/12/2026:

- O glossário chama `QuantidadeNegociada` de "Quantidade de negócios no dia", mas cada linha é um
  negócio e o valor é a quantidade dele.
- `DATA_NEGOCIO` difere de `DATA_REFERENCIA` em parte das linhas: há negócios do pregão seguinte nas
  quatro sessões e, em 27/11, também de pregões anteriores.
- Um cancelamento é uma linha com `ACAO_ATUALIZACAO` `2`; o negócio original nem sempre está no
  mesmo arquivo (em 08/12, nenhum dos dois estava). Nenhuma linha é removida.
- O glossário diz que os derivativos agropecuários são anônimos. Há participante vazio também fora
  deles (por exemplo nos códigos `DII`), às vezes só de um lado; em 08/12 não houve linha vazia.
- Nenhuma combinação de colunas é chave: em 27/11, 31 linhas repetem código, número, data do
  negócio e ação.

## Exemplo

```python
from datetime import date

from opendata_b3.daily_bulletin import BdiTickByTickDerivativesReader

reader = BdiTickByTickDerivativesReader(date(2026, 12, 22))
for df in reader.iter_trades():
    print(df[["CODIGO_INSTRUMENTO", "PRECO_NEGOCIO", "QUANTIDADE_NEGOCIADA"]].head())
```
