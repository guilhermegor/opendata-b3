"""BDI valid lots for Arabica coffee settlement — the lots fit to settle a futures contract.

Reads B3's ``ValidLotsSettle`` table from the Boletim Diário do Mercado (*Lotes válidos para a
liquidação de contratos - café Arábica*, classification *Indicadores e informativos*): per
expiration and discount tier of a session, how many certified lots are valid for settlement,
split by premium (*Ágio*), base, discount (*Deságio*) and non-standard lots.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload, sessions 2026-11-13 to
2026-12-10); B3 publishes no layout document for this table.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import (
        BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader,
    )

    df = BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader(date(2026, 12, 10)).read()

References
----------
.. [1] B3, Boletim Diário do Mercado, "Lotes válidos para a liquidação de contratos - café
   Arábica" (``https://arquivos.b3.com.br/bdi/table/ValidLotsSettle/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.derivatives_valid_lots_settlement_arabica_coffee_contracts import (  # noqa: E501
    BDI_DERIVATIVES_VALID_LOTS_SETTLEMENT_ARABICA_COFFEE_CONTRACTS,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader(_BaseBdiReader):
    """Reader for the BDI Arabica coffee valid lots (``ValidLotsSettle``).

    A session is six to eight rows (2026-11-13 to 2026-12-10), one per discount tier, far under
    the page cap. Page 2 comes back **empty**, not an echo of page 1, so ``int_max_pages`` is
    ``None`` and the read stops at the first empty page. No ``?sort=`` is sent: the table never
    nears a page boundary, and ``?sort=TckrSymb`` returns the same rows in the same order.

    No B3 layout document exists for this table, so the nine columns are **inferred from the
    live payload**, which names them. The labels agree with the field names (``Agio`` is
    *Ágio*, ``Base`` is *Base*, ``DesAgio`` is *Deságio*), unlike the Conilon sibling
    ``CNLValidLotsSettle``, which has eight columns and no ``NonStandard``. ``NonStandard``
    (*Fora do padrão*) is hidden on B3's page but served, and ``TOTAL`` is
    ``AGIO + BASE + DES_AGIO + NON_STANDARD`` on every row read. Every row also carries one
    trailing position no column names, always ``null``, which the base trims.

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
        ``TCKR`` (the expiration code, ``Z26``) and ``TCKR_SYMB`` (the tier's display label,
        ``Z26  - Vértice 0.5``, with its double space) are text. ``AGIO``, ``BASE``,
        ``DES_AGIO``, ``NON_STANDARD`` and ``TOTAL`` are whole lot counts, nullable ``Int64``.
    list_decimal_cols : tuple of str
        ``PERCE`` (the row's share of the day's lots, 0 to 100) and ``PERCE_DESAGIO`` (the
        tier's discount percentage), kept as exact :class:`decimal.Decimal` from the source's
        own text.
    """

    str_source_key = "bdi_derivatives_valid_lots_settlement_arabica_coffee_contracts"
    str_endpoint = "ValidLotsSettle"
    cls_contract = BDI_DERIVATIVES_VALID_LOTS_SETTLEMENT_ARABICA_COFFEE_CONTRACTS
    int_max_pages = None
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR": "str",
        "TCKR_SYMB": "str",
        "AGIO": "Int64",
        "BASE": "Int64",
        "DES_AGIO": "Int64",
        "NON_STANDARD": "Int64",
        "TOTAL": "Int64",
    }
    list_decimal_cols = ("PERCE", "PERCE_DESAGIO")
