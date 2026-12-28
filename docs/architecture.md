# **Arquitetura**

Como o `opendata-b3` está organizado por dentro e por quê.

> **Veja também:** [Referência da API](api/index.md) · [Contribuindo](contributing.md)

---

## Visão geral

O pacote expõe um _reader_ por conjunto de dados público da B3. Cada _reader_ recebe o pregão a ser
lido, baixa o artefato da fonte, valida-o contra um contrato declarado e devolve um
`pandas.DataFrame` tipado, com colunas de proveniência.

```
src/opendata_b3/
    __init__.py                  # exporta apenas __version__
    daily_bulletin/              # macro-seção: Boletim Diário do Pregão (BDI)
    search_trading_session/      # macro-seção: Pesquisa por Pregão
    market_data/                 # macro-seção: dados de mercado
    platforms/                   # macro-seção: plataformas (PUMA)
    market_files/                # macro-seção: arquivos de mercado
    warranties/                  # macro-seção: garantias
    config.py                    # tipos públicos: RetryPolicy e LogEmitter
    _internal/                   # PRIVADO — vai no wheel, mas não é API pública
        utils/                   # helpers vendorizados (dtypes, leitura tabular, retry, download)
        config/
            contracts/           # um FileContract por fonte de dados
            ports/               # ABCs comportamentais privadas
```

## Público e privado

Quem usa a biblioteca importa cada _reader_ **da sua macro-seção** (`from opendata_b3.daily_bulletin
import …`). A raiz do pacote não reexporta _readers_. Tudo sob o subpacote `_internal` acompanha o
wheel, para que os imports resolvam depois do `pip install`, mas o sublinhado inicial o marca como
fora da API pública, e ele nunca entra em um `__all__` público.

## Regras de desenho

- **Uma classe pública por módulo.** A classe leva o nome do arquivo; uma base compartilhada ganha
  um arquivo próprio com prefixo `_` (`_base_bdi_reader.py`). Dois módulos de _readers_ fogem da regra e não
  servem de precedente: `indexes_closing_evolution.py` e `consolidated_trades_derivatives.py`.
- **I/O separado da lógica.** Funções puras no núcleo, efeitos colaterais nas bordas.
- **Colunas da própria fonte e tipadas explicitamente.** Cada _frame_ é tipado na leitura por
  `apply_dtypes`, nunca pela inferência do pandas; valores monetários são `decimal.Decimal`.
- **Contrato declarado por fonte.** Uma fonte que viola o contrato levanta `ContractError`, em vez
  de entregar um _frame_ silenciosamente errado.
- **Proveniência em todo _frame_.** Seis colunas (`url`, `updated_at`, `source_key`,
  `package_version`, `ingestion_run_id`, `content_hash`) dizem de onde veio cada linha.
- **Logging por injeção de dependência.** Nenhum helper importa um backend de logging; o logger é
  injetado, com o `logging` da biblioteca padrão como padrão.

## Fluxo de um _reader_

1. O _reader_ resolve a URL da fonte para o pregão informado.
2. Baixa o artefato (com política de nova tentativa) e, se `path_raw` foi passado, o retém na
   camada bronze.
3. Valida o conteúdo contra o `FileContract` da fonte.
4. Tipa as colunas, anexa as colunas de proveniência e devolve o `DataFrame`.

Veja a [Referência da API](api/index.md) para a lista completa de _readers_ por seção.
