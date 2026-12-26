"""BDI debenture repurchase trades — *Debêntures negociações compromissadas*.

Reads B3's ``Repodebenture`` table from the Boletim Diário do Pregão: the repurchase (repo)
trades in debentures registered on B3's NoMe platform for a given trading session, one row per
instrument and commitment date, with the number of trades, the quantity traded, the term in days
and the financial value in BRL.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiRepodebentureReader

    df = BdiRepodebentureReader(date(2026, 12, 4)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.repodebenture import BDI_REPODEBENTURE
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiRepodebentureReader(_BaseBdiReader):
    """Reader for the BDI debenture repurchase trades (``Repodebenture``).

    Paginated: a session spans four 1 000-row pages (3 505 rows on 2026-12-04), so
    ``int_max_pages`` is ``None`` and the read runs until the first empty page. The source
    sends no total. ``str_sort`` names every column except the report date, which is constant
    within a session: no two rows tie on it, so a page boundary cannot repeat one row and lose
    another. Measured on 2026-12-01, 03 and 04, the default and the sorted reads return the
    same rows, with none repeated.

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
        Sort sent as ``?sort=``; unique per row.
    list_date_cols : tuple of str
        ``RPT_DT`` (reference date) and ``COMMITMENT_DATE`` (the day the trade must be settled)
        arrive as ISO timestamps and are coerced to pure :class:`datetime.date`.
    dict_dtypes : dict of {str: str}
        Explicit column types, covering every non-date, non-decimal column. The trade count,
        the quantity and the term in days are counts, nullable ``Int64``.
    list_decimal_cols : tuple of str
        ``FINANCIAL_VALUE`` (BRL) is money, summed downstream: kept as an exact
        :class:`decimal.Decimal` at the source's own scale, never ``float64``.
    """

    str_source_key = "bdi_repodebenture"
    str_endpoint = "Repodebenture"
    cls_contract = BDI_REPODEBENTURE
    int_max_pages = None
    str_sort = "TckrSymb,CommitmentDate,Term,NumberOfDealings,QuantityTraded,FinancialValue"
    list_date_cols = ("RPT_DT", "COMMITMENT_DATE")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "NUMBER_OF_DEALINGS": "Int64",
        "QUANTITY_TRADED": "Int64",
        "TERM": "Int64",
    }
    list_decimal_cols = ("FINANCIAL_VALUE",)
