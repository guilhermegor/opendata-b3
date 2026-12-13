---
nav: "Derivativos — Fatores de ponderação"
nav_order: 40
readme_order: 40
readme: |
  [`DerivativesMarketConsiderationFactorsReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/derivatives_market_consideration_factors/) — fatores de ponderação por fator de risco e instrumento (`GL{aammdd}.zip`, largura fixa; a B3 não atualiza mais este arquivo).
---

# **Derivativos — fatores de ponderação**

Leitura do arquivo `GL{aammdd}.zip` (`GTSLine.txt`) da Pesquisa por Pregão: os fatores de
ponderação por fator de risco e instrumento, usados no GTSLine.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md).

!!! warning "A B3 não atualiza mais este arquivo"
    O último pregão com conteúdo é **05/02/2026**. Todos os downloads posteriores (e todos
    anteriores a fevereiro de 2017) devolvem um ZIP vazio de 22 bytes, e o _reader_ levanta
    `ValueError` nesse caso. A cada chamada, `read()` registra um _warning_ no _log_ avisando que
    a fonte não é mais atualizada; o aviso some quando a B3 voltar a publicar e o _reader_ for
    atualizado.

---

## Descrição

`DerivativesMarketConsiderationFactorsReader` baixa o arquivo do pregão de `date_ref` e devolve um
`DataFrame` tipado e com proveniência. O download é um ZIP com outro ZIP e o texto `GTSLine.txt`:
largura fixa, sem delimitador, sem cabeçalho, Latin-1. O _reader_ nunca executa nada do que baixa.

### O layout da B3 não descreve este arquivo

O documento da página de download ("Mercado de Derivativos - GTSLiNe - Fatores de Ponderação",
`RILPrecOpcoesAjuste.xls`, válido de 23/09/2008 a 24/05/2009) descreve **outro** arquivo, "Preços
de Opções com Ajuste em Cenários de Estresse": campos separados por `;`, 79 caracteres, preço da
opção por cenário. Nenhum registro real tem esse formato. Os dados prevalecem: o contrato foi
inferido de arquivos reais (2017–2026) e **todas as colunas levam o prefixo `INFERIDO_`**, porque
nenhuma está em um layout da B3. A B3 não publica o layout correto.

### Divergências entre o documento (2008–2009) e os dados

| Ponto | Documento da página | Arquivo real |
|---|---|---|
| Formato | `;` entre campos | sem separador |
| Largura | 79 caracteres | 84 caracteres (e 86, ver abaixo) |
| Campos | mercadoria, mercado, série, sinais e posições de cenário (FPR objeto, volatilidade, juros, carregamento), três preços | data, código FPR, vencimento, instrumento, tipo, campo de 2 dígitos, preço de exercício, fator |
| Disponibilidade | — | vazio até 2017; conteúdo de 02/2017 a 05/02/2026 |

### Colunas (todas inferidas)

| Coluna | Tipo | Posições (84) | Evidência |
|---|---|---|---|
| `INFERIDO_DATA_BASE` | `date` | 1–8 | uma data por arquivo, o dia seguinte ao pregão (`GL260205` traz `20260206`) |
| `INFERIDO_CODIGO_FPR` | `string` | 9–16 | código de fator de risco (`DDI2F27`, `DOL3NVD7`) |
| `INFERIDO_DATA_VENCIMENTO` | `date` | 17–24 | nunca anterior à data base (`00000000`, lido como nulo, em 11 registros `OZ1` de 2017–2020); bate com letra e ano do código do instrumento |
| `INFERIDO_CODIGO_INSTRUMENTO` | `string` | 25–44 | série da opção termina em `C`/`P` + preço de exercício (`DOLN26P005100`) |
| `INFERIDO_TIPO` | `string` | 45–47 | `CEN`/`CAN` nas séries `C`, `VEN`/`VAN` nas séries `P`, `N` nos demais |
| `INFERIDO_CAMPO_48` | `string` | 48–49 | `01` ou `02`; sem hipótese de significado |
| `INFERIDO_PRECO_EXERCICIO` | `Decimal` | 50–64 | 15 dígitos, 3 casas implícitas; é o preço da série × 1000 (`005100` → `000000005100000`); zero fora de opções |
| `INFERIDO_FATOR_PONDERACAO` | `Decimal` | 65–84 | sinal + 19 dígitos, 7 casas implícitas; positivo nas compras, negativo nas vendas, e compra − venda ≈ 1 no mesmo preço de exercício (como um delta); 1,0 ou fator de desconto nos futuros |

O sinal é fundido ao valor e a coluna do sinal não é emitida. O significado de `C`/`V` e
`E`/`A` em `INFERIDO_TIPO`, a escala das casas decimais e a unidade do preço de exercício são
hipóteses, não informações da B3.

### Registros de 86 caracteres

Cerca de 1% dos registros (opções sobre ações, código FPR de 9 caracteres) têm 86 caracteres: o
campo do código FPR ocupa 10 posições em vez de 8, e todos os campos seguintes deslocam 2
posições. O _reader_ escolhe o layout pela largura da linha.

---

## Exemplos

```python
from datetime import date

from opendata_b3.search_trading_session import DerivativesMarketConsiderationFactorsReader

# último pregão com dados
df = DerivativesMarketConsiderationFactorsReader(date_ref=date(2026, 2, 5)).read()
print(df[["INFERIDO_CODIGO_INSTRUMENTO", "INFERIDO_FATOR_PONDERACAO"]].head())
```
