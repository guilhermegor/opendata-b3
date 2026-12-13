"""BDI electronic forward — trades and volume per expiration of the *Termo eletrônico*.

Reads B3's ``EletronicTerm`` table from the Boletim Diário do Mercado (*Termo eletrônico*,
classification *Derivativos de balcão*): per expiration of a session, the number of electronic
forward trades and their volume in BRL and USD.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiEletronicTermReader

    df = BdiEletronicTermReader(date(2026, 12, 9)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.eletronic_term import BDI_ELETRONIC_TERM
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiEletronicTermReader(_BaseBdiReader):
    """Reader for the BDI electronic forward (``EletronicTerm``).

    A session is at most a handful of rows (0 to 5 on every session read, 2026-11-13 to
    2026-12-09), far under the page cap, but the table is declared paginated: ``int_max_pages``
    is ``None``, so the read stops at the first empty page (page 2 of 2026-12-09 is empty). Every
    row carries the same ticker text, so ``str_sort`` names every column: no two distinct rows tie,
    and a page boundary cannot repeat one row and lose another. Measured on 2026-11-27, the sorted
    and the default reads return the same rows in the same order.

    No B3 layout document exists for this table (the *Glossário Derivativos de balcão* only
    explains how the volume is computed), so the five columns are **inferred from the live
    payload**, which names them. ``TckrSymb`` is not an instrument code here: it is the constant
    description ``Termo de Taxa de Câmbio`` (exchange-rate forward) and is kept as the source
    sends it. Every row also carries one trailing position no column names, always ``null``,
    which the base trims. The table carries no date column besides the expiration.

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
        ``TCKR_SYMB`` is text; ``NMBR_BUSINESSES`` is a count, nullable ``Int64``.
    list_decimal_cols : tuple of str
        ``NATIONAL_VOL`` (BRL) and ``INTERNATIONAL_VOL`` (USD) are money, summed downstream:
        kept as exact :class:`decimal.Decimal` at the source's own scale, never ``float64``.
    """

    str_source_key = "bdi_eletronic_term"
    str_endpoint = "EletronicTerm"
    cls_contract = BDI_ELETRONIC_TERM
    int_max_pages = None
    str_sort = "TckrSymb,DueDate,NmbrBusinesses,NationalVol,InternationalVol"
    list_date_cols = ("DUE_DATE",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "NMBR_BUSINESSES": "Int64",
    }
    list_decimal_cols = ("NATIONAL_VOL", "INTERNATIONAL_VOL")
