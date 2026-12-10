# **Outros limites diários de liquidez**

Leitura do arquivo de **limites de liquidez adicionais** da Pesquisa por Pregão
(`LA{aammdd}.zip`), publicado em `www.b3.com.br/pesquisapregao/download`.

> **Veja também:** [Visão geral da seção](index.md) para a forma do _reader_, proveniência e
> `path_raw`; [Limites diários de liquidez](daily_liquidity_limits.md) para o arquivo `LD`, do qual
> este é irmão.

---

## Descrição

`OtherDailyLiquidityLimitsReader` baixa o `LA{aammdd}.zip`, que contém outro ZIP com o
`LLDAdicional.txt`: um arquivo separado por `;`, **sem linha de cabeçalho de colunas**. A primeira
linha traz apenas a data da sessão (`dd/mm/aaaa`); as demais são registros, um por instrumento.

Diferente do `LD`, cada registro tem **seis campos e não termina em `;`**:
`BVMF;8;409614;DDIF27;0;15180`. O _reader_ **falha com `ValueError`** se uma linha tiver `;` no fim,
valor depois do sexto campo ou menos de seis campos.

O layout de referência é a planilha **Layout Limites de Liquidez Diária**
([`Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx`](https://www.b3.com.br/data/files/9D/31/33/D7/416D47108F1C3B47AC094EA8/Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx)),
publicada em "Layout dos arquivos" da Pesquisa por Pregão. É o **único** layout de limites de
liquidez que a B3 publica e descreve o arquivo `LD`; não existe layout próprio para o `LA`. Os
quatro primeiras colunas seguem os rótulos da planilha (sem acento e sem conectivos); as duas
últimas não existem nela e levam o prefixo `INFERIDO_`.

| Coluna | Campo do layout | Tipo |
|--------|-----------------|------|
| `DATA` | Data (primeira linha, repetida em toda linha) | `datetime.date` |
| `IDENTIFICACAO_CAMARA` | Identificação da Câmara (`BVMF` nos arquivos observados) | texto |
| `ORIGEM_INSTRUMENTO` | Origem do Instrumento (`8` nos arquivos observados) | texto |
| `IDENTIFICACAO_INSTRUMENTO` | Identificação do Instrumento | texto |
| `SIMBOLO_INSTRUMENTO` | Símbolo do Instrumento | texto |
| `INFERIDO_CAMPO_5` | **Fora do layout da B3** — quinto campo, sempre `0` | texto |
| `INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL` | **Fora do layout da B3** — sexto campo, limite adicional (mesmo formato numérico `13.4` do `Limite de Liquidez` do `LD`) | `decimal.Decimal` |

### Divergências em relação ao layout

Conferido contra cinco arquivos reais (`LA251128`, `LA260302`, `LA260729`, `LA260821` e `LA261207`,
de 7.045 a 9.147 registros):

- O layout documenta **cinco** campos; o arquivo traz **seis**, sem `;` terminador (os exemplos da
  planilha têm).
- No layout, `Limite de Liquidez` é o quinto campo. No arquivo, o quinto é `0` em todos os
  registros de todas as sessões e o **sexto** é diferente de zero em 40 a 48 registros por sessão
  (os futuros de DDI, como `DDIF27`) e sempre inteiro.
- O sexto campo **não** é o `Limite de Liquidez` do `LD`. Nos arquivos `LA` e `LD` de `03/12/2026`,
  `04/12`, `07/12`, `08/12` e `09/12`, todo instrumento do `LA` também está no `LD`; dos 8.531 a
  8.768 instrumentos com `0` no sexto campo, o `LD` traz limite diferente de zero em todos menos 45
  por sessão (por exemplo `DI1F27`: `0` contra `1066300`; `999999999` na maioria). Entre os 42 com
  sexto campo diferente de zero, o valor é igual ao do `LD` em 41 (a exceção é `DDIF27`: `15180`
  contra `280`); as duas medidas só coincidem num subconjunto pequeno. O arquivo se chama
  `LLDAdicional` e o sexto campo é compatível com um limite adicional, `0` quando não há; nada nos
  dados confirma isso, por isso o nome `INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL`.
- `INFERIDO_CAMPO_5` não está em nenhum documento da B3 e nada nos dados diz o que ele mede, então
  leva o nome posicional e fica como texto.

---

## Exemplos

```python
from datetime import date
from opendata_b3.search_trading_session import OtherDailyLiquidityLimitsReader

df = OtherDailyLiquidityLimitsReader(date(2026, 12, 7)).read()
print(df.head())
```

`date_ref` é **obrigatório** — o endpoint é endereçado por data.
