"""BDI repurchase dealings — the consolidated *negociações compromissadas* of fixed income.

Reads B3's ``RepurchaseDealings`` table from the Boletim Diário do Pregão: one row per instrument
type (CCB, CDCA, CPR, CRA, CRI, DEB, LCA, LCI, LF, NC) for a given reference date, with the
average term, the average financial value, the number of dealings and the total financial value.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiRepurchaseDealingsReader

    df = BdiRepurchaseDealingsReader(date(2026, 11, 11)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.repurchase_dealings import (
    BDI_REPURCHASE_DEALINGS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiRepurchaseDealingsReader(_BaseBdiReader):
    """Reader for the BDI repurchase dealings (``RepurchaseDealings``).

    Single page: a session holds at most one row per instrument type, so ten rows at most (8 on
    2026-11-11; the busiest of 228 sessions had 10). Page 2 of that session came back empty and a
    page size of 5 split it into two pages, so the endpoint does paginate and this table simply
    never fills a page. The 1 701 rows of the 228 sessions are unique by reference date and
    instrument type, so no ``str_sort`` is needed.

    B3 publishes this table one business day late, and the glossary describes it as D-1 data;
    the latest session the service held on 2026-12-08 was 2026-11-11.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_date_cols : tuple of str
        ``RPT_DT`` (the day the dealings took place) arrives as an ISO timestamp and is coerced
        to a pure :class:`datetime.date`.
    dict_dtypes : dict of {str: str}
        Explicit column types. ``TCKR_SYMB`` holds the instrument type code, not a ticker.
        ``AVERAGE_TERM`` (days) and ``NUMBER_OF_DEALINGS`` are counts, nullable ``Int64``.
    list_decimal_cols : tuple of str
        ``AVERAGE_FINANCIAL`` and ``FINANCIAL_VALUE`` are money in BRL, kept as exact
        :class:`decimal.Decimal` at the source's own scale. The source mixes integers and decimals
        in them (``12000000`` and ``521129.88``).
    """

    str_source_key = "bdi_repurchase_dealings"
    str_endpoint = "RepurchaseDealings"
    cls_contract = BDI_REPURCHASE_DEALINGS
    list_date_cols = ("RPT_DT",)
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "AVERAGE_TERM": "Int64",
        "NUMBER_OF_DEALINGS": "Int64",
    }
    list_decimal_cols = ("AVERAGE_FINANCIAL", "FINANCIAL_VALUE")
