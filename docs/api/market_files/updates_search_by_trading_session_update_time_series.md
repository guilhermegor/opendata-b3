---
nav: Séries de atualização da Pesquisa por pregão
nav_order: 2
---

# **Séries de atualização — Pesquisa por pregão**

Leitura da página _Pesquisa por pregão_ da B3 (Market Data e Índices > Boletins diários), que lista
os arquivos disponíveis para download e quando cada um foi atualizado pela última vez.

> **Veja também:** [Visão geral da seção](index.md)

---

## Descrição

`UpdatesSearchByTradingSessionUpdateTimeSeriesReader` devolve **uma linha por arquivo** das duas
tabelas da página (`Arquivos - Clearing B3` e `Cenários de risco`). A página é estática: não
precisa de navegador. A B3 não publica documento de layout: o cabeçalho das tabelas é o contrato, e
a leitura falha com `ContractError` se ele mudar, se a página deixar de ter exatamente duas
tabelas com esse cabeçalho, se alguma linha tiver células a mais (o erro cita a linha e o grupo) ou
se o nome do arquivo ou a atualização vier em branco. Uma tabela sem linhas de arquivo gera um
aviso com o nome do grupo. Linhas com aviso de descontinuação da própria B3
no nome são mantidas como publicadas. A página não tem data de referência; o `updated_at` da
proveniência é o momento da coleta.

## Colunas

| Coluna | Tipo | Origem |
|--------|------|--------|
| `INFERIDO_GRUPO` | `str` | Inferida: cabeçalho da tabela em que o arquivo aparece |
| `ARQUIVOS_CLEARING_B3` | `str` | Nome do arquivo como publicado (português e inglês, separados por espaço) |
| `DATA_ATUALIZACAO` | `datetime` | Atualização (publicada como `dd/mm/aa HH:MM`, horário local da B3, America/Sao_Paulo, sem fuso) |

## Exemplo

```python
from opendata_b3.market_files import UpdatesSearchByTradingSessionUpdateTimeSeriesReader

df = UpdatesSearchByTradingSessionUpdateTimeSeriesReader().read()
print(df[["ARQUIVOS_CLEARING_B3", "DATA_ATUALIZACAO"]].head())
```
