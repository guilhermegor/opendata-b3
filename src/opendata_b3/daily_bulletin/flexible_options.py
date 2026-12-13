"""BDI flexible options — trades, volume and average prices per series of *Opções flexíveis*.

Reads B3's ``FlexibleOptions`` table from the Boletim Diário do Mercado (*Opções flexíveis*,
classification *Derivativos de balcão*): per series of a session, the number of trades, the volume
in BRL, the average premium and the average strike price.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiFlexibleOptionsReader

    df = BdiFlexibleOptionsReader(date(2026, 12, 9)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.flexible_options import (
    BDI_FLEXIBLE_OPTIONS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiFlexibleOptionsReader(_BaseBdiReader):
    """Reader for the BDI flexible options (``FlexibleOptions``).

    A session is 800 to 1 200 rows, so the table is **paginated**: ``int_max_pages`` is ``None``
    and the read stops at the first empty page. Measured on the 13 sessions of 2026-11-19 to
    2026-12-09: 806 rows on 2026-12-09 fit one page, 1 172 rows on 2026-11-30 take two. B3 sorts by
    ticker alone and a ticker repeats across expirations, so ``str_sort`` names every column:
    without it a page boundary can repeat one row and lose another. With it, two reads of
    2026-11-30 return the same rows in the same order, and the ``(TckrSymb, OptionType, OptionNeg,
    DueDate)`` key is unique on the three sessions checked (2026-11-27, 2026-11-30, 2026-12-09).

    No B3 layout document exists for this table (the *Glossário Derivativos de balcão* only
    explains how the volume is computed), so the eight columns are **inferred from the live
    payload**, which names them. ``TckrSymb`` mixes listed tickers (``ABEV3``) and B3 series
    codes (``OFC``, ``FBC``); it is kept as the source sends it. Every row also carries one
    trailing position no column names, always ``null``, which the base trims.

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
        Sort sent as ``?sort=``; names every column.
    list_date_cols : tuple of str
        ``DUE_DATE`` (the expiration) arrives as an ISO timestamp at midnight and is coerced to
        pure :class:`datetime.date`.
    dict_dtypes : dict of {str: str}
        ``TCKR_SYMB``, ``OPTION_TYPE`` and ``OPTION_NEG`` are text; ``NMBR_BUSINESSES`` is a
        count, nullable ``Int64``.
    list_decimal_cols : tuple of str
        ``NATIONAL_VOL`` (BRL), ``AVRG_PREMIUM`` and ``AVRG_PRICE`` (BRL per unit, up to seven
        decimal places) are money: kept as exact :class:`decimal.Decimal` at the source's own
        scale, never ``float64``.
    """

    str_source_key = "bdi_flexible_options"
    str_endpoint = "FlexibleOptions"
    cls_contract = BDI_FLEXIBLE_OPTIONS
    int_max_pages = None
    str_sort = (
        "TckrSymb,OptionType,OptionNeg,DueDate,NmbrBusinesses,NationalVol,AvrgPremium,AvrgPrice"
    )
    list_date_cols = ("DUE_DATE",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "OPTION_TYPE": "str",
        "OPTION_NEG": "str",
        "NMBR_BUSINESSES": "Int64",
    }
    list_decimal_cols = ("NATIONAL_VOL", "AVRG_PREMIUM", "AVRG_PRICE")
