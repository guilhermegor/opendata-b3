"""BDI reader of the reference values (IOPV) of the ETF shares.

Reads B3's ``IOPV`` table from the Boletim Diário do Pregão: the behaviour of the
reference values of ETF shares in the session. Despite the module name, this is not
index OHLC data. One row per ``TCKR_SYMB``; ``OSCILLATION`` is text.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Layout inferido do payload ao vivo (layout inferred from the live payload); B3 publishes no
document for it.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiIndexesOchlReader

    df = BdiIndexesOchlReader(date(2026, 12, 22)).read()

References
----------
.. [1] B3, Boletim Diário do Pregão, table ``IOPV``
   (``https://arquivos.b3.com.br/bdi/table/IOPV/<start>/<end>/<page>/<pageSize>``).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_ochl import (
    BDI_INDEXES_OCHL,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiIndexesOchlReader(_BaseBdiReader):
    """Reader for the BDI ``IOPV`` table, served on one page.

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

    str_source_key = "bdi_indexes_ochl"
    str_endpoint = "IOPV"
    cls_contract = BDI_INDEXES_OCHL
    dict_dtypes = {  # noqa: RUF012 - declarative class config
        "TCKR_SYMB": "str",
        "OSCILLATION": "str",
    }
    list_decimal_cols = (
        "OPENING",
        "MINIMUM",
        "AVERAGE",
        "MAXIMUM",
        "CLOSING",
    )
