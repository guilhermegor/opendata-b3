"""BDI registered securities lending — the daily summary of *empréstimos registrados* (BTB).

Reads B3's ``BTBLoanBalance`` table from the Boletim Diário do Pregão: one row per instrument and
market for a given trading session, with the number of contracts, the quantity of assets lent,
the financial volume in BRL and the donor/taker rates.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiBtbLoanBalanceReader

    df = BdiBtbLoanBalanceReader(date(2026, 12, 4)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.btb_loan_balance import (
    BDI_BTB_LOAN_BALANCE,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiBtbLoanBalanceReader(_BaseBdiReader):
    """Reader for the BDI registered securities lending (``BTBLoanBalance``).

    Genuinely paginated: a session spans several 1 000-row pages (five on 2026-12-04, then an
    empty page), so ``int_max_pages`` is ``None`` and the read runs until exhaustion. The
    B3 sorts by ticker only, and rows tied on it change order between requests, so a page
    boundary can repeat one row and lose another (on 2026-12-04, ``SNCI11`` and ``BMMT11`` went
    missing). ``str_sort`` asks for ``TckrSymb,Market``, which is unique per row.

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
        Sort sent as ``?sort=``; ticker and market identify one row.
    list_date_cols : tuple of str
        ``RPT_DT`` (hidden report date) and ``DT_REF`` (trading session).
    dict_dtypes : dict of {str: str}
        Explicit column types. ``QTY_CTRCTS_DAY`` (contracts) and ``VAL_CTRCTS_DAY`` (assets) are
        counts, nullable ``Int64``. ``DNR`` and ``TKR`` are the donor/taker group headers of
        B3's table: ``null`` on every row, typed as strings so they stay stable across sessions.
    list_decimal_cols : tuple of str
        The six rates and ``BRLVALUE`` (financial volume), kept as exact
        :class:`decimal.Decimal` at the source's own scale.
    """

    str_source_key = "bdi_btb_loan_balance"
    str_endpoint = "BTBLoanBalance"
    cls_contract = BDI_BTB_LOAN_BALANCE
    int_max_pages = None
    str_sort = "TckrSymb,Market"
    list_date_cols = ("RPT_DT", "DT_REF")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "ISIN": "str",
        "COMPANY": "str",
        "MARKET": "str",
        "QTY_CTRCTS_DAY": "Int64",
        "VAL_CTRCTS_DAY": "Int64",
        "DNR": "str",
        "TKR": "str",
    }
    list_decimal_cols = (
        "DNR_MIN_RATE",
        "DNR_AVRG_RATE",
        "DNR_MAX_RATE",
        "TKR_MIN_RATE",
        "TKR_AVRG_RATE",
        "TKR_MAX_RATE",
        "BRLVALUE",
    )
