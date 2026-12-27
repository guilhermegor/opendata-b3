"""Plataformas — the PUMA trading system's schedules, read from B3's institutional pages.

Source: static, server-rendered tables under ``www.b3.com.br/.../solucoes/plataformas/
puma-trading-system/``. B3 publishes no layout file for them, so each reader pins the header of
the table it reads and fails when the page changes.

**Trading hours — one table, one reader.** Twelve readers cover eight pages and share one base
(``_base_trading_hours_reader``): the equities page (stocks and option exercise), the organised
OTC page, and the derivatives pages (commodities, cryptoassets, foreign exchange, indices,
interest rates, exercise and blocking of options). Times are text ``HH:MM``, with the page's
footnote markers in a ``INFERIDO_NOTAS_DE_RODAPE`` column.

Every concrete reader is public from **this section path, and only from here**.
"""

from opendata_b3._internal.utils.discovery import discover_exports


# Readers are found on disk (every public module of this section), never listed by hand: adding a
# reader edits no list here. tests/unit/test_api_boundary.py re-derives the set from source.
__all__ = list(discover_exports(__name__, iter_path=__path__, dict_namespace=globals()))
