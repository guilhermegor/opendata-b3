# **Derivativos — prêmio de referência de opções**

Leitura do arquivo `PE{aammdd}.ex_` da Pesquisa por Pregão: o prêmio teórico de cada opção
autorizada à negociação, uma linha por opção.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

---

## Descrição

`DerivativesMarketOptionReferencePremiumReader` baixa o arquivo do pregão de `date_ref` e devolve
um `DataFrame` tipado e com proveniência. Os nomes das colunas seguem os rótulos do documento da B3
`Premio.xls` ("Layout Mercado de Derivativos - Prêmio de Referência para Opções",
`PS/PR/D105/0199`), em português.

O download é um ZIP com um `.ex_`, um executável autoextraível cujo final é outro ZIP com o texto.
O _reader_ abre o `.ex_` como ZIP em memória e **nunca o executa**.

| Coluna | Tipo | Campo do documento |
|---|---|---|
| `DATA_REFERENCIA` | `date` | Data de Referência (vem da primeira linha do arquivo) |
| `SERIE_OPCOES` | `string` | Série (Opções) |
| `INDICADOR_TIPO_OPCAO` | `string` | Indicador de Tipo de Opção (`C` compra, `V` venda) |
| `TIPO_OPCAO` | `string` | Tipo de Opção (`A` americana, `E` europeia) |
| `DATA_VENCIMENTO_CONTRATO` | `date` | Data de Vencimento do Contrato |
| `PRECO_EXERCICIO_OPCOES` | `Decimal` | Preço de Exercício (Opções) |
| `PRECO_REFERENCIA_OPCAO` | `Decimal` | Preço de Referência da Opção |
| `INFERIDO_VOLATILIDADE` | `Decimal` | **Não consta do layout da B3** (inferido) |

## Divergências entre o documento e o arquivo real

Conferido com `PE261204` (63.678 opções, 04/12/2026). O arquivo **não** segue o registro de 68
caracteres de largura fixa do documento:

- É delimitado por `;`, sem cabeçalho; a primeira linha traz só a data de referência (`AAAAMMDD`).
- Cada linha tem sete campos: série, indicador, tipo, vencimento, exercício, prêmio e um sétimo.
- Ausentes no arquivo: identificação, complemento e tipo de registro, código da mercadoria, tipo de
  mercado e número de casas decimais (os preços já vêm com ponto decimal).
- A série traz o código completo da opção (`A1MDA315`), não os 4 caracteres do documento.
- O sétimo campo não está em nenhum layout da B3. Os valores são não negativos, com 11 casas, de 0,0
  a 182,4, e metade dos zeros está em opções com prêmio de 0,01 (o piso). A ordem de grandeza é a de
  uma volatilidade anualizada em percentual, o que **não foi confirmado**; por isso o prefixo
  `INFERIDO_`.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import DerivativesMarketOptionReferencePremiumReader

df = DerivativesMarketOptionReferencePremiumReader(date_ref=date(2026, 12, 4)).read()
print(df[["SERIE_OPCOES", "PRECO_EXERCICIO_OPCOES", "PRECO_REFERENCIA_OPCAO"]].head())
```
