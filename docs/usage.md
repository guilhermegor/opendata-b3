# **Uso**

Instalando e usando o `opendata-b3` — acesso tipado aos conjuntos de dados públicos da B3 (a bolsa
brasileira).

> **Veja também:** [Referência da API](api/index.md) · [Exemplos](examples.md)

---

## Instalação

```bash
pip install opendata-b3
```

Ou com Poetry:

```bash
poetry add opendata-b3
```

---

## Uso básico

Cada _reader_ recebe o pregão a ser lido e retorna um `pandas.DataFrame` tipado, com colunas de
proveniência:

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiBtbLendingOpenPositionsReader

df = BdiBtbLendingOpenPositionsReader(date(2025, 1, 2)).read()
print(df[["TCKR_SYMB", "STOCK_BALANCE", "BALANCE"]].head())
```

Cada _reader_ vive numa **macro-seção** (`daily_bulletin`, `search_trading_session`, …) e é
importado **de lá, e só de lá**. A raiz do pacote não exporta _readers_.

!!! warning "Mudança na 0.2.0"
    Até a 0.1.x cada _reader_ também era reexportado de forma plana na raiz
    (`from opendata_b3 import BdiBtbLendingOpenPositionsReader`). Isso **foi removido**: com seis
    macro-seções e ~105 datasets previstos, a raiz viraria uma lista de mais de cem nomes — o
    oposto do que a organização por seção existe para resolver. Troque o _import_ pela seção
    correspondente.

`date_ref` é **obrigatório** — o endpoint do BDI é endereçado por data, então não existe um padrão
"mais recente". Precisa do dia útil anterior? Calcule-o e passe explicitamente.

!!! warning "Só o primeiro argumento é posicional"
    Em todo _reader_, do segundo argumento em diante o nome é obrigatório:
    `Reader(date(2025, 1, 2), path_raw=Path("/data"))`. Passá-lo por posição levanta `TypeError`.
    O mesmo vale para um _logger_ injetado: ele é chamado como
    `log_message(mensagem, str_level=nivel)`.

## Tentativas de download e log

Todo _reader_ aceita `cls_logger`, e parte deles aceita `cls_retry_policy` (a assinatura diz quais).
Os tipos dos dois vêm de [`opendata_b3.config`](api/config.md):

```python
from datetime import date
import logging

from opendata_b3.config import LogEmitter, RetryPolicy
from opendata_b3.search_trading_session import PriceReportReader

df = PriceReportReader(
    date(2026, 12, 4),
    cls_retry_policy=RetryPolicy(int_max_attempts=5, float_max_wait_s=30.0),
    cls_logger=LogEmitter(logging.getLogger("meu_app")),
).read()
```

## Mantendo o artefato bruto (camada bronze)

Passe `path_raw` para reter cada página bruta da fonte para a camada bronze de um _datalake_ — uma
quebra de contrato fica, assim, reproduzível contra os bytes exatos:

```python
from datetime import date
from pathlib import Path

from opendata_b3.daily_bulletin import BdiBtbLendingOpenPositionsReader

df = BdiBtbLendingOpenPositionsReader(
    date(2025, 1, 2), path_raw=Path("/data/bronze/b3")
).read()
```

O nome do arquivo diz a tabela (`source_key`) e, quando o _reader_ tem data, o pregão:

| _Reader_ | Nome |
|----------|------|
| Com data | `<source_key>_<AAAA-MM-DD>_page_0001.json` |
| Sem data | `<source_key>_page_0001.json` |

Tabelas diferentes e pregões diferentes podem ficar no mesmo diretório. Uma nova leitura da mesma
tabela e do mesmo pregão substitui o arquivo. Um _reader_ sem data substitui o próprio arquivo a
cada leitura: para guardar o histórico, use um diretório por coleta. Arquivos antigos com outro
nome, como uma página a mais, ficam no diretório.

Alguns arquivos têm outro nome. O detalhe está na página de cada seção.

Na _Pesquisa por pregão_ (`search_trading_session`), o nome é `download_` seguido do nome do
arquivo na B3, que traz o código e a data: `download_IN261223.zip`.

## O que todo _reader_ garante

- As colunas são as da própria fonte, em _UPPER_SNAKE_CASE_ e **tipadas explicitamente** — nunca a
  inferência do pandas.
- Colunas monetárias (`BALANCE`, `AVG_PRIC`, `VLM_TRADED_DAY`, …) são `decimal.Decimal` exato,
  nunca `float` binário.
- Seis colunas de proveniência em todo _frame_: `url`, `updated_at`, `source_key`,
  `package_version`, `ingestion_run_id`, `content_hash`.
- Uma fonte que viola o contrato declarado levanta `ContractError` — uma coluna obrigatória
  ausente falha de forma barulhenta, em vez de silenciosa.

Veja a [Referência da API](api/index.md) para a lista completa de _readers_, organizada por seção.

---

## Executando os testes

```bash
bash bin/poe_exec.sh unit_tests         # apenas testes unitários
bash bin/poe_exec.sh integration_tests  # apenas testes de integração
bash bin/poe_exec.sh test_cov           # testes unitários + relatório de cobertura + badge
```

---

## Lint e formatação

```bash
bash bin/poe_exec.sh lint  # todos os gates, na ordem da CI
```

---

## Publicando no PyPI

Dois workflows do GitHub Actions cuidam dos releases:

- **`release-test-pypi.yaml`** — publica primeiro no [Test PyPI](https://test.pypi.org).
- **`release-pypi.yaml`** — publica no [PyPI](https://pypi.org) e cria um release no GitHub.

Dispare qualquer um pela aba **Actions** (`workflow_dispatch`) com a versão a publicar. Ambos
exigem que a nova versão seja maior que a última já publicada, constroem com o Poetry e publicam
por OIDC (trusted publishing), então nenhum segredo de token é necessário.

Configure uma única vez, em cada índice (pypi.org e test.pypi.org), um _pending publisher_:

- PyPI: workflow `release-pypi.yaml`, environment `release-pypi`.
- Test PyPI: workflow `release-test-pypi.yaml`, environment `release-test-pypi`.

Depois que a primeira execução de `release-pypi.yaml` criar o branch `gh-pages`, rode
`bash bin/poe_exec.sh enable_pages` uma vez para publicar a documentação.
