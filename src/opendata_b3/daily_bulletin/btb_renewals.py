"""BDI securities lending renewals — the contract renewals of *empréstimos de ativos* (BTB).

Reads B3's ``Renewals`` table from the Boletim Diário do Pregão: one row per renewed contract
for a given trading session, with the instrument, the contract quantity and financial value,
the remuneration rate, the trade number and the lender and borrower participants.

Layout: layout inferido do payload ao vivo (session 2026-12-04); B3 publishes no glossary for
this table.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiBtbRenewalsReader

    df = BdiBtbRenewalsReader(date(2026, 12, 4)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão (BDI), table ``Renewals``,
   https://arquivos.b3.com.br/bdi/table/Renewals/{date}/{date}/{page}/{size}
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.btb_renewals import (
    BDI_BTB_RENEWALS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiBtbRenewalsReader(_BaseBdiReader):
    """Reader for the BDI securities lending renewals (``Renewals``).

    Genuinely paginated: a session spans many 1 000-row pages (24 on 2026-12-04, then an empty
    page), so ``int_max_pages`` is ``None`` and the read runs until exhaustion. ``str_sort`` asks
    for ``TradeNumber``, which is unique per row (23 386 distinct values in 23 386 rows on
    2026-12-04), so a page boundary cannot repeat or lose a row.

    The layout is inferred from the live payload (layout inferido do payload ao vivo): B3
    publishes no glossary for this table.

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
        Sort sent as ``?sort=``; the trade number identifies one row.
    list_date_cols : tuple of str
        ``DT_REF`` (trading session).
    dict_dtypes : dict of {str: str}
        Explicit column types. The quantity, trade number and participant codes are whole
        numbers, nullable ``Int64``. ``BORROWER`` and ``LENDER`` are the group headers of B3's
        table: ``null`` on every row, typed as strings so they stay stable across sessions.
    list_decimal_cols : tuple of str
        ``BTBCONTRACT_FINANCIAL_VALUE`` and ``REMUNERATION_RATE_PERCENT``, kept as exact
        :class:`decimal.Decimal` at the source's own scale.
    """

    str_source_key = "bdi_btb_renewals"
    str_endpoint = "Renewals"
    cls_contract = BDI_BTB_RENEWALS
    int_max_pages = None
    str_sort = "TradeNumber"
    list_date_cols = ("DT_REF",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "ASSET_OBJECT_ISIN": "str",
        "BTBCONTRACT_QUANTITY": "Int64",
        "TRADE_NUMBER": "Int64",
        "MARKET_TYPE": "str",
        "RENEWAL_TYPE": "str",
        "LENDER_PARTICIPANT_CODE": "Int64",
        "LENDER_PARTICIPANT_NAME": "str",
        "BORROWER_PARTICIPANT_CODE": "Int64",
        "BORROWER_PARTICIPANT_NAME": "str",
        "BORROWER": "str",
        "LENDER": "str",
    }
    list_decimal_cols = (
        "BTBCONTRACT_FINANCIAL_VALUE",
        "REMUNERATION_RATE_PERCENT",
    )
