"""BDI equities in custody for the ADR program — the daily *ações custodiadas* table.

Reads B3's ``Custody`` table from the Boletim Diário do Pregão (Clearing e depositária): one row
per company and share class with the quantity of shares held in custody for the ADR program on a
given trading session.

Layout: B3 publishes no glossary for this table; the layout is inferred from the live payload
(session 2026-12-09, 64 rows).

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

References
----------
B3, *Boletim Diário do Pregão*, table "Ações custodiadas - programa de ADR":
``https://arquivos.b3.com.br/bdi/table/Custody/<start>/<end>/<page>/<pageSize>``.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiClearingAdrCustodyReader

    df = BdiClearingAdrCustodyReader(date(2026, 12, 9)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.clearing_adr_custody import (
    BDI_CLEARING_ADR_CUSTODY,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiClearingAdrCustodyReader(_BaseBdiReader):
    """Reader for the BDI equities in custody for the ADR program (``Custody``).

    Single-page: the session fits in one response (64 rows on 2026-12-09), so the inherited
    ``int_max_pages = 1`` applies. ``TCKR_SYMB`` and ``TYPE`` identify one row. Each row also
    carries a fourth, unnamed position, always ``null``, which the base trims.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_dtypes : dict of {str: str}
        Explicit column types. ``TCKR_SYMB`` holds the company name (the source's own field
        name is kept); ``QTY_STOCKS`` is a count, nullable ``Int64``.
    """

    str_source_key = "bdi_clearing_adr_custody"
    str_endpoint = "Custody"
    cls_contract = BDI_CLEARING_ADR_CUSTODY
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "TYPE": "str",
        "QTY_STOCKS": "Int64",
    }
