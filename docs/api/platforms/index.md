# **Plataformas (PUMA)**

A seção `opendata_b3.platforms` lê as agendas do sistema de negociação PUMA publicadas nas páginas
institucionais da B3 (`www.b3.com.br/.../solucoes/plataformas/puma-trading-system/`). Cada conjunto
é **uma tabela HTML estática**, entregue pronta no markup da página: basta um `GET`, sem navegador,
sem JavaScript e sem _cookie_.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Horários de negociação

Doze _readers_ cobrem oito páginas e compartilham uma única base. Cada _reader_ devolve **uma
tabela**, com uma linha por mercado ou contrato.

| Página da B3 | _Readers_ |
|--------------|-----------|
| Mercado de ações (Bolsa) | [Ações](trading_hours_stocks.md) · [Exercício de opções](trading_hours_options_exercise.md) |
| Balcão organizado | [Balcão organizado](trading_hours_otc.md) |
| Derivativos — Commodities | [Commodities](trading_hours_commodities_futures.md) |
| Derivativos — Criptoativos | [Criptoativos](trading_hours_crypto_futures.md) |
| Derivativos — Câmbio e dólar à vista | [Taxas de câmbio](trading_hours_exchange_rate_futures.md) |
| Derivativos — Índices | [Índices de preços](trading_hours_pmi_future.md) · [Índices de ações](trading_hours_stock_index_futures.md) |
| Derivativos — Taxas de juros | [Taxas de juros em reais](trading_hours_real_denominated_interest_rates.md) · [Taxas de juros em dólar](trading_hours_usdollar_denominated_interest_rates_futures.md) |
| Derivativos — Exercício e bloqueio de opções | [Antes do vencimento](trading_hours_exercise_blocking_options_before_exercise_date.md) · [No vencimento e depois](trading_hours_exercise_blocking_options_after_exercise_date.md) |

### O formato dos dados

- **A página é o contrato.** A B3 não publica glossário nem arquivo de _layout_ para estes
  horários. Cada _reader_ fixa o **cabeçalho da própria tabela** (um caminho por coluna, por
  exemplo `Negociação normal / Início`) e falha com `ContractError` quando o cabeçalho muda, em vez
  de deslocar colunas em silêncio. É isso que mantém as janelas de _after-hours_ (D+1) e de
  _extended hours_ (D+0), que uma leitura parada na chamada eletrônica perdia sem aviso.
- **Horários são texto.** Um horário puro vira `HH:MM`; `-`, `--` e o travessão (`–`) viram `NA`. Não há
  `datetime.time`, porque as páginas também trazem `Automático` e intervalos numa só célula
  (`9:00 às 15:15`).
- **Notas.** O marcador de rodapé não faz parte do valor (`09:00(1)` é `09:00`). Os marcadores de
  cada linha vão para a coluna `INFERIDO_NOTAS_DE_RODAPE`, no formato `COLUNA:1,2` separado por `;`
  (`NEGOCIACAO_NORMAL_INICIO:1;NEGOCIACAO_NORMAL_FIM:2`). O texto do rodapé fica na página.
- **Nomes de coluna são os rótulos da própria página**, em português, sem tradução: o caminho do
  cabeçalho em UPPER_SNAKE, sem acento (`Negociação normal / Início` vira
  `NEGOCIACAO_NORMAL_INICIO`). Um caminho impresso duas vezes leva o sufixo `_2` na segunda
  ocorrência. Todos os _readers_ leem a página `pt_br`. `INFERIDO_NOTAS_DE_RODAPE` não existe na
  página (vem dos marcadores de rodapé), por isso o prefixo `INFERIDO_`.
- **Sem data de referência.** As páginas não imprimem data; `updated_at` (proveniência) é o
  momento da coleta.
- **Leitura.** `Reader().read()` não recebe data.
- **Artefato bruto.** `path_raw` guarda a página HTML bruta (camada _bronze_) como
  `<source_key>_page.html`. _Readers_ diferentes podem usar o mesmo diretório. Uma nova leitura do
  mesmo _reader_ substitui o arquivo: para guardar o histórico, use um diretório por coleta.

Duas leituras da mesma página baixam a página duas vezes: cada _reader_ é independente.
