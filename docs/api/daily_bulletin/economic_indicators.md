---
nav: Indicadores econômicos
nav_order: 13
readme_order: 22
readme: |
  [`BdiEconomicIndicatorsReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/economic_indicators/) — os indicadores de mercado que a B3 usa para precificar contratos futuros e de opções (`EconomicIndicators`).
---

# **Indicadores econômicos — BDI**

Leitura dos **indicadores econômicos** de cada pregão (tabela `EconomicIndicators` da B3), publicados
no Boletim Diário do Mercado, na classificação _Indicadores e informativos_.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

São os indicadores de mercado que a B3 usa para precificar contratos futuros e de opções: cotações
de referência (dólar PTAX, paridades de moedas, fechamento de índices), taxas de juros de referência
e preços de liquidação de _commodities_. `BdiEconomicIndicatorsReader` baixa a tabela do pregão,
valida o **contrato** de colunas, aplica os **tipos declarados** — nunca a inferência do pandas — e
devolve um `DataFrame` com **uma linha por ativo e indicador**.

O _reader_ pede só a primeira página e não usa `?sort=`. Medido em seis pregões entre 17/11/2026 e
07/12/2026 (a janela do serviço, `limitDate` `D-21`): de **441 a 458 linhas** por pregão, muito
abaixo do teto de 1 000 por página; a página 2 de 04/12/2026 vem vazia. Um pregão sem dados
(feriado 20/11/2026, fim de semana 05/12/2026) devolve um `DataFrame` vazio, com as colunas do
contrato.

É um **contrato de coluna completa**: as 7 colunas da fonte são fixadas em ordem
(`bool_full_column=True`): uma coluna **ausente** vira `ContractError` na leitura; uma coluna
**acrescentada** pela B3 não gera erro e chega ao `DataFrame`, com o nome em `UPPER_SNAKE_CASE` e o
valor como a fonte enviou, sem tipo declarado. O layout é o glossário oficial _Indicadores
Econômicos (BDI)_ (30/11/2023), conferido contra respostas **ao vivo**.

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `RPT_DT` | `date` | Data do pregão. **Não consta do glossário** (ver abaixo). |
| `ASST` | `str` | Ativo: mercadoria associada ao contrato (`DOL`, `BGI`, `DI1`…); `TckrSymb` na fonte. |
| `ASST_DESC` | `str` | Descrição do contrato. |
| `SGMT` | `str` | Segmento do ativo. |
| `INDC_SYMB` | `str` | Código identificador do indicador econômico. |
| `INDC_DESC` | `str` | Descrição do indicador. |
| `INDX_VAL` | `Decimal` | Valor do indicador, exato, na escala da fonte (até oito casas). |

!!! warning "O glossário não lista a coluna de data"
    O glossário descreve seis colunas (_Ativo_ a _Valor_) de um arquivo CSV cuja data está no nome.
    A API envia as mesmas seis, na mesma ordem, **precedidas de `RptDt`** (_Data_). O _reader_ a
    mantém, pois é ela que diz a que pregão cada linha pertence.

!!! warning "A API publica o ativo como `TckrSymb`"
    O campo da API que traz o _Ativo_ chama-se `TckrSymb`, mas o conteúdo é o código da mercadoria
    (`DOL`, `BGI`), não o _ticker_ de um instrumento. Publicá-lo assim criaria uma coluna
    `TCKR_SYMB` que, no resto da biblioteca, guarda tickers, e quem juntasse por ela não casaria
    nada, sem erro algum. O _reader_ renomeia o campo para `ASST`, o mesmo nome que
    [`historical_exchange`](historical_exchange.md) usa para o ativo.

### O que vale em todos os pregões lidos

Seis pregões (17/11, 23/11, 27/11, 01/12, 04/12 e 07/12/2026), 2 666 linhas ao todo:

- **Nenhuma coluna é nula**, e nenhuma traz `""` nem `"-"`.
- Cada pregão tem uma única data, igual à pedida, e a linha tem sempre as sete posições (nenhuma
  linha mais larga que o cabeçalho).
- `INDX_VAL` nunca é negativo nem zero. A fonte o envia ora inteiro (`1621`), ora com casas
  (`0.3265252`, até oito); os dois viram `Decimal` exato.
- A tabela vem ordenada pelo ativo.
- São 64 ativos em todo pregão lido, mas a lista de indicadores varia um pouco: de 292 a 309
  códigos distintos por pregão.

### Irregularidades da fonte, mantidas como vêm

Presentes em **todos** os seis pregões lidos; o _reader_ não as corrige:

- **O par ativo + código do indicador não é único.** Três combinações aparecem duas vezes, com o
  mesmo valor e descrições diferentes: `BGI`/`BGILIQ` ("Média das últimas cinco cotações" e
  "Liquidação"), `CCM`/`CNILIQ` e `ETH`/`ALPPHLIQ`. Para identificar uma linha, use também
  `INDC_DESC`.
- **Um mesmo ativo escreve o segmento de duas formas:** `DI1` aparece em `Taxa de Juros` e em
  `Taxas de Juros`. Entre ativos diferentes, há ainda `Indices` e `Índices`. Agrupar por `SGMT`
  exige normalizar antes.
- **`INDC_DESC` tem espaço no fim** em "Cotação Ptax 800 de venda ". O texto vai como a fonte
  envia.
- O mesmo indicador (por exemplo `RTDOLD1`) aparece para dezenas de ativos, com descrições
  diferentes conforme o ativo.

O glossário não define tipos. A fonte envia a data como texto ISO e o valor como número JSON; o
valor é lido como `Decimal` (nunca `float`), pois a leitura do JSON já usa `Decimal`.

---

## Exemplos

### Ler um pregão

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiEconomicIndicatorsReader

df = BdiEconomicIndicatorsReader(date(2026, 12, 4)).read()
print(df[["RPT_DT", "ASST", "INDC_SYMB", "INDC_DESC", "INDX_VAL"]])
```

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Só há dados dentro da janela do serviço (os últimos 21 dias); para um feriado ou
fim de semana o resultado é um `DataFrame` vazio.

### Manter o artefato bruto (camada _bronze_)

```python
from pathlib import Path

df = BdiEconomicIndicatorsReader(date(2026, 12, 4), path_raw=Path("/data/bronze/b3")).read()

# A proveniência viaja junto com os dados — nenhum repositório de metadados separado é necessário.
print(df[["source_key", "content_hash", "updated_at"]].iloc[0])
```
