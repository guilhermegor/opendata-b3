"""Data contract — Ibovespa theoretical portfolio (``indexProxy/indexCall/GetPortfolioDay``).

B3 publishes no layout document for this endpoint: the contract is the JSON the listed-systems
proxy itself returns (``results[]`` rows plus the ``header`` totals), captured live on
2026-12-08 for ``IBOV`` (76 assets), ``IBRA`` (148) and ``IBXL`` (50). The three indices share
one shape, so the three theoretical-portfolio contracts list the same columns.

Names are the source's own: the Portuguese labels of B3's index page, upper-snake, accents
stripped (``Código`` -> ``CODIGO``, ``Qtde. Teórica`` -> ``QTDE_TEORICA``, ``Part. (%)`` ->
``PART``). The ``header`` totals ``Quantidade Teórica Total`` and ``Redutor`` travel on every
row. Fields the page has no label for are ``INFERIDO_``: the portfolio date (``header.date``),
the index code sent in the request, and the always-null ``partAcum`` / ``segment``.

This is a **subset** contract (``bool_full_column=False``): it requires the columns every row
carries. ``INFERIDO_SEGMENTO`` and ``INFERIDO_PART_ACUM`` are always null in the live source
today, so they are typed but not required.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


THEORETICAL_PORTFOLIO_IBOV = FileContract(
    "Ibovespa Theoretical Portfolio",
    "theoretical_portfolio_ibov",
    (
        "INFERIDO_DATA",
        "INFERIDO_INDICE",
        "CODIGO",
        "ACAO",
        "TIPO",
        "PART",
        "QTDE_TEORICA",
        "QUANTIDADE_TEORICA_TOTAL",
        "REDUTOR",
    ),
    (),
)
