---
nav: "Derivativos — Swap cambial"
nav_order: 41
readme_order: 41
readme: |
  [`DerivativesMarketDollarSwapReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_dollar_swap/) — marcação a mercado de cada série do swap cambial (`MM{aammdd}.ex_`, largura fixa).
---

# **Derivativos — swap cambial (mark to market)**

Leitura do arquivo `MM{aammdd}.ex_` da Pesquisa por Pregão: a marcação a mercado de cada série do
swap cambial (IDxUS), uma linha por série.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`DerivativesMarketDollarSwapReader` baixa o arquivo do pregão de `date_ref` e devolve um
`DataFrame` tipado e com proveniência. O layout vem do documento da B3 `Market.xls` ("Mercado de
Derivativos - Swap Cambial - Mark to Market", referência `PS/RP/E025/0199`), publicado em "Layout
dos arquivos". Os nomes das colunas são os rótulos do próprio documento, em maiúsculas, sem acento
e com `_` entre as palavras.

O download é um ZIP com um `.ex_`, um executável autoextraível cujo final é outro ZIP com o texto
`Market.txt`. O _reader_ abre o `.ex_` como ZIP em memória e **nunca o executa**. Cada registro tem
113 caracteres, sem delimitador e sem cabeçalho, em Latin-1.

| Coluna | Tipo | Campo do documento |
|---|---|---|
| `IDENTIFICACAO_DA_TRANSACAO` | `string` | Identificação da transação (sequência, com zeros à esquerda) |
| `COMPLEMENTO_DA_TRANSACAO` | `string` | Complemento da transação (fixo `001`) |
| `TIPO_DE_REGISTRO` | `string` | Tipo de registro (`01`) |
| `DATA_DE_GERACAO_DO_ARQUIVO` | `date` | Data de geração do arquivo |
| `REFERENCIA` | `string` | Referência (`0` em todos os arquivos conferidos) |
| `CODIGO_DO_PRODUTO` | `string` | Código do produto (`SCC` até 2016, `SCS` depois) |
| `SERIE` | `string` | Série (letra do mês de vencimento, dígito do ano e dia do mês do vencimento, como `F704` = 04/01/2027) |
| `INDICADOR_DE_AJUSTE_PERIODICO` | `string` | Indicador de ajuste periódico (`S`/`N`) |
| `DATA_DE_VENCIMENTO` | `date` | Data de vencimento |
| `PRAZO_EM_DIAS_CORRIDOS` | `Int64` | Prazo em dias corridos |
| `TAXA_DE_MERCADO` | `Decimal` | Taxa de mercado, já com o sinal, 7 casas decimais |
| `FATOR_DE_DESCONTO` | `Decimal` | Fator de desconto, 15 casas decimais |
| `VALOR_DE_MERCADO` | `Decimal` | Valor de mercado, 7 casas decimais |
| `FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA` | `Decimal` | Fator de desconto/taxa operacional básica, 15 casas decimais |

A taxa de mercado vem em dois campos: o sinal (`+`/`-`) e 12 dígitos com **7 casas decimais
implícitas**. O _reader_ junta os dois em um `Decimal` exato (`-000116810000` vira `-11.6810000`),
e a coluna do sinal (`Sinal da taxa de mercado`) não é emitida. Os demais valores também têm casas
implícitas, aplicadas sobre o texto, sem passar por `float`.

---

## Conferência com arquivos reais

Nove sessões entre 2008 e 2026 (03/11/2008, 04/01/2010, 03/01/2012, 02/05/2017, 03/02/2020,
01/03/2023, 02/06/2025, 04/12/2026 e 07/12/2026) trazem todos os registros com 113 caracteres, cada
campo nas posições do documento e nenhuma coluna toda nula. O arquivo tem de 4 a 13 registros por
sessão (5 em dezembro de 2026).

Duas observações sobre os valores, sem efeito na leitura:

- O documento dá `1` como observação de **Referência**; os arquivos trazem `0` em todos os registros
  conferidos.
- O último campo (fator de desconto/taxa operacional básica) está preenchido nos arquivos de 2008 a
  2017 e vale zero nos de 2020 em diante. Continua um `Decimal`, nunca nulo.

A tabela `DerivativesMtM` do Boletim Diário traz os mesmos números da sessão, com três campos a
menos: Referência, indicador de ajuste periódico e fator de desconto/taxa operacional básica.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import DerivativesMarketDollarSwapReader

df = DerivativesMarketDollarSwapReader(date_ref=date(2026, 12, 4)).read()
print(df[["SERIE", "DATA_DE_VENCIMENTO", "TAXA_DE_MERCADO", "VALOR_DE_MERCADO"]])
```
