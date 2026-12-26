"""BDI Stocks Most Traded — the most traded assets of B3's cash (spot) market.

Reads B3's ``InCash`` table from the Boletim Diário do Pregão. Everything but the
declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload, 19 sessions from
2026-11-27 to 2026-12-23); B3 publishes no document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiStocksMostTradedReader

    df = BdiStocksMostTradedReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Ações mais negociadas - à vista"
   (``https://arquivos.b3.com.br/bdi/table/InCash/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_most_traded import (  # noqa: E501
    BDI_STOCKS_MOST_TRADED,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiStocksMostTradedReader(_BaseBdiReader):
    """Reader for the BDI table ``InCash``.

    A short ranking served on one page; the number of rows is not fixed. Asking for a second
    page echoes page 1, so ``int_max_pages`` stays at ``1``.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        One page: the endpoint echoes page 1 for any page number.
    dict_dtypes : dict of {str: str}
        The ticker and the specification code, as text.
    list_decimal_cols : tuple of str
        The numeric columns, kept as exact :class:`decimal.Decimal` from the source's own text.
    """

    str_source_key = "bdi_stocks_most_traded"
    str_endpoint = "InCash"
    cls_contract = BDI_STOCKS_MOST_TRADED
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "COD": "str",
    }
    list_decimal_cols = ("VLM_TRADED_DAY", "PARTICIPATION")
