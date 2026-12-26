---
nav: Composição das carteiras de índices
nav_order: 19
readme_order: 15
readme: |
  [`BdiIndexesCompositionPortfoliosPreviewReader`](https://guilhermegor.github.io/opendata-b3/api/daily_bulletin/indexes_composition_portfolios_preview/) — a composição de todas as carteiras de índices da B3, em um único quadro (`PreviaQuadrimestral`).
---

# **Composição das carteiras de índices — BDI**

Leitura da tabela `PreviaQuadrimestral` do Boletim Diário do Mercado (_Composição das carteiras de
índices_): os ativos de cada carteira de índice da B3, com quantidade teórica e participação.

> **Veja também:** [Visão geral da seção BDI](index.md) para a forma do _reader_, proveniência e
> `path_raw` · [Uso](../../usage.md) para instalação e o conceito geral.

---

## Descrição

A resposta é uma **árvore**: a raiz não tem linhas e cada um dos 34 filhos é um índice.
`BdiIndexesCompositionPortfoliosPreviewReader` junta os filhos em um único `DataFrame`, com **uma
linha por índice e ativo**, e a coluna `INDEX_CODE` diz a qual índice a linha pertence. O valor é o
`friendlyName` do filho, o código que a B3 exibe (`IBOVESPA`, `IBXX`, `AGFS`), e não o nome interno
(`OficialWalletIbrx`).

Medido nos 19 pregões de 27/11/2026 a 23/12/2026:

- 2 253 linhas em todos; 31 índices preenchidos e 3 vazios (`IBEP`, `IBEE` e `IBEW`), que não geram
  linhas;
- o par (`INDEX_CODE`, `TCKR_SYMB`) não se repete, e nenhuma das colunas tem valor nulo;
- a soma de `STOCK_PARTICIPATION` de cada índice preenchido ficou entre 99,9895 e 99,9994 (o menor
  é o `IGCX`): as participações vêm com quatro casas, e o _reader_ não confere a soma;
- as linhas foram **idênticas** nos 19 pregões.

!!! warning "A tabela não tem coluna de data"
    `date_ref` indica de qual pregão você leu a resposta, não o dia a que as participações se
    referem. O texto da própria tabela diz que a participação é a da abertura de um dia específico
    (nas respostas lidas: 04/09, 27/11, 30/11 e 15/12/2026), e mesmo assim os números não mudaram
    entre esses pregões. O _reader_ não lê esse texto.

A B3 não publica documento de colunas para esta tabela: o _layout_ é o da resposta real, aprovado
pelo dono do repositório em 26/12/2026.

| Coluna | Tipo | Rótulo da B3 |
|--------|------|--------------|
| `INDEX_CODE` | `string` | Criada pelo _reader_ a partir do nome do filho. |
| `TCKR_SYMB` | `string` | Código IF. |
| `STOCK` | `string` | Ação. |
| `CODE_TYPE` | `string` | Tipo, com os espaços de largura fixa como a fonte envia (`ON      NM`). |
| `QTY_THEORETICAL` | `Int64` | Quantidade teórica. |
| `STOCK_PARTICIPATION` | `Decimal` | Participação (%), dentro do índice. |

Uma coluna **ausente** vira `ContractError`. A leitura também falha se os filhos sumirem, vierem sem
nome, com nome repetido ou com cabeçalhos diferentes entre si, e se um filho encher a página pedida (o
maior teve 217 linhas). Um dia sem pregão mantém todos os filhos, sem linhas, e volta vazio.

### Diferença para os _readers_ `theoretical_portfolio_*`

Os [_readers_ da carteira teórica](../market_data/theoretical_portfolio_ibov.md) (Ibovespa, IBrA e
IBrX 50) leem o endpoint `indexProxy` e devolvem a carteira vigente de **um** índice, sem parâmetro de
data, com redutor e quantidade teórica total. Este _reader_ lê o BDI: todos os índices de uma vez,
endereçado por pregão, sem redutor nem total.

---

## Exemplos

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiIndexesCompositionPortfoliosPreviewReader

df = BdiIndexesCompositionPortfoliosPreviewReader(date(2026, 12, 22)).read()
print(df[df["INDEX_CODE"] == "IBOVESPA"][["TCKR_SYMB", "STOCK_PARTICIPATION"]])
```

`date_ref` é **obrigatório**. Um pregão sem dados devolve um `DataFrame` vazio, com as colunas do
contrato. Para guardar o JSON bruto, passe `path_raw`.
