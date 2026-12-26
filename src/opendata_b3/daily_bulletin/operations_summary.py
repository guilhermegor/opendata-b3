"""BDI reader of the summary of the stock market operations.

Reads B3's ``StocksOperationSummary`` table from the Boletim Diário do Pregão: the
session's trades, titles and value by kind of operation, then index and segment
shares. Rows mix parts, subtotals and overlapping slices: do not add them up.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiOperationsSummaryReader

    df = BdiOperationsSummaryReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``StocksOperationSummary``
   (``https://arquivos.b3.com.br/bdi/table/StocksOperationSummary/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.operations_summary import (
    BDI_OPERATIONS_SUMMARY,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiOperationsSummaryReader(_BaseBdiReader):
    """Reader for the BDI ``StocksOperationSummary`` table, served on one page.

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

    str_source_key = "bdi_operations_summary"
    str_endpoint = "StocksOperationSummary"
    cls_contract = BDI_OPERATIONS_SUMMARY
    dict_dtypes = {  # noqa: RUF012 - declarative class config
        "TCKR_SYMB": "str",
        "NMBR_TRADES_DAY": "Int64",
        "THOUSAND_TITLES": "Int64",
        "ORDER_COL": "Int64",
    }
    list_decimal_cols = (
        "PART1",
        "VALUE_IN_THOUSAND",
        "PART2",
    )
