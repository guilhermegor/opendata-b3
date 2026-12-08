# **Dados de mercado**

A seção `opendata_b3.market_data` agrupa os arquivos públicos servidos por
`arquivos.b3.com.br/api/download` e as demais fontes de dados de mercado, conforme a decisão de
_layout_ público do pacote (`docs/backlog/public-layout-decision_20260722_181203.md`). Cada arquivo
é um **CSV** obtido em dois passos — o pedido do nome e da data devolve um _token_, e o _token_
baixa o arquivo. Um _reader_ transforma um pregão em um `pandas.DataFrame` tipado, validado por
contrato e com proveniência.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Padrões implementados

- **[Negócios consolidados do pregão](consolidated_trades.md)** — `ConsolidatedTradesReader`: lê o
  `TradeInformationConsolidatedFile` e devolve uma linha por instrumento, com preços, quantidade de
  negócios e volume financeiro do dia.

## Forma comum

Os _readers_ da seção compartilham uma base privada que cuida do fluxo do _token_, da linha de
status que abre o arquivo (`Status do Arquivo: Final`), da vírgula decimal e da proveniência. Um
_reader_ novo só declara o nome do arquivo, o contrato e as tipagens. O arquivo de negócios
consolidados do _after-market_ reaproveitará essa base.

`path_raw=` retém o artefato bruto para a camada _bronze_ de um _datalake_.
