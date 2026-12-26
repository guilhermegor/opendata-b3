"""BDI reader of the session's swap trades.

Reads B3's ``SwapFlex`` table from the Boletim Diário do Pregão: trades, volume and
average rate of fixed income swaps by maturity. ``TCKR_SYMB`` holds the swap's pair
of indexes (``DI1 x PRE``), not a ticker.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document that defines these columns.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiSwapFlexReader

    df = BdiSwapFlexReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``SwapFlex``
   (``https://arquivos.b3.com.br/bdi/table/SwapFlex/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.swap_flex import (
    BDI_SWAP_FLEX,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiSwapFlexReader(_BaseBdiReader):
    """Reader for the BDI ``SwapFlex`` table, served on one page.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_dtypes : dict of {str: str}
        Text and integer columns; dates and decimals are listed apart.
    """

    str_source_key = "bdi_swap_flex"
    str_endpoint = "SwapFlex"
    cls_contract = BDI_SWAP_FLEX
    dict_dtypes = {  # noqa: RUF012 - declarative class config
        "TCKR_SYMB": "str",
        "NMBR_BUSINESSES": "Int64",
    }
    list_date_cols = ("DUE_DATE",)
    list_decimal_cols = (
        "NATIONAL_VOL",
        "AVRG_DAILY_RATE",
    )
