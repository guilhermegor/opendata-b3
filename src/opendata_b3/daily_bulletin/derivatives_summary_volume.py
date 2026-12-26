"""BDI derivatives summary volume — the derivatives contract volume by period.

Reads B3's ``DailyAverageDerivatives2`` table from the Boletim Diário do Pregão: the contracts
traded in the session and the daily average over the month, quarter, half-year and year (and
each previous period), with and without mini contracts.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload, session
2026-12-10); B3 publishes no glossary for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDerivativesSummaryVolumeReader

    df = BdiDerivativesSummaryVolumeReader(date(2026, 12, 10)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, "Derivativos"
   (``https://arquivos.b3.com.br/bdi/table/DailyAverageDerivatives2/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_summary_volume import (
    BDI_DERIVATIVES_SUMMARY_VOLUME,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesSummaryVolumeReader(_BaseBdiReader):
    """Reader for the BDI derivatives volume summary (``DailyAverageDerivatives2``).

    A nine-row table served on one page. Asking for a second page does not end the read: the
    endpoint echoes page 1, so ``int_max_pages`` stays at ``1``. ``TCKR_SYMB`` carries the
    period label (*Dia*, *Mês*, *Ano anterior*...), not a ticker.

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
        The period label as text and ``COL_ORDER`` as an integer.
    list_decimal_cols : tuple of str
        The totals with and without minis. Every row but *Dia* is a daily average with a
        fractional part, so both are kept as exact :class:`decimal.Decimal` from the source's
        own text.
    """

    str_source_key = "bdi_derivatives_summary_volume"
    str_endpoint = "DailyAverageDerivatives2"
    cls_contract = BDI_DERIVATIVES_SUMMARY_VOLUME
    int_max_pages = 1
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "COL_ORDER": "Int64",
    }
    list_decimal_cols = ("TOTAL_WITH_MINIS", "TOTAL_NO_MINIS")
