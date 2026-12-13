"""BDI valid lots for Conilon coffee settlement — the lots fit to settle a futures contract.

Reads B3's ``CNLValidLotsSettle`` table from the Boletim Diário do Mercado (*Lotes válidos para a
liquidação de contratos - café Conilon*, classification *Indicadores e informativos*): per
expiration and discount tier of a session, how many certified lots are valid for settlement.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiCnlValidLotsSettleReader

    df = BdiCnlValidLotsSettleReader(date(2026, 12, 9)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.cnl_valid_lots_settle import (
    BDI_CNL_VALID_LOTS_SETTLE,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiCnlValidLotsSettleReader(_BaseBdiReader):
    """Reader for the BDI Conilon valid lots (``CNLValidLotsSettle``).

    A session is a handful of rows at most (one on every session read, 2026-11-11 to
    2026-12-09), far under the page cap, but the table is declared paginated: ``int_max_pages``
    is ``None``, so the read stops at the first empty page (page 2 of 2026-12-09 is empty). The
    ticker alone cannot be trusted to break ties, so no ``?sort=`` is sent; the default order is
    assumed stable for a table this small (unproven: the one-row probe cannot show it).

    No B3 layout document exists for this table, so the eight columns are **inferred from the
    live payload**, which names them. Three of the API's field names disagree with their own
    labels and are kept as the source sends them: ``Base`` is labelled *Ágio+* and ``DesAgio`` is
    labelled *Base* (``Agio`` is *Ágio++*), and ``Perce`` is labelled *Total (%)*. The labels
    are the source's own word and the only evidence for the meaning: ``AGIO`` and ``BASE`` have
    been ``0`` on every session read, so the data cannot yet tell *Ágio+* from *Base*. The
    data is only consistent with ``TOTAL = AGIO + BASE + DES_AGIO`` (``TOTAL = DES_AGIO`` while
    the others are ``0``) and with ``PERCE`` as the row's share of the day (always ``100`` on
    the single row). The Arabica sibling, ``ValidLotsSettle``, has a **different** layout (nine
    columns, an extra ``NonStandard``, labels that match their field names), so it is no
    evidence here. Every row
    also carries one trailing position no column names, always ``null``, which the base trims.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : None
        Read until the source returns an empty page.
    dict_dtypes : dict of {str: str}
        ``TCKR`` (the expiration code, ``F27``) and ``TCKR_SYMB`` (the tier's display label,
        ``F27  - Vértice 0.0``, with its double space) are text. ``AGIO``, ``BASE``, ``DES_AGIO``
        and ``TOTAL`` are whole lot counts, nullable ``Int64``.
    list_decimal_cols : tuple of str
        ``PERCE`` (labelled *Total (%)*, 0 to 100) and ``PERCE_DESAGIO`` (the discount
        percentage of the tier), kept as exact :class:`decimal.Decimal`.
    """

    str_source_key = "bdi_cnl_valid_lots_settle"
    str_endpoint = "CNLValidLotsSettle"
    cls_contract = BDI_CNL_VALID_LOTS_SETTLE
    int_max_pages = None
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR": "str",
        "TCKR_SYMB": "str",
        "AGIO": "Int64",
        "BASE": "Int64",
        "DES_AGIO": "Int64",
        "TOTAL": "Int64",
    }
    list_decimal_cols = ("PERCE", "PERCE_DESAGIO")
