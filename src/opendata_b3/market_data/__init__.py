"""Market data — B3 files served by ``arquivos.b3.com.br/api/download`` and other market sources.

Each dataset is a CSV fetched through a two-step token hand-off (request the file name and date,
then download with the returned token). The section-local base ``_base_consolidated_trades_reader``
owns that lifecycle, the leading ``Status do Arquivo`` line and the decimal-comma normalisation.

Every concrete reader is public from **this section path, and only from here** — ``from
opendata_b3.market_data import ConsolidatedTradesReader``.
"""

from opendata_b3.market_data.consolidated_trades import ConsolidatedTradesReader


__all__ = ["ConsolidatedTradesReader"]
