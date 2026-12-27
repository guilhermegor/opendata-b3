---
nav: Resumo mensal de negociação
nav_order: 8
---

# **Resumo mensal de negociação**

Negócios e volume por mercado, de uma companhia e da bolsa inteira, num mês fechado, da página
[Resumo Mensal de Negociação](https://bvmf.bmfbovespa.com.br/sig/FormConsultaNegociacoes.asp?strTipoResumo=RES_NEGOCIACOES&strSocEmissora=PETR&strDtReferencia=11/2026&strIdioma=P&intCodNivel=1&intCodCtrl=100).

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md)

---

## Descrição

`B3MonthlyTradingSummaryReader(company_code, reference_month=...)` recebe o código da companhia
(`PETR`, letras e dígitos) e uma data, da qual só o ano e o mês são usados. Cada linha é um mercado
de uma das duas tabelas da página, indicada por `INFERIDO_TABELA`:

- `Resumo de Negociações`: a companhia;
- `Totais por Mercado`: a bolsa inteira (o mesmo valor para qualquer companhia no mês).

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `INFERIDO_TABELA` | `str` | Título da tabela de origem. |
| `INFERIDO_CODIGO_DA_EMPRESA` | `str` | Código pedido, em maiúsculas. Também nas linhas da bolsa. |
| `INFERIDO_MES_DE_REFERENCIA` | `date` | Primeiro dia do mês pedido. |
| `MERCADO` | `str` | Nome publicado; nulo quando a B3 o deixa em branco. |
| `NEGOCIACOES` | `Int64` | Negócios no mês. |
| `VOLUME_R` | `Decimal` | `Volume (R$)` no mês. |
| `NEGOCIACOES_12M` | `Int64` | Negócios nos 12 meses terminados no mês. |
| `VOLUME_R_12M` | `Decimal` | `Volume (R$)` nos mesmos 12 meses. |

As colunas `INFERIDO_` não são colunas da página.

> **Atenção ao somar.** As linhas de total (`Total Geral`, `Total Geral - NM`,
> `Mercado à Vista - Total`, `Mercado de Opções`, as `Participação do ...` de índices e outras)
> ficam como a B3 as publica: somar a coluna conta o mesmo negócio várias vezes. Filtre primeiro
> por `INFERIDO_TABELA` e depois pelas linhas de mercado que você quer.

As linhas percentuais `Participação Empresa/Setor` e `Participação Setor/BOVESPA` ficam de fora. Em
11/2026, 13 linhas da tabela da bolsa vêm sem nome. O _reader_ confere que as linhas da companhia
somam o `Total Geral` dela e levanta `ContractError` se não somarem.

Uma companhia sem negócios no mês traz só as linhas da bolsa.

## Erros

| Situação | Erro |
|----------|------|
| Código com outros caracteres | `ValueError`, sem requisição |
| Companhia desconhecida ou mês ainda aberto | `ValueError` com a mensagem da B3 |
| Código sem resumo naquele mês (ex.: `B3SA` em 01/2000) | `ContractError` |
| Título, cabeçalho ou número diferente do esperado | `ContractError` |

A B3 não publica o primeiro mês disponível. Foram conferidos 01/2000, 06/2005, 03/2010, 07/2015,
05/2020 e 11/2026; os mercados listados mudam com os anos, as colunas não.

## Por que a página e não o download

O download da página (`FormConsultaResumosExcel.asp`) é um conjunto de planilhas Excel em HTML; a
planilha de negociações repete estas duas tabelas. Ler a página exige uma requisição.

---

## Exemplos

```python
from datetime import date

from opendata_b3.market_data import B3MonthlyTradingSummaryReader

df = B3MonthlyTradingSummaryReader("PETR", reference_month=date(2026, 11, 1)).read()
print(len(df))
print(
    df.loc[[0, 7, 8], ["INFERIDO_TABELA", "MERCADO", "NEGOCIACOES", "VOLUME_R"]].to_string(
        index=False
    )
)
```

```text
81
      INFERIDO_TABELA     MERCADO  NEGOCIACOES        VOLUME_R
Resumo de Negociações Lote-Padrão      1924779  57982335887.00
Resumo de Negociações Total Geral      3172093  61756744140.32
   Totais por Mercado Lote-Padrão     46298012 553761469083.98
```

## Artefato bruto — `path_raw`

A página é gravada como `b3_monthly_trading_summary_<código>_<AAAAMM>.html`, em ISO-8859-1.
