"""Data contract — BDI Stocks Forwards (``ForwardMarket``).

One row per asset and maturity term: unique on (``TCKR_SYMB``, ``TERM``) in each of
19 sessions (2026-11-27 to 2026-12-23); ``TCKR_SYMB`` alone repeats. ``COD``, labelled
"Código IF" by B3, holds the share specification (``ON      NM``). ``Oscillation``,
``PchPric``, ``SlPric``, ``Offers`` and ``Trades`` are null on all 2,591 rows.

Layout: **inferred from the live payload**; B3 publishes no document for it (layout approved by
the owner on 2026-12-26). Column names are the API's field names in ``UPPER_SNAKE_CASE``.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


BDI_STOCKS_FORWARDS = FileContract(
    "BDI Stocks Forwards",
    "bdi_stocks_forwards",
    (
        "TCKR_SYMB",
        "COMPANY",
        "COD",
        "TERM",
        "OPENING",
        "MINIMUM",
        "MAXIMUM",
        "AVERAGE",
        "CLOSING",
        "OSCILLATION",
        "PCH_PRIC",
        "SL_PRIC",
        "NUM",
        "TRAD_QTY",
        "OFFERS",
        "TRADES",
    ),
    (),
    bool_full_column=True,
)
