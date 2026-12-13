"""BDI DI over rates — the overnight interbank deposit (DI) rate of each trading session.

Reads B3's ``DIover`` table from the Boletim Diário do Mercado: one row per session, with the
number of operations, the financial volume, the average rate, the daily capitalisation factor and
the SELIC rate.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiDiOverReader

    df = BdiDiOverReader(date(2026, 12, 4)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.di_over import BDI_DI_OVER
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDiOverReader(_BaseBdiReader):
    """Reader for the BDI DI over rates (``DIover``).

    Single page by design: a session is **one row** (``RPT_DT`` identifies it), so the table can
    never reach the 1 000-row page cap and needs neither ``int_max_pages = None`` nor a
    ``str_sort``. Measured live on 2026-12-07: one row for 2026-12-03 and 2026-12-04, none for a
    holiday (2026-11-20) or a weekend. A holiday read returns an empty, contract-shaped frame.

    The six columns follow B3's glossary *Taxas DI Over* (version of 15/12/2025) and a live
    response, which agree on count, order and meaning. The glossary types every value
    "alfanumérico", but the source sends JSON numbers, so they are typed as numbers. The glossary
    also says a missing value shows as "-"; the source sends JSON ``null`` instead (the volume of
    2025-12-08 to 2025-12-11), which becomes a missing value, never ``0``.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_field_renames : dict of {str: str}
        The API publishes the glossary's *Número de operações* under the field code
        ``TckrSymb`` (its own column header reads "Número de operações"). Kept as is it would
        publish ``TCKR_SYMB`` holding a count, which a consumer joining on that column — a ticker
        everywhere else in the library — would match against instrument codes and silently get
        nothing.
    list_date_cols : tuple of str
        ``RPT_DT`` is the trading session the rates belong to.
    dict_dtypes : dict of {str: str}
        ``NMBR_OPS`` is a count, a nullable ``Int64``.
    list_decimal_cols : tuple of str
        The financial volume carries cents (``3545440.05``) and the three rates and the factor
        carry up to eight decimals (``1.00050788``). All are kept as exact
        :class:`decimal.Decimal` at the source's own scale: the factor compounds over 252 business
        days, so a binary float's error would grow with the series.
    """

    str_source_key = "bdi_di_over"
    str_endpoint = "DIover"
    cls_contract = BDI_DI_OVER
    # Keyed by the API's own field names, applied before the UPPER_SNAKE_CASE conversion.
    dict_field_renames = {"TckrSymb": "NmbrOps"}  # noqa: RUF012 - declarative class-level config
    list_date_cols = ("RPT_DT",)
    dict_dtypes = {"NMBR_OPS": "Int64"}  # noqa: RUF012 - declarative class-level config
    list_decimal_cols = ("FINANCIAL_VOLUME", "AVERAGE", "DAILY_FACTOR", "SELIC_RATE")
