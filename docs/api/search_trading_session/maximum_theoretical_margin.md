---
nav: "Margem teórica máxima"
nav_order: 27
readme_order: 30
readme: |
  [`MaximumTheoreticalMarginReader`](https://guilhermegor.github.io/opendata-b3/api/search_trading_session/maximum_theoretical_margin/) — margem teórica máxima (`MT{aammdd}.zip`).
---

# **Margem teórica máxima**

Leitura do arquivo diário de **margem teórica máxima** para posições em aberto da Pesquisa por
Pregão (`MT{aammdd}.zip`), publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`.

---

## Descrição

`MaximumTheoreticalMarginReader` baixa o `MT{aammdd}.zip`, que contém outro ZIP com o
`MaximumTheoreticalMargin.csv`. O arquivo tem um cabeçalho de três campos
(`aaaa-mm-dd;maximumTheoreticalMargin;1`) e, para cada registro `INSTRUMENT`, dez registros `MTM`
(um por dia de manutenção). O _reader_ devolve **uma linha por instrumento e dia de manutenção**
(cerca de 0,8 a 1,5 milhão de linhas por sessão).

O layout vem de `MargemteoricaMaxima-Atualizado2.xlsx` (aba `MARGEM TEÓRICA MÁXIMA`), conferido
contra sessões de `28/11/2025` a `07/12/2026`. Não é o `RILMargemMaxima.xls` legado.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DATA` | Data do cabeçalho | `datetime.date` |
| `IDENTIFICACAO_DO_INSTRUMENTO` | Identificação do instrumento | texto |
| `ORIGEM_DO_INSTRUMENTO` | Origem da identificação | texto |
| `IDENTIFICACAO_DA_CAMARA` | Câmara (`BVMF`) | texto |
| `PRECO_DE_REFERENCIA` | Preço de referência | `Decimal` |
| `CODIGO_DE_NEGOCIACAO` | Código de negociação | texto |
| `HOLDING_DAY` | Dia de manutenção | `Int64` |
| `MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1` | Margem teórica máxima, compra, Phi1 | `Decimal` anulável |
| `MARGEM_TEORICA_MAXIMA_VENDIDA_PHI1` | Margem teórica máxima, venda, Phi1 | `Decimal` anulável |
| `VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI1` | Valor mínimo de garantia, Phi1 | `Decimal` anulável |
| `VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI2` | Valor mínimo de garantia, Phi2 | `Decimal` anulável |

A vírgula decimal vira ponto como texto, antes da tipagem; valores negativos existem.

### O sentido do número muda com a classe do instrumento

O _reader_ entrega o arquivo como a B3 o publica, sem converter sinais nem calcular margem. As duas
colunas de margem seguem convenções diferentes, por isso **não some nem compare instrumentos de
classes diferentes**. Medido em `MT261224`, dia de manutenção 2:

| Classe | O que o arquivo traz | Exemplo | Comprada | Vendida |
|--------|----------------------|---------|----------|---------|
| Futuros | Valor negativo nos dois lados | `DI1F29` | -3334,305 | -2739,6157 |
| Opções | 0 na compra, negativo na venda | `PETRA469W4` | 0 | -6,5292 |
| Ações, ETFs e BDRs | Valor positivo, em torno do preço de referência (164,69 no exemplo) | `BOVA11` | 135,0458 | 194,3342 |

- Quanto de margem uma posição exige é uma regra da câmara, fora do escopo desta biblioteca. A B3 a
  descreve no [Manual de Administração de Risco](https://www.b3.com.br/data/files/38/C7/92/BC/3508F910FC0436F9AC094EA8/Manual%20de%20Administracao%20de%20Risco%20da%20Camara%20B3.pdf)
  (06/07/2026, seção 5.3).
- `CODIGO_DE_NEGOCIACAO` **se repete**: em `MT261221`, `PETR4` é dois instrumentos, um só com as
  colunas de margem e outro só com as de garantia. O instrumento é identificado por
  `IDENTIFICACAO_DO_INSTRUMENTO`; como há uma linha por dia de manutenção, a chave da linha inclui
  também `HOLDING_DAY` (e `DATA`, ao juntar sessões).
- `PRECO_DE_REFERENCIA` pode ser 0, como em `BRL`.

### Diferenças entre o documento e o arquivo real

- O registro `MTM` real tem **sete** campos (um vazio ao final); o layout lista seis. O campo
  extra é ignorado.
- Os campos de margem vêm vazios conforme a classe do instrumento, não conforme compra ou venda.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import MaximumTheoreticalMarginReader

df = MaximumTheoreticalMarginReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
