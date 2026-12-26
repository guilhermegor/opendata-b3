"""BDI derivatives summary trades — the day's derivatives trading summary by contract line.

Reads B3's ``DerivativesOperation2`` table from the Boletim Diário do Pregão: one row per contract
line, subtotal and grand total for a given trading session, with the number of trades, the
contracts traded and the total volume in BRL and USD.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload, session
2026-12-10); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDerivativesSummaryTradesReader

    df = BdiDerivativesSummaryTradesReader(date(2026, 12, 10)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Derivativos - resumo das operações"
   (``https://arquivos.b3.com.br/bdi/table/DerivativesOperation2/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_summary_trades import (
    BDI_DERIVATIVES_SUMMARY_TRADES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesSummaryTradesReader(_BaseBdiReader):
    """Reader for the BDI derivatives operations summary (``DerivativesOperation2``).

    A short table (116 rows on 2026-12-10) served on one page. Asking for a second page does not
    end the read: the endpoint echoes page 1, so ``int_max_pages`` stays at ``1``. The ticker is
    empty on subtotal and total rows, so ``ORDER_COL`` is the unique row key.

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
        The text columns, and ``NMBR_TRADES_DAY``, ``NMBR_CNTRCTS_DAY`` and ``ORDER_COL`` as
        integers.
    list_decimal_cols : tuple of str
        The total volumes in BRL and USD, kept as exact :class:`decimal.Decimal` from the
        source's own text.
    """

    str_source_key = "bdi_derivatives_summary_trades"
    str_endpoint = "DerivativesOperation2"
    cls_contract = BDI_DERIVATIVES_SUMMARY_TRADES
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "CATEGORY": "str",
        "MARKET": "str",
        "DERIVATIVES": "str",
        "TIPO": "str",
        "NMBR_TRADES_DAY": "Int64",
        "NMBR_CNTRCTS_DAY": "Int64",
        "ORDER_COL": "Int64",
    }
    list_decimal_cols = ("TOTAL_VLM_RS", "TOTAL_VLM_US")
