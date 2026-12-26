"""BDI securities lending trades — the individual *negócios* of the banco de títulos (BTB).

Reads B3's ``BTBTrade`` table from the Boletim Diário do Pregão: one row per securities-lending
trade of a trading session, with the instrument, quantity, remuneration rate, trade number, market,
entry timestamp and the donor/taker participants.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiBtbLoanTradesReader

    df = BdiBtbLoanTradesReader(date(2026, 12, 9)).read()

References
----------
B3 publishes no glossary for this table that could be located, so the layout is **inferred from
the live payload** (layout inferido do payload ao vivo): column names are the API's own field
names, and their meanings are the ``friendlyNamePt`` labels in the response header.
``arquivos.b3.com.br/bdi/table/BTBTrade`` (session 2026-12-09).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.btb_loan_trades import (
    BDI_BTB_LOAN_TRADES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiBtbLoanTradesReader(_BaseBdiReader):
    """Reader for the BDI securities lending trades (``BTBTrade``).

    Genuinely paginated: a session spans many 1 000-row pages, so ``int_max_pages`` is ``None``
    and the read runs until exhaustion. B3's default order is not stable across requests, so
    ``str_sort`` asks for ``TradeId``, the trade number, to keep page boundaries from repeating
    one row and losing another.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : None
        Read until the source returns an empty page.
    str_sort : str
        Sort sent as ``?sort=``.
    list_date_cols : tuple of str
        ``ENTRY_DATE`` (the session) arrives as an ISO timestamp, coerced to
        :class:`datetime.date`.
    dict_dtypes : dict of {str: str}
        Explicit column types. ``QUANTITY`` and ``TRADE_ID`` are counts/identifiers (nullable
        ``Int64``). ``ENTRY_TIME`` keeps B3's ISO timestamp text. ``SELLER`` and ``BUYER`` are
        the donor/taker group headers of B3's table: ``null`` on every row, typed as strings.
    list_decimal_cols : tuple of str
        ``RATE`` (remuneration rate, %) kept as exact :class:`decimal.Decimal` at the source's
        own scale.
    """

    str_source_key = "bdi_btb_loan_trades"
    str_endpoint = "BTBTrade"
    cls_contract = BDI_BTB_LOAN_TRADES
    int_max_pages = None
    str_sort = "TradeId"
    list_date_cols = ("ENTRY_DATE",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "QUANTITY": "Int64",
        "TRADE_ID": "Int64",
        "MARKET_BTB": "str",
        "ENTRY_TIME": "str",
        "ENTRY_SELLER": "str",
        "ENTRY_SELLER_NM": "str",
        "ENTRY_BUYER": "str",
        "ENTRY_BUYER_NM": "str",
        "UPDATE_ACTION": "str",
        "TRADE_SESSION_ID": "str",
        "SELLER": "str",
        "BUYER": "str",
    }
    list_decimal_cols = ("RATE",)
