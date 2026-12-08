"""BDI settlement — what B3 settled in over-the-counter fixed income (*Liquidação*).

Reads B3's ``SaleOff`` table from the Boletim Diário do Mercado: the quantity and financial
volume settled in a trading session, per instrument type, operation type and settlement method.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiSaleOffReader

    df = BdiSaleOffReader(date(2026, 12, 7)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import BDI_SALE_OFF
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiSaleOffReader(_BaseBdiReader):
    """Reader for the BDI settlement of over-the-counter fixed income (``SaleOff``).

    Single page by design: a session has one row per instrument type and operation type and
    settlement method (44 to 50 rows on 2026-12-03 to 2026-12-07; 701 over the 16 sessions
    2026-11-16 to 2026-12-07), far below the 1 000-row cap. A holiday or weekend returns an
    empty, contract-shaped frame.

    The columns follow B3's glossary *Liquidação (Balcão)* (20/08/2025) and live responses
    (2026-12-07). The glossary names seven fields; the source sends eight: a hidden ``RptDt``
    that repeats ``DtRef`` (the *Data de referência*), and it puts the instrument before the
    operation date, where the glossary has the reverse. The source order is kept.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    dict_field_renames : dict of {str: str}
        ``TckrSymb`` holds an instrument **type** (``CDCA``, ``CRI``, ``LF``…), not a ticker,
        so it is published as ``INSTRUMENT_TYPE`` (as the ``Stock`` reader does). ``RefDt``,
        the glossary's *Data de Operação*, is published as ``OPERATION_DT`` because next to
        ``DT_REF`` the two reference-date names would be indistinguishable.
    list_date_cols : tuple of str
        Report date, reference date and operation date.
    dict_dtypes : dict of {str: str}
        The instrument type, operation type and settlement method are text. The glossary
        spells the methods ``Bruta_STR``, ``Bruta_Liquidante`` and ``Sem Modalidade``; the
        source sends ``BRUTA_LIQUIDANTE`` and ``SEM MODALIDADE``, returned as sent.
    list_decimal_cols : tuple of str
        The settled quantity (the glossary says "numérico"; other over-the-counter tables send
        fractions) and the volume in reais, exact :class:`decimal.Decimal`.
    """

    str_source_key = "bdi_sale_off"
    str_endpoint = "SaleOff"
    cls_contract = BDI_SALE_OFF
    dict_field_renames = {"TckrSymb": "InstrumentType", "RefDt": "OperationDt"}  # noqa: RUF012
    list_date_cols = ("RPT_DT", "DT_REF", "OPERATION_DT")
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config
        "INSTRUMENT_TYPE": "str",
        "OPERATION_TYPE": "str",
        "SETTLEMENT_METHOD": "str",
    }
    list_decimal_cols = ("QUANTITY", "VOLUME")
