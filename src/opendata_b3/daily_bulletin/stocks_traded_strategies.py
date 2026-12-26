"""BDI strategy trades.

Reads B3's ``NegotiStrategi`` table from the Boletim Diário do Pregão.

Layout inferido do payload ao vivo (layout inferred from the live payload, 19 sessions from
2026-11-27 to 2026-12-23); B3 publishes no document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiStocksTradedStrategiesReader

    df = BdiStocksTradedStrategiesReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Negociação de estratégias"
   (``https://arquivos.b3.com.br/bdi/table/NegotiStrategi/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_traded_strategies import (  # noqa: E501
    BDI_STOCKS_TRADED_STRATEGIES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiStocksTradedStrategiesReader(_BaseBdiReader):
    """Reader for the BDI table ``NegotiStrategi``, served on one page.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : int
        One page.
    list_date_cols : tuple of str
        The due date.
    dict_dtypes : dict of {str: str}
        Text columns and the integer columns.
    list_decimal_cols : tuple of str
        Strike, maximum, minimum and financial volume.
    """

    str_source_key = "bdi_stocks_traded_strategies"
    str_endpoint = "NegotiStrategi"
    cls_contract = BDI_STOCKS_TRADED_STRATEGIES
    int_max_pages = 1
    list_date_cols = ("DUE_DATE",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "ID_SER": "Int64",
        "TCKR_SYMB": "str",
        "SPECIFICATION": "str",
        "ASSET": "str",
        "MARKET": "str",
        "QTDE": "Int64",
        "NNEG": "Int64",
        "SPREAD": "str",
    }
    list_decimal_cols = ("PEXERC", "MAXI", "MINI", "FINANCIAL_VOL")
