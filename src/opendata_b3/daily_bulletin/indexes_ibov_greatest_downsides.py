"""BDI Indexes Ibov Greatest Downsides — the largest losses among IBOVESPA stocks.

Reads B3's ``IbovespaStockBiggestLow`` table from the Boletim Diário do Pregão. Everything but the
declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload, 19 sessions from
2026-11-27 to 2026-12-23); B3 publishes no document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiIndexesIbovGreatestDownsidesReader

    df = BdiIndexesIbovGreatestDownsidesReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Ações do IBOVESPA - maiores baixas"
   (``https://arquivos.b3.com.br/bdi/table/IbovespaStockBiggestLow/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_ibov_greatest_downsides import (  # noqa: E501
    BDI_INDEXES_IBOV_GREATEST_DOWNSIDES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiIndexesIbovGreatestDownsidesReader(_BaseBdiReader):
    """Reader for the BDI table ``IbovespaStockBiggestLow``.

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

    str_source_key = "bdi_indexes_ibov_greatest_downsides"
    str_endpoint = "IbovespaStockBiggestLow"
    cls_contract = BDI_INDEXES_IBOV_GREATEST_DOWNSIDES
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "COD": "str",
    }
    list_decimal_cols = ("PRICE", "OSCILLATION_DESC")
