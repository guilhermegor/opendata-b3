"""BDI reader of the average daily stock volume of each month.

Reads B3's ``AverageChart`` table from the Boletim Diário do Pregão: the average
daily volume of stocks, in R$ millions, for each of the last months. ``TCKR_SYMB``
holds the same date as ``RPT_DT``, not a ticker.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiStocksMonthlyVolumesReader

    df = BdiStocksMonthlyVolumesReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``AverageChart``
   (``https://arquivos.b3.com.br/bdi/table/AverageChart/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_monthly_volumes import (
    BDI_STOCKS_MONTHLY_VOLUMES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiStocksMonthlyVolumesReader(_BaseBdiReader):
    """Reader for the BDI ``AverageChart`` table, served on one page.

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

    str_source_key = "bdi_stocks_monthly_volumes"
    str_endpoint = "AverageChart"
    cls_contract = BDI_STOCKS_MONTHLY_VOLUMES
    dict_dtypes = {}  # noqa: RUF012 - every column is a date or a Decimal
    list_date_cols = (
        "RPT_DT",
        "TCKR_SYMB",
    )
    list_decimal_cols = ("LAST_PRIC",)
