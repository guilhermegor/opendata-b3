"""Data contract — B3 fixed income reference prices and rates (``RF{yymmdd}.ex_``).

B3 publishes **no layout document** for this file, so the contract is inferred from the data
(real ``RF261204`` and ``RF261208``, 79 records each) and every column carries the ``INFERIDO_``
prefix. Evidence: the first line holds the reference date (``20261204``); each record is
``code;maturity;business days;calendar days;unit price;buy rate;sell rate;indicative rate``. The
maturity ``20500815`` is exactly ``8655`` calendar days after ``2026-12-04``, which fixes the
meaning of the two day counts, and the codes are the fixed income ETF tickers (``...ETF11``).
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


FIXED_INCOME = FileContract(
    "Fixed Income",
    "fixed_income",
    (
        "INFERIDO_DATA_ARQUIVO",
        "INFERIDO_CODIGO_ATIVO",
        "INFERIDO_DATA_VENCIMENTO",
        "INFERIDO_PRAZO_DIAS_UTEIS",
        "INFERIDO_PRAZO_DIAS_CORRIDOS",
        "INFERIDO_PRECO_UNITARIO",
        "INFERIDO_TAXA_COMPRA",
        "INFERIDO_TAXA_VENDA",
        "INFERIDO_TAXA_INDICATIVA",
    ),
    (),
    bool_full_column=True,
)
