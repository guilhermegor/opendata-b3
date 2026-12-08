"""BDI TDA — the nominal value of each TDA type (*TDA - Valores nominais*).

Reads B3's ``TDA`` table from the Boletim Diário do Mercado. B3 publishes it **once a month**,
on the fifth business day; every other session returns no rows.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiTdaReader

    df = BdiTdaReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import BDI_TDA
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiTdaReader(_BaseBdiReader):
    """Reader for the BDI TDA nominal values (``TDA``).

    Single page: about fifteen rows when published (15 on 2026-12-07, the fifth business day
    of December). Any other session, such as 2026-12-03 or 2026-12-04, returns an empty,
    contract-shaped frame, as does a holiday.

    The columns follow B3's glossary *TDA - Valores nominais (Balcão)* (15/12/2025) and live
    responses (2026-12-07): the same three fields, in the same order. Two differences from the
    glossary: it names the third field *Volume nominal* and calls it alphanumeric, while the
    source calls it ``NominalValue`` and sends a number with two decimals (``106.45``), which
    reads as a unit value rather than a volume; the published name is the source's. And
    ``RptDt`` carries the publication day (``2026-12-07``), not the month the glossary
    declares (``MM/AAAA``). B3 states that data before 11/12/2025 is on its
    *Histórico de Renda Fixa* page, not here.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_field_renames : dict of {str: str}
        ``TckrSymb`` holds the TDA **type** (``TDA1``, ``TDAM``…), not a ticker, so it is
        published as ``TDA_TYPE``.
    list_date_cols : tuple of str
        The publication date.
    dict_dtypes : dict of {str: str}
        ``TDA_TYPE`` is text.
    list_decimal_cols : tuple of str
        The nominal value, exact :class:`decimal.Decimal`.
    """

    str_source_key = "bdi_tda"
    str_endpoint = "TDA"
    cls_contract = BDI_TDA
    dict_field_renames = {"TckrSymb": "TdaType"}  # noqa: RUF012 - declarative config
    list_date_cols = ("RPT_DT",)
    dict_dtypes = {"TDA_TYPE": "str"}  # noqa: RUF012 - declarative class-level config
    list_decimal_cols = ("NOMINAL_VALUE",)
